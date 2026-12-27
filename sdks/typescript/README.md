# @macros-food/sdk

Zero-dependency TypeScript & JavaScript SDK for [**macros.food**](https://macros.food) — global food search, multi-item natural-language meal parsing, EAN/UPC barcode lookup, calibrated household portion conversion, deterministic recipe physics, and optional OAuth 2.1 PKCE private diary syncing across 4.95M+ verified foods, 15 national laboratory composition tables across 13 countries, 128 global restaurant chains, and 1,040 reviewed Open Dishes.

Works everywhere standard `fetch` exists: **Node 18+**, **Browsers**, **Cloudflare Workers**, **Deno**, and **Bun**.

## Installation

```bash
npm install @macros-food/sdk
```

Zero runtime dependencies.

## Quickstart

```ts
import { MacrosFoodClient } from '@macros-food/sdk'

const client = new MacrosFoodClient({
  apiKey: process.env.MACROS_FOOD_API_KEY, // optional; omit for keyless public tier
})

// 1. Hybrid lexical + semantic food search
const results = await client.search('chicken breast', {
  userCountry: 'US',
  limit: 5,
})
console.log(results.hits[0]?.name, results.hits[0]?.protein_g)

// 2. Fast prefix autocomplete
const suggestions = await client.suggest('avo', { userCountry: 'US', limit: 5 })

// 3. Natural-language multi-item meal parser
const meal = await client.parseMeal(
  '2 scrambled eggs, 2 slices sourdough toast with 1 tbsp butter',
  { userCountry: 'US' },
)
console.log(meal.totals)

// 4. Barcode lookup (preserves leading zeros)
const barcode = await client.lookupBarcode('3017620422003')
if (barcode.found && barcode.food) {
  console.log(barcode.food.name, barcode.food.nutriscore)
}

// 5. Household portion conversion
const portion = await client.convertPortion({
  query: 'avocado',
  quantity: 0.5,
  unit: 'medium',
})
console.log(portion.converted?.grams, portion.converted?.kcal)

// 6. Exact food lookup by canonical_id
const food = await client.getFood('usda_fndds:171077')

// 7. Executable recipe & cooked dish calculation
const dish = await client.calculateRecipe({
  lines: ['400g raw beets', '400g lean beef chuck', '1800ml water'],
  cookingMethod: 'simmer_soup',
  servings: 6,
  allowModeledYield: true,
})
console.log(dish.mass_basis, dish.per_100g?.kcal, dish.allergen_evidence)
```

## Private Diary Sync (`DiaryClient`, OAuth 2.1 PKCE)

```ts
import { ConflictError, DiaryClient, generatePkcePair } from '@macros-food/sdk'

const pkce = await generatePkcePair()
const diary = new DiaryClient({
  baseUrl: 'https://api.macros.food',
  accessToken: process.env.DIARY_ACCESS_TOKEN,
})

const draft = await diary.previewMeal(
  [{ stable_item_key: 'rice', name: 'rice', grams: 150 }],
  {
    mealLabel: 'lunch',
    timezoneIana: 'America/New_York',
    localDate: '2026-12-25',
    clarificationAnswers: { rice: 'cooked' },
  },
)
// After first-party approval:
const receipt = await diary.commitMeal(String(draft.draft_id), {
  idempotencyKey: 'lunch-2026-12-25-1',
})
const totals = await diary.getDayTotals('2026-12-25')
console.log(receipt.meal_id, totals.kcal, pkce.codeChallengeMethod)
```

## Self-Serve Free API Keys

```ts
import { MacrosFoodClient } from '@macros-food/sdk'

const publicClient = new MacrosFoodClient()
const created = await publicClient.createApiKey({ label: 'my-app' })
console.log('Save once:', created.api_key)

const authed = new MacrosFoodClient({ apiKey: created.api_key })
const status = await authed.keyStatus()
console.log(`${status.daily_remaining}/${status.daily_limit} remaining until ${status.resets_at_utc}`)
```

## Edge Runtimes & Custom `fetch`

Inject any custom `fetch` implementation for Cloudflare Workers service bindings, proxies, or deterministic unit tests:

```ts
const client = new MacrosFoodClient({
  baseUrl: 'https://api.macros.food',
  timeoutMs: 8_000,
  fetch: customFetch,
})
```

## Error Handling

```ts
import {
  AuthenticationError,
  BadRequestError,
  MacrosFoodClient,
  MacrosFoodError,
  NotFoundError,
  RateLimitError,
} from '@macros-food/sdk'

try {
  await client.getFood('missing:id')
} catch (err) {
  if (err instanceof NotFoundError) {
    console.error('Food not found:', err.message)
  } else if (err instanceof RateLimitError) {
    console.error('Rate limited:', err.retryAfter, err.dailyLimit, err.resetsAtUtc)
  } else if (err instanceof AuthenticationError) {
    console.error('Invalid API key:', err.statusCode)
  } else if (err instanceof BadRequestError) {
    console.error('Invalid request:', err.message)
  } else if (err instanceof MacrosFoodError) {
    console.error('API error:', err.statusCode, err.message)
  }
}
```

## Links

- Web App: https://macros.food
- Developer Portal & Live Sandbox: https://macros.food/developers
- Methodology, National Lab Sources & Licenses: https://macros.food/methodology
- Verified Nutrition Changelog: https://macros.food/changelog
- Open Companion Repository (SDKs, MCP Manifests & Issue Tracker): https://github.com/ithi663/macros-food-open
- OpenAPI 3.1 Spec: https://api.macros.food/openapi.json
- Public Streamable HTTP MCP Endpoint (8 tools, keyless: `search_food`, `parse_meal`, `resolve_meal`, `lookup_barcode`, `convert_portion`, `compare_foods`, `find_alternatives`, `calculate_recipe`): `https://api.macros.food/mcp`
- Optional Private Diary MCP Endpoint (6 tools, OAuth 2.1 PKCE): `https://api.macros.food/me/mcp`

## License

MIT
