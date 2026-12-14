import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { diagnose } from '../src/worker.js'
import { verifyReader } from '../src/verify.js'
import { prepareWith, PreparationError } from '../src/prepare.js'
import { mcpReader } from '../src/extensions.js'
import { modelWith } from '../src/model.js'
import demo from '../examples/plugin.js'

const rows = readFileSync(new URL('../examples/samples.jsonl', import.meta.url), 'utf8').trim().split(/\r?\n/).map(JSON.parse)
const check = (name = 'read_trace', target = 'tool') => ({
  name, arguments: { target, question: '是否调用音量工具', if_yes: '查调用方', if_no: '核实端侧' }
})
function submit(evidence) {
  const findings = evidence ? [{ id: 'a', label: '测试', fact: '已执行', impact: 'supported', evidence: [evidence] }] : []
  return { name: 'submit_report', arguments: { findings, links: [], roots: evidence ? ['a'] : [], gaps: evidence ? [] : ['不足'], suggestions: [] } }
}
const scripted = (...steps) => ({ ...demo, choose: () => steps.shift() })

test('same symptom, different paths, missing upstream and isolated sessions', async () => {
  const results = await Promise.all(rows.map(row => diagnose(row, demo)))
  assert.deepEqual(results.map(r => r.report.roots), [['intent'], ['tool'], []])
  assert.deepEqual(results.map(r => r.history.length), [3, 2, 3])
  assert.deepEqual(results.map(r => r.report.links.length), [2, 0, 1])
  assert.equal(results[2].history[2].result.status, 'missing')
  assert.ok(results[2].report.gaps.length)
  for (const result of results) {
    assert.equal(result.status, 'submitted')
    assert.ok(result.history[0].result.locator.startsWith(result.snapshot))
  }
})

test('reader contract can be checked without the model', async () => {
  const info = await verifyReader(demo.prepare, rows[0], 'tool')
  assert.equal(info.locator, 'demo-v1-case-1#/tool')
})

test('model receives no source locations or undeclared metadata, basic has two tools', async () => {
  const plugin = { ...demo, choose(request) {
    assert.doesNotMatch(JSON.stringify(request), /example.invalid|synthetic\/|private_key/)
    assert.deepEqual(request.tools.map(t => t.name).sort(), ['read_trace', 'submit_report'])
    return demo.choose(request)
  } }
  assert.equal((await diagnose({ ...rows[1], secret: 'private_key' }, plugin)).status, 'submitted')
})

test('reference rejection and correction inside the same DSH session', async () => {
  const result = await diagnose(rows[0], scripted(check(), submit('E99'), submit('E1')))
  assert.equal(result.corrections.length, 1)
  assert.equal(result.status, 'submitted')
  assert.equal(result.turns, 3)
})

test('reference tools are hidden in basic and cannot prove a finding in deep', async () => {
  const skill = check('read_skill', 'display-v1')
  const denied = await diagnose(rows[0], scripted(skill))
  assert.equal(denied.status, 'model_error')
  assert.equal(denied.history.length, 0)
  const result = await diagnose(rows[0], scripted(skill, submit('R1'), submit()), { level: 'deep' })
  assert.equal(result.history[0].result.id, 'R1')
  assert.equal(result.corrections.length, 1)
  assert.deepEqual(result.report.roots, [])
})

test('tool response without locator cannot be cited', async () => {
  const plugin = { ...scripted(check(), submit('E1'), submit()), async prepare(row, signal) {
    return { ...await demo.prepare(row, signal), read: () => ({ status: 'ok', value: 'unverified' }) }
  } }
  const result = await diagnose(rows[0], plugin)
  assert.equal(result.history[0].result.status, 'unavailable')
  assert.equal(result.corrections.length, 1)
})

test('unknown view is never delegated and malformed checks do not read', async () => {
  const bad = check()
  delete bad.arguments.if_yes
  const result = await diagnose(rows[0], scripted(bad, check('read_trace', 'unknown'), submit()))
  assert.equal(result.history.length, 1)
  assert.equal(result.history[0].result.status, 'unavailable')
  assert.equal(result.turns, 3)
})

test('cycles and unsupported roots are rejected', async () => {
  const cycle = submit('E1')
  cycle.arguments.links.push({ from: 'a', to: 'a', mechanism: 'invalid', evidence: ['E1'] })
  const uncertain = submit('E1')
  uncertain.arguments.findings[0].impact = 'uncertain'
  const result = await diagnose(rows[0], scripted(check(), cycle, uncertain, submit()))
  assert.equal(result.corrections.length, 2)
  assert.deepEqual(result.report.roots, [])
})

