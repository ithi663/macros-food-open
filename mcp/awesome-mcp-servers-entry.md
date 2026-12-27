# Community Directory Entries (`awesome-mcp-servers` & `modelcontextprotocol/servers`)

> **Google SEO & Anti-Link-Spam Policy (Mandatory):**
> Do **not** embed reciprocal directory badge snippets or mandatory backlink widgets on `https://macros.food` or in `README.md`. Reciprocal badge swaps violate Google Search Essentials Link Spam policies. If a third-party directory requires a reciprocal badge/backlink to merge, **decline the badge and skip that directory** — prioritize the Official MCP Registry, Smithery, Glama (via `glama.json` ownership without badge swap), and PulseMCP.

---

## 1. `punkpeye/awesome-mcp-servers`

### Recommended Category
Place alphabetically under **Data Platforms**, **Search**, or **Other Tools and Integrations** (match the active heading in `punkpeye/awesome-mcp-servers/README.md`).

### Exact Formatted Markdown Bullet Entry

```markdown
- [ithi663/macros-food-open](https://github.com/ithi663/macros-food-open) 🦀 ☁️ - Public Streamable HTTP MCP server (`https://api.macros.food/mcp`, 8 keyless tools) for global food search, typed multilingual meal resolution, meal NLP, barcode lookup, portion conversion, semantic smart swaps, and cooking-physics recipe calculation across 4.95M+ verified foods, plus optional OAuth 2.1 PKCE private diary MCP (`/me/mcp`).
```

*(Legend: `🦀` Rust search engine, `☁️` Cloud / Remote Streamable HTTP service.)*

### Pull Request Template

**PR Title:**
```text
Add macros.food — Global Food Search, Recipe Physics & Nutrition MCP server
```

**PR Description:**
```markdown
## Summary
Adds **macros.food**, a free public Streamable HTTP MCP server (`https://api.macros.food/mcp`, MCP `2025-06-18` / `2025-03-26`, JSON-RPC 2.0) built in Rust, paired with an optional OAuth 2.1 PKCE private diary MCP server (`https://api.macros.food/me/mcp`).

### Public Capabilities (8 Keyless Tools — No Account Required)
- `search_food`: Hybrid BM25 + semantic + quantified search across 4.95M+ verified foods (national lab DBs, global chains, branded barcodes, curated dishes) with allergen/diet/macro filters, 23 lab micronutrients, and portions.
- `parse_meal`: Multi-item natural-language meal decomposition with explicit `mass_basis`, `unresolved_count`, and `incomplete_nutrients` flags.
- `resolve_meal`: Typed multilingual meal & food intent resolver across 8+ language groups with calibrated `match_probability`, fail-closed strict allergen checks, and targeted clarifications (`resolved | needs_clarification | partial`).
- `lookup_barcode`: Sub-millisecond EAN-8 / UPC-A / EAN-13 / GTIN-14 barcode lookup preserving US leading zeros.
- `convert_portion`: Exact household, mass, and volume unit conversion without silent gram fallbacks.
- `compare_foods`: Side-by-side nutrition, trust score, and serving comparison for 2–5 foods.
- `find_alternatives`: Sub-10ms semantic Smart Swaps ranked by macro goal with allergen/diet exclusion filters.
- `calculate_recipe`: Deterministic cooking-physics recipe compiler (USDA/INFOODS yields + USDA Rel. 6 retention + honest `allergen_evidence`).

### Optional Protected Private Diary MCP (`/me/mcp` — OAuth 2.1 PKCE + RFC 9728, 6 Tools)
- `preview_meal`, `commit_meal`, `list_changes`, `amend_meal`, `remove_meal`, `get_day_totals`
- Separate private PostgreSQL RLS service with granular scopes (`diary:append/read/edit/delete`, `totals:read`, `recipes:read`) and exactly-once idempotent meal commits.

### Verification
- Public endpoint: `https://api.macros.food/mcp` (keyless public tier: 250 units/day, 30 rpm; optional free `X-API-Key`: 1,000 units/day, 60 rpm)
- Protected diary discovery: `https://api.macros.food/.well-known/oauth-protected-resource/me/mcp`
- Public discovery manifest: `https://macros.food/.well-known/mcp.json`
- MCP Server Card (SEP-1649): `https://macros.food/.well-known/mcp/server-card.json`
- OpenAPI 3.1 spec: `https://api.macros.food/openapi.json`
- Methodology & license ledger: `https://macros.food/methodology`
- Verified changelog: `https://macros.food/changelog`
- Public companion repo (SDKs, MCP manifests, methodology & public verification suite): `https://github.com/ithi663/macros-food-open`
- Official MCP Registry manifest: `server.json`
```

> **Note on `punkpeye/awesome-mcp-servers` PR checks:** If the maintainer bot requires adding a reciprocal badge to `macros.food` or `README.md`, **do not add a reciprocal badge**. Close the PR politely and rely on the Official MCP Registry, Smithery, Glama, and PulseMCP.

---

## 2. `modelcontextprotocol/servers`

### Important Status Note
The official `modelcontextprotocol/servers` GitHub repository **retired third-party README server listings** and now directs all community and third-party servers to the **Official MCP Registry** (`https://registry.modelcontextprotocol.io`). Do **not** open a README PR against `modelcontextprotocol/servers` — publish `mcp_distribution/server.json` via `mcp-publisher` instead (see `PUBLISH_CHECKLIST.md`).

### Reference Bullet Entry (For Community Forks / Curated Lists That Mirror `modelcontextprotocol/servers` Style)

```markdown
- **[macros.food](https://macros.food/developers)** ([GitHub](https://github.com/ithi663/macros-food-open)) - Free public Streamable HTTP MCP server (`https://api.macros.food/mcp`, 8 tools) for hybrid food search, typed multilingual meal resolution, natural-language meal parsing, barcode lookup, household portion conversion, smart swaps, and cooking-physics recipe calculation, plus optional OAuth 2.1 PKCE private diary MCP (`/me/mcp`).
```
