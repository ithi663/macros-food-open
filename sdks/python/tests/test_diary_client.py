"""Unit & conformance tests for the zero-dependency Python DiaryClient."""

from __future__ import annotations

import base64
import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from macros_food import (
    AuthenticationError,
    ConflictError,
    DiaryClient,
    generate_pkce_pair,
)


class _MockDiaryHandler(BaseHTTPRequestHandler):
    recorded: list[dict[str, Any]] = []

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _read_json(self) -> Any:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b""
        return json.loads(raw.decode("utf-8")) if raw else None

    def _send(self, status: int, body: Any) -> None:
        raw = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _handle(self, method: str) -> None:
        body = self._read_json()
        self.recorded.append(
            {
                "method": method,
                "path": self.path,
                "auth": self.headers.get("Authorization"),
                "x_api_key": self.headers.get("X-API-Key"),
                "body": body,
            }
        )
        if self.path == "/.well-known/oauth-protected-resource/v1/me":
            return self._send(200, {"resource": "https://api.macros.food/me", "authorization_servers": ["https://auth.macros.food"]})
        if self.path == "/v1/me/drafts" and method == "POST":
            return self._send(201, {"draft_id": "d-1", "status": "pending_approval", "payload_hash": "abc"})
        if self.path == "/v1/me/meals" and method == "POST":
            if body and body.get("idempotency_key") == "conflict-key":
                return self._send(409, {"detail": {"error": "idempotency_payload_mismatch", "message": "payload mismatch"}})
            return self._send(200, {"meal_id": "m-1", "revision": 1, "change_seq": 10})
        if self.path.startswith("/v1/me/meals/m-1") and method == "PATCH":
            if body and body.get("expected_revision") == 1:
                return self._send(200, {"meal_id": "m-1", "revision": 2, "diff": {"delta_kcal": -150.0, "delta_grams": -100.0}})
            return self._send(409, {"detail": {"error": "stale_revision", "message": "stale"}})
        if self.path.startswith("/v1/me/changes") and method == "GET":
            if self.headers.get("Authorization") != "Bearer tok_valid":
                return self._send(401, {"detail": {"error": "grant_revoked"}})
            return self._send(200, {"cursor_expired": False, "next_cursor": 10, "events": []})
        if self.path == "/v1/me/days/2026-12-25" and method == "GET":
            return self._send(200, {"local_date": "2026-12-25", "meal_count": 1, "kcal": 795.0})
        return self._send(404, {"detail": {"error": "not_found"}})

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_PATCH(self) -> None:
        self._handle("PATCH")

    def do_DELETE(self) -> None:
        self._handle("DELETE")


@pytest.fixture
def mock_diary_server():
    _MockDiaryHandler.recorded = []
    server = HTTPServer(("127.0.0.1", 0), _MockDiaryHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", _MockDiaryHandler.recorded
    finally:
        server.shutdown()
        server.server_close()


def test_pkce_s256_pair_generation():
    verifier, challenge = generate_pkce_pair()
    assert 43 <= len(verifier) <= 128
    expected = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
        .rstrip(b"=")
        .decode("ascii")
    )
    assert challenge == expected


def test_diary_client_sends_bearer_never_api_key_and_handles_conflicts(mock_diary_server):
    base_url, recorded = mock_diary_server
    client = DiaryClient(base_url=base_url, access_token="tok_valid")

    meta = client.discover_protected_resource()
    assert meta["resource"] == "https://api.macros.food/me"

    draft = client.preview_meal([{"name": "Stew", "grams": 400, "kcal": 600}], local_date="2026-12-25")
    assert draft["draft_id"] == "d-1"

    receipt = client.commit_meal("d-1", idempotency_key="k-1")
    assert receipt["meal_id"] == "m-1"

    with pytest.raises(ConflictError) as exc_info:
        client.commit_meal("d-1", idempotency_key="conflict-key")
    assert exc_info.value.status_code == 409
    assert exc_info.value.error_code == "idempotency_payload_mismatch"

    amended = client.amend_meal("m-1", expected_revision=1, item_patches=[{"stable_item_key": "stew", "fraction_numerator": 1, "fraction_denominator": 4}])
    assert amended["diff"]["delta_kcal"] == -150.0

    with pytest.raises(ConflictError):
        client.amend_meal("m-1", expected_revision=99)

    totals = client.get_day_totals("2026-12-25")
    assert totals["kcal"] == 795.0

    # Ensure X-API-Key was NEVER sent on any diary request
    for req in recorded:
        assert req["x_api_key"] is None

    # Revoked token maps to AuthenticationError
    client.set_access_token("tok_revoked")
    with pytest.raises(AuthenticationError):
        client.list_changes(after=0)
