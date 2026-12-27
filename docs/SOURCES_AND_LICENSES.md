# National Laboratory Sources & Open-Data License Ledger

Every single food record served by **macros.food** carries explicit provenance metadata (`canonical_id`, `source_system`, `source_url`, `license_attribution`, `derivation`, `review_state`, and `mass_basis`) so humans, researchers, and AI agents can audit numbers back to primary authorities and satisfy downstream attribution requirements automatically.

**Current Production Index:** `v6-20261226` (`4,952,299` verified foods · `0` pending-rights leaks)  
**Live Changelog:** [https://macros.food/changelog](https://macros.food/changelog) · **Terms:** [https://macros.food/terms](https://macros.food/terms)

---

## 1. Permitted National Laboratory Composition Tables (15 Tables Across 13 Countries)

| # | Country | `source_system` | Authority & Dataset | License | Primary Source / DOI |
| :-: | :-: | :--- | :--- | :--- | :--- |
| 1 | US | `usda_foundation` | USDA FoodData Central — Foundation Foods | `USDA CC0` (Public Domain) | [fdc.nal.usda.gov](https://fdc.nal.usda.gov/) |
| 2 | US | `usda_sr_legacy` | USDA FoodData Central — SR Legacy | `USDA CC0` (Public Domain) | [fdc.nal.usda.gov](https://fdc.nal.usda.gov/) |
| 3 | US | `usda_fndds` | USDA FoodData Central — FNDDS | `USDA CC0` (Public Domain) | [fdc.nal.usda.gov](https://fdc.nal.usda.gov/) |
| 4 | DE | `de_bls_40` | Max Rubner-Institut — Bundeslebensmittelschlüssel (BLS) 4.0 | `CC-BY-4.0` | [doi.org/10.25826/Data20251217-134202-0](https://doi.org/10.25826/Data20251217-134202-0) |
| 5 | GB | `uk_cofid` | Public Health England / Quadram — UK CoFID (McCance & Widdowson) | `OGL-3.0` | [gov.uk CoFID](https://www.gov.uk/government/publications/composition-of-foods-integrated-dataset-cofid) |
| 6 | FR | `fr_ciqual_2025` | ANSES — French Food Composition Table (CIQUAL) | `Etalab-2.0` | [ciqual.anses.fr](https://ciqual.anses.fr/) |
| 7 | CH | `ch_fcdb_2026` | Swiss FSVO — Swiss Food Composition Database | `CH FSVO Open Data` | [naehrwertdaten.ch](https://naehrwertdaten.ch/) |
| 8 | CA | `ca_cnf` | Health Canada — Canadian Nutrient File (CNF) | `OGL-Canada` | [food-nutrition.canada.ca/cnf-fce](https://food-nutrition.canada.ca/cnf-fce/) |
| 9 | AU | `au_fsanz` | FSANZ — Australian Food Composition Database (AFCD / AUSNUT) | `CC-BY-3.0-AU` | [foodstandards.gov.au](https://www.foodstandards.gov.au/) |
| 10 | JP | `jp_mext_2026` | MEXT Japan — Standard Tables of Food Composition | `GoJ-2.0` | [mext.go.jp](https://www.mext.go.jp/en/policy/science_technology/policy/title01/detail01/1374030.htm) |
| 11 | KR | `kr_mfds` | Ministry of Food and Drug Safety — Food Safety Korea | `KOGL-1` | [various.foodsafetykorea.go.kr/nutrient](https://various.foodsafetykorea.go.kr/nutrient/) |
| 12 | TW | `tw_fda_8543` | Taiwan FDA — Food Nutrient Composition Database (Dataset 8543) | `OGDL-Taiwan-1.0` | [data.gov.tw/dataset/8543](https://data.gov.tw/dataset/8543) |
| 13 | SE | `se_livsmedelsverket` | Swedish Food Agency — Livsmedelsdatabasen | `CC-BY-4.0` | [livsmedelsverket.se](https://www.livsmedelsverket.se/en/food-and-content/naringsamnen/livsmedelsdatabasen) |
| 14 | NO | `no_matvaretabellen` | Norwegian Food Safety Authority — Matvaretabellen | `CC-BY-4.0` | [matvaretabellen.no](https://www.matvaretabellen.no/en/) |
| 15 | DK | `dk_frida_61` | Technical University of Denmark (DTU) — Frida | `DTU Frida Open Data` | [frida.fooddata.dk](https://frida.fooddata.dk/) |

---

## 2. Branded Barcodes, Restaurant Chains & Open Dishes

| Category | `source_system` Examples | License / Provenance Class | Notes |
| :--- | :--- | :--- | :--- |
| **Branded Retail Barcodes** | `off_usda_branded`, `off_live_delta`, `ch_foodrepo` | `Open Food Facts ODbL-1.0`, `USDA CC0`, `Swiss FoodRepo CC-BY-4.0` | Leading zeros preserved on EAN-8/UPC-A/EAN-13/GTIN-14; every record carries hygiene anomaly flags and explicit `derivation: "manufacturer_label"`. |
| **Official Restaurant Chains** | `us_chains_2026`, `uk_chains_2026`, `nyc_menustat` | Published brand nutrition disclosures (`derivation: "manufacturer_label"`) | 128 global restaurant chains. Ephemeral promotional combo deals lacking a verified gram weight (`serving_g: null`) are excluded from search sitemaps. |
| **Reviewed Open Dishes** | `open_dish_curated` | `macros.food` deterministic cooking-physics formulas (`derivation: "formula_computed"`) + upstream lab attribution | 1,040 reviewed global dishes live in `v6-20261226`, compiled exclusively from permitted national lab primitives; 30 flagship reference formulas published in [`open_dishes_sample/`](../open_dishes_sample/) under `CC-BY-4.0`. |

---

## 3. Explicitly Excluded Pending-Rights Tables (`0` Live Records)

To maintain strict commercial and open-data license cleanliness, datasets with non-commercial restrictions, unresolved redistribution terms, or unclear copyright status are **hard-excluded** from the production index and verified to `0` hits in release gating:

- **Spanish BEDCA (`es_bedca`)** — Excluded pending explicit commercial redistribution clearance.
- **India ICMR-NIN IFCT 2017 (`in_ifct_2017`)** — Excluded pending explicit redistribution rights.
- **Brazil NEPA/UNICAMP TACO (`br_taco`)** — Excluded pending explicit redistribution clearance.
- **FAO/INFOODS West Africa FCT 2019 (`fao_wafct_2019`)** — Excluded (CC-BY-NC-SA non-commercial clause).

---

## 4. Citation & Attribution Compliance for Downstream Apps and AI Agents

Every REST and MCP response exposes:
- `canonical_id` & `permalink` (`https://macros.food/f/{canonical_id}`)
- `source_system` & `source_url` (clickable national lab or DOI link where available)
- `license_attribution` (array of exact license labels, e.g., `["German BLS 4.0 CC-BY-4.0"]`, `["Open Food Facts ODbL-1.0"]`)
- `wikidata_qid` (live-verified Wikidata QID on mapped generic staples and curated Open Dishes, emitted as `sameAs` in JSON-LD)
- `derivation`, `review_state`, `mass_basis`, and `anomaly_flags`

When redistributing or displaying records from attribution-bearing sources (such as `CC-BY-4.0`, `OGL-3.0`, `Etalab-2.0`, `OGDL-Taiwan-1.0`, `KOGL-1`, or `ODbL-1.0`), preserve the attribution returned in `license_attribution` and link to the upstream authority or `permalink`.
