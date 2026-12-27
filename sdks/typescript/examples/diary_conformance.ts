/**
 * Executable conformance example for @macros-food/sdk Private Diary REST API.
 * Run against a staging diary_service instance via:
 *   DIARY_BASE_URL=http://127.0.0.1:8790 DIARY_ACCESS_TOKEN=... node dist/examples/diary_conformance.js
 */
import { ConflictError, DiaryClient } from '../src/index.js'

export async function runDiaryConformance(baseUrl: string, accessToken: string): Promise<void> {
  const client = new DiaryClient({ baseUrl, accessToken })
  const prm = await client.discoverProtectedResource()
  if (typeof prm.resource !== 'string') {
    throw new Error('Missing protected resource metadata')
  }
  const changes = await client.listChanges(0)
  console.log(JSON.stringify({ resource: prm.resource, next_cursor: changes.next_cursor }))
}

if (process.env.DIARY_BASE_URL && process.env.DIARY_ACCESS_TOKEN) {
  runDiaryConformance(process.env.DIARY_BASE_URL, process.env.DIARY_ACCESS_TOKEN).catch((err) => {
    if (err instanceof ConflictError) {
      console.error('Conflict:', err.message)
    } else {
      console.error(err)
    }
    process.exit(1)
  })
}
