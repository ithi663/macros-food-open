import {
  AuthenticationError,
  BadRequestError,
  MacrosFoodError,
  NotFoundError,
  RateLimitError,
} from './errors.js'
import type {
  ApiKeyCreatedResponse,
  ApiKeyStatusResponse,
  BarcodeLookupOptions,
  BarcodeResponse,
  CalculateRecipeOptions,
  CalculateRecipeResponse,
  CheckWatchOptions,
  ConvertPortionOptions,
  CreateApiKeyOptions,
  FetchLike,
  GetFoodOptions,
  HealthResponse,
  MacrosFoodClientOptions,
  MealParseResponse,
  ParseMealOptions,
  PortionConvertResponse,
  RateLimitInfo,
  RequestOptions,
  SearchHit,
  SearchOptions,
  SearchResponse,
  SuggestDishFixOptions,
  SuggestDishFixResponse,
  SuggestOptions,
  SuggestResponse,
} from './types.js'

export const SDK_VERSION = '0.2.0'
export const DEFAULT_BASE_URL = 'https://api.macros.food'
const DEFAULT_TIMEOUT_MS = 15_000

function parseOptionalInt(value: string | undefined): number | undefined {
  if (!value) return undefined
  const parsed = Number.parseInt(value.trim(), 10)
  return Number.isFinite(parsed) ? parsed : undefined
}

function parseOptionalFloat(value: string | undefined): number | undefined {
  if (!value) return undefined
  const parsed = Number.parseFloat(value.trim())
  return Number.isFinite(parsed) ? parsed : undefined
}

function headersToRecord(headers: Headers): Record<string, string> {
  const out: Record<string, string> = {}
  headers.forEach((value, key) => {
    out[key.toLowerCase()] = value
  })
  return out
}

