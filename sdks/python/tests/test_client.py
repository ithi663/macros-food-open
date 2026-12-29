"""Unit tests for the zero-dependency macros-food Python SDK using a local mock http.server."""

from __future__ import annotations

import gzip
import json
import threading
import tomllib
import urllib.parse
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from macros_food import (
    AllergenEvidence,
    ApiKeyCreated,
    ApiKeyStatus,
    AuthenticationError,
    BadRequestError,
    BarcodeResponse,
    CalculateRecipeResponse,
    DishFormulaV1,
    HealthResponse,
    MacrosFoodClient,
    MacrosFoodError,
    MealParseResponse,
    NotFoundError,
    PortionConvertResponse,
    RateLimitError,
    RecipeComponentInput,
    RecipeIngredientInput,
    RecipeServingToppingInput,
    SearchHit,
    SearchResponse,
    SuggestDishFixResponse,
    SuggestResponse,
)

SAMPLE_HIT: dict[str, Any] = {
    "canonical_id": "usda_fndds:171077",
    "entity_type": "generic",
    "source_system": "usda_fndds",
    "country_code": "US",
    "name": "Chicken breast, grilled, meat only",
    "brand_or_chain": None,
    "store_names": None,
    "nutrition_basis": "per_100g",
    "kcal": 165.0,
    "protein_g": 31.0,
    "carbs_g": 0.0,
    "fat_g": 3.6,
    "fiber_g": 0.0,
    "sugar_g": 0.0,
    "sat_fat_g": 1.0,
    "sodium_mg": 74.0,
    "nutriscore": "a",
    "nova_group": 1,
    "ingredients_text": None,
    "truth_confidence": 0.99,
    "source_url": "https://fdc.nal.usda.gov/fdc-app.html#/food-details/171077/nutrients",
    "matched_via": "hybrid",
    "score": 0.985,
    "trust_score": 98,
    "quality_tier": "verified_lab",
    "anomaly_flags": [],
    "serving_g": 174.0,
    "package_g": None,
    "portions": [
        {
            "label": "1 medium breast",
            "grams": 174.0,
            "source": "usda_fndds",
            "unit_key": "breast",
            "is_default": True,
        }
    ],
}

SAMPLE_RESOLVED: dict[str, Any] = {
    "quantity": 0.5,
    "unit": "medium",
    "matched_label": "0.5 x 1 medium avocado (75g)",
    "grams": 75.0,
    "scale_factor": 0.75,
    "source": "usda_fndds",
    "kcal": 120.0,
    "protein_g": 1.5,
    "carbs_g": 6.4,
    "fat_g": 11.0,
}


@dataclass
class RecordedRequest:
    method: str
    raw_path: str
    path: str
    query: dict[str, list[str]]
    headers: dict[str, str]
    body: Any


@dataclass
class MockServerState:
    requests: list[RecordedRequest] = field(default_factory=list)
    next_override: tuple[int, dict[str, str], Any] | None = None
    gzip_next: bool = False


