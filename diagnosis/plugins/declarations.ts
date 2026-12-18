import { ToolArgsError, validateJsonSchemaValue } from '@deepseek-ai/dsh-tools'
import type { ToolDefinition } from '@deepseek-ai/dsh-tools'

export const declarationTool = 'declare_investigation'
export const reportTool = 'submit_report'
export const policyDenial = 'DIAGNOSE_DECLARATION_REQUIRED'
type Mode = 'observe' | 'enforce'
export type InvestigationRole = 'declaration' | 'execution' | 'report' | 'reference'
type Call = { id: string; role: InvestigationRole }
type Intent = { calls: number[]; text: string }
type Assessment = { callIds: string[]; evidenceIds: string[]; text: string }

const intentSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: { calls: { type: 'array', items: { type: 'integer' } }, text: { type: 'string' } },
  required: ['calls', 'text'], additionalProperties: false,
}
const assessmentSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: {
    callIds: { type: 'array', items: { type: 'string' } },
    evidenceIds: { type: 'array', items: { type: 'string' } },
    text: { type: 'string' },
  },
  required: ['callIds', 'evidenceIds', 'text'], additionalProperties: false,
}

const declarationSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: {
    intents: { type: 'array', items: intentSchema },
    assessments: { type: 'array', items: assessmentSchema },
  },
  required: ['intents', 'assessments'], additionalProperties: false,
}

export class InvestigationDeclarations {
  private round?: {
    step: number
    calls: Call[]
    actions: Call[]
    declaration?: Call
    declarationCount: number
    pending: string[]
    earlierCalls: Set<string>
    intents: Map<string, string>
    accepted: boolean
  }
  private readonly completed = new Map<string, string | undefined>()
  private readonly evidenceCalls = new Map<string, string>()
  private readonly pending = new Set<string>()
  private readonly checkIds = new Map<string, string>()

  constructor(private readonly mode: Mode, private readonly emit: (event: object) => void) {}

  begin(step: number, calls: Call[]) {
    const declarations = calls.filter(call => call.role === 'declaration')
    for (const call of calls) {
      if (call.role !== 'declaration' && call.role !== 'report' && !this.checkIds.has(call.id)) {
        this.checkIds.set(call.id, `C${String(this.checkIds.size + 1).padStart(2, '0')}`)
      }
    }
    this.round = {
      step, calls, actions: calls.filter(call => call.role !== 'declaration'),
      declaration: declarations.length === 1 ? declarations[0] : undefined, declarationCount: declarations.length,
      pending: [...this.pending], earlierCalls: new Set(this.completed.keys()), intents: new Map(), accepted: false,
    }
  }

  complete(callId: string, evidenceId: string | undefined, execution: boolean) {
    this.completed.set(callId, evidenceId)
    if (evidenceId) this.evidenceCalls.set(evidenceId, callId)
    if (execution) this.pending.add(callId)
  }

  intent(callId: string) {
    return this.round?.intents.get(callId)
  }

  order(callId: string) {
    const index = this.round?.actions.findIndex(call => call.id === callId)
    return index !== undefined && index >= 0 ? index + 1 : undefined
  }

  reference(callId: string) {
    return this.checkIds.get(callId) ?? callId
  }

  pendingAfterCompaction() {
    return [...this.pending].slice(0, 60).map(id => this.reference(id))
  }

  check(callId: string, role: InvestigationRole): string | undefined {
    if (role !== 'execution' && role !== 'report') return
    const round = this.round
    const mixedReport = role === 'report' && round?.actions.some(call => call.id !== callId)
    let reason: string | undefined
    if (mixedReport) {
      reason = '提交报告须单独与声明同轮，先处理其他调用'
    } else if (!round?.accepted || !round.declaration ||
        round.calls.findIndex(call => call.id === callId) <= round.calls.indexOf(round.declaration)) {
      reason = '请在本轮受管调用之前提交且只提交一次有效的调查声明'
    } else {
      const open = round.pending.filter(id => this.pending.has(id))
      if (open.length) reason = '请先说明以下已返回检查如何影响判断 '+open.slice(0, 10).map(id => this.reference(id)).join('、')
      else if (role === 'execution' && !round.intents.has(callId)) {
        reason = `请补充本轮第 ${this.order(callId)} 项调用的检查理由`
      }
    }
    if (!reason) return
    const blocked = this.mode === 'enforce' || mixedReport === true
    this.notice(callId, reason, blocked)
    return blocked ? reason : undefined
  }

  private notice(callId: string, message: string, blocked = false) {
    this.emit({ type: 'investigation_notice', step: this.round?.step, callId, message, blocked })
  }

  tool(): ToolDefinition {
    return {
      name: declarationTool, host: 'independent',
      description: '在同一回复中先声明取证目的和已有证据的判断，再调用取证工具或提交报告。',
      parameters: declarationSchema,
      output: {
        schema: { type: 'object', properties: { message: { type: 'string' } }, required: ['message'], additionalProperties: false },
        render: (_args, value) => [{ type: 'text', text: (value as { message: string }).message }],
      },
      execute: async (value, exec) => {
        try {
          return { message: this.accept(value, exec.callId) }
        } catch (error) {
          if (error instanceof ToolArgsError) this.notice(exec.callId, error.message)
          throw error
        }
      },
    }
  }

