import { Context } from '@deepseek-ai/cordis'
import Llm, { LlmAdapter, createUserMessage } from '@deepseek-ai/dsh-llm'
import AgentRegistry from '@deepseek-ai/dsh-agent'
import AgentLoop from '@deepseek-ai/dsh-agent-loop'
import SessionStore from '@deepseek-ai/dsh-session-store'
import SessionData from '@deepseek-ai/dsh-session-data-persisted'
import Projections from '@deepseek-ai/dsh-session-projection'
import SystemPrompt from '@deepseek-ai/dsh-system-prompt'
import Tools, { defineTool } from '@deepseek-ai/dsh-tools'
import * as NativeTools from '@deepseek-ai/dsh-tool-registry-native'
import { z } from 'zod'
import { Check, Decision, Report } from './contracts.js'
import { prompt } from './prompt.js'

// Translate only the subset of Zod used in the two model-facing contracts.
// Runtime validation remains authoritative for lengths, IDs and refinements.
function parameter(node) {
  const spec = { type: node.type, required: true }
  if (node.enum) spec.enum = node.enum
  if (node.type === 'array') {
    const { required, ...items } = parameter(node.items)
    spec.items = items
  }
  if (node.type === 'object') {
    spec.properties = Object.fromEntries(Object.entries(node.properties).map(([k, v]) => [k, parameter(v)]))
    spec.additionalProperties = false
  }
  return spec
}

function register(ctx, name, description, schema, execute) {
  ctx.tools.register(defineTool({
    name, description, parameters: parameter(z.toJSONSchema(schema)).properties,
    output: {
      schema: { type: 'json' },
      render: (_, result) => [{ type: 'text', text: JSON.stringify(result) }]
    },
    async execute(args, exec) {
      const parsed = schema.safeParse(args)
      if (!parsed.success) return { error: '参数无效', fields: parsed.error.issues.map(i => i.path.join('.')) }
      return execute(parsed.data, exec.signal)
    }
  }))
}

// Keep DSH session metadata and internal reasoning out of the plugin contract.
function project({ role, content, toolCallId }) {
  const message = { role, content: content.filter(b => b.type === 'text').map(b => b.text).join('\n') }
  if (role === 'tool') message.tool_call_id = toolCallId
  if (role === 'assistant') {
    message.tool_calls = content.filter(b => b.type === 'tool-call').map(b => ({
      id: b.id, type: 'function', function: { name: b.name, arguments: b.arguments }
    }))
  }
  return message
}

class Model extends LlmAdapter {
  constructor(run) {
    super()
    this.run = run
  }

  async resolveModel(provider, id) { return { provider, id, name: id } }

  async *stream(options) {
    const run = this.run
    if (!run.report && run.turns < run.limits.turns && !run.signal.aborted) {
      run.turns++
      const final = run.remaining === 0 || run.turns === run.limits.turns
      const tools = options.tools.filter(t => !final || t.name === 'submit_report')
        .map(({ name, description, parameters }) => ({ name, description, parameters }))
      const messages = options.messages.map(project)
      messages[0].content += '\n剩余取证次数 ' + run.remaining + (final ? '。本轮只能提交报告。' : '')
      try {
        const raw = await run.wait(run.choose({ messages, tools }, AbortSignal.any([run.signal, options.signal].filter(Boolean))))
        const action = Decision.parse(raw)
        if (!tools.some(tool => tool.name === action.name)) throw Error('unavailable tool')
        const id = 'call_' + run.turns
        const args = JSON.stringify(action.arguments)
        if (args.length > 64000) throw Error('oversized action')
        yield { type: 'block-start', index: 0, blockType: 'tool-call' }
        yield { type: 'tool-call-delta', index: 0, id, name: action.name, argumentsDelta: args }
        yield { type: 'block-end', index: 0, block: { type: 'tool-call', id, name: action.name, arguments: args } }
        yield { type: 'finish', reason: { kind: 'tool-calls' } }
        return
      } catch {
        run.failure = run.signal.aborted ? 'timeout' : 'model_error'
      }
    }
    // DSH normally asks for another generation after a tool. A validated
    // submission is terminal, so acknowledge locally without a paid model call.
    const text = run.report ? 'submitted' : 'stopped'
    yield { type: 'block-start', index: 0, blockType: 'text' }
    yield { type: 'text-delta', index: 0, text }
    yield { type: 'block-end', index: 0, block: { type: 'text', text } }
    yield { type: 'finish', reason: { kind: 'stop' } }
  }
}

export async function investigate(run, input, readers) {
  const ctx = new Context()
  try {
    for (const plugin of [Llm, SessionStore, SessionData, Projections]) await ctx.plugin(plugin)
    await ctx.plugin(SystemPrompt, { personaPrefix: prompt })
    for (const plugin of [Tools, NativeTools, AgentRegistry]) await ctx.plugin(plugin)
    await ctx.plugin(AgentLoop, { maxParallelToolCalls: 1 })
    ctx.llm.registerAdapter(['internal'], new Model(run))
    for (const reader of readers) {
      register(ctx, reader.name, reader.description, Check, (check, signal) => run.check(reader, check, signal))
    }
    register(ctx, 'submit_report', '提交发现、传播关系、根因、缺口和建议，引用当前样本证据。', Report,
      report => run.submit(report))

    const agent = await ctx.agentLoop.create(crypto.randomUUID(), { provider: 'internal', model: 'diagnose' })
    await new Promise((resolve, reject) => {
      const off = ctx.on('agent/status', ({ agent: subject, status }) => {
        if (subject === agent && status === 'idle') { off(); resolve() }
      })
      try {
        agent.followup(createUserMessage({
          content: [{ type: 'text', text: JSON.stringify(input) }], source: { kind: 'user' }
        }))
      } catch (error) { off(); reject(error) }
    })
  } finally {
    await ctx.fiber.dispose()
  }
}