@pytest.fixture()
def mock_server():
    state = MockServerState()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _handle(self, method: str) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length) if length > 0 else b""
            body = json.loads(raw_body.decode("utf-8")) if raw_body else None

            state.requests.append(
                RecordedRequest(
                    method=method,
                    raw_path=self.path,
                    path=parsed.path,
                    query=urllib.parse.parse_qs(parsed.query, keep_blank_values=True),
                    headers={k.lower(): v for k, v in self.headers.items()},
                    body=body,
                )
            )

            if state.next_override is not None:
                status, extra_headers, payload = state.next_override
                state.next_override = None
                self._send_json(status, payload, extra_headers)
                return

            extra_headers = {
                "X-RateLimit-Limit": "1200",
                "X-RateLimit-Remaining": "1199",
                "X-RateLimit-Daily-Limit": "10000",
                "X-RateLimit-Daily-Remaining": "9999",
                "X-RateLimit-Daily-Reset": "2026-12-25T00:00:00Z",
            }

            if method == "GET" and parsed.path == "/health":
                self._send_json(
                    200,
                    {
                        "status": "healthy",
                        "engine": "food_search_rs",
                        "version": "1.1.0",
                        "lexical_docs": 6788672,
                        "semantic_vectors": 4653298,
                        "portions_catalog": 50721,
                        "onnx_pool_replicas": 6,
                        "reranker_active": True,
                        "ner_active": True,
                        "load_sec": 1.42,
                        "uptime_sec": 3600,
                        "stats": {
                            "search_total": 420,
                            "suggest_total": 120,
                            "cache_hit_pct": 64.5,
                            "avg_search_ms": 8.2,
                            "meal_parse_total": 35,
                            "mcp_calls": 18,
                            "tap_events": 12,
                        },
                    },
                )
            elif method == "GET" and parsed.path == "/v1/search":
                q = urllib.parse.parse_qs(parsed.query).get("q", [""])[0]
                self._send_json(
                    200,
                    {
                        "query": q,
                        "rerank_used": True,
                        "analysis": {
                            "intent_probs": {"generic": 0.91, "branded": 0.05},
                            "top_intent": "generic",
                            "cuisines": [["american", 0.45]],
                            "diets": [["high_protein", 0.88]],
                            "kcal_100g_prior": 165.0,
                            "user_country": "US",
                            "regional_query": None,
                        },
                        "timings": {
                            "total_ms": 9.4,
                            "nn_ms": 2.1,
                            "tantivy_ms": 1.3,
                            "vector_ms": 0.6,
                            "rerank_ms": 5.4,
                            "cache_hit": False,
                        },
                        "hits": [SAMPLE_HIT],
                    },
                    extra_headers,
                )
            elif method == "GET" and parsed.path == "/v1/suggest":
                q = urllib.parse.parse_qs(parsed.query).get("q", [""])[0]
                self._send_json(
                    200,
                    {
                        "query": q,
                        "latency_ms": 3.2,
                        "suggestions": [
                            {
                                "canonical_id": "usda_fndds:171705",
                                "name": "Avocados, raw",
                                "brand_or_chain": None,
                                "entity_type": "generic",
                                "source_system": "usda_fndds",
                                "country_code": "US",
                                "kcal": 160.0,
                                "nutrition_basis": "per_100g",
                                "trust_score": 98,
                                "quality_tier": "verified_lab",
                            }
                        ],
                    },
                    extra_headers,
                )
            elif method == "GET" and parsed.path.startswith("/v1/food/") and not parsed.path.endswith("/evidence"):
                cid = urllib.parse.unquote(parsed.path[len("/v1/food/") :])
                if cid == "missing:404":
                    self._send_json(404, {"error": "Food not found"}, extra_headers)
                else:
                    hit = dict(SAMPLE_HIT, canonical_id=cid)
                    self._send_json(200, hit, extra_headers)
            elif method == "GET" and parsed.path.startswith("/v1/barcode/"):
                ean = urllib.parse.unquote(parsed.path[len("/v1/barcode/") :])
                if ean == "0000000000000":
                    self._send_json(404, {"found": False, "barcode": ean}, extra_headers)
                else:
                    self._send_json(
                        200,
                        {"found": True, "barcode": ean, "food": SAMPLE_HIT},
                        extra_headers,
                    )
            elif method == "POST" and parsed.path == "/v1/parse-meal":
                self._send_json(
                    200,
                    {
                        "raw_text": body["text"],
                        "user_country": body.get("user_country", "GLOBAL"),
                        "detected_chain_context": None,
                        "item_count": 1,
                        "avg_trust_score": 98.0,
                        "totals": {
                            "kcal": 120.0,
                            "protein_g": 1.5,
                            "carbs_g": 6.4,
                            "fat_g": 11.0,
                            "grams": 75.0,
                        },
                        "items": [
                            {
                                "raw_clause": "0.5 medium avocado",
                                "parsed": {
                                    "quantity": 0.5,
                                    "unit": "medium",
                                    "food_query": "avocado",
                                    "ner_used": True,
                                },
                                "selected": {
                                    "canonical_id": "usda_fndds:171705",
                                    "name": "Avocados, raw",
                                    "entity_type": "generic",
                                    "source_system": "usda_fndds",
                                    "country_code": "US",
                                    "brand_or_chain": None,
                                    "store_names": None,
                                    "nutrition_basis": "per_100g",
                                    "base_kcal": 160.0,
                                    "trust_score": 98,
                                    "quality_tier": "verified_lab",
                                    "resolved": SAMPLE_RESOLVED,
                                    "portions": SAMPLE_HIT["portions"],
                                },
                                "alternatives": [
                                    {
                                        "canonical_id": "uk_cofid:avocado",
                                        "name": "Avocado, flesh only",
                                        "entity_type": "generic",
                                        "country_code": "GB",
                                        "brand_or_chain": None,
                                        "trust_score": 96,
                                        "quality_tier": "verified_lab",
                                        "matched_label": "0.5 x 1 medium (75g)",
                                        "grams": 75.0,
                                        "kcal": 142.5,
                                        "protein_g": 1.4,
                                        "carbs_g": 1.4,
                                        "fat_g": 14.6,
                                    }
                                ],
                            }
                        ],
                        "latency_ms": 14.2,
                    },
                    extra_headers,
                )
            elif method == "POST" and parsed.path == "/v1/portions/convert":
                self._send_json(
                    200,
                    {
                        "found": True,
                        "food": SAMPLE_HIT,
                        "converted": SAMPLE_RESOLVED,
                    },
                    extra_headers,
                )
            elif method == "POST" and parsed.path == "/v1/recipes/calculate":
                allow_modeled = bool((body or {}).get("allow_modeled_yield", False))
                cooked_override = (body or {}).get("cooked_total_g")
                method_name = (body or {}).get("cooking_method") or "raw"
                servings = float((body or {}).get("servings") or 1.0)
                if cooked_override is not None:
                    mass_basis = "measured"
                    cooked_g = float(cooked_override)
                elif method_name == "raw":
                    mass_basis = "measured"
                    cooked_g = 300.0
                elif allow_modeled:
                    mass_basis = "modeled"
                    cooked_g = 2840.0
                else:
                    mass_basis = "unknown"
                    cooked_g = None
                per_100g = (
                    {
                        "kcal": 58.2,
                        "protein_g": 4.1,
                        "carbs_g": 6.2,
                        "fat_g": 1.8,
                        "fiber_g": 1.4,
                        "sugar_g": 2.6,
                        "sat_fat_g": 0.6,
                        "sodium_mg": 140.0,
                    }
                    if mass_basis != "unknown"
                    else None
                )
                self._send_json(
                    200,
                    {
                        "batch_totals": {
                            "kcal": 1652.0,
                            "protein_g": 116.4,
                            "carbs_g": 176.1,
                            "fat_g": 51.1,
                            "fiber_g": 39.8,
                            "sugar_g": 73.8,
                            "sat_fat_g": 17.0,
                            "sodium_mg": 3976.0,
                            "raw_total_g": 3230.0,
                            "cooked_total_g": cooked_g,
                        },
                        "per_serving": {
                            "kcal": round(1652.0 / servings, 1),
                            "protein_g": round(116.4 / servings, 1),
                            "carbs_g": round(176.1 / servings, 1),
                            "fat_g": round(51.1 / servings, 1),
                            "fiber_g": round(39.8 / servings, 1),
                            "sugar_g": round(73.8 / servings, 1),
                            "sat_fat_g": round(17.0 / servings, 1),
                            "sodium_mg": round(3976.0 / servings, 1),
                            "serving_g": round(cooked_g / servings, 1) if cooked_g is not None else None,
                        },
                        "per_100g": per_100g,
                        "servings": servings,
                        "mass_basis": mass_basis,
                        "derivation": (body or {}).get("derivation") or "formula_computed",
                        "review_state": (body or {}).get("review_state") or "reviewed",
                        "formula_ref": "dish:borscht_beef@v1+gold:v4-20261224",
                        "micronutrients": {
                            "vitamin_c_mg": {
                                "value": 8.4 if mass_basis != "unknown" else None,
                                "unit": "mg",
                                "coverage_pct": 96.0,
                                "batch_value": 238.6,
                                "per_serving_value": round(238.6 / servings, 2),
                            },
                            "iron_mg": {
                                "value": 1.1 if mass_basis != "unknown" else None,
                                "unit": "mg",
                                "coverage_pct": 92.0,
                                "batch_value": 31.2,
                                "per_serving_value": round(31.2 / servings, 2),
                            },
                        },
                        "allergen_evidence": {
                            "contains": ["milk"] if (body or {}).get("serving_toppings") else [],
                            "unknown_ingredients": ["homemade stock"] if (body or {}).get("lines") else [],
                        },
                        "resolved_ingredients": [
                            {
                                "component": "soup_base",
                                "canonical_id": "usda_sr_legacy:169145",
                                "name": "Beets, raw",
                                "label": "Beets, raw",
                                "source_system": "usda_sr_legacy",
                                "raw_grams": 400.0,
                                "edible_grams": 400.0,
                                "cooked_grams": 352.0 if cooked_g is not None else None,
                                "grams": 400.0,
                                "state": "raw",
                                "role": "consumed",
                                "cooking_method": method_name,
                                "food_group": "vegetables",
                                "moisture_change_pct": -12.0,
                                "fat_change_pct": 0.0,
                                "oil_absorbed_g": 0.0,
                                "kcal": 172.0,
                                "protein_g": 6.4,
                                "carbs_g": 38.2,
                                "fat_g": 0.7,
                                "kcal_share_pct": 10.4,
                                "allergens": [],
                                "allergen_known": True,
                                "license": "USDA CC0",
                            }
                        ],
                        "resolved_serving_toppings": (
                            [
                                {
                                    "component": "serving_toppings",
                                    "canonical_id": "usda_sr_legacy:170886",
                                    "name": "Sour cream",
                                    "label": "Sour cream",
                                    "source_system": "usda_sr_legacy",
                                    "raw_grams": 15.0,
                                    "edible_grams": 15.0,
                                    "cooked_grams": 15.0,
                                    "grams": 15.0,
                                    "state": "garnish",
                                    "role": "consumed",
                                    "cooking_method": "raw",
                                    "food_group": "dairy",
                                    "moisture_change_pct": 0.0,
                                    "fat_change_pct": 0.0,
                                    "oil_absorbed_g": 0.0,
                                    "kcal": 29.7,
                                    "protein_g": 0.4,
                                    "carbs_g": 0.7,
                                    "fat_g": 2.9,
                                    "kcal_share_pct": 9.8,
                                    "allergens": ["milk"],
                                    "allergen_known": True,
                                    "license": "USDA CC0",
                                }
                            ]
                            if (body or {}).get("serving_toppings")
                            else []
                        ),
                        "unmatched": [],
                        "assumptions": ["USDA Release 6 nutrient retention applied"],
                        "warnings": (
                            ["Cooked weight unknown; per_100g omitted until cooked_total_g or allow_modeled_yield=true is supplied."]
                            if mass_basis == "unknown"
                            else []
                        ),
                        "license_attribution": ["USDA CC0"],
                        "engine_version": "recipe_calc.v1",
                        "latency_ms": 4.8,
                    },
                    extra_headers,
                )
            elif method == "POST" and parsed.path == "/v1/dishes/suggest-fix":
                self._send_json(
                    202,
                    {
                        "accepted": True,
                        "submission_id": "sub_20261224_abc123",
                        "mode": (body or {}).get("mode", "fix_canonical"),
                        "queued_at_utc": "2026-12-24T19:30:00Z",
                    },
                    extra_headers,
                )
            elif method == "GET" and parsed.path.startswith("/v1/food/") and parsed.path.endswith("/evidence"):
                cid = urllib.parse.unquote(parsed.path[len("/v1/food/") : -len("/evidence")])
                self._send_json(
                    200,
                    {
                        "canonical_id": cid,
                        "absence_semantics": "not listed in declared ingredients; cross-contact unknown",
                        "concepts": [{"concept_id": "mf:c:add:E171", "name": "Titanium Dioxide"}],
                        "recalls": {"status": "no_matching_notice_found", "notices": []},
                    },
                    extra_headers,
                )
            elif method == "GET" and parsed.path.startswith("/v1/concepts/"):
                key = urllib.parse.unquote(parsed.path[len("/v1/concepts/") :])
                self._send_json(
                    200,
                    {
                        "concept_id": "mf:c:add:E171",
                        "slug": key,
                        "name": "Titanium Dioxide",
                        "wikidata_qid": "Q193521",
                        "claims": [{"jurisdiction": "EU", "status": "not_authorized"}],
                    },
                    extra_headers,
                )
            elif method == "POST" and parsed.path == "/v1/watch/check":
                self._send_json(
                    200,
                    {
                        "checked_count": len((body or {}).get("gtins") or []) + len((body or {}).get("canonical_ids") or []),
                        "license_lane_filter": (body or {}).get("license_lane") or "all",
                        "alert_count": 1,
                        "items": [{"key": "3250393483592", "recall_status": "possibly_affected"}],
                    },
                    extra_headers,
                )
            elif method == "GET" and parsed.path == "/v1/evidence/ban-horizon":
                self._send_json(
                    200,
                    {
                        "ban_horizon_summary": {
                            "FDA_RED_3_2027": {"effective_date": "2027-01-15", "affected_us_skus": 434}
                        }
                    },
                    extra_headers,
                )
            elif method == "POST" and parsed.path == "/v1/keys":
                label = (body or {}).get("label") or "default"
                self._send_json(
                    201,
                    {
                        "api_key": "mf_live_0123456789abcdef0123456789abcdef",
                        "key_prefix": "mf_live_0123",
                        "label": label,
                        "tier": "free",
                        "daily_limit": 10000,
                        "rpm_limit": 1200,
                        "created_at_utc": "2026-12-24T01:00:00Z",
                    },
                )
            elif method == "GET" and parsed.path == "/v1/keys/status":
                key = self.headers.get("X-API-Key")
                if not key or not key.startswith("mf_live_"):
                    self._send_json(401, {"error": "Missing or invalid X-API-Key"})
                else:
                    self._send_json(
                        200,
                        {
                            "key_prefix": key[:12],
                            "label": "ci-key",
                            "tier": "free",
                            "daily_limit": 10000,
                            "daily_used": 42,
                            "daily_remaining": 9958,
                            "resets_at_utc": "2026-12-25T00:00:00Z",
                            "rpm_limit": 1200,
                        },
                    )
            else:
                self._send_json(404, {"error": "Not found"})

        def _send_json(
            self,
            status: int,
            payload: Any,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            raw = json.dumps(payload).encode("utf-8")
            use_gzip = state.gzip_next
            state.gzip_next = False
            if use_gzip:
                raw = gzip.compress(raw)

            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            if use_gzip:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(raw)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", state
    finally:
        server.shutdown()
        server.server_close()


def test_search_query_encoding_and_typed_response(mock_server):
    base_url, state = mock_server
    with MacrosFoodClient(base_url=f"{base_url}/", api_key="mf_live_testkey") as client:
        res = client.search(
            "куриная грудка & rice",
            limit=5,
            entity="generic",
            country="US",
            user_country="GB",
            clean_only=True,
            include_duplicates=False,
            max_kcal=250.5,
            min_protein=20,
            max_carbs=10,
            rerank=True,
        )

    assert isinstance(res, SearchResponse)
    assert res.query == "куриная грудка & rice"
    assert res.rerank_used is True
    assert res.analysis.top_intent == "generic"
    assert res.analysis.cuisines == [("american", 0.45)]
    assert res.timings.total_ms == 9.4
    assert len(res.hits) == 1
    hit = res.hits[0]
    assert hit.canonical_id == "usda_fndds:171077"
    assert hit.protein_g == 31.0
    assert hit.nutriscore == "a"
    assert hit.nova_group == 1
    assert hit.portions[0].grams == 174.0

    req = state.requests[-1]
    assert req.method == "GET"
    assert req.path == "/v1/search"
    assert req.headers["x-api-key"] == "mf_live_testkey"
    assert req.query["q"] == ["куриная грудка & rice"]
    assert req.query["limit"] == ["5"]
    assert req.query["entity"] == ["generic"]
    assert req.query["country"] == ["US"]
    assert req.query["user_country"] == ["GB"]
    assert req.query["clean_only"] == ["true"]
    assert req.query["include_duplicates"] == ["false"]
    assert req.query["max_kcal"] == ["250.5"]
    assert req.query["min_protein"] == ["20"]
    assert req.query["max_carbs"] == ["10"]
    assert req.query["rerank"] == ["true"]

    assert client.last_rate_limit is not None
    assert client.last_rate_limit.limit == 1200
    assert client.last_rate_limit.remaining == 1199
    assert client.last_rate_limit.daily_limit == 10000
    assert client.last_rate_limit.daily_remaining == 9999
    assert client.last_rate_limit.daily_reset == "2026-12-25T00:00:00Z"


def test_suggest_and_country_bias(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)
    res = client.suggest("avo", user_country="US", limit=6)

    assert isinstance(res, SuggestResponse)
    assert res.query == "avo"
    assert res.latency_ms == 3.2
    assert len(res.suggestions) == 1
    assert res.suggestions[0].name == "Avocados, raw"

    req = state.requests[-1]
    assert "x-api-key" not in req.headers
    assert req.query == {"q": ["avo"], "cc": ["US"], "limit": ["6"]}


def test_get_food_url_encoding_and_404(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)

    cid = "usda/special:123 456"
    hit = client.get_food(cid)
    assert isinstance(hit, SearchHit)
    assert hit.canonical_id == cid
    assert state.requests[-1].raw_path == "/v1/food/usda%2Fspecial%3A123%20456"

    with pytest.raises(NotFoundError) as exc_info:
        client.get_food("missing:404")
    assert exc_info.value.status_code == 404
    assert "Food not found" in exc_info.value.message


def test_lookup_barcode_found_and_not_found(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)

    found = client.lookup_barcode("0012345678905")
    assert isinstance(found, BarcodeResponse)
    assert found.found is True
    assert found.barcode == "0012345678905"
    assert found.food is not None
    assert state.requests[-1].raw_path == "/v1/barcode/0012345678905"

    missing = client.lookup_barcode("0000000000000")
    assert missing.found is False
    assert missing.food is None
    assert missing.barcode == "0000000000000"


def test_parse_meal_and_convert_portion(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url, api_key="mf_live_abc")

    meal = client.parse_meal("0.5 medium avocado", user_country="US")
    assert isinstance(meal, MealParseResponse)
    assert meal.item_count == 1
    assert meal.totals.kcal == 120.0
    assert meal.items[0].parsed.ner_used is True
    assert meal.items[0].selected is not None
    assert meal.items[0].selected.resolved.grams == 75.0
    assert meal.items[0].alternatives[0].country_code == "GB"
    assert state.requests[-1].body == {"text": "0.5 medium avocado", "user_country": "US"}

    conv = client.convert_portion(query="avocado", quantity=0.5, unit="medium", user_country="US")
    assert isinstance(conv, PortionConvertResponse)
    assert conv.found is True
    assert conv.converted is not None
    assert conv.converted.kcal == 120.0
    assert state.requests[-1].body == {
        "query": "avocado",
        "quantity": 0.5,
        "unit": "medium",
        "user_country": "US",
    }

    with pytest.raises(ValueError, match="canonical_id or query"):
        client.convert_portion(quantity=1.0, unit="cup")


def test_api_key_lifecycle_and_auth_error(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)

    created = client.create_api_key(label="sdk-test")
    assert isinstance(created, ApiKeyCreated)
    assert created.api_key.startswith("mf_live_")
    assert created.key_prefix == "mf_live_0123"
    assert created.label == "sdk-test"
    assert created.tier == "free"
    assert created.daily_limit == 10000
    assert created.rpm_limit == 1200
    assert state.requests[-1].body == {"label": "sdk-test"}

    # Missing key -> 401 AuthenticationError
    with pytest.raises(AuthenticationError) as auth_err:
        client.key_status()
    assert auth_err.value.status_code == 401

    # Passing override key -> 200 ApiKeyStatus
    status = client.key_status(api_key=created.api_key)
    assert isinstance(status, ApiKeyStatus)
    assert status.daily_used == 42
    assert status.daily_remaining == 9958
    assert status.rpm_limit == 1200
    assert state.requests[-1].headers["x-api-key"] == created.api_key


def test_health_and_gzip_decompression(mock_server):
    base_url, state = mock_server
    state.gzip_next = True
    client = MacrosFoodClient(base_url=base_url)

    health = client.health()
    assert isinstance(health, HealthResponse)
    assert health.status == "healthy"
    assert health.lexical_docs == 6788672
    assert health.stats.suggest_total == 120
    assert health.reranker_active is True


def test_rate_limit_rpm_and_daily_quota_errors(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url, api_key="mf_live_abc")

    # 1. Per-minute RPM limit
    state.next_override = (
        429,
        {"Retry-After": "1"},
        {"error": "Rate limit exceeded", "limit_rpm": 600},
    )
    with pytest.raises(RateLimitError) as rpm_err:
        client.search("oats")
    assert rpm_err.value.status_code == 429
    assert rpm_err.value.retry_after == 1.0
    assert rpm_err.value.limit_rpm == 600

    # 2. Daily quota exceeded
    state.next_override = (
        429,
        {"Retry-After": "3600", "X-RateLimit-Daily-Limit": "10000"},
        {
            "error": "daily_quota_exceeded",
            "daily_limit": 10000,
            "resets_at_utc": "2026-12-25T00:00:00Z",
        },
    )
    with pytest.raises(RateLimitError) as daily_err:
        client.search("oats")
    assert daily_err.value.error_code == "daily_quota_exceeded"
    assert daily_err.value.daily_limit == 10000
    assert daily_err.value.resets_at_utc == "2026-12-25T00:00:00Z"


def test_bad_request_and_server_error_handling(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)

    state.next_override = (400, {}, {"error": "Query must be 1..200 chars"})
    with pytest.raises(BadRequestError) as bad_req:
        client.search("")
    assert bad_req.value.status_code == 400

    state.next_override = (500, {}, {"error": "internal failure"})
    with pytest.raises(MacrosFoodError) as srv_err:
        client.search("oats")
    assert srv_err.value.status_code == 500


def test_zero_runtime_dependencies_in_pyproject():
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert data["project"]["name"] == "macros-food"
    assert data["project"]["version"] == "0.2.0"
    assert data["project"]["dependencies"] == []


def test_calculate_recipe_structured_measured_modeled_unknown_and_lines(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url, api_key="mf_live_test")

    # 1. allow_modeled_yield=False with thermal cooking -> unknown mass_basis & per_100g=None
    res_unknown = client.calculate_recipe(
        ingredients=[
            RecipeIngredientInput(
                food_id="usda_sr_legacy:169145",
                label="Beets, raw",
                grams=400.0,
                state="raw",
                role="consumed",
            )
        ],
        cooking_method="simmer_soup",
        servings=6.0,
        allow_modeled_yield=False,
    )
    assert isinstance(res_unknown, CalculateRecipeResponse)
    assert res_unknown.mass_basis == "unknown"
    assert res_unknown.per_100g is None
    assert res_unknown.batch_totals.cooked_total_g is None
    assert res_unknown.per_serving.serving_g is None
    assert res_unknown.micronutrients["vitamin_c_mg"].value is None
    assert res_unknown.micronutrients["vitamin_c_mg"].coverage_pct == 96.0
    assert res_unknown.engine_version == "recipe_calc.v1"
    assert len(res_unknown.warnings) == 1

    # 2. allow_modeled_yield=True with components + serving_toppings
    res_modeled = client.calculate_recipe(
        components=[
            RecipeComponentInput(
                name="soup_base",
                method="simmer_soup",
                moisture_change_pct=-12.0,
                ingredients=[
                    RecipeIngredientInput(food_id="usda_sr_legacy:169145", grams=400.0)
                ],
            )
        ],
        serving_toppings=[
            RecipeServingToppingInput(food_id="usda_sr_legacy:170886", grams=15.0)
        ],
        cooking_method="simmer_soup",
        servings=6.0,
        allow_modeled_yield=True,
        formula_id="open_dish:borscht_beef",
        formula_version=1,
    )
    assert res_modeled.mass_basis == "modeled"
    assert res_modeled.per_100g is not None
    assert res_modeled.per_100g.kcal == 58.2
    assert res_modeled.batch_totals.cooked_total_g == 2840.0
    assert res_modeled.allergen_evidence.contains == ["milk"]
    assert len(res_modeled.resolved_serving_toppings) == 1
    assert res_modeled.license_attribution == ["USDA CC0"]
    req_body = state.requests[-1].body
    assert req_body["allow_modeled_yield"] is True
    assert req_body["components"][0]["name"] == "soup_base"
    assert req_body["serving_toppings"][0]["food_id"] == "usda_sr_legacy:170886"

    # 3. cooked_total_g measured override + free-text lines
    res_measured = client.calculate_recipe(
        lines=["400g raw beets", "1800ml homemade stock"],
        cooking_method="simmer_soup",
        servings=4.0,
        cooked_total_g=2150.0,
        user_country="US",
    )
    assert res_measured.mass_basis == "measured"
    assert res_measured.batch_totals.cooked_total_g == 2150.0
    assert res_measured.per_serving.serving_g == 537.5
    assert res_measured.allergen_evidence.unknown_ingredients == ["homemade stock"]
    assert state.requests[-1].body["lines"] == ["400g raw beets", "1800ml homemade stock"]

    # 4. Input validation
    with pytest.raises(ValueError, match="ingredients, components, or lines"):
        client.calculate_recipe()
    with pytest.raises(ValueError, match="servings must be positive"):
        client.calculate_recipe(lines=["100g oats"], servings=0)


def test_dish_fields_on_search_hit_portion_meal_and_suggest_fix(mock_server):
    base_url, state = mock_server
    client = MacrosFoodClient(base_url=base_url)

    # SearchHit parses full Milestone 4 dish metadata & dish_formula.v1
    dish_hit = SearchHit.from_dict(
        {
            **SAMPLE_HIT,
            "canonical_id": "open_dish:borscht_beef",
            "entity_type": "recipe",
            "source_system": "open_dish_curated",
            "name": "Borscht (Beef)",
            "mass_basis": "modeled",
            "derivation": "formula_computed",
            "review_state": "reviewed",
            "formula_ref": "dish:borscht_beef@v1+gold:v4-20261224",
            "license_attribution": ["USDA CC0"],
            "allergen_evidence": {"contains": [], "unknown_ingredients": []},
            "variance_p25_p75": {
                "basis": "per_100g",
                "kcal": [42.0, 68.0],
                "protein_g": [2.8, 5.4],
                "carbs_g": [4.9, 8.2],
                "fat_g": [1.1, 3.2],
                "sample_count": 42,
            },
            "regional_variants": [
                {
                    "canonical_id": "open_dish:borscht_pork",
                    "variant_label": "Pork Borscht",
                    "name": "Borscht (Pork)",
                    "kcal_100g": 64.0,
                    "protein_g_100g": 4.2,
                    "carbs_g_100g": 5.8,
                    "fat_g_100g": 2.8,
                    "evidence_unique_domains": 27,
                    "mass_basis": "modeled",
                }
            ],
            "micronutrient_coverage": {"vitamin_c_mg": 96.0, "iron_mg": 92.0},
            "recipe_formula": {
                "schema_version": "dish_formula.v1",
                "id": "open_dish:borscht_beef",
                "version": 1,
                "canonical_family": "borscht",
                "variant_label": "Eastern European Beef Borscht",
                "names": {"en": "Borscht (Beef)", "uk": "Борщ з яловичиною"},
                "cuisines": ["ukrainian"],
                "servings": 6.0,
                "default_portion": {"label": "1 bowl", "grams": 350.0, "basis": "fixed_mass"},
                "components": [
                    {
                        "name": "soup_base",
                        "method": "simmer_soup",
                        "moisture_change_pct": -12.0,
                        "ingredients": [
                            {"food_id": "usda_sr_legacy:169145", "label": "Beets, raw", "grams": 400.0}
                        ],
                    }
                ],
                "provenance": {
                    "derivation": "formula_computed",
                    "review_state": "reviewed",
                    "mass_basis": "modeled",
                    "evidence_unique_domains": 42,
                },
            },
        }
    )
    assert dish_hit.mass_basis == "modeled"
    assert dish_hit.derivation == "formula_computed"
    assert dish_hit.review_state == "reviewed"
    assert dish_hit.formula_ref == "dish:borscht_beef@v1+gold:v4-20261224"
    assert isinstance(dish_hit.allergen_evidence, AllergenEvidence)
    assert dish_hit.variance_p25_p75 is not None
    assert dish_hit.variance_p25_p75.kcal == (42.0, 68.0)
    assert len(dish_hit.regional_variants) == 1
    assert isinstance(dish_hit.recipe_formula, DishFormulaV1)
    assert dish_hit.recipe_formula.schema_version == "dish_formula.v1"
    assert dish_hit.recipe_formula.components[0].ingredients[0].food_id == "usda_sr_legacy:169145"
    assert dish_hit.micronutrient_coverage == {"vitamin_c_mg": 96.0, "iron_mg": 92.0}

    # Phase 0 honesty fields on ResolvedPortion & MealTotals
    portion_unknown = PortionConvertResponse.from_dict(
        {
            "found": True,
            "converted": {
                "quantity": 250.0,
                "unit": "g",
                "matched_label": "1 serving (weight unknown)",
                "grams": None,
                "scale_factor": 1.0,
                "source": "unscaled_serving_fallback",
                "mass_basis": "unknown",
                "warning": "Serving weight unknown; returning unscaled 1-serving values.",
                "kcal": 310.0,
            },
        }
    )
    assert portion_unknown.converted is not None
    assert portion_unknown.converted.grams is None
    assert portion_unknown.converted.mass_basis == "unknown"
    assert portion_unknown.converted.warning is not None

    meal_incomplete = MealParseResponse.from_dict(
        {
            "raw_text": "1 mystery bar",
            "user_country": "US",
            "item_count": 1,
            "avg_trust_score": 50.0,
            "totals": {
                "kcal": 0.0,
                "protein_g": 0.0,
                "carbs_g": 0.0,
                "fat_g": 0.0,
                "grams": 0.0,
                "unresolved_count": 1,
                "incomplete_nutrients": ["kcal", "protein_g"],
                "mass_basis": "unknown",
            },
            "items": [],
            "latency_ms": 5.0,
        }
    )
    assert meal_incomplete.totals.unresolved_count == 1
    assert meal_incomplete.totals.incomplete_nutrients == ["kcal", "protein_g"]
    assert meal_incomplete.totals.mass_basis == "unknown"

    # Suggest dish fix endpoint
    fix_res = client.suggest_dish_fix(
        "open_dish:borscht_beef",
        mode="fix_canonical",
        reasons=["wrong_oil_amount"],
        notes="Typical Eastern European borscht uses 2 tbsp oil.",
    )
    assert isinstance(fix_res, SuggestDishFixResponse)
    assert fix_res.accepted is True
    assert fix_res.submission_id == "sub_20261224_abc123"
    assert state.requests[-1].path == "/v1/dishes/suggest-fix"
    assert state.requests[-1].body["canonical_id"] == "open_dish:borscht_beef"


def test_evidence_strict_allergen_concepts_watch_and_ban_horizon(mock_server) -> None:
    base_url, state = mock_server
    with MacrosFoodClient(base_url=base_url) as client:
        strict_res = client.search(
            "chocolate",
            exclude_allergens=["milk", "tree_nuts"],
            allergen_mode="strict",
            diet="vegan",
            max_sugar_g=5.0,
        )
        assert isinstance(strict_res, SearchResponse)
        last_q = state.requests[-1].query
        assert last_q["exclude_allergens"] == ["milk,tree_nuts"]
        assert last_q["allergen_mode"] == ["strict"]
        assert last_q["diet"] == ["vegan"]
        assert last_q["max_sugar_g"] == ["5.0"]

        ev = client.get_food_evidence("usda_sr_legacy:169145")
        assert ev["canonical_id"] == "usda_sr_legacy:169145"
        assert "cross-contact unknown" in ev["absence_semantics"]

        concept = client.get_concept("e171")
        assert concept["wikidata_qid"] == "Q193521"

        watch = client.check_watch(
            gtins=["3250393483592"],
            exclude_allergens=["milk"],
            license_lane="commercial_cleared",
            since_date="2026-12-01",
        )
        assert watch["checked_count"] == 1
        assert watch["license_lane_filter"] == "commercial_cleared"
        assert state.requests[-1].body["license_lane"] == "commercial_cleared"
        assert state.requests[-1].body["exclude_allergens"] == ["milk"]
        assert state.requests[-1].body["since_date"] == "2026-12-01"

        ban = client.get_ban_horizon()
        assert ban["ban_horizon_summary"]["FDA_RED_3_2027"]["effective_date"] == "2027-01-15"

        bc = client.lookup_barcode("3017620422003", include_evidence=True)
        assert bc.found is True
        assert state.requests[-1].query["include"] == ["evidence"]

        with pytest.raises(ValueError):
            client.check_watch()
