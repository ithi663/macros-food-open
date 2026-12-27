"""Executable conformance example for macros.food Private Diary REST API (Python SDK)."""

from __future__ import annotations

import os
import sys
import uuid

from macros_food import ConflictError, DiaryClient


def main() -> int:
    base_url = os.environ.get("DIARY_BASE_URL", "http://127.0.0.1:8790")
    token = os.environ.get("DIARY_ACCESS_TOKEN")
    if not token:
        print("Set DIARY_ACCESS_TOKEN (OAuth2 Bearer token) before running.", file=sys.stderr)
        return 2

    client = DiaryClient(base_url=base_url, access_token=token)
    meta = client.discover_protected_resource()
    print("Discovered protected resource:", meta["resource"])

    draft = client.preview_meal(
        [{"stable_item_key": "rice", "canonical_id": "usda_foundation:169757", "grams": 150.0}],
        meal_label="lunch",
        timezone_iana="UTC",
        local_date="2026-12-25",
    )
    print("Draft created:", draft["draft_id"], "totals:", draft["totals"])

    idem_key = f"py-conformance-{uuid.uuid4()}"
    try:
        receipt1 = client.commit_meal(draft["draft_id"], idempotency_key=idem_key)
        receipt2 = client.commit_meal(draft["draft_id"], idempotency_key=idem_key)
        assert receipt1["meal_id"] == receipt2["meal_id"]
        print("Idempotent commit verified:", receipt1["meal_id"])
    except ConflictError as exc:
        print("Conflict:", exc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
