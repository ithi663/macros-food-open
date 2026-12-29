#!/usr/bin/env python3
"""Zero-dependency live verification runner for macros.food (API, MCP & SSR).

Runs the transparent benchmark cases in evals/public_cases.json directly against
https://api.macros.food and https://macros.food using Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
import time
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "macros-food-public-verify/1.0 (+https://github.com/ithi663/macros-food-open)"


def http_request(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15.0,
) -> tuple[int, str, float]:
    req_headers = {"User-Agent": USER_AGENT, "Accept": "application/json, text/html"}
    if headers:
        req_headers.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req_headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            text = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        text = exc.read().decode("utf-8", errors="replace")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return status, text, elapsed_ms


def get_nested(obj: Any, dotted_key: str) -> Any:
    cur = obj
    for part in dotted_key.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def check_hit(hit: dict[str, Any], checks: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    if "min_protein_g" in checks:
        val = hit.get("protein_g")
        if not isinstance(val, (int, float)) or val < checks["min_protein_g"]:
            errs.append(f"protein_g={val!r} < {checks['min_protein_g']}")
    if "max_kcal" in checks:
        val = hit.get("kcal")
        if not isinstance(val, (int, float)) or val > checks["max_kcal"]:
            errs.append(f"kcal={val!r} > {checks['max_kcal']}")
    if "permalink_prefix" in checks:
        val = hit.get("permalink") or ""
        if not isinstance(val, str) or not val.startswith(checks["permalink_prefix"]):
            errs.append(f"permalink={val!r} does not start with {checks['permalink_prefix']!r}")
    if "source_system_prefix" in checks:
        val = str(hit.get("source_system") or "")
        if not val.startswith(checks["source_system_prefix"]):
            errs.append(f"source_system={val!r} does not start with {checks['source_system_prefix']!r}")
    if "source_url_contains" in checks:
        val = str(hit.get("source_url") or "")
        if checks["source_url_contains"] not in val:
            errs.append(f"source_url={val!r} missing {checks['source_url_contains']!r}")
    if "license_contains" in checks:
        lics = hit.get("license_attribution") or []
        joined = " | ".join(str(x) for x in lics) if isinstance(lics, list) else str(lics)
        if checks["license_contains"] not in joined:
            errs.append(f"license_attribution={lics!r} missing {checks['license_contains']!r}")
    if "name_contains_ci" in checks:
        val = str(hit.get("name") or "").lower()
        if checks["name_contains_ci"].lower() not in val:
            errs.append(f"name={hit.get('name')!r} missing {checks['name_contains_ci']!r}")
    if "derivation" in checks:
        if hit.get("derivation") != checks["derivation"]:
            errs.append(f"derivation={hit.get('derivation')!r} != {checks['derivation']!r}")
    if "review_state" in checks:
        if hit.get("review_state") != checks["review_state"]:
            errs.append(f"review_state={hit.get('review_state')!r} != {checks['review_state']!r}")
    return errs


def run_case(case: dict[str, Any], api_url: str, web_url: str, api_key: str | None) -> dict[str, Any]:
    kind = case["kind"]
    headers: dict[str, str] = {}
    if api_key and kind in ("api_get", "api_post", "mcp"):
        headers["X-API-Key"] = api_key

    if kind == "api_get":
        status, text, ms = http_request(f"{api_url}{case['path']}", method="GET", headers=headers)
    elif kind == "api_post":
        status, text, ms = http_request(
            f"{api_url}{case['path']}", method="POST", body=case.get("body", {}), headers=headers
        )
    elif kind == "mcp":
        rpc_body = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": case["method"],
            "params": case.get("params", {}),
        }
        status, text, ms = http_request(f"{api_url}/mcp", method="POST", body=rpc_body, headers=headers)
    elif kind == "web_get":
        status, text, ms = http_request(f"{web_url}{case['path']}", method="GET", headers=headers)
    else:
        return {"id": case["id"], "passed": False, "latency_ms": 0.0, "errors": [f"Unknown kind: {kind}"]}

    errors: list[str] = []
    expected_status = case.get("expect_status", 200)
    if status != expected_status:
        errors.append(f"HTTP {status} != expected {expected_status}")
        return {"id": case["id"], "category": case["category"], "passed": False, "latency_ms": round(ms, 1), "errors": errors}

    if kind == "web_get":
        for needle in case.get("html_contains", []):
            if needle not in text:
                errors.append(f"HTML missing {needle!r}")
        for banned in case.get("html_forbids", []):
            if banned in text:
                errors.append(f"HTML unexpectedly contained {banned!r}")
        return {"id": case["id"], "category": case["category"], "passed": not errors, "latency_ms": round(ms, 1), "errors": errors}

    if expected_status == 404:
        return {"id": case["id"], "category": case["category"], "passed": True, "latency_ms": round(ms, 1), "errors": []}

    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON: {exc}")
        return {"id": case["id"], "category": case["category"], "passed": False, "latency_ms": round(ms, 1), "errors": errors}

    if kind == "mcp":
        if "error" in payload and payload["error"] is not None:
            errors.append(f"MCP error: {payload['error']}")
        res = payload.get("result") or {}
        for k, expected_v in case.get("expect_mcp_field", {}).items():
            if res.get(k) != expected_v:
                errors.append(f"MCP result.{k}={res.get(k)!r} != {expected_v!r}")
        if "expect_mcp_tools" in case:
            names = {t.get("name") for t in res.get("tools", []) if isinstance(t, dict)}
            missing = [t for t in case["expect_mcp_tools"] if t not in names]
            if missing:
                errors.append(f"Missing MCP tools: {missing}")
        if "expect_mcp_text_contains" in case:
            content_text = "\n".join(
                c.get("text", "") for c in res.get("content", []) if isinstance(c, dict)
            )
            for needle in case["expect_mcp_text_contains"]:
                if needle not in content_text:
                    errors.append(f"MCP tool text missing {needle!r}")
        return {"id": case["id"], "category": case["category"], "passed": not errors, "latency_ms": round(ms, 1), "errors": errors}

    for k, min_v in case.get("min_int", {}).items():
        val = get_nested(payload, k)
        if not isinstance(val, (int, float)) or val < min_v:
            errors.append(f"{k}={val!r} < {min_v}")

    for k, expected_v in case.get("exact_str", {}).items():
        val = get_nested(payload, k)
        if val != expected_v:
            errors.append(f"{k}={val!r} != {expected_v!r}")

    for k, expected_b in case.get("exact_bool", {}).items():
        val = get_nested(payload, k)
        if val is not expected_b:
            errors.append(f"{k}={val!r} is not {expected_b!r}")

    for k in case.get("has_keys", []):
        val = get_nested(payload, k)
        if val is None:
            errors.append(f"Missing expected key {k!r}")

    for k, min_len in case.get("min_list_len", {}).items():
        val = get_nested(payload, k)
        if not isinstance(val, list) or len(val) < min_len:
            errors.append(f"len({k})={len(val) if isinstance(val, list) else None} < {min_len}")

    for k, bounds in case.get("nested_range", {}).items():
        val = get_nested(payload, k)
        lo, hi = bounds
        if not isinstance(val, (int, float)) or not (lo <= val <= hi):
            errors.append(f"{k}={val!r} outside [{lo}, {hi}]")

    if "food_checks" in case:
        food = payload.get("food") if isinstance(payload.get("food"), dict) else payload
        if not isinstance(food, dict):
            errors.append("Expected food object in response")
        else:
            errors.extend(check_hit(food, case["food_checks"]))

    hits = payload.get("hits") if isinstance(payload.get("hits"), list) else []
    if "first_hit_checks" in case:
        if not hits:
            errors.append("No hits returned")
        else:
            errors.extend(check_hit(hits[0], case["first_hit_checks"]))

    if "any_hit_checks" in case:
        if not hits:
            errors.append("No hits returned")
        else:
            best_errs: list[str] | None = None
            matched = False
            for h in hits:
                h_errs = check_hit(h, case["any_hit_checks"])
                if not h_errs:
                    matched = True
                    break
                if best_errs is None or len(h_errs) < len(best_errs):
                    best_errs = h_errs
            if not matched:
                errors.append(f"No hit matched checks (closest errors: {best_errs})")

    if "all_hits_forbid_allergens" in case:
        banned = set(case["all_hits_forbid_allergens"])
        for h in hits:
            allergens = set(h.get("allergens") or [])
            overlap = allergens & banned
            if overlap:
                errors.append(f"Hit {h.get('canonical_id')} leaked forbidden allergens {sorted(overlap)}")

    if "forbid_source_prefixes" in case:
        prefixes = tuple(case["forbid_source_prefixes"])
        for h in hits:
            src = str(h.get("source_system") or "")
            if src.startswith(prefixes):
                errors.append(f"Hit {h.get('canonical_id')} leaked excluded source {src!r}")

    return {"id": case["id"], "category": case["category"], "passed": not errors, "latency_ms": round(ms, 1), "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live macros.food API, MCP, and SSR guarantees.")
    parser.add_argument("--api-url", default="https://api.macros.food")
    parser.add_argument("--web-url", default="https://macros.food")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--cases", default=str(pathlib.Path(__file__).with_name("public_cases.json")))
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args()

    spec = json.loads(pathlib.Path(args.cases).read_text(encoding="utf-8"))
    results = [
        run_case(case, args.api_url.rstrip("/"), args.web_url.rstrip("/"), args.api_key)
        for case in spec["cases"]
    ]
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    latencies = [r["latency_ms"] for r in results]
    median_ms = round(statistics.median(latencies), 1) if latencies else 0.0

    summary = {
        "suite": spec["suite"],
        "api_url": args.api_url,
        "web_url": args.web_url,
        "passed": passed,
        "total": total,
        "median_latency_ms": median_ms,
        "results": results,
    }

    if args.as_json:
        print(json.dumps(summary, indent=2))
    else:
        for r in results:
            tag = "PASS" if r["passed"] else "FAIL"
            print(f"[{tag}] {r['id']:36s} ({r['latency_ms']:6.1f} ms)")
            for err in r["errors"]:
                print(f"       -> {err}")
        print(f"\nResult: {passed}/{total} passed (median latency: {median_ms} ms)")

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
