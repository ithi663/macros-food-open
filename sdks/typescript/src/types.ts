export type EntityType = 'generic' | 'branded' | 'restaurant_item' | 'recipe'

export type NutritionBasis = 'per_100g' | 'per_serving'

export type NutriScore = 'a' | 'b' | 'c' | 'd' | 'e'

export type MassBasis = 'measured' | 'source_reported' | 'modeled' | 'unknown'

export type Derivation =
  | 'measured_lab'
  | 'survey_computed'
  | 'manufacturer_label'
  | 'ocr_label'
  | 'formula_computed'
  | 'web_scraped'

export type ReviewState = 'official' | 'reviewed' | 'consensus' | 'community_fork' | 'unreviewed'

export type IngredientState = 'raw' | 'cooked' | 'liquid' | 'garnish'

export type IngredientRole = 'consumed' | 'frying_medium' | 'cooking_liquid' | 'marinade'

export type CookingMethod =
  | 'raw'
  | 'boiled'
  | 'steamed'
  | 'simmer_soup'
  | 'roasted'
  | 'grilled'
  | 'pan_fried'
  | 'deep_fried'
  | 'baked'
  | 'stir_fried'

export type PortionBasis = 'fixed_mass' | 'fixed_fraction'

export type DishFixMode = 'fix_canonical' | 'new_variant'

export type AllergenMode = 'strict' | 'contains_only'

export type FetchLike = (input: string | URL, init?: RequestInit) => Promise<Response>

export interface MacrosFoodClientOptions {
  /** Base API URL. Defaults to `https://api.macros.food`. */
  baseUrl?: string
  /** Optional API key sent as `X-API-Key`. */
  apiKey?: string
  /** Default request timeout in milliseconds. Defaults to `15000`. */
  timeoutMs?: number
  /** Custom fetch implementation for tests or edge runtimes. Defaults to `globalThis.fetch`. */
  fetch?: FetchLike
  /** Additional default headers sent on every request. */
  headers?: Record<string, string>
}

export interface RequestOptions {
  signal?: AbortSignal
  timeoutMs?: number
}

export interface RateLimitInfo {
  limit?: number
  remaining?: number
  dailyLimit?: number
  dailyRemaining?: number
  dailyReset?: string
}

export interface PortionOption {
  label: string
  grams: number
  source: string
  unit_key: string
  is_default: boolean
}

export interface AllergenEvidence {
  contains: string[]
  unknown_ingredients: string[]
}

export interface DishVariance {
  basis: string
  kcal: [number, number] | null
  protein_g: [number, number] | null
  carbs_g: [number, number] | null
  fat_g: [number, number] | null
  sample_count: number
}

export interface RegionalVariantSummary {
  canonical_id: string
  variant_label: string
  name: string
  kcal_100g: number | null
  protein_g_100g: number | null
  carbs_g_100g: number | null
  fat_g_100g: number | null
  evidence_unique_domains: number
  mass_basis: MassBasis | (string & {})
}

export interface DishDefaultPortion {
  label: string
  grams: number
  basis: PortionBasis | (string & {})
}

export interface DishLeverOption {
  value: string
  label: string
  patch_key?: string
}

export interface DishEditableLever {
  key: string
  label: string
  kind?: string
  scope?: 'pot' | 'serving' | (string & {})
  default_option?: string
  options?: (string | DishLeverOption)[]
  default_g?: number
  step_g?: number
  max_g?: number
  food_id?: string
  food_label?: string
}

export interface DishFormulaIngredient {
  food_id: string
  label: string
  grams: number
  state?: IngredientState | (string & {})
  role?: IngredientRole | (string & {})
  refuse_pct?: number
  food_group?: string | null
  retention_code?: string | null
}

export interface DishFormulaComponent {
  name: string
  label?: string | null
  method?: CookingMethod | (string & {})
  moisture_change_pct?: number | null
  fat_change_pct?: number | null
  oil_absorption_pct?: number | null
  cooked_total_g?: number | null
  ingredients: DishFormulaIngredient[]
}

