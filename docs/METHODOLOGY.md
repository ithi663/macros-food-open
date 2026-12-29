# Methodology — Provenance, Cooking Physics, Safety & Evaluation

**Live Reference:** [https://macros.food/methodology](https://macros.food/methodology)  
**Source & License Ledger:** [`SOURCES_AND_LICENSES.md`](SOURCES_AND_LICENSES.md)

`macros.food` follows a simple epistemic rule: **never ask users or AI agents to trust an opaque number**. Every food record, portion conversion, allergen filter, and cooked dish calculation surfaces how it was derived and what remains uncertain.

---

## 1. Provenance & Derivation Taxonomy

Every index record carries explicit machine-readable provenance fields:

| Field | Values / Meaning |
| :--- | :--- |
| `derivation` | `measured_lab` (national analytical table), `survey_computed` (national survey recipe such as USDA FNDDS), `manufacturer_label` (packaged barcode or official chain PDF), `formula_computed` (deterministic Open Dish formula), `ocr_label`, or `web_scraped`. |
| `review_state` | `official`, `reviewed`, `consensus`, `community_fork`, or `unreviewed`. |
| `mass_basis` | `measured` (weighed cooked/prepared mass), `source_reported` (label or lab serving weight), `modeled` (USDA/INFOODS cooking yield factor applied), or `unknown` (never silently invented as 100 g). |
| `trust_score` | `0–100` composite confidence score incorporating primary source authority, Atwater/macro balance checks, nutrient completeness, and hygiene anomaly flags. |
| `anomaly_flags` | Explicit warnings (e.g., macro sum > 105 g/100 g, extreme Atwater calorie mismatch, sodium/saturated-fat plausibility flags). |

---

## 2. Deterministic Cooking-Physics Engine (`calculate_recipe` & Open Dishes)

Composite dishes (such as *Borscht*, *Spaghetti Carbonara*, *Pad Thai*, or *Chicken Tikka Masala*) are **not** hallucinated by an LLM or scraped from unverified blog nutrition widgets. They are compiled through a single deterministic cooking-physics kernel from licensed national laboratory ingredients.

### Core Conservation & Retention Equations

1. **Edible Raw Mass (Refuse Adjustment):**
   $$m_{\text{edible},i} = m_{\text{raw},i} \cdot \left(1 - \frac{\text{refuse\%}_i}{100}\right)$$

2. **Cooked Yield Mass (USDA / FAO INFOODS Factors):**
   - If the caller supplies an exact weighed cooked total (`cooked_total_g`), `mass_basis = "measured"` and final mass is exact.
   - Otherwise, per-component moisture loss/gain (`moisture_change_pct`), rendered fat change (`fat_change_pct`), and frying-oil uptake (`oil_absorption_pct` for `role: "frying_medium"`) yield:
     $$m_{\text{cooked}} = \sum_i m_{\text{edible},i} + \Delta m_{\text{moisture}} + \Delta m_{\text{fat}} + m_{\text{oil\_absorbed}}$$
     and the output explicitly sets `mass_basis = "modeled"`.
   - If no measured weight is supplied and `allow_modeled_yield` is false, the engine refuses to fabricate per-100g density (`mass_basis = "unknown"`).

3. **Nutrient Conservation & USDA Release 6 Retention Factors:**
   - Macronutrients and dietary fiber conserve across total edible + absorbed lipid mass (adjusting lipid mass for rendered or absorbed fat).
   - Heat- and water-sensitive vitamins and minerals (23 canonical micronutrients) apply **USDA Table of Nutrient Retention Factors (Release 6)** keyed by food group (`beef_pork`, `poultry`, `fish_seafood`, `vegetables`, `leafy_greens`, `potatoes_roots`, `grains_dry`, `legumes`, `eggs`, `dairy`, etc.) and cooking method (`boiled`, `steamed`, `simmer_soup`, `roasted`, `grilled`, `pan_fried`, `deep_fried`, `baked`, `stir_fried`, `raw`):
     $$N_{\text{retained}} = \sum_i N_{\text{edible},i} \cdot R(\text{nutrient}, \text{group}_i, \text{method})$$

4. **Empirical Calibration Results:**
   - **USDA FNDDS (`n = 300` multi-ingredient recipes):** `3.78%` median absolute kcal error against published FNDDS survey values.
   - **FSANZ AUSNUT (`n = 219` unseen Australian recipes, zero retuning):** `8.44%` median absolute kcal error (generalization check across a completely independent national composition system).
   - **Real-World Recipe Variance (`variance_p25_p75`):** Curated Open Dishes additionally expose empirical 25th–75th percentile bands across independent culinary variants so users see genuine recipe spread rather than false precision.

Inspect 30 complete flagship reference formulas in [`open_dishes_sample/dishes/`](../open_dishes_sample/dishes/) and the JSON Schema in [`open_dishes_sample/schema.json`](../open_dishes_sample/schema.json).

---

## 3. Fail-Closed Allergen Safety, PAL Separation & Evidence Graph

`macros.food` enforces **fail-closed** tri-state safety rules for allergens, precautionary statements (PAL), and strict diet labels:

- **Strict Tri-State Allergen Filtering (`allergen_mode=strict`):** Covers 15 EU/US canonical allergens **plus JP/KR mandatory `buckwheat`** (`soba`, `메밀`, `そば`) and hidden allergen sources (`lysozyme`/`E1105` → eggs, `caseinate`/`whey` → milk, `E322` lecithin soy/sunflower ambiguity, `isinglass` EU fining exemption). In `strict` mode (the default across MCP `search_food`, `find_alternatives`, and `compare_foods`), products with **unknown allergen status** (missing or truncated ingredient panel) are **rejected** rather than silently passing as safe. Precautionary *"may contain"* (PAL) traces are stored separately from direct `contains` declarations.
- **Honest `absence_semantics` & `*_free` Tags:** Packaged foods lacking an ingredient panel are never inferred `dairy_free`, `nut_free`, or `gluten_free`. Every evidence response carries an explicit `absence_semantics` statement (e.g., *"not listed in declared ingredients; cross-contact unknown"*).
- **3-Level Epistemic Evidence Graph (`L1 → L2 → L3`):**
  1. **L1 Product Declarations:** Revision-scoped ingredient, allergen, PAL, and live government recall status (`matched | possibly_affected | insufficient_identifiers | no_matching_notice_found` — never *"safe"*).
  2. **L2 Concept & Regulatory Facts:** Jurisdiction- and date-bound (`valid_from`, `valid_to`, `review_by`) additive & allergen-source determinations anchored on INS/E-number, FDA UNII, ChEBI, FoodOn, Wikidata QID, EUR-Lex Reg. 1333/2008, and 21 CFR. Published openly as the Zenodo-ready [`additive_regulatory_atlas_v1/`](../additive_regulatory_atlas_v1/).
  3. **L3 Measured Lab Chemistry & Footprint Totals:** Measured 18 amino acids (incl. Leucine), purines, raw fructose/glucose/lactose/polyols, EPA/DHA, and choline extracted from `DE BLS 4.0` (`CC-BY-4.0`) and `USDA` (`CC0`), plus AGRIBALYSE 3.2 (`Etalab-2.0`) / CONCITO CO₂e `P10–P90` bands propagated on **raw input ingredient mass** (never reduced by nutrient retention factors).
- **Two-Lane Rights Isolation & Safety-Monotonic Offline Linking:** All offline neural models (`ingredient_span_linker_v1`, `sku_matcher_v1`, `reformulation_verifier_v1`) are trained strictly on `Lane A` commercial-cleared corpora (`rights_leaks == 0`, zero ODbL/NC/ND data) and enforce **`final = rules ∪ NN`** monotonicity — an offline neural model can add a missing allergen/PAL flag, never erase a deterministic rule hit.
- **Incomplete Panels & Honest Portions:** Diet tags (`low_sugar`, `keto`, etc.) are withheld when nutrients are `null`; `parse_meal` and `convert_portion` never silently fabricate missing gram weights.

---

## 4. Entity Anchoring & Citation Graph

- **Primary Authority Links:** National laboratory records emit clickable upstream `source_url` / DOI links (e.g., German BLS 4.0 DOI `10.25826/Data20251217-134202-0`) in REST, MCP, SSR HTML, and `NutritionInformation` JSON-LD (`isBasedOn`, `license`).
- **Wikidata Outlinks (`sameAs`):** Canonical generic staple foods and curated Open Dishes emit live-verified Wikidata QIDs (strict exact head-noun or curated dish-slug mapping to prevent false matches like tagging *Apple Pie* as raw apple `Q89`).
- **Direct Permalinks:** Every REST and MCP hit includes `"permalink": "https://macros.food/f/{canonical_id}"` so AI agents can cite verifiable human-readable food pages directly.

---

## 5. Evaluation & Quality Gate Summary (`v6-20261226`)

Every production index and engine release must pass automated regression gates before promotion:

| Benchmark | Scope | Result (`v6-20261226`) |
| :--- | :--- | :--- |
| **Golden Regression Gate** | 641 permitted-source golden cases (exact staples, multilingual queries, barcodes, portions, chains, allergens, diet fail-closed, cooking physics) | **641 / 641 (100.0%) PASS** |
| **Sealed Multilingual Blind Retrieval** | 10,000 unseen real-world meal & food intents across 8 language groups (`en`, `es`, `fr`, `de`, `ja`, `ko`, `zh`, `ru`/`uk`) | **99.02% precision · 0 unsafe allergen claims** |
| **Rights & License Leak Check** | Automated index scan for pending-rights tables (`es_bedca`, `in_ifct_2017`, `br_taco`, `fao_wafct_2019`) | **0 leaks** |
| **Public Live Verifier** | Reproducible stdlib script anyone can run right now (`python3 evals/public_verify.py`) | **29 / 29 PASS** |
