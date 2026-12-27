# Public Live Verification Suite (`evals/`)

Verify live accuracy, primary-source provenance, open-license attribution, Wikidata entity links, fail-closed allergen/diet guards, cooking physics, MCP Streamable HTTP tools, and SSR crawlability directly against production `macros.food` — using **Python 3.10+ standard library only** (zero dependencies, zero API key required).

## Run Verification

```bash
python3 evals/public_verify.py
```

Optional flags:
- `--api-url https://api.macros.food` — override API base URL
- `--web-url https://macros.food` — override web SSR origin
- `--api-key mf_live_...` — attach optional free `X-API-Key` header
- `--json` — emit machine-readable JSON summary (exit code `0` on 100% pass, `1` on any failure)

## What `public_cases.json` Verifies (22 Transparent Checks)

1. **National Lab Provenance & DOIs:** USDA Foundation, German BLS 4.0 (with DOI `10.25826/Data20251217-134202-0` & `CC-BY-4.0`), UK CoFID (`OGL-3.0`), French CIQUAL (`Etalab-2.0`), Taiwan FDA 8543 (`OGDL-Taiwan-1.0`).
2. **Branded Barcodes & ODbL-1.0 Attribution:** Nutella EAN-13 (`3017620422003`) returning `Open Food Facts ODbL-1.0` + direct `permalink`, plus fail-closed missing-barcode `404`.
3. **Curated Open Dishes & Recipe Physics:** `open_dish:borscht_beef` lookup + Wikidata `Q4551` + deterministic `POST /v1/recipes/calculate` modeled yield math.
4. **Household Portion Conversion & Multi-Item Meal Parsing:** `0.5 medium avocado` gram conversion + `POST /v1/parse-meal` structured totals.
5. **Fail-Closed Safety & Rights Hygiene:** `exclude_allergens=milk,nuts` filter enforcement and verification that pending-rights tables (`es_bedca`, `in_ifct_2017`, `br_taco`, `fao_wafct_2019`) return zero live hits.
6. **Streamable HTTP MCP (`POST /mcp`):** Keyless `initialize` (`2025-06-18`), `tools/list` (all 8 public tools), and `search_food` returning clickable `permalink` citations.
7. **Web SSR Trust, Citation & Routing Hygiene:** Self-canonical `200 OK` SSR HTML on `/about`, `/methodology`, `/terms`, `/privacy`, `/changelog`, live BLS 4.0 `/f/...` JSON-LD `isBasedOn` + `license` + Wikidata `sameAs`, and genuine HTTP `404` + `noindex` on unknown paths.
