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
type Declaration = { intents: Intent[]; assessments: Assessment[] }

const declarationSchema: ToolDefinition['parameters'] = {
  type: 'object',
  properties: {
    intents: { type: 'array', items: {
      type: 'object',
      properties: { calls: { type: 'array', items: { type: 'integer' } }, text: { type: 'string' } },
      required: ['calls', 'text'], additionalProperties: false,
    } },
    assessments: { type: 'array', items: {
      type: 'object',
      properties: {
        callIds: { type: 'array', items: { type: 'string' } },
        evidenceIds: { type: 'array', items: { type: 'string' } },
        text: { type: 'string' },
      },
      required: ['callIds', 'evidenceIds', 'text'], additionalProperties: false,
    } },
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

  constructor(private readonly mode: Mode, private readonly emit: (event: object) => void) {}

  begin(step: number, calls: Call[]) {
    const declarations = calls.filter(call => call.role === 'declaration')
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

  pendingAfterCompaction() {
    return [...this.pending].slice(0, 60)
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
      if (open.length) reason = '请先说明以下已返回检查如何影响判断 '+open.slice(0, 10).join('、')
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
    const invalid = validateJsonSchemaValue(declarationSchema, value)
    if (invalid.length) throw new ToolArgsError(invalid)
    const { intents, assessments } = value as Declaration
    if (intents.length > 30 || assessments.length > 30) {
      throw new ToolArgsError(['intents 和 assessments 各最多 30 条'])
    }
    const issues: string[] = []
    for (const intent of intents) {
      const targets = intent.calls.map(index => round.actions[index - 1])
      if (!intent.text.trim() || intent.text.length > 500 || !targets.length || targets.length > 30 ||
          targets.some(call => !call || call.role === 'report' ||
            round.calls.indexOf(call) <= round.calls.indexOf(round.declaration!))) {
        issues.push('检查来由须关联本轮声明之后的有效调用序号，文本为 1 至 500 字')
        continue
      }
      for (const call of targets) {
        if (round.intents.has(call.id)) issues.push('同一项调用只能关联一条查前理由')
        else round.intents.set(call.id, intent.text.trim())
      }
    }
    for (const assessment of assessments) {
      const evidenceIds = [...new Set(assessment.evidenceIds)]
      const resolved = evidenceIds.map(id => this.evidenceCalls.get(id))
      const callIds = [...new Set([...assessment.callIds, ...resolved])]
      if (!assessment.text.trim() || assessment.text.length > 500 ||
          assessment.callIds.length > 30 || assessment.evidenceIds.length > 30 || !callIds.length ||
          !callIds.every((id): id is string => id !== undefined && round.earlierCalls.has(id))) {
        issues.push('阶段判断须关联本次调查已返回的调用号或有效证据编号，文本为 1 至 500 字')
        continue
      }
      for (const id of callIds) this.pending.delete(id)
      this.emit({ type: 'judgment', step: round.step, callIds, evidenceIds, text: assessment.text.trim() })
    }
    round.accepted = true
    const message = [...new Set(issues)].join('。')
    if (message) this.notice(callId, message)
    return message ? `有效条目已保存。请修正：${message}` : '调查声明已保存。'
  }
}
