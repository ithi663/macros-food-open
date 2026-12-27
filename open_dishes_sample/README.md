# Flagship Reference Open Dishes (`open_dishes_sample/`)

This folder contains the **`dish_formula.v1` JSON Schema** ([`schema.json`](schema.json)) and **30 globally diverse flagship reference dishes** ([`dishes/`](dishes/)) published under **[CC-BY-4.0](../LICENSE-DATA)** to make the `macros.food` deterministic cooking-physics model completely transparent and inspectable.

## What Each Formula Contains

Every YAML file defines a single reviewed, non-branded global dish compiled from licensed national laboratory ingredient IDs (USDA FoodData Central `CC0`, UK CoFID `OGL-3.0`, French CIQUAL `Etalab-2.0`, etc.):

- **Multilingual canonical names & cuisines** (`names`, `cuisines`, `canonical_family`, `variant_label`)
- **Explicit serving defaults** (`servings`, `default_portion` with `fixed_mass` or `fixed_fraction`)
- **Interactive recipe levers & patches** (`editable_levers`, `patches` — e.g., beef vs. vegetarian beans, sour cream or cheese toppings)
- **Cooking physics parameters** (`method`, `moisture_change_pct`, `fat_change_pct`, `oil_absorption_pct`, per-ingredient `food_group` & `role`)
- **Fail-closed allergen evidence** (`allergen_evidence.contains` + `allergen_evidence.unknown_ingredients`)
- **Empirical real-world variance** (`variance_p25_p75` across independent culinary recipes) and **micronutrient coverage**

## Included Flagship Dishes (30 Reference Formulas)

| Region / Cuisine | Reference Dish Files |
| :--- | :--- |
| **East & Southeast Asia** | `baechu_kimchi.yaml`, `banh_mi_pork.yaml`, `bibimbap.yaml`, `kimchi_jjigae.yaml`, `mapo_tofu.yaml`, `miso_soup.yaml`, `pad_thai_chicken.yaml`, `pho_bo.yaml`, `ramen_miso.yaml` |
| **South Asia** | `biryani_chicken.yaml`, `butter_chicken.yaml`, `tikka_masala_chicken.yaml` |
| **Europe & Caucasus** | `borscht_beef.yaml`, `carbonara.yaml`, `goulash_beef.yaml`, `greek_salad.yaml`, `khachapuri_adjaruli.yaml`, `lasagna_beef.yaml`, `paella_seafood.yaml`, `pierogi_potato_cheese.yaml`, `tiramisu.yaml` |
| **Middle East & North Africa** | `chicken_shawarma.yaml`, `falafel.yaml`, `hummus_classic.yaml`, `shakshuka.yaml` |
| **Americas & West Africa** | `ceviche_de_camaron_mexicano.yaml`, `feijoada_black_bean.yaml`, `guacamole.yaml`, `jollof_rice_chicken.yaml`, `tacos_al_pastor.yaml` |

## Full Catalog & Live Interactive Calculation

The live `macros.food` production index serves **1,040 reviewed Open Dishes** interactively via:
- Web pages: `https://macros.food/f/open_dish:<slug>` (e.g., [Borscht (Beef)](https://macros.food/f/open_dish:borscht_beef), [Spaghetti Carbonara](https://macros.food/f/open_dish:carbonara))
- REST API & MCP: `GET /v1/food/open_dish:<slug>`, `POST /v1/recipes/calculate`, and MCP `calculate_recipe`

Want to suggest a regional variant or ingredient correction? Open a [Food Correction Issue](https://github.com/ithi663/macros-food-open/issues/new?template=food_correction.yml) or call `POST https://api.macros.food/v1/dishes/suggest-fix`. For commercial bulk snapshots of the full Open Dishes catalog, see [https://macros.food/terms](https://macros.food/terms).
