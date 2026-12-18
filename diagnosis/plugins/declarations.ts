import { ToolArgsError, validateJsonSchemaValue } from '@deepseek-ai/dsh-tools'
import type { ToolDefinition } from '@deepseek-ai/dsh-tools'

export const declarationTool = 'declare_investigation'
export const reportTool = 'submit_report'
export const policyDenial = 'DIAGNOSE_DECLARATION_REQUIRED'
type Mode = 'observe' | 'enforce'
export type InvestigationRole = 'declaration' | 'execution' | 'report' | 'reference'
type Call = { id: string; role: InvestigationRole }
type Assessment = { callIds: string[]; text: string }
const assessmentSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: {
    callIds: { type: 'array', items: { type: 'string' } },
    text: { type: 'string' },
  },
  required: ['callIds', 'text'], additionalProperties: false,
}

const declarationSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: {
    assessments: { type: 'array', items: assessmentSchema },
  },
  required: ['assessments'], additionalProperties: false,
}

export class InvestigationDeclarations {
  private round?: {
    step: number
    actions: Call[]
    earlierCalls: Set<string>
  }
  private readonly completed = new Map<string, string | undefined>()
  private readonly evidenceCalls = new Map<string, string>()
  private readonly pending = new Set<string>()
  private readonly checkIds = new Map<string, string>()

  constructor(private readonly mode: Mode, private readonly emit: (event: object) => void) {}

  begin(step: number, calls: Call[]) {
    for (const call of calls) {
      if (call.role !== 'declaration' && call.role !== 'report' && !this.checkIds.has(call.id)) {
        this.checkIds.set(call.id, `C${String(this.checkIds.size + 1).padStart(2, '0')}`)
      }
    }
    this.round = {
      step, actions: calls.filter(call => call.role !== 'declaration'),
      earlierCalls: new Set(this.completed.keys()),
    }
  }

  complete(callId: string, evidenceId: string | undefined, execution: boolean) {
    this.completed.set(callId, evidenceId)
    if (evidenceId) this.evidenceCalls.set(evidenceId, callId)
    if (execution) this.pending.add(callId)
  }

  hasPending() {
    return this.pending.size > 0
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

  check(callId: string, role: InvestigationRole, question: unknown): string | undefined {
    if (role !== 'execution' && role !== 'report') return
    const round = this.round
    const mixedReport = role === 'report' && round?.actions.some(call => call.id !== callId)
    let reason: string | undefined
    if (mixedReport) {
      reason = '提交报告时请先处理其他调用，可以同时记录已有判断'
    } else if (role === 'execution' && (typeof question !== 'string' || !question.trim())) {
      reason = '请通过 question 参数说明本次取证目的'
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
      description: '每轮收到新的执行取证结果后优先记录查后判断，尽量覆盖所有尚未判断的检查。每条判断至少关联一项新检查，可合并多项检查；缺失或失败也须说明还无法确认什么。',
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
    if (!round || !this.hasPending()) throw new ToolArgsError(['没有尚待判断的新检查，请继续取证或提交报告'])
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new ToolArgsError(['声明须为包含 assessments 的对象'])
    }
    const input = value as Record<string, unknown>
    const issues: string[] = []
    if (Object.keys(input).some(key => key !== 'assessments')) {
      issues.push('声明只接受 assessments 字段，检查目的请写入取证工具的 question')
    }
    let assessments = input.assessments ?? []
    if (typeof assessments === 'string') {
      try { assessments = JSON.parse(assessments) } catch {}
    }
    if (!Array.isArray(assessments) || assessments.length > 30) {
      throw new ToolArgsError(['assessments 须为最多 30 条的数组'])
    }
    let savedJudgments = 0
    for (const [index, item] of assessments.entries()) {
      // Normalize the old evidenceIds input without advertising a second set of references.
      let candidate = item
      if (item && typeof item === 'object' && Array.isArray(item.evidenceIds) &&
          (item.callIds === undefined || Array.isArray(item.callIds))) {
        const { evidenceIds, ...rest } = item
        candidate = { ...rest, callIds: [...rest.callIds ?? [], ...evidenceIds] }
      }
      const invalid = validateJsonSchemaValue(assessmentSchema, candidate, `assessments[${index}]`)
      if (invalid.length) {
        issues.push(...invalid.slice(0, 3))
        continue
      }
      const assessment = candidate as Assessment
      if (!assessment.text.trim() || assessment.text.length > 500 ||
          assessment.callIds.length > 30) {
        issues.push(`assessments[${index}] 的判断文本须为 1 至 500 字，引用最多 30 项`)
        continue
      }
      const callIds = new Set<string>()
      const invalidRefs: string[] = []
      for (const ref of assessment.callIds) {
        const alias = [...this.checkIds].find(([, shortId]) => shortId === ref)?.[0]
        const native = this.checkIds.has(ref) || this.completed.has(ref) ? ref : undefined
        const candidates = new Set([alias, native, this.evidenceCalls.get(ref)].filter(id => id !== undefined))
        const id = candidates.values().next().value
        if (candidates.size === 1 && id && round.earlierCalls.has(id)) callIds.add(id)
        else invalidRefs.push(ref)
      }
      if (invalidRefs.length || !callIds.size) {
        const available = [...this.pending].filter(id => round.earlierCalls.has(id)).slice(0, 10).map(id => this.reference(id))
        const refs = invalidRefs.slice(0, 5).map(ref => ref.slice(0, 80))
        issues.push(`assessments[${index}] ${refs.length ? `无效引用 ${JSON.stringify(refs)}` : '缺少有效引用'}；待判断检查编号：${available.join('、') || '无'}`)
      }
      if (!callIds.size) continue
      if (![...callIds].some(id => this.pending.has(id))) {
        const available = [...this.pending].filter(id => round.earlierCalls.has(id)).slice(0, 10).map(id => this.reference(id))
        issues.push(`assessments[${index}] 没有关联尚待判断的新检查；待判断检查编号：${available.join('、') || '无'}。请继续取证或提交报告`)
        continue
      }
      for (const id of callIds) this.pending.delete(id)
      const evidenceIds = new Set([...callIds].map(id => this.completed.get(id)).filter(id => id !== undefined))
      this.emit({ type: 'judgment', step: round.step, callIds: [...callIds], evidenceIds: [...evidenceIds], text: assessment.text.trim() })
      savedJudgments++
    }
    const message = [...new Set(issues)].join('。')
    if (!savedJudgments) throw new ToolArgsError([message || '未提供新的判断，请继续取证或提交报告'])
    if (message) this.notice(callId, message)
    return message ? `有效条目已保存。请修正：${message}` : '调查声明已保存。'
  }
}
