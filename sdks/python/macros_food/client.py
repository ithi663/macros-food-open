"""Zero-dependency HTTP client for the macros.food REST API."""

from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Mapping

from .errors import (
    AuthenticationError,
    BadRequestError,
    MacrosFoodError,
    NotFoundError,
    RateLimitError,
)
from .types import (
    AllergenMode,
    ApiKeyCreated,
    ApiKeyStatus,
    BarcodeResponse,
    CalculateRecipeResponse,
    CookingMethod,
    Derivation,
    DishFixMode,
    EntityType,
    HealthResponse,
    MealParseResponse,
    PortionConvertResponse,
    RateLimitInfo,
    RecipeComponentInput,
    RecipeIngredientInput,
    RecipeServingToppingInput,
    ReviewState,
    SearchHit,
    SearchResponse,
    SuggestDishFixResponse,
    SuggestResponse,
)

SDK_VERSION = "0.2.0"
DEFAULT_BASE_URL = "https://api.macros.food"


def _parse_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value.strip())
    except ValueError:
        return None


def _parse_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value.strip())
    except ValueError:
        return None


def _extract_rate_limit(headers: Mapping[str, str]) -> RateLimitInfo | None:
    lower = {k.lower(): v for k, v in headers.items()}
    info = RateLimitInfo(
        limit=_parse_int(lower.get("x-ratelimit-limit")),
        remaining=_parse_int(lower.get("x-ratelimit-remaining")),
        daily_limit=_parse_int(lower.get("x-ratelimit-daily-limit")),
        daily_remaining=_parse_int(lower.get("x-ratelimit-daily-remaining")),
        daily_reset=lower.get("x-ratelimit-daily-reset"),
    )
    if (
        info.limit is None
        and info.remaining is None
        and info.daily_limit is None
        and info.daily_remaining is None
        and info.daily_reset is None
    ):
        return None
    return info