export interface DishPatchOp {
  op: string
  target_food_id?: string
  food_id?: string
  label?: string
  grams?: number
  state?: IngredientState | (string & {})
  role?: IngredientRole | (string & {})
  component?: string
}

export interface DishPatch {
  label?: string
  ops: DishPatchOp[]
}

export interface DishProvenance {
  derivation: Derivation | (string & {})
  review_state: ReviewState | (string & {})
  mass_basis?: MassBasis | (string & {})
  evidence_unique_domains?: number | null
  calibration_median_err_pct?: number | null
  formula_ref?: string | null
  source_yaml_path?: string | null
  license_attribution?: string[]
}

export interface DishFormulaV1 {
  schema_version: 'dish_formula.v1' | (string & {})
  id: string
  version: number
  canonical_family: string
  variant_label: string
  names: Record<string, string>
  cuisines: string[]
  servings: number
  default_portion?: DishDefaultPortion | null
  editable_levers?: DishEditableLever[]
  components: DishFormulaComponent[]
  patches?: Record<string, DishPatch>
  provenance?: DishProvenance | null
  allergen_evidence?: AllergenEvidence | null
  variance_p25_p75?: DishVariance | null
  regional_variants?: RegionalVariantSummary[]
  micronutrient_coverage?: Record<string, number> | null
}

export type ParsedUnitKind = 'mass' | 'volume' | 'count' | 'size' | 'household'

export type ParsedQueryPosition = 'leading' | 'trailing' | 'inline'

export interface ParsedSearchQuery {
  raw_query: string
  food_query: string
  quantity: number
  unit: string
  unit_kind: ParsedUnitKind | (string & {})
  raw_quantity_text: string
  position: ParsedQueryPosition | (string & {})
  confidence: number
  parser: string
}

export interface ResolvedPortion {
  quantity: number
  unit: string
  matched_label: string
  grams: number | null
  scale_factor: number
  source: string
  kcal: number | null
  protein_g: number | null
  carbs_g: number | null
  fat_g: number | null
  mass_basis?: MassBasis | (string & {})
  warning?: string | null
}

export interface SearchHit {
  canonical_id: string
  entity_type: EntityType | (string & {})
  source_system: string
  country_code: string
  name: string
  brand_or_chain: string | null
  store_names: string | null
  nutrition_basis: NutritionBasis | (string & {})
  kcal: number | null
  protein_g: number | null
  carbs_g: number | null
  fat_g: number | null
  fiber_g: number | null
  sugar_g: number | null
  sat_fat_g: number | null
  sodium_mg: number | null
  nutriscore: NutriScore | (string & {}) | null
  nova_group: number | null
  ingredients_text: string | null
  truth_confidence: number
  source_url: string | null
  matched_via: string
  score: number
  trust_score: number
  quality_tier: string
  anomaly_flags: string[]
  serving_g: number | null
  package_g: number | null
  portions: PortionOption[]
  allergens?: string[]
  diet_tags?: string[]
  micronutrients?: Record<string, number> | null
  mass_basis?: MassBasis | (string & {})
  derivation?: Derivation | (string & {})
  review_state?: ReviewState | (string & {})
  formula_ref?: string | null
  license_attribution?: string[]
  allergen_evidence?: AllergenEvidence | null
  variance_p25_p75?: DishVariance | null
  regional_variants?: RegionalVariantSummary[]
  recipe_formula?: DishFormulaV1 | null
  micronutrient_coverage?: Record<string, number> | null
  resolved_portion?: ResolvedPortion | null
  permalink?: string | null
  evidence?: Record<string, unknown> | null
}

export interface QueryAnalysis {
  intent_probs: Record<string, number>
  top_intent: string
  cuisines: [string, number][]
  diets: [string, number][]
  kcal_100g_prior: number
  user_country?: string | null
  regional_query?: string | null
}

export interface SearchTimings {
  total_ms: number
  nn_ms: number
  tantivy_ms: number
  vector_ms: number
  rerank_ms: number
  cache_hit: boolean
}

