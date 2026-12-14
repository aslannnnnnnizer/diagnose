import { z } from 'zod'

export const VERSION = '1.0'
const text = z.string().trim().min(1).max(2000)
const id = z.string().regex(/^[a-zA-Z0-9_.-]{1,80}$/)
const list = item => z.array(item).max(64)
const unique = xs => new Set(xs).size === xs.length
export const Row = z.object({
  id: text, query: text, verdict: text,
  dm_log_path: z.string().optional(), dm_log_url: z.string().optional()
}).passthrough()

export const Catalog = z.object({
  snapshot: text,
  views: list(z.strictObject({ id: id, description: text })).min(1)
    .refine(xs => unique(xs.map(x => x.id)), 'duplicate views')
})

export const Check = z.strictObject({
  target: text, question: text,
  if_yes: text, if_no: text
}).refine(x => x.if_yes !== x.if_no, '说明两种结果如何改变判断')

export const Observation = z.discriminatedUnion('status', [
  z.strictObject({
    status: z.literal('ok'), locator: text, value: z.string().trim().min(1).max(8000),
    truncated: z.boolean(), redacted: z.boolean()
  }),
  z.strictObject({ status: z.enum(['missing', 'unavailable']), reason: text })
])

const refs = list(id).min(1)
export const Report = z.strictObject({
  findings: list(z.strictObject({
    id, label: text, fact: text, evidence: refs,
    impact: z.enum(['supported', 'uncertain'])
  })),
  links: list(z.strictObject({ from: id, to: id, mechanism: text, evidence: refs })),
  roots: list(id),
  gaps: list(text),
  suggestions: list(text)
})

export const Decision = z.strictObject({ name: id, arguments: z.record(z.string(), z.unknown()) })
export const Extension = z.object({
  name: z.string().regex(/^[a-z][a-z0-9_]{0,47}$/),
  description: text
})
export const Limits = z.strictObject({
  reads: z.int().min(0).max(64),
  turns: z.int().min(1).max(100),
  timeoutMs: z.int().min(1).max(3600000)
})

// A rule or a historical case can guide a check but cannot prove a fact in this case.
export function validateReport(report, history) {
  const trace = new Set(history.filter(x => x.tool === 'read_trace' && x.result.status === 'ok')
    .map(x => x.result.id))
  const findings = new Map(report.findings.map(f => [f.id, f]))
  if (findings.size !== report.findings.length) return '发现 ID 不能重复'
  if (!report.roots.length && !report.gaps.length) return '没有根因时请填写证据缺口'
  const incoming = new Set()
  const outgoing = new Map()
  for (const item of [...report.findings, ...report.links]) {
    if (!item.evidence.every(ref => trace.has(ref))) return '发现和因果边只能引用本样本已读取的有效 trace 证据'
  }
  for (const { from, to } of report.links) {
    if (!findings.has(from) || !findings.has(to)) return '因果边必须引用已有发现'
    incoming.add(to)
    if (!outgoing.has(from)) outgoing.set(from, [])
    outgoing.get(from).push(to)
  }
  const visiting = new Set(), done = new Set()
  function cycle(node) {
    if (visiting.has(node)) return true
    if (done.has(node)) return false
    visiting.add(node)
    if (outgoing.get(node)?.some(cycle)) return true
    visiting.delete(node)
    done.add(node)
    return false
  }
  if (report.findings.some(f => cycle(f.id))) return '因果边存在环'
  if (!unique(report.roots) || report.roots.some(root =>
    incoming.has(root) || findings.get(root)?.impact !== 'supported'
  )) return '根因必须是已有、影响已获支持且没有已证实上游的发现'
}