function extractRateLimit(headers: Record<string, string>): RateLimitInfo | null {
  const info: RateLimitInfo = {
    limit: parseOptionalInt(headers['x-ratelimit-limit']),
    remaining: parseOptionalInt(headers['x-ratelimit-remaining']),
    dailyLimit: parseOptionalInt(headers['x-ratelimit-daily-limit']),
    dailyRemaining: parseOptionalInt(headers['x-ratelimit-daily-remaining']),
    dailyReset: headers['x-ratelimit-daily-reset'],
  }
  if (
    info.limit === undefined &&
    info.remaining === undefined &&
    info.dailyLimit === undefined &&
    info.dailyRemaining === undefined &&
    info.dailyReset === undefined
  ) {
    return null
  }
  return info
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export class MacrosFoodClient {
  readonly baseUrl: string
  readonly apiKey: string | undefined
  readonly timeoutMs: number
  private readonly fetchFn: FetchLike
  private readonly defaultHeaders: Record<string, string>
  private _lastRateLimit: RateLimitInfo | null = null

  constructor(options: MacrosFoodClientOptions = {}) {
    const rawBase = (options.baseUrl ?? DEFAULT_BASE_URL).trim().replace(/\/+$/, '')
    if (!rawBase) {
      throw new Error('baseUrl must not be empty')
    }
    const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS
    if (timeoutMs <= 0 || !Number.isFinite(timeoutMs)) {
      throw new Error('timeoutMs must be a positive finite number')
    }
    const resolvedFetch: FetchLike | undefined =
      options.fetch ??
      (typeof globalThis.fetch === 'function'
        ? (input, init) => globalThis.fetch(input, init)
        : undefined)
    if (!resolvedFetch) {
      throw new Error(
        'No fetch implementation found. Use Node 18+ or pass a custom fetch function.',
      )
    }

    this.baseUrl = rawBase
    this.apiKey = options.apiKey?.trim() || undefined
    this.timeoutMs = timeoutMs
    this.fetchFn = resolvedFetch
    this.defaultHeaders = { ...(options.headers ?? {}) }
  }

  /** Rate-limit metadata parsed from the most recent HTTP response headers. */
  get lastRateLimit(): RateLimitInfo | null {
    return this._lastRateLimit
  }

  private async decodeBody(response: Response): Promise<unknown> {
    const text = await response.text()
    if (!text) return null
    try {
      return JSON.parse(text) as unknown
    } catch {
      return text
    }
  }

  private throwForStatus(
    status: number,
    body: unknown,
    headers: Record<string, string>,
    statusText: string,
  ): never {
    let message = statusText ? `HTTP ${status}: ${statusText}` : `HTTP ${status}`
    let errorCode: string | undefined

    if (isRecord(body)) {
      const rawError = body.error ?? body.message
      if (typeof rawError === 'string' && rawError.trim()) {
        message = rawError.trim()
        if (!message.includes(' ') && /^[\x20-\x7E]+$/.test(message)) {
          errorCode = message
        }
      }
      if (typeof body.code === 'string' && body.code.trim()) {
        errorCode = body.code.trim()
      }
    } else if (typeof body === 'string' && body.trim()) {
      message = body.trim()
    }

    if (status === 429) {
      const retryAfter = parseOptionalFloat(headers['retry-after'])
      const limitRpm =
        isRecord(body) && typeof body.limit_rpm === 'number'
          ? body.limit_rpm
          : parseOptionalInt(headers['x-ratelimit-limit'])
      const dailyLimit =
        isRecord(body) && typeof body.daily_limit === 'number'
          ? body.daily_limit
          : parseOptionalInt(headers['x-ratelimit-daily-limit'])
      const resetsAtUtc =
        isRecord(body) && typeof body.resets_at_utc === 'string'
          ? body.resets_at_utc
          : headers['x-ratelimit-daily-reset']

      throw new RateLimitError(message, {
        statusCode: status,
        errorCode,
        retryAfter,
        limitRpm,
        dailyLimit,
        resetsAtUtc,
        body,
        headers,
      })
    }
    if (status === 404) {
      throw new NotFoundError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 401 || status === 403) {
      throw new AuthenticationError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 400 || status === 422) {
      throw new BadRequestError(message, { statusCode: status, errorCode, body, headers })
    }
    throw new MacrosFoodError(message, { statusCode: status, errorCode, body, headers })
  }

  private async requestJson<T>(
    method: 'GET' | 'POST',
    path: string,
    opts: {
      params?: Record<string, string | number | boolean | undefined>
      body?: Record<string, unknown>
      apiKeyOverride?: string
      allow404Body?: boolean
      requestOptions?: RequestOptions
    } = {},
  ): Promise<{ status: number; data: T }> {
    let url = `${this.baseUrl}${path}`
    if (opts.params) {
      const search = new URLSearchParams()
      for (const [key, value] of Object.entries(opts.params)) {
        if (value === undefined) continue
        search.set(key, typeof value === 'boolean' ? (value ? 'true' : 'false') : String(value))
      }
      const qs = search.toString()
      if (qs) url = `${url}?${qs}`
    }

    const headers: Record<string, string> = {
      Accept: 'application/json',
      ...this.defaultHeaders,
    }
    const effectiveKey = opts.apiKeyOverride !== undefined ? opts.apiKeyOverride : this.apiKey
    if (effectiveKey) {
      headers['X-API-Key'] = effectiveKey
    }

    let serializedBody: string | undefined
    if (opts.body !== undefined) {
      headers['Content-Type'] = 'application/json'
      serializedBody = JSON.stringify(opts.body)
    }

    const effectiveTimeoutMs = opts.requestOptions?.timeoutMs ?? this.timeoutMs
    const controller = new AbortController()
    const externalSignal = opts.requestOptions?.signal
    const onExternalAbort = () => controller.abort(externalSignal?.reason)
    if (externalSignal) {
      if (externalSignal.aborted) {
        controller.abort(externalSignal.reason)
      } else {
        externalSignal.addEventListener('abort', onExternalAbort, { once: true })
      }
    }

    let timedOut = false
    const timer = setTimeout(() => {
      timedOut = true
      controller.abort()
    }, effectiveTimeoutMs)

    let response: Response
    try {
      response = await this.fetchFn(url, {
        method,
        headers,
        body: serializedBody,
        signal: controller.signal,
      })
    } catch (err) {
      if (timedOut) {
        throw new MacrosFoodError(
          `Request to ${url} timed out after ${effectiveTimeoutMs}ms`,
          { cause: err },
        )
      }
      throw new MacrosFoodError(
        `Network error contacting ${url}: ${err instanceof Error ? err.message : String(err)}`,
        { cause: err },
      )
    } finally {
      clearTimeout(timer)
      if (externalSignal) {
        externalSignal.removeEventListener('abort', onExternalAbort)
      }
    }

    const respHeaders = headersToRecord(response.headers)
    this._lastRateLimit = extractRateLimit(respHeaders)
    const payload = await this.decodeBody(response)

    if (!response.ok) {
      if (opts.allow404Body && response.status === 404 && isRecord(payload)) {
        return { status: 404, data: payload as T }
      }
      this.throwForStatus(response.status, payload, respHeaders, response.statusText)
    }

    return { status: response.status, data: payload as T }
  }

  /** Hybrid lexical + semantic + cross-encoder search (`GET /v1/search`). */
  async search(query: string, options: SearchOptions = {}): Promise<SearchResponse> {
    const excludeAllergens = Array.isArray(options.excludeAllergens)
      ? options.excludeAllergens.map((x) => x.trim()).filter(Boolean).join(',')
      : options.excludeAllergens
    const { data } = await this.requestJson<SearchResponse>('GET', '/v1/search', {
      params: {
        q: query,
        limit: options.limit,
        entity: options.entity,
        country: options.country,
        user_country: options.userCountry,
        clean_only: options.cleanOnly,
        include_duplicates: options.includeDuplicates,
        max_kcal: options.maxKcal,
        min_protein: options.minProtein,
        min_protein_g: options.minProteinG,
        max_carbs: options.maxCarbs,
        max_sugar_g: options.maxSugarG,
        exclude_allergens: excludeAllergens,
        allergen_mode: options.allergenMode,
        diet: options.diet,
        rerank: options.rerank,
      },
      requestOptions: options,
    })
    return data
  }

  /** Fast prefix & popularity-ranked autocomplete (`GET /v1/suggest`). */
  async suggest(query: string, options: SuggestOptions = {}): Promise<SuggestResponse> {
    const countryBias = options.cc ?? options.userCountry
    const { data } = await this.requestJson<SuggestResponse>('GET', '/v1/suggest', {
      params: {
        q: query,
        cc: countryBias,
        limit: options.limit,
      },
      requestOptions: options,
    })
    return data
  }

  /** Exact food lookup by canonical ID (`GET /v1/food/{canonical_id}`). */
  async getFood(canonicalId: string, options: GetFoodOptions = {}): Promise<SearchHit> {
    const cid = canonicalId.trim()
    if (!cid) {
      throw new Error('canonicalId must not be empty')
    }
    const { data } = await this.requestJson<SearchHit>(
      'GET',
      `/v1/food/${encodeURIComponent(cid)}`,
      {
        params: options.includeEvidence ? { include: 'evidence' } : undefined,
        requestOptions: options,
      },
    )
    return data
  }

  /** Fetch full regulatory, allergen, bioactive, footprint & recall evidence (`GET /v1/food/{canonical_id}/evidence`). */
  async getFoodEvidence(
    canonicalId: string,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    const cid = canonicalId.trim()
    if (!cid) {
      throw new Error('canonicalId must not be empty')
    }
    const { data } = await this.requestJson<Record<string, unknown>>(
      'GET',
      `/v1/food/${encodeURIComponent(cid)}/evidence`,
      { requestOptions: options },
    )
    return data
  }

  /** Look up a canonical additive, allergen, or bioactive concept (`GET /v1/concepts/{slug_or_id}`). */
  async getConcept(
    slugOrId: string,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    const key = slugOrId.trim()
    if (!key) {
      throw new Error('slugOrId must not be empty')
    }
    const { data } = await this.requestJson<Record<string, unknown>>(
      'GET',
      `/v1/concepts/${encodeURIComponent(key)}`,
      { requestOptions: options },
    )
    return data
  }

  /** Check GTINs and/or canonical IDs against live government recalls & allergen changes (`POST /v1/watch/check`). */
  async checkWatch(options: CheckWatchOptions): Promise<Record<string, unknown>> {
    const hasGtins = Array.isArray(options.gtins) && options.gtins.length > 0
    const hasCids = Array.isArray(options.canonicalIds) && options.canonicalIds.length > 0
    if (!hasGtins && !hasCids) {
      throw new Error('Provide at least one of gtins or canonicalIds')
    }
    const body: Record<string, unknown> = {}
    if (options.gtins !== undefined) body.gtins = options.gtins
    if (options.canonicalIds !== undefined) body.canonical_ids = options.canonicalIds
    if (options.excludeAllergens !== undefined) body.exclude_allergens = options.excludeAllergens
    if (options.licenseLane !== undefined) body.license_lane = options.licenseLane
    if (options.sinceDate !== undefined) body.since_date = options.sinceDate
    const { data } = await this.requestJson<Record<string, unknown>>('POST', '/v1/watch/check', {
      body,
      requestOptions: options,
    })
    return data
  }

  /** Fetch live regulatory ban-horizon summary (`GET /v1/evidence/ban-horizon`). */
  async getBanHorizon(options: RequestOptions = {}): Promise<Record<string, unknown>> {
    const { data } = await this.requestJson<Record<string, unknown>>(
      'GET',
      '/v1/evidence/ban-horizon',
      { requestOptions: options },
    )
    return data
  }

  /**
   * Exact EAN-8 / UPC-A / EAN-13 / GTIN-14 lookup (`GET /v1/barcode/{ean}`).
   * Automatically includes `active_recall_alert` when matched against live government recalls.
   * Returns `{ found: false, barcode }` when the server responds with HTTP 404 and `found: false`.
   */
  async lookupBarcode(
    barcode: string,
    options: BarcodeLookupOptions = {},
  ): Promise<BarcodeResponse> {
    const code = barcode.trim()
    if (!code) {
      throw new Error('barcode must not be empty')
    }
    const { status, data } = await this.requestJson<BarcodeResponse>(
      'GET',
      `/v1/barcode/${encodeURIComponent(code)}`,
      {
        params: options.includeEvidence ? { include: 'evidence' } : undefined,
        allow404Body: true,
        requestOptions: options,
      },
    )
    if (status === 404 && (!isRecord(data) || data.found !== false)) {
      throw new NotFoundError(`Barcode ${code} not found`, { statusCode: 404, body: data })
    }
    return data
  }

  /** Decompose a multi-item natural-language meal (`POST /v1/parse-meal`). */
  async parseMeal(text: string, options: ParseMealOptions = {}): Promise<MealParseResponse> {
    const body: Record<string, unknown> = { text }
    if (options.userCountry !== undefined) {
      body.user_country = options.userCountry
    }
    const { data } = await this.requestJson<MealParseResponse>('POST', '/v1/parse-meal', {
      body,
      requestOptions: options,
    })
    return data
  }

  /** Convert household, mass, or volume units into grams & scaled macros (`POST /v1/portions/convert`). */
  async convertPortion(options: ConvertPortionOptions): Promise<PortionConvertResponse> {
    const effectiveQuery = options.query ?? options.food
    if (!options.canonicalId?.trim() && !effectiveQuery?.trim()) {
      throw new Error('Provide either canonicalId or query')
    }
    const body: Record<string, unknown> = {
      quantity: options.quantity ?? 1.0,
      unit: options.unit ?? 'serving',
    }
    if (options.canonicalId !== undefined) body.canonical_id = options.canonicalId
    if (effectiveQuery !== undefined) body.query = effectiveQuery
    if (options.userCountry !== undefined) body.user_country = options.userCountry

    const { data } = await this.requestJson<PortionConvertResponse>(
      'POST',
      '/v1/portions/convert',
      { body, requestOptions: options },
    )
    return data
  }

  /** Compute deterministic cooked dish nutrition via `POST /v1/recipes/calculate`. */
  async calculateRecipe(options: CalculateRecipeOptions): Promise<CalculateRecipeResponse> {
    const hasIngredients = Array.isArray(options.ingredients) && options.ingredients.length > 0
    const hasComponents = Array.isArray(options.components) && options.components.length > 0
    const hasLines = Array.isArray(options.lines) && options.lines.length > 0
    if (!hasIngredients && !hasComponents && !hasLines) {
      throw new Error('Provide at least one of ingredients, components, or lines')
    }
    if (options.servings !== undefined && options.servings <= 0) {
      throw new Error('servings must be positive')
    }
    if (options.cookedTotalG !== undefined && options.cookedTotalG <= 0) {
      throw new Error('cookedTotalG must be positive')
    }

    const body: Record<string, unknown> = {}
    if (options.ingredients !== undefined) body.ingredients = options.ingredients
    if (options.components !== undefined) body.components = options.components
    if (options.lines !== undefined) body.lines = options.lines
    if (options.servingToppings !== undefined) body.serving_toppings = options.servingToppings
    if (options.cookingMethod !== undefined) body.cooking_method = options.cookingMethod
    if (options.servings !== undefined) body.servings = options.servings
    if (options.cookedTotalG !== undefined) body.cooked_total_g = options.cookedTotalG
    if (options.allowModeledYield !== undefined) body.allow_modeled_yield = options.allowModeledYield
    if (options.userCountry !== undefined) body.user_country = options.userCountry
    if (options.formulaId !== undefined) body.formula_id = options.formulaId
    if (options.formulaVersion !== undefined) body.formula_version = options.formulaVersion
    if (options.derivation !== undefined) body.derivation = options.derivation
    if (options.reviewState !== undefined) body.review_state = options.reviewState

    const { data } = await this.requestJson<CalculateRecipeResponse>(
      'POST',
      '/v1/recipes/calculate',
      { body, requestOptions: options },
    )
    return data
  }

  /** Submit a structured dish formula correction or variant proposal (`POST /v1/dishes/suggest-fix`). */
  async suggestDishFix(options: SuggestDishFixOptions): Promise<SuggestDishFixResponse> {
    const cid = options.canonicalId.trim()
    if (!cid) {
      throw new Error('canonicalId must not be empty')
    }
    const body: Record<string, unknown> = {
      canonical_id: cid,
      mode: options.mode,
    }
    if (options.proposedVariantLabel !== undefined) {
      body.proposed_variant_label = options.proposedVariantLabel
    }
    if (options.forkHash !== undefined) body.fork_hash = options.forkHash
    if (options.proposedFormula !== undefined) body.proposed_formula = options.proposedFormula
    if (options.reasons !== undefined) body.reasons = options.reasons
    if (options.evidenceUrl !== undefined) body.evidence_url = options.evidenceUrl
    if (options.notes !== undefined) body.notes = options.notes
    if (options.turnstileToken !== undefined) body.turnstile_token = options.turnstileToken

    const { data } = await this.requestJson<SuggestDishFixResponse>(
      'POST',
      '/v1/dishes/suggest-fix',
      { body, requestOptions: options },
    )
    return data
  }

  /** Self-serve issue a free API key (`POST /v1/keys`). */
  async createApiKey(options: CreateApiKeyOptions = {}): Promise<ApiKeyCreatedResponse> {
    const body: Record<string, unknown> = {}
    if (options.label !== undefined) {
      body.label = options.label
    }
    const { data } = await this.requestJson<ApiKeyCreatedResponse>('POST', '/v1/keys', {
      body,
      requestOptions: options,
    })
    return data
  }

  /** Inspect daily quota and RPM limits for an API key (`GET /v1/keys/status`). */
  async keyStatus(
    apiKey?: string,
    options: RequestOptions = {},
  ): Promise<ApiKeyStatusResponse> {
    const { data } = await this.requestJson<ApiKeyStatusResponse>('GET', '/v1/keys/status', {
      apiKeyOverride: apiKey?.trim(),
      requestOptions: options,
    })
    return data
  }

  /** Inspect engine health, index counts, and live metrics (`GET /health`). */
  async health(options: RequestOptions = {}): Promise<HealthResponse> {
    const { data } = await this.requestJson<HealthResponse>('GET', '/health', {
      requestOptions: options,
    })
    return data
  }
}
