import { test } from 'node:test'
import assert from 'node:assert/strict'
import { once } from 'node:events'
import { dashboard } from '../server.js'
import plugin from '../examples/plugin.js'

async function serve(t, options) {
  const server = dashboard(options).listen(0,'127.0.0.1')
  await once(server, 'listening')
  t.after(() => new Promise(resolve => server.close(resolve)))
  const origin = 'http://127.0.0.1:' + server.address().port
  return {
    get: path => fetch(origin + path),
    run: (row, headers = {}) => fetch(origin + '/api/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Diagnose': '1', ...headers },
      body: JSON.stringify({ row, level: 'basic' })
    })
  }
}

test('dashboard runs synthetic cases using the worker and keeps path fields out of reports', async t => {
  const {get, run} = await serve(t)
  const cfg = await (await get('/api/config')).json()
  assert.equal(cfg.synthetic, true)
  assert.equal(cfg.viewer, null)
  assert.equal(cfg.samples.length, 8)
  for (const row of cfg.samples) {
    const report = await (await run(row)).json()
    assert.equal(report.status, 'submitted')
    assert.ok(report.history.length >= 2)
    assert.doesNotMatch(JSON.stringify(report), /dm_log_url|synthetic\//)
    if (row.id === 'case-1') {
      assert.deepEqual(report.report.roots, ['intent'])
      assert.equal(report.report.links.length, 2)
      assert.equal(report.history.at(-1).result.locator, 'demo-v1-case-1#/route')
    }
    if (row.id === 'case-3') assert.deepEqual(report.report.roots, [])
  }
  assert.equal((await (await run({ ...cfg.samples[0], query: 'unrelated' })).json()).status,'prepare_error')
  assert.equal((await (await run(null)).json()).status,'invalid_row')
})

test('no arbitrary filesystem serving, cross-site submission or uploaded viewer configuration', async t => {
  const { get, run } = await serve(t, { plugin, viewer: 'https://logs.example.invalid/view' })
  const cfg = await (await get('/api/config')).json()
  assert.deepEqual(cfg, { synthetic:false, samples:[], viewer:'https://logs.example.invalid/view' })
  assert.equal((await get('/private/plugin.mjs')).status, 404)
  assert.equal((await get('/src/worker.js')).status, 404)
  const page = await get('/')
  assert.match(page.headers.get('content-security-policy'), /frame-src https:\/\/logs.example.invalid/)
  assert.equal(page.headers.get('cache-control'), 'no-store')
  for (const asset of ['/app.js', '/style.css', '/mark.svg']) assert.equal((await get(asset)).status, 200)
  assert.equal((await run({}, { Origin:'https://untrusted.invalid' })).status,403)
  assert.equal((await run({}, { 'X-Diagnose':'0' })).status,415)
  assert.equal((await run({ query:'x'.repeat(1024 * 1024) })).status,413)
  assert.throws(() => dashboard({ viewer:'file:///tmp/log.html' }))
  assert.throws(() => dashboard({ viewer:'http://untrusted.invalid/view' }))
  assert.throws(() => dashboard({ viewer:'https://same.invalid/view', publicOrigin:'https://same.invalid' }))
})