export interface SearchOptions extends RequestOptions {
  limit?: number
  entity?: EntityType
  country?: string
  userCountry?: string
  cleanOnly?: boolean
  includeDuplicates?: boolean
  maxKcal?: number
  minProtein?: number
  minProteinG?: number
  maxCarbs?: number
  maxSugarG?: number
  excludeAllergens?: string | string[]
  allergenMode?: AllergenMode
  diet?: string
  rerank?: boolean
}

export interface SearchResponse {
  query: string
  parsed_query?: ParsedSearchQuery | null
  rerank_used: boolean
  analysis: QueryAnalysis
  timings: SearchTimings
  hits: SearchHit[]
  allergen_filter_semantics?: Record<string, unknown> | null
}

export interface GetFoodOptions extends RequestOptions {
  includeEvidence?: boolean
}

export interface BarcodeLookupOptions extends RequestOptions {
  includeEvidence?: boolean
}

export interface CheckWatchOptions extends RequestOptions {
  gtins?: string[]
  canonicalIds?: string[]
  excludeAllergens?: string[]
  licenseLane?: 'commercial_cleared' | 'all' | (string & {})
  sinceDate?: string
}

export interface SuggestItem {
  canonical_id: string
  name: string
  brand_or_chain: string | null
  entity_type: EntityType | (string & {})
  source_system: string
  country_code: string
  kcal: number | null
  nutrition_basis: NutritionBasis | (string & {})
  trust_score: number
  quality_tier: string
}

export interface SuggestOptions extends RequestOptions {
  userCountry?: string
  cc?: string
  limit?: number
}

export interface SuggestResponse {
  query: string
  parsed_query?: ParsedSearchQuery | null
  suggestions: SuggestItem[]
  latency_ms: number
}

export interface ParsedClause {
  quantity: number
  unit: string
  food_query: string
  ner_used: boolean
}

export interface MealAlternative {
  canonical_id: string
  name: string
  entity_type: string
  country_code: string
  brand_or_chain: string | null
  trust_score: number
  quality_tier: string
  matched_label: string
  grams: number | null
  kcal: number | null
  protein_g: number | null
  carbs_g: number | null
  fat_g: number | null
}

export interface MealSelectedItem {
  canonical_id: string
  name: string
  entity_type: string
  source_system: string
  country_code: string
  brand_or_chain: string | null
  store_names: string | null
  nutrition_basis: string
  base_kcal: number | null
  trust_score: number
  quality_tier: string
  resolved: ResolvedPortion
  portions: PortionOption[]
}

export interface MealItemResult {
  raw_clause: string
  parsed: ParsedClause
  selected: MealSelectedItem | null
  alternatives: MealAlternative[]
}

export interface MealTotals {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  grams: number
  unresolved_count?: number
  incomplete_nutrients?: string[]
  mass_basis?: MassBasis | (string & {})
}

export interface ParseMealOptions extends RequestOptions {
  userCountry?: string
}

export interface MealParseResponse {
  raw_text: string
  user_country: string
  detected_chain_context: string | null
  item_count: number
  avg_trust_score: number
  totals: MealTotals
  items: MealItemResult[]
  latency_ms: number
}

export interface BarcodeResponse {
  found: boolean
  food?: SearchHit
  barcode?: string | null
  active_recall_alert?: Record<string, unknown> | null
  evidence?: Record<string, unknown> | null
}

export interface ConvertPortionOptions extends RequestOptions {
  canonicalId?: string
  query?: string
  food?: string
  quantity?: number
  unit?: string
  userCountry?: string
}

export interface PortionConvertResponse {
  found: boolean
  food?: SearchHit
  converted?: ResolvedPortion
}

export interface CreateApiKeyOptions extends RequestOptions {
  label?: string
}

export interface ApiKeyCreatedResponse {
  api_key: string
  key_prefix: string
  label: string
  tier: string
  daily_limit: number
  rpm_limit: number
  created_at_utc: string
}

export interface ApiKeyStatusResponse {
  key_prefix: string
  label: string
  tier: string
  daily_limit: number
  daily_used: number
  daily_remaining: number
  resets_at_utc: string
  rpm_limit: number
}

export interface HealthStats {
  search_total: number
  suggest_total: number
  cache_hit_pct: number
  avg_search_ms: number
  meal_parse_total: number
  mcp_calls: number
  tap_events: number
}