test('read cap reserves a submission and invalid final answer fails closed', async () => {
  const limited = await diagnose(rows[0], demo, { limits: { reads: 1 } })
  assert.equal(limited.status, 'submitted')
  assert.equal(limited.history.length, 1)
  assert.deepEqual(limited.report.roots, [])
  assert.ok(limited.report.gaps.length)
  const invalid = await diagnose(rows[0], scripted(submit('E1')), { limits: { turns: 1 } })
  assert.equal(invalid.status, 'incomplete')
  assert.ok(invalid.report.gaps.length)
})

test('path preferred, URL fallback only on no local source, mismatch never calls model', async () => {
  let downloads = 0, calls = 0
  const prepare = prepareWith({
    local: path => path === 'missing' ? undefined : path,
    download: () => { downloads++; return 'synthetic/1' },
    verifyAndOpen(row, source, signal) {
      if (source !== 'synthetic/1') throw new PreparationError('mismatch')
      return demo.prepare({ ...row, dm_log_path: source }, signal)
    }
  })
  const plugin = { ...demo, prepare, choose(request) { calls++; return demo.choose(request) } }
  assert.equal((await diagnose({ ...rows[0], dm_log_path: 'bad' }, plugin)).reason, 'mismatch')
  assert.equal(calls, 0)
  assert.equal((await diagnose(rows[0], plugin)).status, 'submitted')
  assert.equal(downloads, 0)
  assert.equal((await diagnose({ ...rows[0], dm_log_path: 'missing' }, plugin)).status, 'submitted')
  assert.equal(downloads, 1)
})

test('timeout releases the trace, plugin exceptions never enter evidence', async () => {
  let closed = false
  const plugin = { ...demo, async prepare(row, signal) {
    return { ...await demo.prepare(row, signal), close() { closed = true } }
  }, choose: () => new Promise(() => {}) }
  assert.equal((await diagnose(rows[0], plugin, { limits: { timeoutMs: 80 } })).status, 'timeout')
  assert.equal(closed, true)
  const failure = await diagnose(rows[1], { ...demo, prepare() { throw Error('secret') } })
  assert.equal(failure.status, 'prepare_error')
  assert.doesNotMatch(JSON.stringify(failure), /secret/)
})

test('MCP wrapper binds the allowlisted method, passes target and signal', async () => {
  let seen
  const ext = mcpReader({ name: 'rules', description: '规则', method: 'lookup',
    client: { callTool(request, _, options) { seen = request; options.signal.throwIfAborted(); return { value: 'rule' } } },
    decode: reply => ({ status: 'ok', value: reply.value, locator: 'ref1', truncated: false, redacted: false })
  })
  const plugin = { ...scripted(check('rules', 'display'), submit()), async prepare(row, signal) {
    return { ...await demo.prepare(row, signal), extensions: [ext] }
  } }
  const result = await diagnose(rows[1], plugin, { level: 'deep' })
  assert.deepEqual(seen, { name: 'lookup', arguments: { target: 'display' } })
  assert.equal(result.history[0].result.id, 'R1')
})

test('optional model bridge sends projected messages and only one action', async () => {
  const choose = modelWith(async ({ messages, tools, parallel_tool_calls }, signal) => {
    signal.throwIfAborted()
    assert.equal(parallel_tool_calls, false)
    const choice = await demo.choose({ messages, tools: tools.map(t => t.function) })
    return { choices: [{ message: { tool_calls: [{ function: { name: choice.name, arguments: JSON.stringify(choice.arguments) } }] } }] }
  })
  assert.deepEqual((await diagnose(rows[1], { ...demo, choose })).report.roots, ['tool'])
})

test('JSONL batch emits one output per nonempty line and continues after bad input', () => {
  const run = spawnSync(process.execPath, ['cli.js', 'test/mixed.jsonl', 'examples/plugin.js'], { encoding: 'utf8' })
  assert.equal(run.status, 1)
  const records = run.stdout.trim().split('\n').map(JSON.parse)
  assert.deepEqual(records.map(r => r.status), ['invalid_row', 'prepare_error', 'submitted'])
})

test('neutral reference changes the check order but not the trace-backed finding', async () => {
  const result = await diagnose(rows[0], scripted(check('read_skill', 'display-v1'), check(), submit('E2')), { level: 'deep' })
  assert.equal(result.status, 'submitted')
  assert.deepEqual(result.history.map(x => x.result.id), ['R1', 'E2'])
  assert.deepEqual(result.report.findings[0].evidence, ['E2'])
})

test('access denial never downloads and duplicate views prevent model invocation', async () => {
  let called = false
  const prepare = prepareWith({
    local() { throw new PreparationError('access_denied') },
    download() { called = true }
  })
  assert.equal((await diagnose(rows[0], { ...demo, prepare })).reason, 'access_denied')
  const plugin = {
    version: '1.0', choose() { called = true },
    async prepare(row, signal) {
      const p = await demo.prepare(row, signal)
      p.views.push(p.views[0])
      return p
    }
  }
  assert.equal((await diagnose(rows[0], plugin)).status, 'prepare_error')
  assert.equal(called, false)
})
