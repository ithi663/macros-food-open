"""Typed dataclasses matching the macros.food REST API schemas."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal, Mapping

EntityType = Literal["generic", "branded", "restaurant_item", "recipe"]
NutritionBasis = Literal["per_100g", "per_serving"]
NutriScore = Literal["a", "b", "c", "d", "e"]
MassBasis = Literal["measured", "source_reported", "modeled", "unknown"]
Derivation = Literal[
    "measured_lab",
    "survey_computed",
    "manufacturer_label",
    "ocr_label",
    "formula_computed",
    "web_scraped",
]
ReviewState = Literal["official", "reviewed", "consensus", "community_fork", "unreviewed"]
IngredientState = Literal["raw", "cooked", "liquid", "garnish"]
IngredientRole = Literal["consumed", "frying_medium", "cooking_liquid", "marinade"]
CookingMethod = Literal[
    "raw",
    "boiled",
    "steamed",
    "simmer_soup",
    "roasted",
    "grilled",
    "pan_fried",
    "deep_fried",
    "baked",
    "stir_fried",
]
PortionBasis = Literal["fixed_mass", "fixed_fraction"]
DishFixMode = Literal["fix_canonical", "new_variant"]
AllergenMode = Literal["strict", "contains_only"]


def _opt_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def _opt_int(value: Any) -> int | None:
    if value is None:
        return None
    return int(value)


def _opt_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _pair_list(raw: Any) -> list[tuple[str, float]]:
    if not isinstance(raw, list):
        return []
    out: list[tuple[str, float]] = []
    for item in raw:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            out.append((str(item[0]), float(item[1])))
    return out


def _str_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(x) for x in raw]


def _float_dict(raw: Any) -> dict[str, float]:
    if not isinstance(raw, Mapping):
        return {}
    out: dict[str, float] = {}
    for k, v in raw.items():
        if v is not None:
            out[str(k)] = float(v)
    return out


def _float_band(raw: Any) -> tuple[float, float] | None:
    if isinstance(raw, (list, tuple)) and len(raw) >= 2 and raw[0] is not None and raw[1] is not None:
        return (float(raw[0]), float(raw[1]))
    return None


class _DictMixin:
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)  # type: ignore[arg-type]


@dataclass(frozen=True, slots=True)
class AllergenEvidence(_DictMixin):
    contains: list[str] = field(default_factory=list)
    unknown_ingredients: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> AllergenEvidence:
        return cls(
            contains=_str_list(data.get("contains")),
            unknown_ingredients=_str_list(data.get("unknown_ingredients")),
        )


@dataclass(frozen=True, slots=True)
class DishVariance(_DictMixin):
    basis: str
    kcal: tuple[float, float] | None = None
    protein_g: tuple[float, float] | None = None
    carbs_g: tuple[float, float] | None = None
    fat_g: tuple[float, float] | None = None
    sample_count: int = 0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishVariance:
        return cls(
            basis=str(data.get("basis", "per_100g")),
            kcal=_float_band(data.get("kcal")),
            protein_g=_float_band(data.get("protein_g")),
            carbs_g=_float_band(data.get("carbs_g")),
            fat_g=_float_band(data.get("fat_g")),
            sample_count=int(data.get("sample_count", 0)),
        )


@dataclass(frozen=True, slots=True)
class RegionalVariantSummary(_DictMixin):
    canonical_id: str
    variant_label: str
    name: str
    kcal_100g: float | None = None
    protein_g_100g: float | None = None
    carbs_g_100g: float | None = None
    fat_g_100g: float | None = None
    evidence_unique_domains: int = 0
    mass_basis: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RegionalVariantSummary:
        return cls(
            canonical_id=str(data.get("canonical_id", "")),
            variant_label=str(data.get("variant_label", "")),
            name=str(data.get("name", "")),
            kcal_100g=_opt_float(data.get("kcal_100g")),
            protein_g_100g=_opt_float(data.get("protein_g_100g")),
            carbs_g_100g=_opt_float(data.get("carbs_g_100g")),
            fat_g_100g=_opt_float(data.get("fat_g_100g")),
            evidence_unique_domains=int(data.get("evidence_unique_domains", 0)),
            mass_basis=_opt_str(data.get("mass_basis")),
        )


@dataclass(frozen=True, slots=True)
class DishDefaultPortion(_DictMixin):
    label: str
    grams: float
    basis: str = "fixed_mass"

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishDefaultPortion:
        return cls(
            label=str(data.get("label", "")),
            grams=float(data.get("grams", 0.0)),
            basis=str(data.get("basis", "fixed_mass")),
        )


@dataclass(frozen=True, slots=True)
class DishFormulaIngredient(_DictMixin):
    food_id: str
    label: str
    grams: float
    state: str = "raw"
    role: str = "consumed"
    refuse_pct: float = 0.0
    food_group: str | None = None
    retention_code: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishFormulaIngredient:
        return cls(
            food_id=str(data.get("food_id", "")),
            label=str(data.get("label", "")),
            grams=float(data.get("grams", 0.0)),
            state=str(data.get("state", "raw")),
            role=str(data.get("role", "consumed")),
            refuse_pct=float(data.get("refuse_pct", 0.0)),
            food_group=_opt_str(data.get("food_group")),
            retention_code=_opt_str(data.get("retention_code")),
        )


@dataclass(frozen=True, slots=True)
class DishFormulaComponent(_DictMixin):
    name: str
    ingredients: list[DishFormulaIngredient] = field(default_factory=list)
    label: str | None = None
    method: str = "raw"
    moisture_change_pct: float | None = None
    fat_change_pct: float | None = None
    oil_absorption_pct: float | None = None
    cooked_total_g: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishFormulaComponent:
        raw_ings = data.get("ingredients")
        ings = (
            [DishFormulaIngredient.from_dict(i) for i in raw_ings if isinstance(i, Mapping)]
            if isinstance(raw_ings, list)
            else []
        )
        return cls(
            name=str(data.get("name", "")),
            label=_opt_str(data.get("label")),
            method=str(data.get("method", "raw")),
            moisture_change_pct=_opt_float(data.get("moisture_change_pct")),
            fat_change_pct=_opt_float(data.get("fat_change_pct")),
            oil_absorption_pct=_opt_float(data.get("oil_absorption_pct")),
            cooked_total_g=_opt_float(data.get("cooked_total_g")),
            ingredients=ings,
        )


@dataclass(frozen=True, slots=True)
class DishProvenance(_DictMixin):
    derivation: str
    review_state: str
    mass_basis: str | None = None
    evidence_unique_domains: int | None = None
    calibration_median_err_pct: float | None = None
    formula_ref: str | None = None
    source_yaml_path: str | None = None
    license_attribution: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishProvenance:
        return cls(
            derivation=str(data.get("derivation", "formula_computed")),
            review_state=str(data.get("review_state", "unreviewed")),
            mass_basis=_opt_str(data.get("mass_basis")),
            evidence_unique_domains=_opt_int(data.get("evidence_unique_domains")),
            calibration_median_err_pct=_opt_float(data.get("calibration_median_err_pct")),
            formula_ref=_opt_str(data.get("formula_ref")),
            source_yaml_path=_opt_str(data.get("source_yaml_path")),
            license_attribution=_str_list(data.get("license_attribution")),
        )


@dataclass(frozen=True, slots=True)
class DishFormulaV1(_DictMixin):
    schema_version: str
    id: str
    version: int
    canonical_family: str
    variant_label: str
    servings: float
    names: dict[str, str] = field(default_factory=dict)
    cuisines: list[str] = field(default_factory=list)
    default_portion: DishDefaultPortion | None = None
    editable_levers: list[dict[str, Any]] = field(default_factory=list)
    components: list[DishFormulaComponent] = field(default_factory=list)
    patches: dict[str, dict[str, Any]] = field(default_factory=dict)
    provenance: DishProvenance | None = None
    allergen_evidence: AllergenEvidence | None = None
    variance_p25_p75: DishVariance | None = None
    regional_variants: list[RegionalVariantSummary] = field(default_factory=list)
    micronutrient_coverage: dict[str, float] | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> DishFormulaV1:
        raw_names = data.get("names")
        names = (
            {str(k): str(v) for k, v in raw_names.items() if v is not None}
            if isinstance(raw_names, Mapping)
            else {}
        )
        raw_dp = data.get("default_portion")
        raw_levers = data.get("editable_levers")
        raw_comps = data.get("components")
        raw_patches = data.get("patches")
        raw_prov = data.get("provenance")
        raw_ae = data.get("allergen_evidence")
        raw_var = data.get("variance_p25_p75")
        raw_rv = data.get("regional_variants")
        raw_mc = data.get("micronutrient_coverage")
        return cls(
            schema_version=str(data.get("schema_version", "dish_formula.v1")),
            id=str(data.get("id", "")),
            version=int(data.get("version", 1)),
            canonical_family=str(data.get("canonical_family", "")),
            variant_label=str(data.get("variant_label", "")),
            servings=float(data.get("servings", 1.0)),
            names=names,
            cuisines=_str_list(data.get("cuisines")),
            default_portion=(
                DishDefaultPortion.from_dict(raw_dp) if isinstance(raw_dp, Mapping) else None
            ),
            editable_levers=(
                [dict(lv) for lv in raw_levers if isinstance(lv, Mapping)]
                if isinstance(raw_levers, list)
                else []
            ),
            components=(
                [DishFormulaComponent.from_dict(c) for c in raw_comps if isinstance(c, Mapping)]
                if isinstance(raw_comps, list)
                else []
            ),
            patches=(
                {str(k): dict(v) for k, v in raw_patches.items() if isinstance(v, Mapping)}
                if isinstance(raw_patches, Mapping)
                else {}
            ),
            provenance=(
                DishProvenance.from_dict(raw_prov) if isinstance(raw_prov, Mapping) else None
            ),
            allergen_evidence=(
                AllergenEvidence.from_dict(raw_ae) if isinstance(raw_ae, Mapping) else None
            ),
            variance_p25_p75=(
                DishVariance.from_dict(raw_var) if isinstance(raw_var, Mapping) else None
            ),
            regional_variants=(
                [RegionalVariantSummary.from_dict(r) for r in raw_rv if isinstance(r, Mapping)]
                if isinstance(raw_rv, list)
                else []
            ),
            micronutrient_coverage=_float_dict(raw_mc) if isinstance(raw_mc, Mapping) else None,
        )


@dataclass(frozen=True, slots=True)
class PortionOption(_DictMixin):
    label: str
    grams: float
    source: str
    unit_key: str
    is_default: bool

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PortionOption:
        return cls(
            label=str(data.get("label", "")),
            grams=float(data.get("grams", 0.0)),
            source=str(data.get("source", "")),
            unit_key=str(data.get("unit_key", "")),
            is_default=bool(data.get("is_default", False)),
        )


@dataclass(frozen=True, slots=True)
class ParsedSearchQuery(_DictMixin):
    raw_query: str
    food_query: str
    quantity: float
    unit: str
    unit_kind: str
    raw_quantity_text: str
    position: str
    confidence: float
    parser: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParsedSearchQuery:
        return cls(
            raw_query=str(data.get("raw_query", "")),
            food_query=str(data.get("food_query", "")),
            quantity=float(data.get("quantity", 1.0)),
            unit=str(data.get("unit", "serving")),
            unit_kind=str(data.get("unit_kind", "household")),
            raw_quantity_text=str(data.get("raw_quantity_text", "")),
            position=str(data.get("position", "leading")),
            confidence=float(data.get("confidence", 0.0)),
            parser=str(data.get("parser", "")),
        )


@dataclass(frozen=True, slots=True)
class ResolvedPortion(_DictMixin):
    quantity: float
    unit: str
    matched_label: str
    grams: float | None
    scale_factor: float
    source: str
    kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    mass_basis: str | None = None
    warning: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ResolvedPortion:
        return cls(
            quantity=float(data.get("quantity", 1.0)),
            unit=str(data.get("unit", "serving")),
            matched_label=str(data.get("matched_label", "")),
            grams=_opt_float(data.get("grams")),
            scale_factor=float(data.get("scale_factor", 1.0)),
            source=str(data.get("source", "")),
            kcal=_opt_float(data.get("kcal")),
            protein_g=_opt_float(data.get("protein_g")),
            carbs_g=_opt_float(data.get("carbs_g")),
            fat_g=_opt_float(data.get("fat_g")),
            mass_basis=_opt_str(data.get("mass_basis")),
            warning=_opt_str(data.get("warning")),
        )


@dataclass(frozen=True, slots=True)
class SearchHit(_DictMixin):
    canonical_id: str
    entity_type: str
    source_system: str
    country_code: str
    name: str
    nutrition_basis: str
    truth_confidence: float
    matched_via: str
    score: float
    trust_score: int
    quality_tier: str
    brand_or_chain: str | None = None
    store_names: str | None = None
    kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    fiber_g: float | None = None
    sugar_g: float | None = None
    sat_fat_g: float | None = None
    sodium_mg: float | None = None
    nutriscore: str | None = None
    nova_group: int | None = None
    ingredients_text: str | None = None
    source_url: str | None = None
    anomaly_flags: list[str] = field(default_factory=list)
    serving_g: float | None = None
    package_g: float | None = None
    portions: list[PortionOption] = field(default_factory=list)
    allergens: list[str] = field(default_factory=list)
    diet_tags: list[str] = field(default_factory=list)
    micronutrients: dict[str, float] | None = None
    mass_basis: str | None = None
    derivation: str | None = None
    review_state: str | None = None
    formula_ref: str | None = None
    license_attribution: list[str] = field(default_factory=list)
    allergen_evidence: AllergenEvidence | None = None
    variance_p25_p75: DishVariance | None = None
    regional_variants: list[RegionalVariantSummary] = field(default_factory=list)
    recipe_formula: DishFormulaV1 | None = None
    micronutrient_coverage: dict[str, float] | None = None
    resolved_portion: ResolvedPortion | None = None
    permalink: str | None = None
    evidence: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SearchHit:
        raw_flags = data.get("anomaly_flags")
        flags = [str(f) for f in raw_flags] if isinstance(raw_flags, list) else []
        raw_portions = data.get("portions")
        portions = (
            [PortionOption.from_dict(p) for p in raw_portions if isinstance(p, Mapping)]
            if isinstance(raw_portions, list)
            else []
        )
        raw_micros = data.get("micronutrients")
        raw_ae = data.get("allergen_evidence")
        raw_var = data.get("variance_p25_p75")
        raw_rv = data.get("regional_variants")
        raw_rf = data.get("recipe_formula")
        raw_mc = data.get("micronutrient_coverage")
        raw_rp = data.get("resolved_portion")
        return cls(
            canonical_id=str(data.get("canonical_id", "")),
            entity_type=str(data.get("entity_type", "")),
            source_system=str(data.get("source_system", "")),
            country_code=str(data.get("country_code", "")),
            name=str(data.get("name", "")),
            brand_or_chain=_opt_str(data.get("brand_or_chain")),
            store_names=_opt_str(data.get("store_names")),
            nutrition_basis=str(data.get("nutrition_basis", "per_100g")),
            kcal=_opt_float(data.get("kcal")),
            protein_g=_opt_float(data.get("protein_g")),
            carbs_g=_opt_float(data.get("carbs_g")),
            fat_g=_opt_float(data.get("fat_g")),
            fiber_g=_opt_float(data.get("fiber_g")),
            sugar_g=_opt_float(data.get("sugar_g")),
            sat_fat_g=_opt_float(data.get("sat_fat_g")),
            sodium_mg=_opt_float(data.get("sodium_mg")),
            nutriscore=_opt_str(data.get("nutriscore")),
            nova_group=_opt_int(data.get("nova_group")),
            ingredients_text=_opt_str(data.get("ingredients_text")),
            truth_confidence=float(data.get("truth_confidence", 0.0)),
            source_url=_opt_str(data.get("source_url")),
            matched_via=str(data.get("matched_via", "")),
            score=float(data.get("score", 0.0)),
            trust_score=int(data.get("trust_score", 0)),
            quality_tier=str(data.get("quality_tier", "")),
            anomaly_flags=flags,
            serving_g=_opt_float(data.get("serving_g")),
            package_g=_opt_float(data.get("package_g")),
            portions=portions,
            allergens=_str_list(data.get("allergens")),
            diet_tags=_str_list(data.get("diet_tags")),
            micronutrients=_float_dict(raw_micros) if isinstance(raw_micros, Mapping) else None,
            mass_basis=_opt_str(data.get("mass_basis")),
            derivation=_opt_str(data.get("derivation")),
            review_state=_opt_str(data.get("review_state")),
            formula_ref=_opt_str(data.get("formula_ref")),
            license_attribution=_str_list(data.get("license_attribution")),
            allergen_evidence=(
                AllergenEvidence.from_dict(raw_ae) if isinstance(raw_ae, Mapping) else None
            ),
            variance_p25_p75=(
                DishVariance.from_dict(raw_var) if isinstance(raw_var, Mapping) else None
            ),
            regional_variants=(
                [RegionalVariantSummary.from_dict(r) for r in raw_rv if isinstance(r, Mapping)]
                if isinstance(raw_rv, list)
                else []
            ),
            recipe_formula=(
                DishFormulaV1.from_dict(raw_rf) if isinstance(raw_rf, Mapping) else None
            ),
            micronutrient_coverage=_float_dict(raw_mc) if isinstance(raw_mc, Mapping) else None,
            resolved_portion=(
                ResolvedPortion.from_dict(raw_rp) if isinstance(raw_rp, Mapping) else None
            ),
            permalink=_opt_str(data.get("permalink")),
            evidence=dict(data["evidence"]) if isinstance(data.get("evidence"), Mapping) else None,
        )


@dataclass(frozen=True, slots=True)
class QueryAnalysis(_DictMixin):
    intent_probs: dict[str, float]
    top_intent: str
    cuisines: list[tuple[str, float]]
    diets: list[tuple[str, float]]
    kcal_100g_prior: float
    user_country: str | None = None
    regional_query: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> QueryAnalysis:
        raw_probs = data.get("intent_probs")
        probs = (
            {str(k): float(v) for k, v in raw_probs.items()}
            if isinstance(raw_probs, Mapping)
            else {}
        )
        return cls(
            intent_probs=probs,
            top_intent=str(data.get("top_intent", "")),
            cuisines=_pair_list(data.get("cuisines")),
            diets=_pair_list(data.get("diets")),
            kcal_100g_prior=float(data.get("kcal_100g_prior", 0.0)),
            user_country=_opt_str(data.get("user_country")),
            regional_query=_opt_str(data.get("regional_query")),
        )


@dataclass(frozen=True, slots=True)
class SearchTimings(_DictMixin):
    total_ms: float
    nn_ms: float
    tantivy_ms: float
    vector_ms: float
    rerank_ms: float
    cache_hit: bool

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SearchTimings:
        return cls(
            total_ms=float(data.get("total_ms", 0.0)),
            nn_ms=float(data.get("nn_ms", 0.0)),
            tantivy_ms=float(data.get("tantivy_ms", 0.0)),
            vector_ms=float(data.get("vector_ms", 0.0)),
            rerank_ms=float(data.get("rerank_ms", 0.0)),
            cache_hit=bool(data.get("cache_hit", False)),
        )


@dataclass(frozen=True, slots=True)
class SearchResponse(_DictMixin):
    query: str
    rerank_used: bool
    analysis: QueryAnalysis
    timings: SearchTimings
    hits: list[SearchHit]
    parsed_query: ParsedSearchQuery | None = None
    allergen_filter_semantics: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SearchResponse:
        raw_hits = data.get("hits")
        hits = (
            [SearchHit.from_dict(h) for h in raw_hits if isinstance(h, Mapping)]
            if isinstance(raw_hits, list)
            else []
        )
        raw_analysis = data.get("analysis")
        raw_timings = data.get("timings")
        raw_pq = data.get("parsed_query")
        raw_afs = data.get("allergen_filter_semantics")
        return cls(
            query=str(data.get("query", "")),
            parsed_query=(
                ParsedSearchQuery.from_dict(raw_pq) if isinstance(raw_pq, Mapping) else None
            ),
            rerank_used=bool(data.get("rerank_used", False)),
            analysis=QueryAnalysis.from_dict(
                raw_analysis if isinstance(raw_analysis, Mapping) else {}
            ),
            timings=SearchTimings.from_dict(
                raw_timings if isinstance(raw_timings, Mapping) else {}
            ),
            hits=hits,
            allergen_filter_semantics=dict(raw_afs) if isinstance(raw_afs, Mapping) else None,
        )


@dataclass(frozen=True, slots=True)
class SuggestItem(_DictMixin):
    canonical_id: str
    name: str
    entity_type: str
    source_system: str
    country_code: str
    nutrition_basis: str
    trust_score: int
    quality_tier: str
    brand_or_chain: str | None = None
    kcal: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SuggestItem:
        return cls(
            canonical_id=str(data.get("canonical_id", "")),
            name=str(data.get("name", "")),
            brand_or_chain=_opt_str(data.get("brand_or_chain")),
            entity_type=str(data.get("entity_type", "")),
            source_system=str(data.get("source_system", "")),
            country_code=str(data.get("country_code", "")),
            kcal=_opt_float(data.get("kcal")),
            nutrition_basis=str(data.get("nutrition_basis", "per_100g")),
            trust_score=int(data.get("trust_score", 0)),
            quality_tier=str(data.get("quality_tier", "")),
        )


@dataclass(frozen=True, slots=True)
class SuggestResponse(_DictMixin):
    query: str
    suggestions: list[SuggestItem]
    latency_ms: float
    parsed_query: ParsedSearchQuery | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SuggestResponse:
        raw_items = data.get("suggestions")
        suggestions = (
            [SuggestItem.from_dict(s) for s in raw_items if isinstance(s, Mapping)]
            if isinstance(raw_items, list)
            else []
        )
        raw_pq = data.get("parsed_query")
        return cls(
            query=str(data.get("query", "")),
            parsed_query=(
                ParsedSearchQuery.from_dict(raw_pq) if isinstance(raw_pq, Mapping) else None
            ),
            suggestions=suggestions,
            latency_ms=float(data.get("latency_ms", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class ParsedClause(_DictMixin):
    quantity: float
    unit: str
    food_query: str
    ner_used: bool

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ParsedClause:
        return cls(
            quantity=float(data.get("quantity", 1.0)),
            unit=str(data.get("unit", "serving")),
            food_query=str(data.get("food_query", "")),
            ner_used=bool(data.get("ner_used", False)),
        )


@dataclass(frozen=True, slots=True)
class MealAlternative(_DictMixin):
    canonical_id: str
    name: str
    entity_type: str
    country_code: str
    trust_score: int
    quality_tier: str
    matched_label: str
    brand_or_chain: str | None = None
    grams: float | None = None
    kcal: float | None = None
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MealAlternative:
        return cls(
            canonical_id=str(data.get("canonical_id", "")),
            name=str(data.get("name", "")),
            entity_type=str(data.get("entity_type", "")),
            country_code=str(data.get("country_code", "")),
            brand_or_chain=_opt_str(data.get("brand_or_chain")),
            trust_score=int(data.get("trust_score", 0)),
            quality_tier=str(data.get("quality_tier", "")),
            matched_label=str(data.get("matched_label", "")),
            grams=_opt_float(data.get("grams")),
            kcal=_opt_float(data.get("kcal")),
            protein_g=_opt_float(data.get("protein_g")),
            carbs_g=_opt_float(data.get("carbs_g")),
            fat_g=_opt_float(data.get("fat_g")),
        )


@dataclass(frozen=True, slots=True)
class MealSelectedItem(_DictMixin):
    canonical_id: str
    name: str
    entity_type: str
    source_system: str
    country_code: str
    nutrition_basis: str
    trust_score: int
    quality_tier: str
    resolved: ResolvedPortion
    brand_or_chain: str | None = None
    store_names: str | None = None
    base_kcal: float | None = None
    portions: list[PortionOption] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MealSelectedItem:
        raw_resolved = data.get("resolved")
        raw_portions = data.get("portions")
        portions = (
            [PortionOption.from_dict(p) for p in raw_portions if isinstance(p, Mapping)]
            if isinstance(raw_portions, list)
            else []
        )
        return cls(
            canonical_id=str(data.get("canonical_id", "")),
            name=str(data.get("name", "")),
            entity_type=str(data.get("entity_type", "")),
            source_system=str(data.get("source_system", "")),
            country_code=str(data.get("country_code", "")),
            brand_or_chain=_opt_str(data.get("brand_or_chain")),
            store_names=_opt_str(data.get("store_names")),
            nutrition_basis=str(data.get("nutrition_basis", "per_100g")),
            base_kcal=_opt_float(data.get("base_kcal")),
            trust_score=int(data.get("trust_score", 0)),
            quality_tier=str(data.get("quality_tier", "")),
            resolved=ResolvedPortion.from_dict(
                raw_resolved if isinstance(raw_resolved, Mapping) else {}
            ),
            portions=portions,
        )


@dataclass(frozen=True, slots=True)
class MealItemResult(_DictMixin):
    raw_clause: str
    parsed: ParsedClause
    selected: MealSelectedItem | None = None
    alternatives: list[MealAlternative] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MealItemResult:
        raw_parsed = data.get("parsed")
        raw_selected = data.get("selected")
        raw_alts = data.get("alternatives")
        alts = (
            [MealAlternative.from_dict(a) for a in raw_alts if isinstance(a, Mapping)]
            if isinstance(raw_alts, list)
            else []
        )
        return cls(
            raw_clause=str(data.get("raw_clause", "")),
            parsed=ParsedClause.from_dict(
                raw_parsed if isinstance(raw_parsed, Mapping) else {}
            ),
            selected=(
                MealSelectedItem.from_dict(raw_selected)
                if isinstance(raw_selected, Mapping)
                else None
            ),
            alternatives=alts,
        )


@dataclass(frozen=True, slots=True)
class MealTotals(_DictMixin):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    grams: float
    unresolved_count: int = 0
    incomplete_nutrients: list[str] = field(default_factory=list)
    mass_basis: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MealTotals:
        return cls(
            kcal=float(data.get("kcal", 0.0)),
            protein_g=float(data.get("protein_g", 0.0)),
            carbs_g=float(data.get("carbs_g", 0.0)),
            fat_g=float(data.get("fat_g", 0.0)),
            grams=float(data.get("grams", 0.0)),
            unresolved_count=int(data.get("unresolved_count", 0)),
            incomplete_nutrients=_str_list(data.get("incomplete_nutrients")),
            mass_basis=_opt_str(data.get("mass_basis")),
        )


@dataclass(frozen=True, slots=True)
class MealParseResponse(_DictMixin):
    raw_text: str
    user_country: str
    item_count: int
    avg_trust_score: float
    totals: MealTotals
    items: list[MealItemResult]
    latency_ms: float
    detected_chain_context: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MealParseResponse:
        raw_totals = data.get("totals")
        raw_items = data.get("items")
        items = (
            [MealItemResult.from_dict(i) for i in raw_items if isinstance(i, Mapping)]
            if isinstance(raw_items, list)
            else []
        )
        return cls(
            raw_text=str(data.get("raw_text", "")),
            user_country=str(data.get("user_country", "GLOBAL")),
            detected_chain_context=_opt_str(data.get("detected_chain_context")),
            item_count=int(data.get("item_count", len(items))),
            avg_trust_score=float(data.get("avg_trust_score", 0.0)),
            totals=MealTotals.from_dict(
                raw_totals if isinstance(raw_totals, Mapping) else {}
            ),
            items=items,
            latency_ms=float(data.get("latency_ms", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class BarcodeResponse(_DictMixin):
    found: bool
    food: SearchHit | None = None
    barcode: str | None = None
    active_recall_alert: dict[str, Any] | None = None
    evidence: dict[str, Any] | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> BarcodeResponse:
        raw_food = data.get("food")
        raw_alert = data.get("active_recall_alert")
        raw_ev = data.get("evidence")
        return cls(
            found=bool(data.get("found", False)),
            food=SearchHit.from_dict(raw_food) if isinstance(raw_food, Mapping) else None,
            barcode=_opt_str(data.get("barcode")),
            active_recall_alert=dict(raw_alert) if isinstance(raw_alert, Mapping) else None,
            evidence=dict(raw_ev) if isinstance(raw_ev, Mapping) else None,
        )


@dataclass(frozen=True, slots=True)
class PortionConvertResponse(_DictMixin):
    found: bool
    food: SearchHit | None = None
    converted: ResolvedPortion | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PortionConvertResponse:
        raw_food = data.get("food")
        raw_conv = data.get("converted")
        return cls(
            found=bool(data.get("found", False)),
            food=SearchHit.from_dict(raw_food) if isinstance(raw_food, Mapping) else None,
            converted=(
                ResolvedPortion.from_dict(raw_conv)
                if isinstance(raw_conv, Mapping)
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class ApiKeyCreated(_DictMixin):
    api_key: str
    key_prefix: str
    label: str
    tier: str
    daily_limit: int
    rpm_limit: int
    created_at_utc: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ApiKeyCreated:
        return cls(
            api_key=str(data.get("api_key", "")),
            key_prefix=str(data.get("key_prefix", "")),
            label=str(data.get("label", "")),
            tier=str(data.get("tier", "free")),
            daily_limit=int(data.get("daily_limit", 0)),
            rpm_limit=int(data.get("rpm_limit", 0)),
            created_at_utc=str(data.get("created_at_utc", "")),
        )


@dataclass(frozen=True, slots=True)
class ApiKeyStatus(_DictMixin):
    key_prefix: str
    label: str
    tier: str
    daily_limit: int
    daily_used: int
    daily_remaining: int
    resets_at_utc: str
    rpm_limit: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ApiKeyStatus:
        return cls(
            key_prefix=str(data.get("key_prefix", "")),
            label=str(data.get("label", "")),
            tier=str(data.get("tier", "free")),
            daily_limit=int(data.get("daily_limit", 0)),
            daily_used=int(data.get("daily_used", 0)),
            daily_remaining=int(data.get("daily_remaining", 0)),
            resets_at_utc=str(data.get("resets_at_utc", "")),
            rpm_limit=int(data.get("rpm_limit", 0)),
        )


@dataclass(frozen=True, slots=True)
class HealthStats(_DictMixin):
    search_total: int
    suggest_total: int
    cache_hit_pct: float
    avg_search_ms: float
    meal_parse_total: int
    mcp_calls: int
    tap_events: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> HealthStats:
        return cls(
            search_total=int(data.get("search_total", 0)),
            suggest_total=int(data.get("suggest_total", 0)),
            cache_hit_pct=float(data.get("cache_hit_pct", 0.0)),
            avg_search_ms=float(data.get("avg_search_ms", 0.0)),
            meal_parse_total=int(data.get("meal_parse_total", 0)),
            mcp_calls=int(data.get("mcp_calls", 0)),
            tap_events=int(data.get("tap_events", 0)),
        )


@dataclass(frozen=True, slots=True)
class HealthResponse(_DictMixin):
    status: str
    engine: str
    version: str
    lexical_docs: int
    semantic_vectors: int
    portions_catalog: int
    onnx_pool_replicas: int
    reranker_active: bool
    ner_active: bool
    load_sec: float
    uptime_sec: int
    stats: HealthStats

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> HealthResponse:
        raw_stats = data.get("stats")
        return cls(
            status=str(data.get("status", "")),
            engine=str(data.get("engine", "")),
            version=str(data.get("version", "")),
            lexical_docs=int(data.get("lexical_docs", 0)),
            semantic_vectors=int(data.get("semantic_vectors", 0)),
            portions_catalog=int(data.get("portions_catalog", 0)),
            onnx_pool_replicas=int(data.get("onnx_pool_replicas", 0)),
            reranker_active=bool(data.get("reranker_active", False)),
            ner_active=bool(data.get("ner_active", False)),
            load_sec=float(data.get("load_sec", 0.0)),
            uptime_sec=int(data.get("uptime_sec", 0)),
            stats=HealthStats.from_dict(
                raw_stats if isinstance(raw_stats, Mapping) else {}
            ),
        )


@dataclass(frozen=True, slots=True)
class RateLimitInfo(_DictMixin):
    """Rate-limit metadata parsed from HTTP response headers."""

    limit: int | None = None
    remaining: int | None = None
    daily_limit: int | None = None
    daily_remaining: int | None = None
    daily_reset: str | None = None


@dataclass(frozen=True, slots=True)
class RecipeIngredientInput(_DictMixin):
    food_id: str | None = None
    query: str | None = None
    label: str | None = None
    grams: float | None = None
    quantity: float | None = None
    unit: str | None = None
    state: IngredientState | str | None = None
    role: IngredientRole | str | None = None
    prep_method: str | None = None
    refuse_pct: float | None = None
    food_group: str | None = None
    retention_code: str | None = None
    component: str | None = None

    def to_payload(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass(frozen=True, slots=True)
class RecipeServingToppingInput(_DictMixin):
    food_id: str | None = None
    query: str | None = None
    label: str | None = None
    grams: float | None = None
    quantity: float | None = None
    unit: str | None = None

    def to_payload(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass(frozen=True, slots=True)
class RecipeComponentInput(_DictMixin):
    name: str
    ingredients: list[RecipeIngredientInput | Mapping[str, Any]] = field(default_factory=list)
    label: str | None = None
    method: CookingMethod | str | None = None
    moisture_change_pct: float | None = None
    fat_change_pct: float | None = None
    oil_absorption_pct: float | None = None
    cooked_total_g: float | None = None

    def to_payload(self) -> dict[str, Any]:
        out: dict[str, Any] = {"name": self.name}
        if self.label is not None:
            out["label"] = self.label
        if self.method is not None:
            out["method"] = self.method
        if self.moisture_change_pct is not None:
            out["moisture_change_pct"] = self.moisture_change_pct
        if self.fat_change_pct is not None:
            out["fat_change_pct"] = self.fat_change_pct
        if self.oil_absorption_pct is not None:
            out["oil_absorption_pct"] = self.oil_absorption_pct
        if self.cooked_total_g is not None:
            out["cooked_total_g"] = self.cooked_total_g
        out["ingredients"] = [
            i.to_payload() if isinstance(i, RecipeIngredientInput) else dict(i)
            for i in self.ingredients
        ]
        return out


@dataclass(frozen=True, slots=True)
class RecipeBatchTotals(_DictMixin):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sugar_g: float
    sat_fat_g: float
    sodium_mg: float
    raw_total_g: float
    cooked_total_g: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RecipeBatchTotals:
        return cls(
            kcal=float(data.get("kcal", 0.0)),
            protein_g=float(data.get("protein_g", 0.0)),
            carbs_g=float(data.get("carbs_g", 0.0)),
            fat_g=float(data.get("fat_g", 0.0)),
            fiber_g=float(data.get("fiber_g", 0.0)),
            sugar_g=float(data.get("sugar_g", 0.0)),
            sat_fat_g=float(data.get("sat_fat_g", 0.0)),
            sodium_mg=float(data.get("sodium_mg", 0.0)),
            raw_total_g=float(data.get("raw_total_g", 0.0)),
            cooked_total_g=_opt_float(data.get("cooked_total_g")),
        )


@dataclass(frozen=True, slots=True)
class RecipePerServing(_DictMixin):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sugar_g: float
    sat_fat_g: float
    sodium_mg: float
    serving_g: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RecipePerServing:
        return cls(
            kcal=float(data.get("kcal", 0.0)),
            protein_g=float(data.get("protein_g", 0.0)),
            carbs_g=float(data.get("carbs_g", 0.0)),
            fat_g=float(data.get("fat_g", 0.0)),
            fiber_g=float(data.get("fiber_g", 0.0)),
            sugar_g=float(data.get("sugar_g", 0.0)),
            sat_fat_g=float(data.get("sat_fat_g", 0.0)),
            sodium_mg=float(data.get("sodium_mg", 0.0)),
            serving_g=_opt_float(data.get("serving_g")),
        )


@dataclass(frozen=True, slots=True)
class RecipePer100g(_DictMixin):
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    sugar_g: float
    sat_fat_g: float
    sodium_mg: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RecipePer100g:
        return cls(
            kcal=float(data.get("kcal", 0.0)),
            protein_g=float(data.get("protein_g", 0.0)),
            carbs_g=float(data.get("carbs_g", 0.0)),
            fat_g=float(data.get("fat_g", 0.0)),
            fiber_g=float(data.get("fiber_g", 0.0)),
            sugar_g=float(data.get("sugar_g", 0.0)),
            sat_fat_g=float(data.get("sat_fat_g", 0.0)),
            sodium_mg=float(data.get("sodium_mg", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class RecipeMicronutrientValue(_DictMixin):
    value: float | None
    unit: str
    coverage_pct: float
    batch_value: float
    per_serving_value: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RecipeMicronutrientValue:
        return cls(
            value=_opt_float(data.get("value")),
            unit=str(data.get("unit", "")),
            coverage_pct=float(data.get("coverage_pct", 0.0)),
            batch_value=float(data.get("batch_value", 0.0)),
            per_serving_value=float(data.get("per_serving_value", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class ResolvedRecipeIngredient(_DictMixin):
    component: str
    canonical_id: str
    name: str
    label: str
    source_system: str
    raw_grams: float
    edible_grams: float
    cooked_grams: float | None
    grams: float
    state: str
    role: str
    cooking_method: str
    food_group: str
    moisture_change_pct: float
    fat_change_pct: float
    oil_absorbed_g: float
    kcal: float
    protein_g: float
    carbs_g: float
    fat_g: float
    kcal_share_pct: float
    allergens: list[str] = field(default_factory=list)
    allergen_known: bool = False
    license: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ResolvedRecipeIngredient:
        return cls(
            component=str(data.get("component", "main")),
            canonical_id=str(data.get("canonical_id", "")),
            name=str(data.get("name", "")),
            label=str(data.get("label", "")),
            source_system=str(data.get("source_system", "")),
            raw_grams=float(data.get("raw_grams", 0.0)),
            edible_grams=float(data.get("edible_grams", 0.0)),
            cooked_grams=_opt_float(data.get("cooked_grams")),
            grams=float(data.get("grams", 0.0)),
            state=str(data.get("state", "raw")),
            role=str(data.get("role", "consumed")),
            cooking_method=str(data.get("cooking_method", "raw")),
            food_group=str(data.get("food_group", "other")),
            moisture_change_pct=float(data.get("moisture_change_pct", 0.0)),
            fat_change_pct=float(data.get("fat_change_pct", 0.0)),
            oil_absorbed_g=float(data.get("oil_absorbed_g", 0.0)),
            kcal=float(data.get("kcal", 0.0)),
            protein_g=float(data.get("protein_g", 0.0)),
            carbs_g=float(data.get("carbs_g", 0.0)),
            fat_g=float(data.get("fat_g", 0.0)),
            kcal_share_pct=float(data.get("kcal_share_pct", 0.0)),
            allergens=_str_list(data.get("allergens")),
            allergen_known=bool(data.get("allergen_known", False)),
            license=_opt_str(data.get("license")),
        )


@dataclass(frozen=True, slots=True)
class CalculateRecipeResponse(_DictMixin):
    batch_totals: RecipeBatchTotals
    per_serving: RecipePerServing
    per_100g: RecipePer100g | None
    servings: float
    mass_basis: str
    derivation: str
    review_state: str
    formula_ref: str
    micronutrients: dict[str, RecipeMicronutrientValue] = field(default_factory=dict)
    allergen_evidence: AllergenEvidence = field(default_factory=AllergenEvidence)
    resolved_ingredients: list[ResolvedRecipeIngredient] = field(default_factory=list)
    resolved_serving_toppings: list[ResolvedRecipeIngredient] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    license_attribution: list[str] = field(default_factory=list)
    engine_version: str = "recipe_calc.v1"
    latency_ms: float = 0.0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CalculateRecipeResponse:
        raw_bt = data.get("batch_totals")
        raw_ps = data.get("per_serving")
        raw_p100 = data.get("per_100g")
        raw_micros = data.get("micronutrients")
        micros = (
            {
                str(k): RecipeMicronutrientValue.from_dict(v)
                for k, v in raw_micros.items()
                if isinstance(v, Mapping)
            }
            if isinstance(raw_micros, Mapping)
            else {}
        )
        raw_ae = data.get("allergen_evidence")
        raw_res = data.get("resolved_ingredients")
        raw_top = data.get("resolved_serving_toppings")
        return cls(
            batch_totals=RecipeBatchTotals.from_dict(
                raw_bt if isinstance(raw_bt, Mapping) else {}
            ),
            per_serving=RecipePerServing.from_dict(
                raw_ps if isinstance(raw_ps, Mapping) else {}
            ),
            per_100g=(
                RecipePer100g.from_dict(raw_p100) if isinstance(raw_p100, Mapping) else None
            ),
            servings=float(data.get("servings", 1.0)),
            mass_basis=str(data.get("mass_basis", "unknown")),
            derivation=str(data.get("derivation", "formula_computed")),
            review_state=str(data.get("review_state", "unreviewed")),
            formula_ref=str(data.get("formula_ref", "")),
            micronutrients=micros,
            allergen_evidence=(
                AllergenEvidence.from_dict(raw_ae)
                if isinstance(raw_ae, Mapping)
                else AllergenEvidence()
            ),
            resolved_ingredients=(
                [ResolvedRecipeIngredient.from_dict(i) for i in raw_res if isinstance(i, Mapping)]
                if isinstance(raw_res, list)
                else []
            ),
            resolved_serving_toppings=(
                [ResolvedRecipeIngredient.from_dict(i) for i in raw_top if isinstance(i, Mapping)]
                if isinstance(raw_top, list)
                else []
            ),
            unmatched=_str_list(data.get("unmatched")),
            assumptions=_str_list(data.get("assumptions")),
            warnings=_str_list(data.get("warnings")),
            license_attribution=_str_list(data.get("license_attribution")),
            engine_version=str(data.get("engine_version", "recipe_calc.v1")),
            latency_ms=float(data.get("latency_ms", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class SuggestDishFixResponse(_DictMixin):
    accepted: bool
    submission_id: str
    mode: str
    queued_at_utc: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> SuggestDishFixResponse:
        return cls(
            accepted=bool(data.get("accepted", False)),
            submission_id=str(data.get("submission_id", "")),
            mode=str(data.get("mode", "")),
            queued_at_utc=str(data.get("queued_at_utc", "")),
        )
