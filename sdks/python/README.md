# macros-food

Zero-dependency Python SDK (Python 3.10+ stdlib only) for [**macros.food**](https://macros.food) — global food search, multi-item natural-language meal parsing, EAN/UPC barcode lookup, calibrated household portion conversion, deterministic recipe physics, and optional OAuth 2.1 PKCE private diary syncing across 4.95M+ verified foods, 15 national laboratory composition tables across 13 countries, 128 global restaurant chains, and 1,040 reviewed Open Dishes.

## Installation

```bash
pip install macros-food
```

Zero third-party runtime dependencies — built strictly on Python's standard library (`urllib.request`, `json`, `gzip`).

## Quickstart

```python
from macros_food import MacrosFoodClient

with MacrosFoodClient() as client:
    # 1. Hybrid lexical + semantic food search
    results = client.search("chicken breast", user_country="US", limit=5)
    for hit in results.hits:
        print(hit.name, hit.kcal, hit.protein_g, hit.trust_score)

    # 2. Fast prefix autocomplete
    suggestions = client.suggest("avo", user_country="US", limit=5)

    # 3. Natural-language multi-item meal parsing
    meal = client.parse_meal(
        "2 scrambled eggs, 2 slices sourdough toast with 1 tbsp butter",
        user_country="US",
    )
    print(meal.totals.kcal, meal.totals.protein_g)

    # 4. Barcode lookup (preserves leading zeros)
    barcode = client.lookup_barcode("3017620422003")
    if barcode.found and barcode.food:
        print(barcode.food.name, barcode.food.nutriscore)

    # 5. Household portion conversion
    portion = client.convert_portion(query="avocado", quantity=0.5, unit="medium")
    if portion.converted:
        print(portion.converted.grams, portion.converted.kcal)

    # 6. Exact food lookup by canonical_id
    food = client.get_food(results.hits[0].canonical_id)
```

## Self-Serve Free API Keys

Anonymous public search works out of the box (`250 units/day`, `30 rpm` per IP). Mint a free API key (`1,000 units/day`, `60 rpm`) via `https://macros.food/developers` (Turnstile-verified) or self-serve API.

## Private Diary Sync (`DiaryClient`, OAuth 2.1 PKCE)

`DiaryClient` talks to the separate private diary service using short-lived, audience-bound OAuth 2.1 PKCE Bearer tokens (`Authorization: Bearer ...`) and never transmits public `X-API-Key` credentials:

```python
from macros_food import ConflictError, DiaryClient, generate_pkce_pair

verifier, challenge = generate_pkce_pair()
diary = DiaryClient(base_url="https://api.macros.food", access_token="<oauth_bearer_token>")

draft = diary.preview_meal(
    [{"stable_item_key": "rice", "name": "rice", "grams": 150.0}],
    meal_label="lunch",
    timezone_iana="America/New_York",
    local_date="2026-12-25",
    clarification_answers={"rice": "cooked"},
)
# After first-party approval:
receipt = diary.commit_meal(draft["draft_id"], idempotency_key="lunch-2026-12-25-1")
totals = diary.get_day_totals("2026-12-25")
```

## Error Handling

```python
from macros_food import (
    AuthenticationError,
    BadRequestError,
    MacrosFoodClient,
    MacrosFoodError,
    NotFoundError,
    RateLimitError,
)

client = MacrosFoodClient(api_key="mf_live_...")

try:
    food = client.get_food("nonexistent:id")
except NotFoundError as err:
    print("Not found:", err.message)
except RateLimitError as err:
    print("Rate limited:", err.retry_after, err.daily_limit, err.resets_at_utc)
except AuthenticationError as err:
    print("Auth failed:", err.status_code)
except MacrosFoodError as err:
    print("API error:", err.status_code, err.message)
```

## API Methods

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `search(query, ...)` | `GET /v1/search` | Hybrid BM25 + semantic + cross-encoder search with filters & geo bias |
| `suggest(query, ...)` | `GET /v1/suggest` | Sub-15ms prefix autocomplete |
| `get_food(canonical_id)` | `GET /v1/food/{canonical_id}` | Exact food record lookup (raises `NotFoundError` on 404) |
| `lookup_barcode(barcode)` | `GET /v1/barcode/{ean}` | EAN-8 / UPC-A / EAN-13 / GTIN-14 lookup (returns `found=False` on 404) |
| `parse_meal(text, ...)` | `POST /v1/parse-meal` | Multi-item natural-language meal parser |
| `convert_portion(...)` | `POST /v1/portions/convert` | Household, mass, or volume portion conversion |
| `calculate_recipe(...)` | `POST /v1/recipes/calculate` | Executable dish/recipe physics engine (structured IDs, components, or free-text lines) |
| `suggest_dish_fix(...)` | `POST /v1/dishes/suggest-fix` | Submit a structured dish formula correction or variant proposal |
| `create_api_key(label=None)` | `POST /v1/keys` | Self-serve free API key issuance |
| `key_status(api_key=None)` | `GET /v1/keys/status` | Live daily quota and RPM status |
| `health()` | `GET /health` | Engine health, index counts, and stats |

## Links

- Web App: https://macros.food
- Developer Portal & Live Sandbox: https://macros.food/developers
- Methodology, National Lab Sources & Licenses: https://macros.food/methodology
- Verified Nutrition Changelog: https://macros.food/changelog
- Open Companion Repository (SDKs, MCP Manifests & Issue Tracker): https://github.com/ithi663/macros-food-open
- OpenAPI 3.1 Spec: https://api.macros.food/openapi.json
- Public Streamable HTTP MCP Endpoint (8 tools, keyless: `search_food`, `parse_meal`, `resolve_meal`, `lookup_barcode`, `convert_portion`, `compare_foods`, `find_alternatives`, `calculate_recipe`): `https://api.macros.food/mcp`
- Optional Private Diary MCP Endpoint (6 tools, OAuth 2.1 PKCE): `https://api.macros.food/me/mcp`

## License

MIT
