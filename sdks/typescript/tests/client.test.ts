import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { describe, it } from 'node:test'
import { fileURLToPath } from 'node:url'

import {
  AuthenticationError,
  BadRequestError,
  MacrosFoodClient,
  MacrosFoodError,
  NotFoundError,
  RateLimitError,
  type FetchLike,
  type SearchHit,
} from '../src/index.js'

const SAMPLE_HIT: SearchHit = {
  canonical_id: 'usda_fndds:171077',
  entity_type: 'generic',
  source_system: 'usda_fndds',
  country_code: 'US',
  name: 'Chicken breast, grilled, meat only',
  brand_or_chain: null,
  store_names: null,
  nutrition_basis: 'per_100g',
  kcal: 165,
  protein_g: 31,
  carbs_g: 0,
  fat_g: 3.6,
  fiber_g: 0,
  sugar_g: 0,
  sat_fat_g: 1,
  sodium_mg: 74,
  nutriscore: 'a',
  nova_group: 1,
  ingredients_text: null,
  truth_confidence: 0.99,
  source_url: 'https://fdc.nal.usda.gov/fdc-app.html#/food-details/171077/nutrients',
  matched_via: 'hybrid',
  score: 0.985,
  trust_score: 98,
  quality_tier: 'verified_lab',
  anomaly_flags: [],
  serving_g: 174,
  package_g: null,
  portions: [
    {
      label: '1 medium breast',
      grams: 174,
      source: 'usda_fndds',
      unit_key: 'breast',
      is_default: true,
    },
  ],
}

interface RecordedCall {
  url: string
  method: string
  headers: Record<string, string>
  body: unknown
}

function makeJsonResponse(
  status: number,
  body: unknown,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json',
      ...headers,
    },
  })
}

function createMockFetch(
  handler: (call: RecordedCall, signal?: AbortSignal | null) => Promise<Response> | Response,
): { fetch: FetchLike; calls: RecordedCall[] } {
  const calls: RecordedCall[] = []
  const fetch: FetchLike = async (input, init) => {
    const url = typeof input === 'string' ? input : input.toString()
    const rawHeaders = new Headers(init?.headers)
    const headers: Record<string, string> = {}
    rawHeaders.forEach((v, k) => {
      headers[k.toLowerCase()] = v
    })
    const body = typeof init?.body === 'string' && init.body ? JSON.parse(init.body) : undefined
    const call: RecordedCall = {
      url,
      method: init?.method ?? 'GET',
      headers,
      body,
    }
    calls.push(call)
    return handler(call, init?.signal)
  }
  return { fetch, calls }
}

