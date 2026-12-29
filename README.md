# macros.food — Open SDKs, MCP Manifests & Verification Suite

**Food, measured.** Public companion repository for [**macros.food**](https://macros.food) — an independent global food composition search engine, deterministic recipe physics compiler, Open REST API, and public Streamable HTTP MCP server across **4.95M+ verified foods**, **15 national laboratory composition tables across 13 countries**, **128 global restaurant chains**, and **1,040 reviewed Open Dishes**.

> **Show the Proof, Protect the Factory:** Every food record on `macros.food` traces back to its primary national laboratory URL or DOI, exact open license, derivation class, mass basis, Wikidata entity (`sameAs` where mapped), and deterministic cooking-physics formula. This public repository ships our zero-dependency SDKs, MCP registry manifests, national lab license ledger, cooking-physics & evaluation methodology, 30 `CC-BY-4.0` flagship reference dishes, a live public verification script, and our public data-correction issue tracker.

---

## Live Endpoints & Documentation

| Surface | URL | Notes |
| :--- | :--- | :--- |
| **Web App** | [https://macros.food](https://macros.food) | Canonical SSR food (`/f/{id}`) & regulatory substance (`/s/{slug}`) pages, live recipe lab, and interactive search |
| **Public MCP (10 Tools, Keyless)** | `POST https://api.macros.food/mcp` | Streamable HTTP JSON-RPC 2.0 (`MCP 2025-06-18` / `2025-03-26`), strict allergen safety by default, `250 units/day` keyless, `1,000 units/day` with free `X-API-Key` |
| **Private Diary MCP (6 Tools, Optional)** | `POST https://api.macros.food/me/mcp` | OAuth 2.1 PKCE (`S256`) + RFC 9728 discovery, isolated per-account RLS |
| **Developer Portal & OpenAPI 3.1** | [https://macros.food/developers](https://macros.food/developers) | Interactive sandbox + [`openapi.json`](https://api.macros.food/openapi.json) |
| **Methodology & License Ledger** | [https://macros.food/methodology](https://macros.food/methodology) | Also in [`docs/SOURCES_AND_LICENSES.md`](docs/SOURCES_AND_LICENSES.md) & [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) |
| **Verified Nutrition Changelog** | [https://macros.food/changelog](https://macros.food/changelog) | Machine-readable release history at [`/changelog.json`](https://macros.food/changelog.json) |
| **MCP Discovery & Agent Guide** | [`server-card.json`](https://macros.food/.well-known/mcp/server-card.json) | Plus [`/.well-known/mcp.json`](https://macros.food/.well-known/mcp.json) & [`/llms.txt`](https://macros.food/llms.txt) |
| **Terms & Privacy** | [`/terms`](https://macros.food/terms) · [`/privacy`](https://macros.food/privacy) | Interactive use, upstream attribution, and privacy disclosures |

---

## Quickstart: Connect via MCP (Zero Account Required)

### Claude Code CLI
```bash
claude mcp add --transport http macros-food https://api.macros.food/mcp
```

### Cursor / VS Code / Generic Streamable HTTP MCP Config
```json
{
  "mcpServers": {
    "macros-food": {
      "url": "https://api.macros.food/mcp"
    }
  }
}
```

See [`mcp/install-snippets.md`](mcp/install-snippets.md) for ChatGPT, Claude Desktop, Windsurf, VS Code, Cursor 1-click deeplinks, optional `X-API-Key` headers, and optional OAuth 2.1 PKCE Private Diary MCP (`/me/mcp`).

### Exposed Public MCP Tools (`POST https://api.macros.food/mcp`)
1. `search_food` — Hybrid lexical + semantic + quantified food search across 100+ languages with **strict-by-default** allergen exclusion (`allergen_mode="strict"`), diet/macro filters, `permalink`, provenance, and portions.
2. `parse_meal` — Natural-language multi-item meal decomposition with explicit `mass_basis`, `unresolved_count`, and `incomplete_nutrients` flags.
3. `resolve_meal` — Typed multilingual meal & intent resolver (`resolved | needs_clarification | partial`) with calibrated `match_probability` and fail-closed allergen enforcement.
4. `lookup_barcode` — Sub-millisecond EAN-8 / UPC-A / EAN-13 / GTIN-14 lookup preserving US leading zeros, upstream ODbL-1.0 / USDA provenance, and **live government recall alerts**.
5. `convert_portion` — Household, mass, and volume unit conversion without silent gram fallbacks when unlisted.
6. `compare_foods` — Side-by-side macro, micronutrient, trust score, and serving comparison for 2–5 foods.
7. `find_alternatives` — Semantic Smart Swaps ranked by macro goal (`higher_protein`, `lower_kcal`, `lower_sugar`, `lower_fat`, `lower_carb`, `balanced`).
8. `calculate_recipe` — Deterministic cooking-physics recipe calculator (USDA/INFOODS yields + USDA Release 6 retention + measured amino acids & raw-input-mass CO₂e bands + honest `allergen_evidence`).
9. `get_food_evidence` — Full verifiable L1/L2/L3 evidence chain for any food or barcode: additives & EU-vs-US regulatory citations, hidden-allergen & PAL provenance, 18 amino acids & lab bioactives, AGRIBALYSE 3.2 footprint bands, live government recalls, and gated revision diffs.
10. `explain_ingredient` — Canonical additive (E/INS/UNII/ChEBI/Wikidata QID), allergen-source, and jurisdiction labeling-exemption lookup citing EUR-Lex Reg. 1333/2008, 21 CFR, and primary EFSA DOIs.

---

## Zero-Dependency SDKs

Both SDKs have **zero third-party runtime dependencies** and cover both the public API (`MacrosFoodClient`) and optional OAuth 2.1 PKCE Private Diary sync (`DiaryClient`).

### Python (`sdks/python/`) — Python 3.10+ stdlib only
```python
from macros_food import MacrosFoodClient

with MacrosFoodClient() as client:
    res = client.search("chicken breast", user_country="US", limit=3)
    top = res.hits[0]
    print(top.name, top.kcal, top.protein_g, top.source_system)
```
See [`sdks/python/README.md`](sdks/python/README.md) for full documentation.

### TypeScript / JavaScript (`sdks/typescript/`) — Node 18+, Browsers, Workers, Deno, Bun
```ts
import { MacrosFoodClient } from '@macros-food/sdk'

const client = new MacrosFoodClient()
const res = await client.search('chicken breast', { userCountry: 'US', limit: 3 })
console.log(res.hits[0]?.name, res.hits[0]?.kcal, res.hits[0]?.protein_g)
```
See [`sdks/typescript/README.md`](sdks/typescript/README.md) for full documentation.

---

## Verify Live Accuracy Yourself

Run the zero-dependency public verification suite against `https://api.macros.food` and `https://macros.food`:

```bash
python3 evals/public_verify.py
```

It independently checks national lab provenance & DOIs (USDA, German BLS 4.0, UK CoFID, French CIQUAL, Taiwan FDA 8543), Wikidata `sameAs` links, Open Food Facts `ODbL-1.0` barcode lookup, fail-closed diet/allergen enforcement, household portion conversion, deterministic recipe physics, MCP tool schemas & `permalink` citations, SSR trust pages, and real HTTP `404` behavior.

---

## Repository Contents

| Path | Description | License |
| :--- | :--- | :--- |
| [`sdks/python/`](sdks/python/) | Zero-dependency Python SDK (`macros-food` `0.2.0`) + unit tests | MIT |
| [`sdks/typescript/`](sdks/typescript/) | Zero-dependency TypeScript SDK (`@macros-food/sdk` `0.2.0`) + unit tests | MIT |
| [`server.json`](server.json), [`glama.json`](glama.json), [`smithery.yaml`](smithery.yaml), [`mcp/`](mcp/) | Official MCP Registry (`1.3.0`), Glama, Smithery, PulseMCP & client install configs | MIT |
| [`additive_regulatory_atlas_v1/`](additive_regulatory_atlas_v1/) | Zenodo-ready L2 Open Food Additive & Allergen-Source Regulatory Atlas (`243` cleared concepts + `CITATION.cff`, `0` rights leaks) | CC0 / EU-2011-833 |
| [`docs/SOURCES_AND_LICENSES.md`](docs/SOURCES_AND_LICENSES.md) | Complete ledger of all 15 national lab tables, 13 cleared regulatory/recall/footprint/price sources & explicit blocked/pending-rights exclusions | MIT |
| [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) | Cooking-physics equations, 3-level Evidence Graph, strict tri-state allergen safety, Two-Lane rights isolation & evaluation methodology | MIT |
| [`open_dishes_sample/`](open_dishes_sample/) | `dish_formula.v1` JSON Schema + 30 flagship global reference dishes | MIT (schema) / CC-BY-4.0 (dishes) |
| [`evals/`](evals/) | Public stdlib-only live API/MCP/SSR verifier + 29 transparent test cases | MIT |

---

## Report a Food, Barcode, or Dish Correction

Spotted an outdated retail barcode label, a missing household serving size, an allergen gap, or a regional dish improvement?

- **Data / Nutrition Correction:** [Open a Food Correction Issue](https://github.com/ithi663/macros-food-open/issues/new?template=food_correction.yml)
- **SDK / API / MCP Bug Report:** [Open a Bug Report](https://github.com/ithi663/macros-food-open/issues/new?template=bug_report.yml)

---

## License

- Code, SDKs, MCP manifests, schemas, and verification scripts: **[MIT](LICENSE)**
- Flagship reference dish formulas (`open_dishes_sample/dishes/*.yaml`): **[CC-BY-4.0](LICENSE-DATA)**
- Live API/web nutrition records remain subject to their upstream open-data licenses as listed in [`docs/SOURCES_AND_LICENSES.md`](docs/SOURCES_AND_LICENSES.md) and [`https://macros.food/terms`](https://macros.food/terms).
