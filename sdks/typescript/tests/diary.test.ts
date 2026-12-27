import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import {
  AuthenticationError,
  ConflictError,
  DiaryClient,
  generatePkcePair,
} from '../src/index.js'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('DiaryClient (TypeScript zero-dependency SDK)', () => {
  it('generates RFC 7636 S256 PKCE pairs', async () => {
    const pair = await generatePkcePair()
    assert.equal(pair.codeChallengeMethod, 'S256')
    assert.ok(pair.codeVerifier.length >= 43)
    assert.ok(pair.codeChallenge.length >= 43)
  })

  it('authenticates strictly with Bearer token, strips X-API-Key, and maps 409 ConflictError', async () => {
    const seen: Array<{ url: string; method: string; headers: Record<string, string> }> = []
    const client = new DiaryClient({
      baseUrl: 'https://diary.test',
      accessToken: 'tok_ts_valid',
      headers: { 'X-API-Key': 'mf_live_should_be_stripped' },
      fetch: async (input, init) => {
        const url = String(input)
        const method = init?.method ?? 'GET'
        const headers = (init?.headers ?? {}) as Record<string, string>
        seen.push({ url, method, headers })

        if (url.endsWith('/.well-known/oauth-protected-resource/v1/me')) {
          return jsonResponse({ resource: 'https://api.macros.food/me' })
        }
        if (url.endsWith('/v1/me/drafts') && method === 'POST') {
          return jsonResponse({ draft_id: 'd-ts-1', status: 'pending_approval' }, 201)
        }
        if (url.endsWith('/v1/me/meals') && method === 'POST') {
          const parsed = JSON.parse(String(init?.body)) as { idempotency_key: string }
          if (parsed.idempotency_key === 'mutated') {
            return jsonResponse({ detail: { error: 'idempotency_payload_mismatch' } }, 409)
          }
          return jsonResponse({ meal_id: 'm-ts-1', revision: 1, change_seq: 42 })
        }
        if (url.endsWith('/v1/me/meals/m-ts-1') && method === 'PATCH') {
          const parsed = JSON.parse(String(init?.body)) as { expected_revision: number }
          if (parsed.expected_revision !== 1) {
            return jsonResponse({ detail: { error: 'stale_revision' } }, 409)
          }
          return jsonResponse({
            meal_id: 'm-ts-1',
            revision: 2,
            diff: { delta_kcal: -150, delta_grams: -100 },
          })
        }
        if (url.includes('/v1/me/changes')) {
          if (headers.Authorization !== 'Bearer tok_ts_valid') {
            return jsonResponse({ detail: { error: 'grant_revoked' } }, 401)
          }
          return jsonResponse({ cursor_expired: false, next_cursor: 42, events: [] })
        }
        return jsonResponse({ detail: { error: 'not_found' } }, 404)
      },
    })

    const prm = await client.discoverProtectedResource()
    assert.equal(prm.resource, 'https://api.macros.food/me')

    const draft = await client.previewMeal([{ name: 'Stew', grams: 400, kcal: 600 }])
    assert.equal(draft.draft_id, 'd-ts-1')

    const receipt = await client.commitMeal('d-ts-1', { idempotencyKey: 'k-ts-1' })
    assert.equal(receipt.meal_id, 'm-ts-1')

    await assert.rejects(
      () => client.commitMeal('d-ts-1', { idempotencyKey: 'mutated' }),
      (err: unknown) => err instanceof ConflictError && err.statusCode === 409,
    )

    const amended = await client.amendMeal('m-ts-1', { expectedRevision: 1 })
    assert.deepEqual(amended.diff, { delta_kcal: -150, delta_grams: -100 })

    await assert.rejects(
      () => client.amendMeal('m-ts-1', { expectedRevision: 99 }),
      (err: unknown) => err instanceof ConflictError && err.errorCode === 'stale_revision',
    )

    // Ensure X-API-Key was stripped on every request
    for (const req of seen) {
      assert.equal(req.headers['X-API-Key'], undefined)
      assert.equal(req.headers['x-api-key'], undefined)
    }

    client.setAccessToken('tok_revoked')
    await assert.rejects(
      () => client.listChanges(0),
      (err: unknown) => err instanceof AuthenticationError && err.statusCode === 401,
    )
  })
})