describe('MacrosFoodClient', () => {
  it('encodes search query parameters, attaches X-API-Key, and parses rate-limit headers', async () => {
    const { fetch, calls } = createMockFetch(() =>
      makeJsonResponse(
        200,
        {
          query: 'chicken & rice',
          rerank_used: true,
          analysis: {
            intent_probs: { generic: 0.92 },
            top_intent: 'generic',
            cuisines: [['american', 0.45]],
            diets: [['high_protein', 0.85]],
            kcal_100g_prior: 165,
            user_country: 'US',
          },
          timings: {
            total_ms: 8.1,
            nn_ms: 2.0,
            tantivy_ms: 1.1,
            vector_ms: 0.5,
            rerank_ms: 4.5,
            cache_hit: false,
          },
          hits: [SAMPLE_HIT],
        },
        {
          'X-RateLimit-Limit': '1200',
          'X-RateLimit-Remaining': '1198',
          'X-RateLimit-Daily-Limit': '10000',
          'X-RateLimit-Daily-Remaining': '9950',
          'X-RateLimit-Daily-Reset': '2026-12-25T00:00:00Z',
        },
      ),
    )

    const client = new MacrosFoodClient({
      baseUrl: 'https://api.macros.food/',
      apiKey: 'mf_live_test123',
      fetch,
    })

    const res = await client.search('chicken & rice', {
      limit: 5,
      entity: 'generic',
      country: 'US',
      userCountry: 'GB',
      cleanOnly: true,
      includeDuplicates: false,
      maxKcal: 300,
      minProtein: 25,
      maxCarbs: 15,
      rerank: true,
    })

    assert.equal(res.hits.length, 1)
    assert.equal(res.hits[0]?.canonical_id, 'usda_fndds:171077')
    assert.equal(res.hits[0]?.protein_g, 31)

    assert.equal(calls.length, 1)
    const call = calls[0]!
    assert.equal(call.method, 'GET')
    assert.equal(call.headers['x-api-key'], 'mf_live_test123')

    const parsed = new URL(call.url)
    assert.equal(parsed.pathname, '/v1/search')
    assert.equal(parsed.searchParams.get('q'), 'chicken & rice')
    assert.equal(parsed.searchParams.get('limit'), '5')
    assert.equal(parsed.searchParams.get('entity'), 'generic')
    assert.equal(parsed.searchParams.get('country'), 'US')
    assert.equal(parsed.searchParams.get('user_country'), 'GB')
    assert.equal(parsed.searchParams.get('clean_only'), 'true')
    assert.equal(parsed.searchParams.get('include_duplicates'), 'false')
    assert.equal(parsed.searchParams.get('max_kcal'), '300')
    assert.equal(parsed.searchParams.get('min_protein'), '25')
    assert.equal(parsed.searchParams.get('max_carbs'), '15')
    assert.equal(parsed.searchParams.get('rerank'), 'true')

    assert.deepEqual(client.lastRateLimit, {
      limit: 1200,
      remaining: 1198,
      dailyLimit: 10000,
      dailyRemaining: 9950,
      dailyReset: '2026-12-25T00:00:00Z',
    })
  })

  it('supports suggest, getFood URL encoding, and 404 NotFoundError', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      const parsed = new URL(call.url)
      if (parsed.pathname === '/v1/suggest') {
        return makeJsonResponse(200, {
          query: 'avo',
          latency_ms: 3.1,
          suggestions: [
            {
              canonical_id: 'usda_fndds:171705',
              name: 'Avocados, raw',
              brand_or_chain: null,
              entity_type: 'generic',
              source_system: 'usda_fndds',
              country_code: 'US',
              kcal: 160,
              nutrition_basis: 'per_100g',
              trust_score: 98,
              quality_tier: 'verified_lab',
            },
          ],
        })
      }
      if (parsed.pathname === '/v1/food/usda%2Fitem%3A1%202') {
        return makeJsonResponse(200, { ...SAMPLE_HIT, canonical_id: 'usda/item:1 2' })
      }
      return makeJsonResponse(404, { error: 'Food not found' })
    })

    const client = new MacrosFoodClient({ fetch })

    const suggest = await client.suggest('avo', { userCountry: 'US', limit: 6 })
    assert.equal(suggest.suggestions.length, 1)
    assert.equal(new URL(calls[0]!.url).searchParams.get('cc'), 'US')
    assert.equal(calls[0]!.headers['x-api-key'], undefined)

    const food = await client.getFood('usda/item:1 2')
    assert.equal(food.canonical_id, 'usda/item:1 2')
    assert.equal(new URL(calls[1]!.url).pathname, '/v1/food/usda%2Fitem%3A1%202')

    await assert.rejects(
      () => client.getFood('missing:404'),
      (err: unknown) => {
        assert.ok(err instanceof NotFoundError)
        assert.equal(err.statusCode, 404)
        assert.equal(err.message, 'Food not found')
        return true
      },
    )
  })

  it('handles lookupBarcode for found (200) and not found (404 found:false)', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      if (call.url.endsWith('/0012345678905')) {
        return makeJsonResponse(200, { found: true, barcode: '0012345678905', food: SAMPLE_HIT })
      }
      return makeJsonResponse(404, { found: false, barcode: '0000000000000' })
    })

    const client = new MacrosFoodClient({ fetch })

    const found = await client.lookupBarcode('0012345678905')
    assert.equal(found.found, true)
    assert.equal(found.food?.canonical_id, 'usda_fndds:171077')
    assert.ok(calls[0]!.url.endsWith('/v1/barcode/0012345678905'))

    const missing = await client.lookupBarcode('0000000000000')
    assert.equal(missing.found, false)
    assert.equal(missing.barcode, '0000000000000')
    assert.equal(missing.food, undefined)
  })

  it('supports parseMeal, convertPortion, and health', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      const path = new URL(call.url).pathname
      if (path === '/v1/parse-meal') {
        return makeJsonResponse(200, {
          raw_text: '2 eggs and 1 slice sourdough toast',
          user_country: 'US',
          detected_chain_context: null,
          item_count: 2,
          avg_trust_score: 97.5,
          totals: { kcal: 245, protein_g: 16.5, carbs_g: 21, fat_g: 10.4, grams: 148 },
          items: [],
          latency_ms: 12.4,
        })
      }
      if (path === '/v1/portions/convert') {
        return makeJsonResponse(200, {
          found: true,
          food: SAMPLE_HIT,
          converted: {
            quantity: 0.5,
            unit: 'medium',
            matched_label: '0.5 x 1 medium avocado (75g)',
            grams: 75,
            scale_factor: 0.75,
            source: 'usda_fndds',
            kcal: 120,
            protein_g: 1.5,
            carbs_g: 6.4,
            fat_g: 11,
          },
        })
      }
      return makeJsonResponse(200, {
        status: 'healthy',
        engine: 'food_search_rs',
        version: '1.1.0',
        lexical_docs: 6788672,
        semantic_vectors: 4653298,
        portions_catalog: 50721,
        onnx_pool_replicas: 6,
        reranker_active: true,
        ner_active: true,
        load_sec: 1.35,
        uptime_sec: 7200,
        stats: {
          search_total: 100,
          suggest_total: 40,
          cache_hit_pct: 71.2,
          avg_search_ms: 6.4,
          meal_parse_total: 12,
          mcp_calls: 9,
          tap_events: 4,
        },
      })
    })

    const client = new MacrosFoodClient({ fetch })

    const meal = await client.parseMeal('2 eggs and 1 slice sourdough toast', {
      userCountry: 'US',
    })
    assert.equal(meal.item_count, 2)
    assert.deepEqual(calls[0]!.body, {
      text: '2 eggs and 1 slice sourdough toast',
      user_country: 'US',
    })

    const conv = await client.convertPortion({
      query: 'avocado',
      quantity: 0.5,
      unit: 'medium',
      userCountry: 'US',
    })
    assert.equal(conv.found, true)
    assert.equal(conv.converted?.grams, 75)
    assert.deepEqual(calls[1]!.body, {
      query: 'avocado',
      quantity: 0.5,
      unit: 'medium',
      user_country: 'US',
    })

    await assert.rejects(() => client.convertPortion({ quantity: 1, unit: 'cup' }), /canonicalId or query/)

    const health = await client.health()
    assert.equal(health.status, 'healthy')
    assert.equal(health.lexical_docs, 6788672)
    assert.equal(health.stats.suggest_total, 40)
  })

  it('supports self-serve API key issuance, status check, and 401 AuthenticationError', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      const path = new URL(call.url).pathname
      if (path === '/v1/keys' && call.method === 'POST') {
        return makeJsonResponse(201, {
          api_key: 'mf_live_0123456789abcdef0123456789abcdef',
          key_prefix: 'mf_live_0123',
          label: 'ts-test',
          tier: 'free',
          daily_limit: 10000,
          rpm_limit: 1200,
          created_at_utc: '2026-12-24T01:00:00Z',
        })
      }
      if (path === '/v1/keys/status') {
        if (!call.headers['x-api-key']) {
          return makeJsonResponse(401, { error: 'Missing or invalid X-API-Key' })
        }
        return makeJsonResponse(200, {
          key_prefix: 'mf_live_0123',
          label: 'ts-test',
          tier: 'free',
          daily_limit: 10000,
          daily_used: 15,
          daily_remaining: 9985,
          resets_at_utc: '2026-12-25T00:00:00Z',
          rpm_limit: 1200,
        })
      }
      return makeJsonResponse(404, { error: 'Not found' })
    })

    const client = new MacrosFoodClient({ fetch })
    const created = await client.createApiKey({ label: 'ts-test' })
    assert.equal(created.api_key, 'mf_live_0123456789abcdef0123456789abcdef')
    assert.equal(created.daily_limit, 10000)
    assert.deepEqual(calls[0]!.body, { label: 'ts-test' })

    await assert.rejects(
      () => client.keyStatus(),
      (err: unknown) => err instanceof AuthenticationError && err.statusCode === 401,
    )

    const status = await client.keyStatus(created.api_key)
    assert.equal(status.daily_used, 15)
    assert.equal(status.daily_remaining, 9985)
    assert.equal(calls[2]!.headers['x-api-key'], created.api_key)
  })

  it('maps 429 RPM, 429 daily quota, 400 BadRequestError, 500, and timeout errors', async () => {
    let step = 0
    const { fetch } = createMockFetch((_call, signal) => {
      step += 1
      if (step === 1) {
        return makeJsonResponse(
          429,
          { error: 'Rate limit exceeded', limit_rpm: 600 },
          { 'Retry-After': '1' },
        )
      }
      if (step === 2) {
        return makeJsonResponse(429, {
          error: 'daily_quota_exceeded',
          daily_limit: 10000,
          resets_at_utc: '2026-12-25T00:00:00Z',
        })
      }
      if (step === 3) {
        return makeJsonResponse(400, { error: 'Query must be 1..200 chars' })
      }
      if (step === 4) {
        return makeJsonResponse(500, { error: 'Internal server error' })
      }
      return new Promise<Response>((_resolve, reject) => {
        signal?.addEventListener('abort', () => reject(new Error('Aborted')), { once: true })
      })
    })

    const client = new MacrosFoodClient({ fetch, timeoutMs: 30 })

    await assert.rejects(
      () => client.search('oats'),
      (err: unknown) => {
        assert.ok(err instanceof RateLimitError)
        assert.equal(err.statusCode, 429)
        assert.equal(err.retryAfter, 1)
        assert.equal(err.limitRpm, 600)
        return true
      },
    )

    await assert.rejects(
      () => client.search('oats'),
      (err: unknown) => {
        assert.ok(err instanceof RateLimitError)
        assert.equal(err.errorCode, 'daily_quota_exceeded')
        assert.equal(err.dailyLimit, 10000)
        assert.equal(err.resetsAtUtc, '2026-12-25T00:00:00Z')
        return true
      },
    )

    await assert.rejects(
      () => client.search(''),
      (err: unknown) => err instanceof BadRequestError && err.statusCode === 400,
    )

    await assert.rejects(
      () => client.search('oats'),
      (err: unknown) => err instanceof MacrosFoodError && err.statusCode === 500,
    )

    await assert.rejects(
      () => client.search('oats'),
      (err: unknown) => err instanceof MacrosFoodError && /timed out/i.test(err.message),
    )
  })

  it('declares zero runtime dependencies in package.json', () => {
    const here = dirname(fileURLToPath(import.meta.url))
    const pkgPath = resolve(here, '..', '..', 'package.json')
    const pkg = JSON.parse(readFileSync(pkgPath, 'utf-8')) as {
      name: string
      version: string
      dependencies?: Record<string, string>
    }
    assert.equal(pkg.name, '@macros-food/sdk')
    assert.equal(pkg.version, '0.2.0')
    assert.equal(pkg.dependencies, undefined)
  })

  it('supports calculateRecipe (structured, modeled, measured, unknown, free-text lines) and suggestDishFix', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      const path = new URL(call.url).pathname
      if (path === '/v1/recipes/calculate') {
        const req = (call.body ?? {}) as Record<string, unknown>
        const cookedOverride = typeof req.cooked_total_g === 'number' ? req.cooked_total_g : null
        const allowModeled = Boolean(req.allow_modeled_yield)
        const massBasis =
          cookedOverride !== null ? 'measured' : allowModeled ? 'modeled' : 'unknown'
        const cookedG = cookedOverride ?? (allowModeled ? 2840 : null)
        return makeJsonResponse(200, {
          batch_totals: {
            kcal: 1652,
            protein_g: 116.4,
            carbs_g: 176.1,
            fat_g: 51.1,
            fiber_g: 39.8,
            sugar_g: 73.8,
            sat_fat_g: 17,
            sodium_mg: 3976,
            raw_total_g: 3230,
            cooked_total_g: cookedG,
          },
          per_serving: {
            kcal: 275.3,
            protein_g: 19.4,
            carbs_g: 29.4,
            fat_g: 8.5,
            fiber_g: 6.6,
            sugar_g: 12.3,
            sat_fat_g: 2.8,
            sodium_mg: 662.7,
            serving_g: cookedG !== null ? Number((cookedG / 6).toFixed(1)) : null,
          },
          per_100g:
            massBasis === 'unknown'
              ? null
              : {
                  kcal: 58.2,
                  protein_g: 4.1,
                  carbs_g: 6.2,
                  fat_g: 1.8,
                  fiber_g: 1.4,
                  sugar_g: 2.6,
                  sat_fat_g: 0.6,
                  sodium_mg: 140,
                },
          servings: 6,
          mass_basis: massBasis,
          derivation: 'formula_computed',
          review_state: 'reviewed',
          formula_ref: 'dish:borscht_beef@v1+gold:v4-20261224',
          micronutrients: {
            vitamin_c_mg: {
              value: massBasis === 'unknown' ? null : 8.4,
              unit: 'mg',
              coverage_pct: 96,
              batch_value: 238.6,
              per_serving_value: 39.8,
            },
          },
          allergen_evidence: {
            contains: Array.isArray(req.serving_toppings) ? ['milk'] : [],
            unknown_ingredients: Array.isArray(req.lines) ? ['homemade stock'] : [],
          },
          resolved_ingredients: [
            {
              component: 'soup_base',
              canonical_id: 'usda_sr_legacy:169145',
              name: 'Beets, raw',
              label: 'Beets, raw',
              source_system: 'usda_sr_legacy',
              raw_grams: 400,
              edible_grams: 400,
              cooked_grams: cookedG !== null ? 352 : null,
              grams: 400,
              state: 'raw',
              role: 'consumed',
              cooking_method: 'simmer_soup',
              food_group: 'vegetables',
              moisture_change_pct: -12,
              fat_change_pct: 0,
              oil_absorbed_g: 0,
              kcal: 172,
              protein_g: 6.4,
              carbs_g: 38.2,
              fat_g: 0.7,
              kcal_share_pct: 10.4,
              allergens: [],
              allergen_known: true,
              license: 'USDA CC0',
            },
          ],
          unmatched: [],
          assumptions: ['USDA Rel. 6 retention'],
          warnings: massBasis === 'unknown' ? ['Cooked weight unknown'] : [],
          license_attribution: ['USDA CC0'],
          engine_version: 'recipe_calc.v1',
          latency_ms: 4.5,
        })
      }
      if (path === '/v1/dishes/suggest-fix') {
        return makeJsonResponse(202, {
          accepted: true,
          submission_id: 'sub_ts_001',
          mode: 'new_variant',
          queued_at_utc: '2026-12-24T19:35:00Z',
        })
      }
      return makeJsonResponse(404, { error: 'Not found' })
    })

    const client = new MacrosFoodClient({ fetch, apiKey: 'mf_live_ts' })

    const unknownRes = await client.calculateRecipe({
      ingredients: [{ food_id: 'usda_sr_legacy:169145', grams: 400, state: 'raw', role: 'consumed' }],
      cookingMethod: 'simmer_soup',
      servings: 6,
      allowModeledYield: false,
    })
    assert.equal(unknownRes.mass_basis, 'unknown')
    assert.equal(unknownRes.per_100g, null)
    assert.equal(unknownRes.batch_totals.cooked_total_g, null)
    assert.equal(unknownRes.micronutrients.vitamin_c_mg?.value, null)
    assert.equal(unknownRes.micronutrients.vitamin_c_mg?.coverage_pct, 96)

    const modeledRes = await client.calculateRecipe({
      components: [
        {
          name: 'soup_base',
          method: 'simmer_soup',
          moisture_change_pct: -12,
          ingredients: [{ food_id: 'usda_sr_legacy:169145', grams: 400 }],
        },
      ],
      servingToppings: [{ food_id: 'usda_sr_legacy:170886', grams: 15 }],
      cookingMethod: 'simmer_soup',
      servings: 6,
      allowModeledYield: true,
      formulaId: 'open_dish:borscht_beef',
      formulaVersion: 1,
    })
    assert.equal(modeledRes.mass_basis, 'modeled')
    assert.equal(modeledRes.per_100g?.kcal, 58.2)
    assert.deepEqual(modeledRes.allergen_evidence.contains, ['milk'])
    assert.equal((calls[1]!.body as Record<string, unknown>).allow_modeled_yield, true)

    const measuredRes = await client.calculateRecipe({
      lines: ['400g beets', '1800ml homemade stock'],
      cookingMethod: 'simmer_soup',
      servings: 6,
      cookedTotalG: 2700,
      userCountry: 'US',
    })
    assert.equal(measuredRes.mass_basis, 'measured')
    assert.equal(measuredRes.batch_totals.cooked_total_g, 2700)
    assert.deepEqual(measuredRes.allergen_evidence.unknown_ingredients, ['homemade stock'])

    await assert.rejects(() => client.calculateRecipe({}), /ingredients, components, or lines/)
    await assert.rejects(() => client.calculateRecipe({ lines: ['100g oats'], servings: 0 }), /servings/)

    const fix = await client.suggestDishFix({
      canonicalId: 'open_dish:borscht_beef',
      mode: 'new_variant',
      proposedVariantLabel: 'Ukrainian Green Borscht',
      reasons: ['regional_variant'],
    })
    assert.equal(fix.accepted, true)
    assert.equal(fix.submission_id, 'sub_ts_001')
    assert.deepEqual(calls[3]!.body, {
      canonical_id: 'open_dish:borscht_beef',
      mode: 'new_variant',
      proposed_variant_label: 'Ukrainian Green Borscht',
      reasons: ['regional_variant'],
    })
  })

  it('supports strict allergen search, evidence, concepts, watch check, and ban-horizon endpoints', async () => {
    const { fetch, calls } = createMockFetch((call) => {
      const u = new URL(call.url)
      if (u.pathname === '/v1/search') {
        return makeJsonResponse(200, {
          query: u.searchParams.get('q') ?? '',
          rerank_used: false,
          analysis: {
            intent_probs: { generic: 1 },
            top_intent: 'generic',
            cuisines: [],
            diets: [],
            kcal_100g_prior: 200,
          },
          timings: { total_ms: 5, nn_ms: 1, tantivy_ms: 2, vector_ms: 1, rerank_ms: 0, cache_hit: false },
          hits: [],
          allergen_filter_semantics: { mode: u.searchParams.get('allergen_mode') ?? 'contains_only' },
        })
      }
      if (u.pathname === '/v1/food/usda_sr_legacy%3A169145/evidence') {
        return makeJsonResponse(200, {
          canonical_id: 'usda_sr_legacy:169145',
          absence_semantics: 'not listed in declared ingredients; cross-contact unknown',
        })
      }
      if (u.pathname === '/v1/concepts/e171') {
        return makeJsonResponse(200, {
          concept_id: 'mf:c:add:E171',
          wikidata_qid: 'Q193521',
          claims: [{ jurisdiction: 'EU', status: 'not_authorized' }],
        })
      }
      if (u.pathname === '/v1/watch/check' && call.method === 'POST') {
        return makeJsonResponse(200, {
          checked_count: 1,
          license_lane_filter: 'commercial_cleared',
          alert_count: 1,
          items: [{ key: '3250393483592', recall_status: 'possibly_affected' }],
        })
      }
      if (u.pathname === '/v1/evidence/ban-horizon') {
        return makeJsonResponse(200, {
          ban_horizon_summary: { FDA_RED_3_2027: { effective_date: '2027-01-15' } },
        })
      }
      if (u.pathname === '/v1/barcode/3250393483592') {
        return makeJsonResponse(200, {
          found: true,
          barcode: '3250393483592',
          active_recall_alert: { status: 'possibly_affected', agencies: ['FR_RAPPELCONSO'] },
        })
      }
      return makeJsonResponse(404, { error: 'Not found' })
    })

    const client = new MacrosFoodClient({ fetch })
    const searchRes = await client.search('chocolate', {
      excludeAllergens: ['milk', 'tree_nuts'],
      allergenMode: 'strict',
      diet: 'vegan',
      maxSugarG: 5,
    })
    assert.equal((searchRes.allergen_filter_semantics as Record<string, unknown>).mode, 'strict')
    const searchUrl = new URL(calls[0]!.url)
    assert.equal(searchUrl.searchParams.get('exclude_allergens'), 'milk,tree_nuts')
    assert.equal(searchUrl.searchParams.get('allergen_mode'), 'strict')

    const ev = await client.getFoodEvidence('usda_sr_legacy:169145')
    assert.equal(ev.canonical_id, 'usda_sr_legacy:169145')

    const concept = await client.getConcept('e171')
    assert.equal(concept.wikidata_qid, 'Q193521')

    const watch = await client.checkWatch({
      gtins: ['3250393483592'],
      excludeAllergens: ['milk'],
      licenseLane: 'commercial_cleared',
      sinceDate: '2026-12-01',
    })
    assert.equal(watch.checked_count, 1)
    assert.deepEqual(calls[3]!.body, {
      gtins: ['3250393483592'],
      exclude_allergens: ['milk'],
      license_lane: 'commercial_cleared',
      since_date: '2026-12-01',
    })

    const ban = await client.getBanHorizon()
    assert.ok((ban.ban_horizon_summary as Record<string, unknown>).FDA_RED_3_2027)

    const bc = await client.lookupBarcode('3250393483592', { includeEvidence: true })
    assert.equal(bc.found, true)
    assert.equal((bc.active_recall_alert as Record<string, unknown>).status, 'possibly_affected')
    assert.equal(new URL(calls[5]!.url).searchParams.get('include'), 'evidence')

    await assert.rejects(() => client.checkWatch({}), /gtins or canonicalIds/)
  })
})
