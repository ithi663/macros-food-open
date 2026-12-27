"""Zero-dependency Python client for the standalone macros.food Private Diary API (`/v1/me/*`).

Uses ONLY the Python standard library (`urllib.request`, `urllib.parse`, `json`, `gzip`, `hashlib`,
`base64`, `secrets`). Authenticates strictly with OAuth 2.1 Bearer access tokens (`Authorization:
Bearer ...`) — never transmits public developer API keys (`X-API-Key`) to private diary endpoints.
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Mapping

from .client import SDK_VERSION
from .errors import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    MacrosFoodError,
    NotFoundError,
    RateLimitError,
)

DEFAULT_DIARY_BASE_URL = "https://api.macros.food"


def generate_pkce_pair() -> tuple[str, str]:
    """Generate an RFC 7636 PKCE `(code_verifier, S256 code_challenge)` pair."""
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
        .rstrip(b"=")
        .decode("ascii")
    )
    return verifier, challenge


class DiaryClient:
    """Zero-dependency OAuth 2.1 Bearer REST client for the macros.food Private Diary Service."""

    def __init__(
        self,
        base_url: str = DEFAULT_DIARY_BASE_URL,
        access_token: str | None = None,
        timeout: float = 15.0,
        *,
        user_agent: str | None = None,
    ) -> None:
        cleaned = base_url.strip().rstrip("/")
        if not cleaned:
            raise ValueError("base_url must not be empty")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = cleaned
        self.access_token = access_token.strip() if access_token and access_token.strip() else None
        self.timeout = float(timeout)
        self.user_agent = user_agent or f"macros-food-diary-python/{SDK_VERSION}"

    def set_access_token(self, access_token: str | None) -> None:
        self.access_token = access_token.strip() if access_token and access_token.strip() else None

    def _decode(self, raw: bytes, headers: Mapping[str, str]) -> Any:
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

    def _raise_for_status(self, status: int, body: Any, headers: dict[str, str]) -> None:
        message = f"HTTP {status}"
        error_code: str | None = None
        if isinstance(body, Mapping):
            detail = body.get("detail") if isinstance(body.get("detail"), Mapping) else body
            raw_err = detail.get("message") or detail.get("error") or body.get("error")
            if isinstance(raw_err, str) and raw_err.strip():
                message = raw_err.strip()
            if isinstance(detail.get("error"), str):
                error_code = str(detail["error"])
        elif isinstance(body, str) and body.strip():
            message = body.strip()

        if status in (401, 403):
            raise AuthenticationError(
                message, status_code=status, error_code=error_code, body=body, headers=headers
            )
        if status == 404:
            raise NotFoundError(
                message, status_code=status, error_code=error_code, body=body, headers=headers
            )
        if status == 409:
            raise ConflictError(
                message, status_code=status, error_code=error_code, body=body, headers=headers
            )
        if status in (400, 422):
            raise BadRequestError(
                message, status_code=status, error_code=error_code, body=body, headers=headers
            )
        if status == 429:
            raise RateLimitError(
                message, status_code=status, error_code=error_code, body=body, headers=headers
            )
        raise MacrosFoodError(
            message, status_code=status, error_code=error_code, body=body, headers=headers
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Mapping[str, Any] | None = None,
        authenticated: bool = True,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if params:
            pairs = [
                (k, "true" if v is True else "false" if v is False else str(v))
                for k, v in params.items()
                if v is not None
            ]
            if pairs:
                url = f"{url}?{urllib.parse.urlencode(pairs)}"

        headers: dict[str, str] = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": self.user_agent,
        }
        if authenticated and self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"

        data: bytes | None = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                resp_headers = dict(resp.headers.items())
                return self._decode(resp.read(), resp_headers)
        except urllib.error.HTTPError as exc:
            resp_headers = dict(exc.headers.items()) if exc.headers else {}
            payload = self._decode(exc.read(), resp_headers)
            self._raise_for_status(int(exc.code), payload, resp_headers)
            raise AssertionError("unreachable")  # pragma: no cover
        except urllib.error.URLError as exc:
            raise MacrosFoodError(f"Network error contacting {url}: {exc.reason}") from exc

    # ------------------------------------------------------------------
    # Discovery & OAuth 2.1 PKCE
    # ------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        return dict(self._request("GET", "/health", authenticated=False))

    def discover_protected_resource(self, *, for_mcp: bool = False) -> dict[str, Any]:
        path = (
            "/.well-known/oauth-protected-resource/me/mcp"
            if for_mcp
            else "/.well-known/oauth-protected-resource/v1/me"
        )
        return dict(self._request("GET", path, authenticated=False))

    def discover_authorization_server(self) -> dict[str, Any]:
        return dict(
            self._request("GET", "/.well-known/oauth-authorization-server", authenticated=False)
        )

    def exchange_authorization_code(
        self,
        *,
        client_id: str,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        resource: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "code": code,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
        }
        if resource is not None:
            body["resource"] = resource
        tok = dict(self._request("POST", "/oauth/token", json_body=body, authenticated=False))
        if isinstance(tok.get("access_token"), str):
            self.access_token = tok["access_token"]
        return tok

    def refresh_access_token(
        self,
        *,
        client_id: str,
        refresh_token: str,
        resource: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "grant_type": "refresh_token",
            "client_id": client_id,
            "refresh_token": refresh_token,
        }
        if resource is not None:
            body["resource"] = resource
        tok = dict(self._request("POST", "/oauth/token", json_body=body, authenticated=False))
        if isinstance(tok.get("access_token"), str):
            self.access_token = tok["access_token"]
        return tok

    # ------------------------------------------------------------------
    # Minimal Diary Protocol (`/v1/me/*`)
    # ------------------------------------------------------------------

    def preview_meal(
        self,
        items: list[Mapping[str, Any]],
        *,
        meal_label: str = "meal",
        timezone_iana: str = "UTC",
        local_date: str | None = None,
        consumed_at_utc: str | None = None,
        origin_namespace: str | None = None,
        external_event_id: str | None = None,
        clarification_answers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "meal_label": meal_label,
            "timezone_iana": timezone_iana,
            "items": [dict(i) for i in items],
        }
        if local_date is not None:
            body["local_date"] = local_date
        if consumed_at_utc is not None:
            body["consumed_at_utc"] = consumed_at_utc
        if origin_namespace is not None:
            body["origin_namespace"] = origin_namespace
        if external_event_id is not None:
            body["external_event_id"] = external_event_id
        if clarification_answers:
            body["clarification_answers"] = dict(clarification_answers)
        return dict(self._request("POST", "/v1/me/drafts", json_body=body))

    def approve_draft(self, draft_id: str, *, approver_note: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if approver_note is not None:
            body["approver_note"] = approver_note
        return dict(self._request("POST", f"/v1/me/drafts/{draft_id}/approve", json_body=body))

    def commit_meal(
        self,
        draft_id: str,
        *,
        idempotency_key: str,
        expected_draft_hash: str | None = None,
        agent_confirmed: bool = False,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "draft_id": draft_id,
            "idempotency_key": idempotency_key,
            "agent_confirmed": agent_confirmed,
        }
        if expected_draft_hash is not None:
            body["expected_draft_hash"] = expected_draft_hash
        return dict(self._request("POST", "/v1/me/meals", json_body=body))

    def get_meal(self, meal_id: str) -> dict[str, Any]:
        return dict(self._request("GET", f"/v1/me/meals/{meal_id}"))

    def amend_meal(
        self,
        meal_id: str,
        *,
        expected_revision: int,
        item_patches: list[Mapping[str, Any]] | None = None,
        meal_label: str | None = None,
        undo_to_revision: int | None = None,
        reason: str | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "expected_revision": expected_revision,
            "item_patches": [dict(p) for p in (item_patches or [])],
            "dry_run": dry_run,
        }
        if meal_label is not None:
            body["meal_label"] = meal_label
        if undo_to_revision is not None:
            body["undo_to_revision"] = undo_to_revision
        if reason is not None:
            body["reason"] = reason
        return dict(self._request("PATCH", f"/v1/me/meals/{meal_id}", json_body=body))

    def undo_meal(
        self,
        meal_id: str,
        *,
        expected_revision: int,
        target_revision: int | None = None,
        reason: str = "user_undo",
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"expected_revision": expected_revision, "reason": reason}
        if target_revision is not None:
            body["target_revision"] = target_revision
        return dict(self._request("POST", f"/v1/me/meals/{meal_id}/undo", json_body=body))

    def recalculate_meal(
        self,
        meal_id: str,
        *,
        expected_revision: int,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        return dict(
            self._request(
                "POST",
                f"/v1/me/meals/{meal_id}/recalculate",
                params={"expected_revision": expected_revision, "dry_run": dry_run},
            )
        )

    def remove_meal(
        self,
        meal_id: str,
        *,
        expected_revision: int,
        reason: str = "user_deleted",
    ) -> dict[str, Any]:
        return dict(
            self._request(
                "DELETE",
                f"/v1/me/meals/{meal_id}",
                params={"expected_revision": expected_revision, "reason": reason},
            )
        )

    def list_changes(self, *, after: int = 0, limit: int = 100) -> dict[str, Any]:
        return dict(self._request("GET", "/v1/me/changes", params={"after": after, "limit": limit}))

    def get_day_totals(self, local_date: str) -> dict[str, Any]:
        return dict(self._request("GET", f"/v1/me/days/{urllib.parse.quote(local_date, safe='')}"))

    # ------------------------------------------------------------------
    # Private Recipes, Guest Import, Grants, Handoff, Export & Erasure
    # ------------------------------------------------------------------

    def create_recipe(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return dict(self._request("POST", "/v1/me/recipes", json_body=dict(payload)))

    def list_recipes(self) -> dict[str, Any]:
        return dict(self._request("GET", "/v1/me/recipes"))

    def update_recipe(self, recipe_id: str, payload: Mapping[str, Any]) -> dict[str, Any]:
        return dict(self._request("PATCH", f"/v1/me/recipes/{recipe_id}", json_body=dict(payload)))

    def preview_guest_import(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        return dict(self._request("POST", "/v1/me/import/preview", json_body=dict(payload)))

    def confirm_guest_import(self, payload: Mapping[str, Any]) -> dict[str, Any]:
        body = {**dict(payload), "confirmed_opt_in": True}
        return dict(self._request("POST", "/v1/me/import/confirm", json_body=body))

    def list_grants(self) -> dict[str, Any]:
        return dict(self._request("GET", "/v1/me/grants"))

    def revoke_grant(self, grant_id: str) -> dict[str, Any]:
        return dict(self._request("POST", f"/v1/me/grants/{grant_id}/revoke"))

    def create_handoff(self, draft_id: str) -> dict[str, Any]:
        return dict(self._request("POST", "/v1/me/handoff", json_body={"draft_id": draft_id}))

    def export_account(self) -> dict[str, Any]:
        return dict(self._request("GET", "/v1/me/export"))

    def erase_account(self, *, confirm_erase: bool = True, reason: str = "user_requested") -> dict[str, Any]:
        return dict(
            self._request(
                "POST",
                "/v1/me/erase",
                json_body={"confirm_erase": confirm_erase, "reason": reason},
            )
        )