export interface HealthResponse {
  status: string
  engine: string
  version: string
  lexical_docs: number
  semantic_vectors: number
  portions_catalog: number
  onnx_pool_replicas: number
  reranker_active: boolean
  ner_active: boolean
  load_sec: number
  uptime_sec: number
  stats: HealthStats
}

export interface RecipeIngredientInput {
  food_id?: string
  query?: string
  label?: string
  grams?: number
  quantity?: number
  unit?: string
  state?: IngredientState | (string & {})
  role?: IngredientRole | (string & {})
  prep_method?: string
  refuse_pct?: number
  food_group?: string
  retention_code?: string
  component?: string
}

export interface RecipeServingToppingInput {
  food_id?: string
  query?: string
  label?: string
  grams?: number
  quantity?: number
  unit?: string
}

export interface RecipeComponentInput {
  name: string
  label?: string
  method?: CookingMethod | (string & {})
  moisture_change_pct?: number
  fat_change_pct?: number
  oil_absorption_pct?: number
  cooked_total_g?: number
  ingredients: RecipeIngredientInput[]
}

export interface CalculateRecipeOptions extends RequestOptions {
  ingredients?: RecipeIngredientInput[]
  components?: RecipeComponentInput[]
  lines?: string[]
  servingToppings?: RecipeServingToppingInput[]
  cookingMethod?: CookingMethod | (string & {})
  servings?: number
  cookedTotalG?: number
  allowModeledYield?: boolean
  userCountry?: string
  formulaId?: string
  formulaVersion?: number
  derivation?: Derivation | (string & {})
  reviewState?: ReviewState | (string & {})
}

export interface RecipeBatchTotals {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fiber_g: number
  sugar_g: number
  sat_fat_g: number
  sodium_mg: number
  raw_total_g: number
  cooked_total_g: number | null
}

export interface RecipePerServing {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fiber_g: number
  sugar_g: number
  sat_fat_g: number
  sodium_mg: number
  serving_g: number | null
}

export interface RecipePer100g {
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fiber_g: number
  sugar_g: number
  sat_fat_g: number
  sodium_mg: number
}

export interface RecipeMicronutrientValue {
  value: number | null
  unit: string
  coverage_pct: number
  batch_value: number
  per_serving_value: number
}

export interface ResolvedRecipeIngredient {
  component: string
  canonical_id: string
  name: string
  label: string
  source_system: string
  raw_grams: number
  edible_grams: number
  cooked_grams: number | null
  grams: number
  state: IngredientState | (string & {})
  role: IngredientRole | (string & {})
  cooking_method: CookingMethod | (string & {})
  food_group: string
  moisture_change_pct: number
  fat_change_pct: number
  oil_absorbed_g: number
  kcal: number
  protein_g: number
  carbs_g: number
  fat_g: number
  kcal_share_pct: number
  allergens: string[]
  allergen_known: boolean
  license?: string | null
}

export interface CalculateRecipeResponse {
  batch_totals: RecipeBatchTotals
  per_serving: RecipePerServing
  per_100g: RecipePer100g | null
  servings: number
  mass_basis: MassBasis | (string & {})
  derivation: Derivation | (string & {})
  review_state: ReviewState | (string & {})
  formula_ref: string
  micronutrients: Record<string, RecipeMicronutrientValue>
  allergen_evidence: AllergenEvidence
  resolved_ingredients: ResolvedRecipeIngredient[]
  resolved_serving_toppings?: ResolvedRecipeIngredient[]
  unmatched: string[]
  assumptions: string[]
  warnings: string[]
  license_attribution: string[]
  engine_version: string
  latency_ms: number
}

export interface SuggestDishFixOptions extends RequestOptions {
  canonicalId: string
  mode: DishFixMode | (string & {})
  proposedVariantLabel?: string
  forkHash?: string
  proposedFormula?: Record<string, unknown>
  reasons?: string[]
  evidenceUrl?: string
  notes?: string
  turnstileToken?: string
}

export interface SuggestDishFixResponse {
  accepted: boolean
  submission_id: string
  mode: string
  queued_at_utc: string
}
