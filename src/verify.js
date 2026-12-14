import assert from 'node:assert/strict'
import { Catalog, Observation, Row } from './contracts.js'

// Smoke check only. Supply a synthetic fixture and one known-readable view.
export async function verifyReader(prepare, input, target, signal = AbortSignal.timeout(10000)) {
  const row = Row.parse(input)
  const prepared = await prepare(row, signal)
  try {
    const { snapshot, views } = Catalog.parse(prepared)
    assert(views.some(view => view.id === target), 'target must be in the catalog')
    const first = Observation.parse(await prepared.read(target, signal))
    assert.equal(first.status, 'ok', 'fixture view should be readable')
    const second = Observation.parse(await prepared.read(target, signal))
    assert.deepEqual(second, first, 'same snapshot should reproduce the observation')
    return { snapshot, target, locator: first.locator }
  } finally {
    await prepared.close?.()
  }
}
