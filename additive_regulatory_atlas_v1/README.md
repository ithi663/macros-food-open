# macros.food Open Food Additive & Allergen Regulatory Atlas (`v1.0.0`)

An open, commercially clean (**Lane A**) Level-2 concept-and-regulatory dataset
published by [macros.food](https://macros.food) for researchers, nutritionists,
food-safety engineers, and AI agents.

## Contents

- `atlas.json` — Full structured concept-claim graph (`243` concepts: `190` food additives, `46` allergens & hidden-source/exemption rules, `7` dark-chemistry bioactives; `38` EU-vs-US regulatory divergences).
- `atlas.csv` — Flat tabular index linking E-number, INS code, FDA UNII, ChEBI, Wikidata QID, EU/US status, ban-horizon dates, and primary citations.
- `CITATION.cff` — Machine-readable Zenodo / GitHub citation metadata.

## Provenance & Rights Hygiene

- **License:** Dedicated under **CC0-1.0** by macros.food. Primary statutory citations reference EU legislative texts under **Commission Decision 2011/833/EU** (`EUR-Lex`), U.S. federal regulations (**21 CFR** / **FDA GSRS UNII**, Public Domain), and **link-only** EFSA Journal DOIs.
- **Strictly Excluded:** Contains **zero** derived EFSA OpenFoodTox (`CC-BY-ND-4.0`) tables/text, **zero** ODbL / Open Food Facts product data, **zero** FooDB/Phenol-Explorer (`CC-BY-NC`), and **zero** proprietary FODMAP scoring.
- **Epistemic Scope (`L2` Only):** Records dated, jurisdiction-scoped regulatory and labeling facts — not medical advice or product-level safety guarantees.

## Key Regulatory Divergences Highlighted

| Substance | EU Status | US Status | Key Date / Basis |
| :--- | :--- | :--- | :--- |
| **E171** Titanium dioxide | Not authorized | Authorized (`<=1%`) | EU banned `2022-08-07` (`Reg. EU 2022/63`) vs `21 CFR 73.575` |
| **E127** Erythrosine (Red 3) | Restricted (cherries) | Phase-out scheduled | FDA revoked `2025-01-15`, deadline `2027-01-15` |
| **E443** Brominated vegetable oil | Not authorized | Not authorized | FDA revoked `21 CFR 180.30` effective `2024-08-02` |
| **E924** Potassium bromate | Not authorized | Authorized (`21 CFR 136.110`) | Banned EU/UK/CA; CA AB 418 effective `2027-01-01` |
| **E952** Cyclamates | Authorized | Not authorized | Prohibited in US under `21 CFR 189.135` since 1969 |
| **Coconut** | Non-allergen | Exempt (`Jan 2025`) | Removed from FDA tree-nut list in Guidance Ed. 5 |

## Checksum

- `atlas.json` SHA-256: `aaeb457a31cf46610223ee212091d37735e10360703c21a164a4725dd7f8e0cb`