class MacrosFoodClient:
    """Zero-dependency Python client for the macros.food global food search API.

    Uses only the Python standard library (`urllib.request`, `urllib.parse`, `json`, `gzip`).
    Supports use as a context manager (`with MacrosFoodClient() as client:`).
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        timeout: float = 15.0,
        *,
        user_agent: str | None = None,
    ) -> None:
        cleaned_base = base_url.strip().rstrip("/")
        if not cleaned_base:
            raise ValueError("base_url must not be empty")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = cleaned_base
        self.api_key = api_key.strip() if api_key and api_key.strip() else None
        self.timeout = float(timeout)
        self.user_agent = user_agent or f"macros-food-python/{SDK_VERSION}"
        self.last_rate_limit: RateLimitInfo | None = None
        self._closed = False

    def __enter__(self) -> MacrosFoodClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the client (idempotent)."""
        self._closed = True

    def _decode_body(self, raw: bytes, headers: Mapping[str, str]) -> Any:
        if not raw:
            return None
        enc = ""
        for k, v in headers.items():
            if k.lower() == "content-encoding":
                enc = v.lower()
                break
        if "gzip" in enc:
            raw = gzip.decompress(raw)
        text = raw.decode("utf-8", errors="replace")
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text

    def _raise_for_status(
        self,
        status: int,
        body: Any,
        headers: dict[str, str],
        reason: str = "",
    ) -> None:
        lower_headers = {k.lower(): v for k, v in headers.items()}
        error_code: str | None = None
        message = f"HTTP {status}"
        if isinstance(body, Mapping):
            raw_err = body.get("error") or body.get("message")
            if isinstance(raw_err, str) and raw_err.strip():
                message = raw_err.strip()
                if " " not in message and message.isascii():
                    error_code = message
            if isinstance(body.get("code"), str):
                error_code = str(body["code"])
        elif isinstance(body, str) and body.strip():
            message = body.strip()
        elif reason:
            message = f"HTTP {status}: {reason}"

        if status == 429:
            retry_after = _parse_float(lower_headers.get("retry-after"))
            limit_rpm = (
                int(body["limit_rpm"])
                if isinstance(body, Mapping) and body.get("limit_rpm") is not None
                else _parse_int(lower_headers.get("x-ratelimit-limit"))
            )
            daily_limit = (
                int(body["daily_limit"])
                if isinstance(body, Mapping) and body.get("daily_limit") is not None
                else _parse_int(lower_headers.get("x-ratelimit-daily-limit"))
            )
            resets_at_utc = (
                str(body["resets_at_utc"])
                if isinstance(body, Mapping) and body.get("resets_at_utc") is not None
                else lower_headers.get("x-ratelimit-daily-reset")
            )
            raise RateLimitError(
                message,
                status_code=status,
                error_code=error_code,
                retry_after=retry_after,
                limit_rpm=limit_rpm,
                daily_limit=daily_limit,
                resets_at_utc=resets_at_utc,
                body=body,
                headers=headers,
            )
        if status == 404:
            raise NotFoundError(
                message,
                status_code=status,
                error_code=error_code,
                body=body,
                headers=headers,
            )
        if status in (401, 403):
            raise AuthenticationError(
                message,
                status_code=status,
                error_code=error_code,
                body=body,
                headers=headers,
            )
        if status in (400, 422):
            raise BadRequestError(
                message,
                status_code=status,
                error_code=error_code,
                body=body,
                headers=headers,
            )
        raise MacrosFoodError(
            message,
            status_code=status,
            error_code=error_code,
            body=body,
            headers=headers,
        )

    def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Mapping[str, Any] | None = None,
        api_key_override: str | None = None,
        allow_404_body: bool = False,
    ) -> tuple[int, Any]:
        if self._closed:
            raise MacrosFoodError("MacrosFoodClient is closed")

        url = f"{self.base_url}{path}"
        if params:
            encoded_pairs: list[tuple[str, str]] = []
            for key, value in params.items():
                if value is None:
                    continue
                if isinstance(value, bool):
                    encoded_pairs.append((key, "true" if value else "false"))
                else:
                    encoded_pairs.append((key, str(value)))
            if encoded_pairs:
                url = f"{url}?{urllib.parse.urlencode(encoded_pairs)}"

        headers: dict[str, str] = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": self.user_agent,
        }
        effective_key = api_key_override if api_key_override is not None else self.api_key
        if effective_key:
            headers["X-API-Key"] = effective_key

        data: bytes | None = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                resp_headers = dict(resp.headers.items())
                self.last_rate_limit = _extract_rate_limit(resp_headers)
                payload = self._decode_body(resp.read(), resp_headers)
                return int(resp.status), payload
        except urllib.error.HTTPError as exc:
            resp_headers = dict(exc.headers.items()) if exc.headers else {}
            self.last_rate_limit = _extract_rate_limit(resp_headers)
            raw_err = exc.read()
            payload = self._decode_body(raw_err, resp_headers)
            if allow_404_body and exc.code == 404 and isinstance(payload, Mapping):
                return 404, payload
            self._raise_for_status(int(exc.code), payload, resp_headers, reason=str(exc.reason))
            raise AssertionError("unreachable")  # pragma: no cover
        except urllib.error.URLError as exc:
            raise MacrosFoodError(f"Network error contacting {url}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise MacrosFoodError(f"Request to {url} timed out after {self.timeout}s") from exc
        except OSError as exc:
            raise MacrosFoodError(f"Transport error contacting {url}: {exc}") from exc

    def search(
        self,
        query: str,
        *,
        limit: int | None = None,
        entity: EntityType | str | None = None,
        country: str | None = None,
        user_country: str | None = None,
        clean_only: bool | None = None,
        include_duplicates: bool | None = None,
        max_kcal: float | None = None,
        min_protein: float | None = None,
        min_protein_g: float | None = None,
        max_carbs: float | None = None,
        max_sugar_g: float | None = None,
        exclude_allergens: str | list[str] | None = None,
        allergen_mode: AllergenMode | str | None = None,
        diet: str | None = None,
        rerank: bool | None = None,
    ) -> SearchResponse:
        """Hybrid lexical + semantic + cross-encoder search (`GET /v1/search`)."""
        excl = (
            ",".join(str(x).strip() for x in exclude_allergens if str(x).strip())
            if isinstance(exclude_allergens, list)
            else exclude_allergens
        )
        _, data = self._request_json(
            "GET",
            "/v1/search",
            params={
                "q": query,
                "limit": limit,
                "entity": entity,
                "country": country,
                "user_country": user_country,
                "clean_only": clean_only,
                "include_duplicates": include_duplicates,
                "max_kcal": max_kcal,
                "min_protein": min_protein,
                "min_protein_g": min_protein_g,
                "max_carbs": max_carbs,
                "max_sugar_g": max_sugar_g,
                "exclude_allergens": excl,
                "allergen_mode": allergen_mode,
                "diet": diet,
                "rerank": rerank,
            },
        )
        return SearchResponse.from_dict(data if isinstance(data, Mapping) else {})

    def suggest(
        self,
        query: str,
        *,
        user_country: str | None = None,
        cc: str | None = None,
        limit: int | None = None,
    ) -> SuggestResponse:
        """Fast prefix & popularity-ranked autocomplete (`GET /v1/suggest`)."""
        country_bias = cc if cc is not None else user_country
        _, data = self._request_json(
            "GET",
            "/v1/suggest",
            params={
                "q": query,
                "cc": country_bias,
                "limit": limit,
            },
        )
        return SuggestResponse.from_dict(data if isinstance(data, Mapping) else {})

    def get_food(
        self,
        canonical_id: str,
        *,
        include_evidence: bool = False,
    ) -> SearchHit:
        """Exact food lookup by canonical ID (`GET /v1/food/{canonical_id}`)."""
        cid = canonical_id.strip()
        if not cid:
            raise ValueError("canonical_id must not be empty")
        encoded = urllib.parse.quote(cid, safe="")
        params = {"include": "evidence"} if include_evidence else None
        _, data = self._request_json("GET", f"/v1/food/{encoded}", params=params)
        return SearchHit.from_dict(data if isinstance(data, Mapping) else {})

    def get_food_evidence(self, canonical_id: str) -> dict[str, Any]:
        """Fetch full L1/L2/L3 regulatory, allergen, bioactive, footprint & recall evidence (`GET /v1/food/{canonical_id}/evidence`)."""
        cid = canonical_id.strip()
        if not cid:
            raise ValueError("canonical_id must not be empty")
        encoded = urllib.parse.quote(cid, safe="")
        _, data = self._request_json("GET", f"/v1/food/{encoded}/evidence")
        return dict(data) if isinstance(data, Mapping) else {}

    def get_concept(self, slug_or_id: str) -> dict[str, Any]:
        """Look up a canonical additive, allergen, or bioactive regulatory concept (`GET /v1/concepts/{slug_or_id}`)."""
        key = slug_or_id.strip()
        if not key:
            raise ValueError("slug_or_id must not be empty")
        encoded = urllib.parse.quote(key, safe="")
        _, data = self._request_json("GET", f"/v1/concepts/{encoded}")
        return dict(data) if isinstance(data, Mapping) else {}

    def check_watch(
        self,
        *,
        gtins: list[str] | None = None,
        canonical_ids: list[str] | None = None,
        exclude_allergens: list[str] | None = None,
        license_lane: str | None = None,
        since_date: str | None = None,
    ) -> dict[str, Any]:
        """Check GTINs and/or canonical IDs against live recalls & allergen change alerts (`POST /v1/watch/check`)."""
        if not gtins and not canonical_ids:
            raise ValueError("Provide at least one of gtins or canonical_ids")
        body: dict[str, Any] = {}
        if gtins is not None:
            body["gtins"] = [str(g).strip() for g in gtins if str(g).strip()]
        if canonical_ids is not None:
            body["canonical_ids"] = [str(c).strip() for c in canonical_ids if str(c).strip()]
        if exclude_allergens is not None:
            body["exclude_allergens"] = [str(a).strip() for a in exclude_allergens if str(a).strip()]
        if license_lane is not None:
            body["license_lane"] = license_lane
        if since_date is not None:
            body["since_date"] = since_date
        _, data = self._request_json("POST", "/v1/watch/check", json_body=body)
        return dict(data) if isinstance(data, Mapping) else {}

    def get_ban_horizon(self) -> dict[str, Any]:
        """Fetch live regulatory ban-horizon summary & EU sister-SKU counts (`GET /v1/evidence/ban-horizon`)."""
        _, data = self._request_json("GET", "/v1/evidence/ban-horizon")
        return dict(data) if isinstance(data, Mapping) else {}

    def lookup_barcode(
        self,
        barcode: str,
        *,
        include_evidence: bool = False,
    ) -> BarcodeResponse:
        """Exact EAN-8 / UPC-A / EAN-13 / GTIN-14 lookup (`GET /v1/barcode/{ean}`).

        Automatically includes `active_recall_alert` when matched against live government
        recall feeds; pass `include_evidence=True` for full additive/bioactive evidence.
        When the server responds with HTTP 404 and `{"found": false, ...}`,
        returns `BarcodeResponse(found=False, barcode=..., food=None)`.
        """
        code = barcode.strip()
        if not code:
            raise ValueError("barcode must not be empty")
        encoded = urllib.parse.quote(code, safe="")
        params = {"include": "evidence"} if include_evidence else None
        status, data = self._request_json(
            "GET",
            f"/v1/barcode/{encoded}",
            params=params,
            allow_404_body=True,
        )
        if status == 404:
            if isinstance(data, Mapping) and data.get("found") is False:
                return BarcodeResponse.from_dict(data)
            raise NotFoundError(
                f"Barcode {code} not found",
                status_code=404,
                body=data,
            )
        return BarcodeResponse.from_dict(data if isinstance(data, Mapping) else {})

    def parse_meal(
        self,
        text: str,
        *,
        user_country: str | None = None,
    ) -> MealParseResponse:
        """Decompose a multi-item natural-language meal (`POST /v1/parse-meal`)."""
        body: dict[str, Any] = {"text": text}
        if user_country is not None:
            body["user_country"] = user_country
        _, data = self._request_json("POST", "/v1/parse-meal", json_body=body)
        return MealParseResponse.from_dict(data if isinstance(data, Mapping) else {})

    def convert_portion(
        self,
        *,
        canonical_id: str | None = None,
        query: str | None = None,
        food: str | None = None,
        quantity: float = 1.0,
        unit: str = "serving",
        user_country: str | None = None,
    ) -> PortionConvertResponse:
        """Convert household, mass, or volume units into grams & macros (`POST /v1/portions/convert`)."""
        effective_query = query if query is not None else food
        if not (canonical_id and canonical_id.strip()) and not (
            effective_query and effective_query.strip()
        ):
            raise ValueError("Provide either canonical_id or query")

        body: dict[str, Any] = {
            "quantity": quantity,
            "unit": unit,
        }
        if canonical_id is not None:
            body["canonical_id"] = canonical_id
        if effective_query is not None:
            body["query"] = effective_query
        if user_country is not None:
            body["user_country"] = user_country

        _, data = self._request_json("POST", "/v1/portions/convert", json_body=body)
        return PortionConvertResponse.from_dict(data if isinstance(data, Mapping) else {})

    def calculate_recipe(
        self,
        *,
        ingredients: list[RecipeIngredientInput | Mapping[str, Any]] | None = None,
        components: list[RecipeComponentInput | Mapping[str, Any]] | None = None,
        lines: list[str] | None = None,
        serving_toppings: list[RecipeServingToppingInput | Mapping[str, Any]] | None = None,
        cooking_method: CookingMethod | str | None = None,
        servings: float | None = None,
        cooked_total_g: float | None = None,
        allow_modeled_yield: bool | None = None,
        user_country: str | None = None,
        formula_id: str | None = None,
        formula_version: int | None = None,
        derivation: Derivation | str | None = None,
        review_state: ReviewState | str | None = None,
    ) -> CalculateRecipeResponse:
        """Compute deterministic cooked dish nutrition via `POST /v1/recipes/calculate`.

        Accepts structured `ingredients`, multi-stage `components`, or free-text `lines`.
        """
        if not ingredients and not components and not lines:
            raise ValueError("Provide at least one of ingredients, components, or lines")
        if servings is not None and servings <= 0:
            raise ValueError("servings must be positive")
        if cooked_total_g is not None and cooked_total_g <= 0:
            raise ValueError("cooked_total_g must be positive")

        body: dict[str, Any] = {}
        if ingredients is not None:
            body["ingredients"] = [
                i.to_payload() if isinstance(i, RecipeIngredientInput) else dict(i)
                for i in ingredients
            ]
        if components is not None:
            body["components"] = [
                c.to_payload() if isinstance(c, RecipeComponentInput) else dict(c)
                for c in components
            ]
        if lines is not None:
            body["lines"] = [str(line) for line in lines]
        if serving_toppings is not None:
            body["serving_toppings"] = [
                t.to_payload() if isinstance(t, RecipeServingToppingInput) else dict(t)
                for t in serving_toppings
            ]
        if cooking_method is not None:
            body["cooking_method"] = cooking_method
        if servings is not None:
            body["servings"] = servings
        if cooked_total_g is not None:
            body["cooked_total_g"] = cooked_total_g
        if allow_modeled_yield is not None:
            body["allow_modeled_yield"] = allow_modeled_yield
        if user_country is not None:
            body["user_country"] = user_country
        if formula_id is not None:
            body["formula_id"] = formula_id
        if formula_version is not None:
            body["formula_version"] = formula_version
        if derivation is not None:
            body["derivation"] = derivation
        if review_state is not None:
            body["review_state"] = review_state

        _, data = self._request_json("POST", "/v1/recipes/calculate", json_body=body)
        return CalculateRecipeResponse.from_dict(data if isinstance(data, Mapping) else {})

    def suggest_dish_fix(
        self,
        canonical_id: str,
        *,
        mode: DishFixMode | str = "fix_canonical",
        proposed_variant_label: str | None = None,
        fork_hash: str | None = None,
        proposed_formula: Mapping[str, Any] | None = None,
        reasons: list[str] | None = None,
        evidence_url: str | None = None,
        notes: str | None = None,
        turnstile_token: str | None = None,
    ) -> SuggestDishFixResponse:
        """Submit a structured dish formula correction or variant proposal (`POST /v1/dishes/suggest-fix`)."""
        cid = canonical_id.strip()
        if not cid:
            raise ValueError("canonical_id must not be empty")
        body: dict[str, Any] = {"canonical_id": cid, "mode": mode}
        if proposed_variant_label is not None:
            body["proposed_variant_label"] = proposed_variant_label
        if fork_hash is not None:
            body["fork_hash"] = fork_hash
        if proposed_formula is not None:
            body["proposed_formula"] = dict(proposed_formula)
        if reasons is not None:
            body["reasons"] = [str(r) for r in reasons]
        if evidence_url is not None:
            body["evidence_url"] = evidence_url
        if notes is not None:
            body["notes"] = notes
        if turnstile_token is not None:
            body["turnstile_token"] = turnstile_token
        _, data = self._request_json("POST", "/v1/dishes/suggest-fix", json_body=body)
        return SuggestDishFixResponse.from_dict(data if isinstance(data, Mapping) else {})

    def create_api_key(self, label: str | None = None) -> ApiKeyCreated:
        """Self-serve issue a free API key (`POST /v1/keys`)."""
        body: dict[str, Any] = {}
        if label is not None:
            body["label"] = label
        _, data = self._request_json("POST", "/v1/keys", json_body=body)
        return ApiKeyCreated.from_dict(data if isinstance(data, Mapping) else {})

    def key_status(self, api_key: str | None = None) -> ApiKeyStatus:
        """Inspect daily quota and RPM limits for an API key (`GET /v1/keys/status`)."""
        override = api_key.strip() if api_key is not None else None
        _, data = self._request_json(
            "GET",
            "/v1/keys/status",
            api_key_override=override,
        )
        return ApiKeyStatus.from_dict(data if isinstance(data, Mapping) else {})

    def health(self) -> HealthResponse:
        """Inspect engine health, index counts, and live stats (`GET /health`)."""
        _, data = self._request_json("GET", "/health")
        return HealthResponse.from_dict(data if isinstance(data, Mapping) else {})
