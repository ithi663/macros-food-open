import {
  AuthenticationError,
  BadRequestError,
  ConflictError,
  MacrosFoodError,
  NotFoundError,
  RateLimitError,
} from './errors.js'
import type { FetchLike, RequestOptions } from './types.js'

export const DEFAULT_DIARY_BASE_URL = 'https://api.macros.food'
const DEFAULT_TIMEOUT_MS = 15_000

export interface DiaryClientOptions {
  baseUrl?: string
  accessToken?: string
  timeoutMs?: number
  fetch?: FetchLike
  headers?: Record<string, string>
}

export interface PkcePair {
  codeVerifier: string
  codeChallenge: string
  codeChallengeMethod: 'S256'
}

export interface DraftItemPayload {
  stable_item_key?: string
  recipe_id?: string
  fraction_numerator?: number
  fraction_denominator?: number
  fraction?: number
  canonical_id?: string
  food_revision_id?: string
  name?: string
  preparation_state?: string
  portion_label?: string
  portion_basis?: 'fixed_mass' | 'fixed_fraction' | 'per_100g' | 'per_serving'
  mass_basis?: 'measured' | 'source_reported' | 'modeled' | 'unknown'
  servings?: number
  grams?: number | null
  kcal?: number | null
  protein_g?: number | null
  carbs_g?: number | null
  fat_g?: number | null
  fiber_g?: number | null
  sugar_g?: number | null
  [key: string]: unknown
}

export interface PreviewMealOptions extends RequestOptions {
  mealLabel?: string
  timezoneIana?: string
  localDate?: string
  consumedAtUtc?: string
  originNamespace?: string
  externalEventId?: string
  clarificationAnswers?: Record<string, string>
}

export interface CommitMealOptions extends RequestOptions {
  idempotencyKey: string
  expectedDraftHash?: string
  agentConfirmed?: boolean
}

export interface AmendMealOptions extends RequestOptions {
  expectedRevision: number
  itemPatches?: Array<Record<string, unknown>>
  mealLabel?: string
  undoToRevision?: number
  reason?: string
  dryRun?: boolean
}

function base64UrlEncode(bytes: Uint8Array): string {
  let binary = ''
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]!)
  }
  const b64 =
    typeof globalThis.btoa === 'function'
      ? globalThis.btoa(binary)
      : Buffer.from(bytes).toString('base64')
  return b64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '')
}

