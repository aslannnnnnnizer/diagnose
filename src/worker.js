import { VERSION, Row, Catalog, Limits, Extension, Observation, validateReport } from './contracts.js'
import { reason } from './prepare.js'
import { investigate } from './harness.js'

const budgets = {
  basic: { reads: 6, turns: 9, timeoutMs: 90000 },
  deep: { reads: 14, turns: 18, timeoutMs: 240000 }
}

function bounded(signal, task) {
  signal.throwIfAborted()
  return new Promise((resolve, reject) => {
    const cancel = () => reject(signal.reason)
    signal.addEventListener('abort', cancel, { once: true })
    Promise.resolve(task).then(resolve, reject).finally(() => signal.removeEventListener('abort', cancel))
  })
}

class Investigation {
  turns = 0
  history = []
  corrections = []
  constructor(plugin, limits, signal, catalog) {
    this.choose = plugin.choose.bind(plugin)
    this.limits = limits
    this.signal = signal
    this.catalog = catalog
  }

  get remaining() { return this.limits.reads - this.history.length }
  wait(task) { return bounded(this.signal, task) }

  async check(reader, check, toolSignal) {
    if (!this.remaining || this.signal.aborted) return { error: '取证已结束，请提交' }
    const trace = reader.name === 'read_trace'
    let result
    if (trace && !this.catalog.views.some(v => v.id === check.target)) {
      result = { status: 'unavailable', reason: '目标不在视图目录中' }
    } else {
      try {
        const signal = AbortSignal.any([this.signal, toolSignal].filter(Boolean))
        const raw = await this.wait(reader.read(check.target, signal))
        const observation = Observation.safeParse(raw)
        result = observation.success ? observation.data : { status: 'unavailable', reason: '返回格式或长度不符合契约' }
      } catch {
        result = { status: 'unavailable', reason: this.signal.aborted ? '超时' : '读取失败' }
      }
    }
    if (result.status === 'ok') result.id = (trace ? 'E' : 'R') + (this.history.length + 1)
    this.history.push({ tool: reader.name, check, result })
    return { ...result, remaining: this.remaining }
  }

  submit(report) {
    const error = validateReport(report, this.history)
    if (error) {
      this.corrections.push(error)
      return { error }
    }
    this.report = report
    return { accepted: true }
  }
}

export async function diagnose(raw, plugin, { level = 'basic', limits = {} } = {}) {
  if (plugin?.version !== VERSION || typeof plugin.prepare !== 'function' || typeof plugin.choose !== 'function')
    throw Error('需要 v1.0 插件，包含 prepare 和 choose')
  if (!Object.hasOwn(budgets, level)) throw Error('未知调查等级')
  const budget = Limits.parse({ ...budgets[level], ...limits })
  const parsed = Row.safeParse(raw)
  if (!parsed.success) return { version: VERSION, status: 'invalid_row', fields: parsed.error.issues.map(i => i.path.join('.')) }
  const { id, query, verdict } = parsed.data
  const base = { version: VERSION, id, level }
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), budget.timeoutMs)
  const { signal } = controller
  let prepared, run, outcome
  try {
    const opening = Promise.resolve(plugin.prepare(parsed.data, signal))
    try {
      prepared = await bounded(signal, opening)
    } catch (error) {
      if (signal.aborted) opening.then(late => late?.close?.()).catch(() => {})
      throw error
    }
    const catalog = Catalog.parse(prepared)
    if (typeof prepared.read !== 'function') throw Error('missing reader')
    const readers = [{ name: 'read_trace', description: '读取当前快照的一项视图。target 填视图 ID。', read: prepared.read.bind(prepared) }]
    if (level === 'deep') {
      const names = new Set(['read_trace', 'submit_report'])
      for (const ext of prepared.extensions ?? []) {
        const { name, description } = Extension.parse(ext)
        if (names.has(name) || typeof ext.read !== 'function') throw Error('invalid extension')
        names.add(name)
        readers.push({ name, description, read: ext.read.bind(ext) })
      }
    }
    run = new Investigation(plugin, budget, signal, catalog)
    await investigate(run, { query, verdict, ...catalog }, readers)
    const status = signal.aborted ? 'timeout' : run.failure ?? (run.report ? 'submitted' : 'incomplete')
    return outcome = {
      ...base, snapshot: catalog.snapshot, status, turns: run.turns,
      history: run.history, corrections: run.corrections,
      report: status === 'submitted' ? run.report : {
        findings: [], links: [], roots: [], suggestions: [],
        gaps: ['未取得有效报告，保留取证记录供复查。状态为 ' + status]
      }
    }
  } catch (error) {
    if (signal.aborted) return outcome = { ...base, status: 'timeout' }
    if (run) return outcome = { ...base, status: 'worker_error', history: run.history }
    return outcome = { ...base, status: 'prepare_error', reason: reason(error) }
  } finally {
    clearTimeout(timer)
    controller.abort()
    if (prepared?.close) {
      const cleanup = new AbortController()
      const stop = setTimeout(() => cleanup.abort(), 5000)
      try { await bounded(cleanup.signal, prepared.close()) }
      catch { outcome.cleanupFailed = true }
      finally { clearTimeout(stop) }
    }
  }
}