  private accept(value: unknown, callId: string): string {
    const round = this.round
    if (round?.declarationCount !== 1 || round.declaration?.id !== callId || round.accepted) {
      throw new ToolArgsError(['每轮只能调用一次 declare_investigation'])
    }
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new ToolArgsError(['声明须为包含 intents 和 assessments 的对象'])
    }
    const input = value as Record<string, unknown>
    const issues: string[] = []
    if (Object.keys(input).some(key => key !== 'intents' && key !== 'assessments')) {
      issues.push('声明只接受 intents 和 assessments 两个字段')
    }
    const list = (key: 'intents' | 'assessments'): unknown[] => {
      let entries = input[key] ?? []
      if (typeof entries === 'string') {
        try { entries = JSON.parse(entries) } catch {}
      }
      if (!Array.isArray(entries) || entries.length > 30) {
        issues.push(`${key} 须为最多 30 条的数组，空数组写为 []`)
        return []
      }
      return entries
    }
    const intents = list('intents')
    const assessments = list('assessments')
    let savedJudgments = 0
    for (const [index, item] of intents.entries()) {
      const invalid = validateJsonSchemaValue(intentSchema, item, `intents[${index}]`)
      if (invalid.length) {
        issues.push(...invalid.slice(0, 3))
        continue
      }
      const intent = item as Intent
      const targets = intent.calls.map(index => round.actions[index - 1])
      if (!intent.text.trim() || intent.text.length > 500 || !targets.length || targets.length > 30) {
        issues.push(`intents[${index}] 须提供 1 至 30 个调用序号及 1 至 500 字的检查理由`)
        continue
      }
      const invalidCalls = intent.calls.filter((_, i) => !targets[i] || targets[i].role === 'report' ||
        round.calls.indexOf(targets[i]) <= round.calls.indexOf(round.declaration!))
      if (invalidCalls.length) {
        issues.push(`intents[${index}].calls ${JSON.stringify(invalidCalls)} 无效；本轮除声明外共 ${round.actions.length} 个调用，序号从 1 开始，且须在声明后执行，报告调用除外`)
        continue
      }
      for (const call of targets) {
        if (round.intents.has(call.id)) issues.push('同一项调用只能关联一条查前理由')
        else round.intents.set(call.id, intent.text.trim())
      }
    }
    for (const [index, item] of assessments.entries()) {
      const invalid = validateJsonSchemaValue(assessmentSchema, item, `assessments[${index}]`)
      if (invalid.length) {
        issues.push(...invalid.slice(0, 3))
        continue
      }
      const assessment = item as Assessment
      if (!assessment.text.trim() || assessment.text.length > 500 ||
          assessment.callIds.length > 30 || assessment.evidenceIds.length > 30) {
        issues.push(`assessments[${index}] 的判断文本须为 1 至 500 字，每种引用最多 30 项`)
        continue
      }
      const callIds = new Set<string>()
      const evidenceIds = new Set<string>()
      const invalidRefs: string[] = []
      for (const ref of assessment.callIds) {
        const alias = [...this.checkIds].find(([, shortId]) => shortId === ref)?.[0]
        const id = alias ?? ref
        const ambiguous = id !== ref && round.earlierCalls.has(ref)
        if (round.earlierCalls.has(id) && !ambiguous) callIds.add(id)
        else invalidRefs.push(ref)
      }
      for (const ref of assessment.evidenceIds) {
        const id = this.evidenceCalls.get(ref)
        if (id && round.earlierCalls.has(id)) {
          evidenceIds.add(ref)
          callIds.add(id)
        } else invalidRefs.push(ref)
      }
      if (invalidRefs.length || !callIds.size) {
        const available = [...new Set([...round.pending, ...round.earlierCalls])].slice(0, 10).map(id => this.reference(id))
        const refs = invalidRefs.slice(0, 5).map(ref => ref.slice(0, 80))
        issues.push(`assessments[${index}] ${refs.length ? `无效引用 ${JSON.stringify(refs)}` : '缺少有效引用'}；已返回检查编号：${available.join('、') || '无'}，也可引用有效证据编号`)
      }
      if (!callIds.size) continue
      for (const id of callIds) this.pending.delete(id)
      this.emit({ type: 'judgment', step: round.step, callIds: [...callIds], evidenceIds: [...evidenceIds], text: assessment.text.trim() })
      savedJudgments++
    }
    const message = [...new Set(issues)].join('。')
    if (message && !round.intents.size && !savedJudgments) throw new ToolArgsError([message])
    round.accepted = true
    if (message) this.notice(callId, message)
    return message ? `有效条目已保存。请修正：${message}` : '调查声明已保存。'
  }
}