/** Generate an RFC 7636 S256 PKCE verifier + challenge using Web Crypto (zero dependencies). */
export async function generatePkcePair(): Promise<PkcePair> {
  const randomBytes = new Uint8Array(48)
  globalThis.crypto.getRandomValues(randomBytes)
  const codeVerifier = base64UrlEncode(randomBytes)
  const digest = await globalThis.crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode(codeVerifier),
  )
  const codeChallenge = base64UrlEncode(new Uint8Array(digest))
  return {
    codeVerifier,
    codeChallenge,
    codeChallengeMethod: 'S256',
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function headersToRecord(headers: Headers): Record<string, string> {
  const out: Record<string, string> = {}
  headers.forEach((value, key) => {
    out[key.toLowerCase()] = value
  })
  return out
}

/**
 * Zero-dependency OAuth 2.1 Bearer REST client for the standalone macros.food Private Diary API.
 * Never transmits public `X-API-Key` credentials to `/v1/me/*`.
 */
export class DiaryClient {
  readonly baseUrl: string
  readonly timeoutMs: number
  private _accessToken: string | undefined
  private readonly fetchFn: FetchLike
  private readonly defaultHeaders: Record<string, string>

  constructor(options: DiaryClientOptions = {}) {
    const rawBase = (options.baseUrl ?? DEFAULT_DIARY_BASE_URL).trim().replace(/\/+$/, '')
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
      throw new Error('No fetch implementation found. Use Node 18+ or pass custom fetch.')
    }

    this.baseUrl = rawBase
    this._accessToken = options.accessToken?.trim() || undefined
    this.timeoutMs = timeoutMs
    this.fetchFn = resolvedFetch
    this.defaultHeaders = { ...(options.headers ?? {}) }
  }

  get accessToken(): string | undefined {
    return this._accessToken
  }

  setAccessToken(token: string | undefined): void {
    this._accessToken = token?.trim() || undefined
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
      const detail = isRecord(body.detail) ? body.detail : body
      const rawMsg = detail.message ?? detail.error ?? body.error
      if (typeof rawMsg === 'string' && rawMsg.trim()) message = rawMsg.trim()
      if (typeof detail.error === 'string' && detail.error.trim()) errorCode = detail.error.trim()
    } else if (typeof body === 'string' && body.trim()) {
      message = body.trim()
    }

    if (status === 401 || status === 403) {
      throw new AuthenticationError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 404) {
      throw new NotFoundError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 409) {
      throw new ConflictError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 400 || status === 422) {
      throw new BadRequestError(message, { statusCode: status, errorCode, body, headers })
    }
    if (status === 429) {
      throw new RateLimitError(message, { statusCode: status, errorCode, body, headers })
    }
    throw new MacrosFoodError(message, { statusCode: status, errorCode, body, headers })
  }

  private async requestJson<T>(
    method: 'GET' | 'POST' | 'PATCH' | 'DELETE',
    path: string,
    opts: {
      params?: Record<string, string | number | boolean | undefined>
      body?: Record<string, unknown>
      authenticated?: boolean
      requestOptions?: RequestOptions
    } = {},
  ): Promise<T> {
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
    // Strip any accidental X-API-Key header so developer keys never leak onto private diary calls
    delete headers['X-API-Key']
    delete headers['x-api-key']

    if (opts.authenticated !== false && this._accessToken) {
      headers.Authorization = `Bearer ${this._accessToken}`
    }

    let serialized: string | undefined
    if (opts.body !== undefined) {
      headers['Content-Type'] = 'application/json'
      serialized = JSON.stringify(opts.body)
    }

    const controller = new AbortController()
    const timeoutMs = opts.requestOptions?.timeoutMs ?? this.timeoutMs
    const timer = setTimeout(() => controller.abort(), timeoutMs)
    let response: Response
    try {
      response = await this.fetchFn(url, {
        method,
        headers,
        body: serialized,
        signal: opts.requestOptions?.signal ?? controller.signal,
      })
    } catch (err) {
      throw new MacrosFoodError(
        `Network error contacting ${url}: ${err instanceof Error ? err.message : String(err)}`,
        { cause: err },
      )
    } finally {
      clearTimeout(timer)
    }

    const respHeaders = headersToRecord(response.headers)
    const text = await response.text()
    let payload: unknown = null
    if (text) {
      try {
        payload = JSON.parse(text) as unknown
      } catch {
        payload = text
      }
    }

    if (!response.ok) {
      this.throwForStatus(response.status, payload, respHeaders, response.statusText)
    }
    return payload as T
  }

  async health(options: RequestOptions = {}): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/health', { authenticated: false, requestOptions: options })
  }

  async discoverProtectedResource(forMcp = false): Promise<Record<string, unknown>> {
    const path = forMcp
      ? '/.well-known/oauth-protected-resource/me/mcp'
      : '/.well-known/oauth-protected-resource/v1/me'
    return this.requestJson('GET', path, { authenticated: false })
  }

  async discoverAuthorizationServer(): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/.well-known/oauth-authorization-server', {
      authenticated: false,
    })
  }

  async exchangeAuthorizationCode(params: {
    clientId: string
    code: string
    redirectUri: string
    codeVerifier: string
    resource?: string
  }): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      grant_type: 'authorization_code',
      client_id: params.clientId,
      code: params.code,
      redirect_uri: params.redirectUri,
      code_verifier: params.codeVerifier,
    }
    if (params.resource !== undefined) body.resource = params.resource
    const tok = await this.requestJson<Record<string, unknown>>('POST', '/oauth/token', {
      body,
      authenticated: false,
    })
    if (typeof tok.access_token === 'string') {
      this._accessToken = tok.access_token
    }
    return tok
  }

  async refreshAccessToken(params: {
    clientId: string
    refreshToken: string
    resource?: string
  }): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      grant_type: 'refresh_token',
      client_id: params.clientId,
      refresh_token: params.refreshToken,
    }
    if (params.resource !== undefined) body.resource = params.resource
    const tok = await this.requestJson<Record<string, unknown>>('POST', '/oauth/token', {
      body,
      authenticated: false,
    })
    if (typeof tok.access_token === 'string') {
      this._accessToken = tok.access_token
    }
    return tok
  }

  async previewMeal(
    items: DraftItemPayload[],
    options: PreviewMealOptions = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      meal_label: options.mealLabel ?? 'meal',
      timezone_iana: options.timezoneIana ?? 'UTC',
      items,
    }
    if (options.localDate !== undefined) body.local_date = options.localDate
    if (options.consumedAtUtc !== undefined) body.consumed_at_utc = options.consumedAtUtc
    if (options.originNamespace !== undefined) body.origin_namespace = options.originNamespace
    if (options.externalEventId !== undefined) body.external_event_id = options.externalEventId
    if (options.clarificationAnswers !== undefined) {
      body.clarification_answers = options.clarificationAnswers
    }
    return this.requestJson('POST', '/v1/me/drafts', { body, requestOptions: options })
  }

  async approveDraft(
    draftId: string,
    approverNote?: string,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {}
    if (approverNote !== undefined) body.approver_note = approverNote
    return this.requestJson('POST', `/v1/me/drafts/${encodeURIComponent(draftId)}/approve`, {
      body,
      requestOptions: options,
    })
  }

  async commitMeal(draftId: string, options: CommitMealOptions): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      draft_id: draftId,
      idempotency_key: options.idempotencyKey,
      agent_confirmed: options.agentConfirmed ?? false,
    }
    if (options.expectedDraftHash !== undefined) {
      body.expected_draft_hash = options.expectedDraftHash
    }
    return this.requestJson('POST', '/v1/me/meals', { body, requestOptions: options })
  }

  async getMeal(mealId: string, options: RequestOptions = {}): Promise<Record<string, unknown>> {
    return this.requestJson('GET', `/v1/me/meals/${encodeURIComponent(mealId)}`, {
      requestOptions: options,
    })
  }

  async amendMeal(mealId: string, options: AmendMealOptions): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = {
      expected_revision: options.expectedRevision,
      item_patches: options.itemPatches ?? [],
      dry_run: options.dryRun ?? false,
    }
    if (options.mealLabel !== undefined) body.meal_label = options.mealLabel
    if (options.undoToRevision !== undefined) body.undo_to_revision = options.undoToRevision
    if (options.reason !== undefined) body.reason = options.reason
    return this.requestJson('PATCH', `/v1/me/meals/${encodeURIComponent(mealId)}`, {
      body,
      requestOptions: options,
    })
  }

  async undoMeal(
    mealId: string,
    expectedRevision: number,
    targetRevision?: number,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    const body: Record<string, unknown> = { expected_revision: expectedRevision }
    if (targetRevision !== undefined) body.target_revision = targetRevision
    return this.requestJson('POST', `/v1/me/meals/${encodeURIComponent(mealId)}/undo`, {
      body,
      requestOptions: options,
    })
  }

  async removeMeal(
    mealId: string,
    expectedRevision: number,
    reason = 'user_deleted',
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('DELETE', `/v1/me/meals/${encodeURIComponent(mealId)}`, {
      params: { expected_revision: expectedRevision, reason },
      requestOptions: options,
    })
  }

  async listChanges(
    after = 0,
    limit = 100,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/v1/me/changes', {
      params: { after, limit },
      requestOptions: options,
    })
  }

  async getDayTotals(
    localDate: string,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('GET', `/v1/me/days/${encodeURIComponent(localDate)}`, {
      requestOptions: options,
    })
  }

  async createRecipe(
    payload: Record<string, unknown>,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('POST', '/v1/me/recipes', { body: payload, requestOptions: options })
  }

  async listRecipes(options: RequestOptions = {}): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/v1/me/recipes', { requestOptions: options })
  }

  async previewGuestImport(
    payload: Record<string, unknown>,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('POST', '/v1/me/import/preview', {
      body: payload,
      requestOptions: options,
    })
  }

  async confirmGuestImport(
    payload: Record<string, unknown>,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('POST', '/v1/me/import/confirm', {
      body: { ...payload, confirmed_opt_in: true },
      requestOptions: options,
    })
  }

  async listGrants(options: RequestOptions = {}): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/v1/me/grants', { requestOptions: options })
  }

  async revokeGrant(
    grantId: string,
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('POST', `/v1/me/grants/${encodeURIComponent(grantId)}/revoke`, {
      requestOptions: options,
    })
  }

  async exportAccount(options: RequestOptions = {}): Promise<Record<string, unknown>> {
    return this.requestJson('GET', '/v1/me/export', { requestOptions: options })
  }

  async eraseAccount(
    reason = 'user_requested',
    options: RequestOptions = {},
  ): Promise<Record<string, unknown>> {
    return this.requestJson('POST', '/v1/me/erase', {
      body: { confirm_erase: true, reason },
      requestOptions: options,
    })
  }
}
