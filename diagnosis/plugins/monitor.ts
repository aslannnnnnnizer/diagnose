// Observe original results before the headless JSON and model-context limits.
// Only the trusted profile can assign a source category or a visible argument.
import { appendFileSync } from 'node:fs'
import { checkPrefix, registerTools } from './tools.ts'
export function monitor(settings) {
  return {name:'diagnosis',inject:['tools','agents'],apply(ctx) {
    let step=0
    const checks = new Map<string, string | undefined>()
    const skills = new Map<string, string>()
    const pruneOrigins = new Set<number>()
    const corrections = new Set<string>()
    const emit = (message: object) => process.stdout.write(JSON.stringify(message)+'\n')
    const source = tool => settings.servers.find(s=>tool.startsWith('mcp__'+s.serverName+'__'))
    registerTools(ctx, settings, checks, skills, (callId, message) => {
      corrections.add(callId)
      emit({type:'correction', message})
    })
    ctx.on('session/event',(_session,event)=>{
      if (event.type === 'compaction/prune') {
        for (const origin of event.data.shadowedSeqs) pruneOrigins.add(origin)
      }
      if (event.type === 'tool/result' && event.surfaceOp?.op === 'replace' &&
          event.sourceEventSeqs?.some(origin => pruneOrigins.delete(origin))) {
        emit({type:'pruned', callId:event.data.message.source.callId, step, seq:event.seq, time:event.time})
      }
      if (['compaction/prune','compaction/summary'].includes(event.type)) {
        emit({type:'checkpoint',phase:event.type})
      }
    })
    ctx.on('agent/pre-step',async (event,next)=>{
      if(event.step>settings.steps) {
        process.stdout.write('{"type":"budget"}\n')
        return {kind:'reject'}
      }
      step=event.step
      return next()
    },{prepend:true})
    ctx.on('tools/post-execute', async (exec,result,next) => {
      const decision = await next()
      if (decision.kind !== 'accept' || 'value' in decision || !source(exec.name)) return decision
      return {...decision, content: [...decision.content ?? result.content, {type:'text', text:`${checkPrefix}${exec.callId}`}]}
    })
    ctx.on('tools/result',(exec,result)=>{
      const tool=exec.name
      if (tool === 'submit_report') {
        if (!result.isError && result.concludesTurn) emit({type:'report_accepted', ...result.value})
        else if (result.isError && result.error?.info?.code !== 'ABORTED' && result.error?.info?.code !== 'ABORTED_BEFORE_DISPATCH' &&
          !exec.signal.aborted && !corrections.has(exec.callId)) {
          emit({type:'correction', message:'报告工具调用未通过，请检查 report 参数及其字段'})
        }
        corrections.delete(exec.callId)
        return
      }
      if (tool === 'record_judgment') {
        if (!result.isError) emit({type:'judgment', step, ...result.value})
        return
      }
      if (tool === 'skill' && !result.isError && result.value?.resourceBase?.kind === 'directory' && !result.value.resourceBase.host) {
        skills.set(result.value.name, result.value.resourceBase.path)
      }
      const server=source(tool)
      const policy=settings.sources[server?.serverName]
      const args=Object.fromEntries(Object.entries(exec.arguments??{}).filter(([k])=>policy?.visibleArgs?.includes(k)||
        tool==='skill'&&k==='name'||tool==='read_skill_resource'&&['skill','path','offset'].includes(k)))
      let observation
      if(policy && !result.isError){
        const text=result.content.filter(b=>b.type==='text'&&!b.text.startsWith(checkPrefix+exec.callId)).map(b=>b.text).join('')
        try {observation=result.value?.structuredContent??JSON.parse(text)} catch {}
      }
      const record={step,tool,callId:exec.callId,args,kind:policy?.kind??'rule',error:result.isError,
        observation:observation&&typeof observation==='object'?{
          status:observation.status,id:observation.id,snapshot:observation.snapshot,value:observation.value,
          locator:observation.locator,reason:observation.reason,redacted:observation.redacted,truncated:observation.truncated
        }:undefined}
      appendFileSync('observations.jsonl',JSON.stringify(record)+'\n',{encoding:'utf8',mode:0o600})
      checks.set(exec.callId, policy?.kind === 'execution' && observation?.snapshot === settings.snapshot &&
        observation?.status === 'ok' && typeof observation?.id === 'string' && /^[A-Za-z0-9_.-]{1,128}$/.test(observation.id) &&
        typeof observation.locator === 'string' && observation.locator.trim() && observation.value != null &&
        observation.value !== '' && !(Array.isArray(observation.value) && !observation.value.length) &&
        !(typeof observation.value === 'object' && !Object.keys(observation.value).length) &&
        typeof observation.truncated === 'boolean' && typeof observation.redacted === 'boolean' ? observation.id : undefined)
      emit({type:'observation',callId:exec.callId})
    })
  }}
}
