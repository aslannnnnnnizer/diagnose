// Observe original results before the headless JSON and model-context limits.
// Only the trusted profile can assign a source category or a visible argument.
import { appendFileSync } from 'node:fs'
import { createUserMessage } from '@deepseek-ai/dsh-llm'
import { checkPrefix, registerTools } from './tools.ts'
import { declarationTool, InvestigationDeclarations, policyDenial, reportTool } from './declarations.ts'
import type { InvestigationRole } from './declarations.ts'

declare module '@deepseek-ai/dsh-llm' {
  interface MessageSourceMap {
    'diagnose-pending-assessments': { kind: 'diagnose-pending-assessments' }
  }
}
export function monitor(settings) {
  return {name:'diagnosis',inject:['tools','agents'],apply(ctx) {
    let step=0
    let refreshReferences=false
    const skills = new Map<string, string>()
    const pruneOrigins = new Set<number>()
    const corrections = new Set<string>()
    const emit = (message: object) => process.stdout.write(JSON.stringify(message)+'\n')
    const source = tool => settings.servers.find(s=>tool.startsWith('mcp__'+s.serverName+'__'))
    const toolPolicy = tool => settings.sources[source(tool)?.serverName]
    const role = (tool: string): InvestigationRole => tool === declarationTool ? 'declaration' : tool === reportTool ? 'report'
      : toolPolicy(tool)?.kind === 'execution' ? 'execution' : 'reference'
    const mode = settings.declarations
    const declarations = mode === 'observe' || mode === 'enforce' ? new InvestigationDeclarations(mode, emit) : undefined
    let unregisterDeclaration: (() => void) | undefined
    const checkMarker = (callId: string) => checkPrefix + (declarations?.reference(callId) ?? callId)
    const callRecord = exec => {
      const tool = exec.name
      const policy = toolPolicy(tool)
      const args = Object.fromEntries(Object.entries(exec.arguments ?? {}).filter(([key]) =>
        policy?.visibleArgs?.includes(key) || tool === 'skill' && key === 'name' ||
        tool === 'read_skill_resource' && ['skill','path','offset'].includes(key)))
      return {step, tool, callId:exec.callId, args, kind:policy?.kind ?? 'rule',
        order:declarations?.order(exec.callId)}
    }
    const recordObservation = (record: {callId: string; phase: 'started' | 'finished'}) => {
      appendFileSync('observations.jsonl',JSON.stringify(record)+'\n',{encoding:'utf8',mode:0o600})
      emit({type:'observation',callId:record.callId,phase:record.phase})
    }
    if (declarations) {
      ctx.on('tools/pre-execute', async (exec, next) => {
        const question = (exec.arguments as {question?: unknown} | undefined)?.question
        const reason = declarations.check(exec.callId, role(exec.name), question)
        return reason ? { kind: 'deny', reason, info: { name: 'InvestigationDeclarationError', code: policyDenial } } : next()
      })
    }
    registerTools(ctx, settings, skills, (callId, message) => {
      corrections.add(callId)
      emit({type:'correction', message})
    })
    ctx.on('session/event',(_session,event)=>{
      if (declarations && event.type === 'assistant/message') {
        const calls = event.data.message.content.filter(block => block.type === 'tool-call')
        declarations.begin(event.data.step, calls.map(({id, name}) => ({id, role:role(name)})))
      }
      // Update the tool registry after the whole step settles, before DSH captures the next tool list.
      if (declarations && event.type === 'step/end') {
        if (declarations.hasPending() && !unregisterDeclaration) {
          unregisterDeclaration = ctx.tools.register(declarations.tool())
        } else if (!declarations.hasPending() && unregisterDeclaration) {
          unregisterDeclaration()
          unregisterDeclaration = undefined
        }
      }
      if (event.type === 'compaction/prune') {
        for (const origin of event.data.shadowedSeqs) pruneOrigins.add(origin)
      }
      if (event.type === 'tool/result' && event.surfaceOp?.op === 'replace' &&
          event.sourceEventSeqs?.some(origin => pruneOrigins.delete(origin))) {
        emit({type:'pruned', callId:event.data.message.source.callId, step, seq:event.seq, time:event.time})
      }
      if (['compaction/prune','compaction/summary'].includes(event.type)) {
        emit({type:'checkpoint',phase:event.type})
        refreshReferences=true
      }
    })
    ctx.on('agent/pre-step',async (event,next)=>{
      if(event.step>settings.steps) {
        process.stdout.write('{"type":"budget"}\n')
        return {kind:'reject'}
      }
      step=event.step
      const decision = await next()
      if (!refreshReferences || decision.kind !== 'enter') return decision
      refreshReferences = false
      const callIds = declarations?.pendingAfterCompaction()
      if (!callIds?.length) return decision
      const reminder = createUserMessage({
        source: { kind: 'diagnose-pending-assessments' },
        content: [{type:'text', text:'如形成新判断，可引用下列尚未记录判断的检查编号。缺少支持材料时请如实说明。\n待判断取证调用号 '+callIds.join(' ')}],
      })
      return {...decision, messages:[...decision.messages, reminder]}
    },{prepend:true})
    ctx.on('tools/execute', async (exec, next) => {
      if (exec.name !== declarationTool && exec.name !== reportTool) {
        recordObservation({...callRecord(exec), phase:'started'})
      }
      return next()
    })
    ctx.on('tools/post-execute', async (exec,result,next) => {
      const decision = await next()
      if (decision.kind !== 'accept' || 'value' in decision || exec.name === declarationTool || exec.name === reportTool ||
          (!declarations && !source(exec.name))) return decision
      return {...decision, content: [...decision.content ?? result.content, {type:'text', text:checkMarker(exec.callId)}]}
    })
    ctx.on('tools/result',(exec,result)=>{
      const tool=exec.name
      const blocked = result.error?.info?.code === policyDenial ? result.error.message : undefined
      if (tool === reportTool) {
        if (!result.isError && result.concludesTurn) emit({type:'report_accepted', ...result.value})
        else if (result.isError && result.error?.info?.code !== 'ABORTED' && result.error?.info?.code !== 'ABORTED_BEFORE_DISPATCH' &&
          !exec.signal.aborted && !blocked && !corrections.has(exec.callId)) {
          emit({type:'correction', message:'报告工具调用未通过，请检查 report 参数及其字段'})
        }
        corrections.delete(exec.callId)
        return
      }
      if (tool === declarationTool) return
      if (tool === 'skill' && !result.isError && result.value?.resourceBase?.kind === 'directory' && !result.value.resourceBase.host) {
        skills.set(result.value.name, result.value.resourceBase.path)
      }
      const policy=toolPolicy(tool)
      let observation
      if(policy && !result.isError){
        const text=result.content.filter(b=>b.type==='text'&&b.text!==checkMarker(exec.callId)).map(b=>b.text).join('')
        try {observation=result.value?.structuredContent??JSON.parse(text)} catch {}
      }
      const record={...callRecord(exec),phase:'finished' as const,error:result.isError,blocked,
        observation:observation&&typeof observation==='object'?{
          status:observation.status,id:observation.id,snapshot:observation.snapshot,value:observation.value,
          locator:observation.locator,reason:observation.reason,redacted:observation.redacted,truncated:observation.truncated
        }:undefined}
      const evidenceId = policy?.kind === 'execution' && observation?.snapshot === settings.snapshot &&
        observation?.status === 'ok' && typeof observation?.id === 'string' && /^[A-Za-z0-9_.-]{1,128}$/.test(observation.id) &&
        typeof observation.locator === 'string' && observation.locator.trim() && observation.value != null &&
        observation.value !== '' && !(Array.isArray(observation.value) && !observation.value.length) &&
        !(typeof observation.value === 'object' && !Object.keys(observation.value).length) &&
        typeof observation.truncated === 'boolean' && typeof observation.redacted === 'boolean' ? observation.id : undefined
      if (!blocked && declarations) {
        declarations.complete(exec.callId, evidenceId, policy?.kind === 'execution')
        // Some native failures settle before post-execute and have no check marker.
        if (policy?.kind === 'execution' && !result.content.some(b=>b.type==='text'&&b.text===checkMarker(exec.callId))) {
          refreshReferences=true
        }
      }
      recordObservation(record)
    })
  }}
}
