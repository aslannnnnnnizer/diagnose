// Observe original results before the headless JSON and model-context limits.
// Only the trusted profile can assign a source category or a visible argument.
import { appendFileSync } from 'node:fs'
export function monitor(settings) {
  return {name:'diagnosis',inject:['tools','agents'],apply(ctx) {
    let step=0
    ctx.on('session/event',(_session,event)=>{
      if (['compaction/prune','compaction/summary'].includes(event.type)) {
        process.stdout.write(JSON.stringify({type:'checkpoint',phase:event.type})+'\n')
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
    ctx.on('tools/result',(exec,result)=>{
      const tool=exec.name
      const server=settings.servers.find(s=>tool.startsWith('mcp__'+s.serverName+'__'))
      const policy=settings.sources[server?.serverName]
      const args=Object.fromEntries(Object.entries(exec.arguments??{}).filter(([k])=>policy?.visibleArgs?.includes(k)||tool==='skill'&&k==='name'))
      let observation
      if(policy && !result.isError){
        const text=result.content.filter(b=>b.type==='text').map(b=>b.text).join('')
        try {observation=result.value?.structuredContent??JSON.parse(text)} catch {}
      }
      const record={step,tool,callId:exec.callId,args,kind:policy?.kind??'rule',error:result.isError,
        observation:observation&&typeof observation==='object'?{
          status:observation.status,id:observation.id,snapshot:observation.snapshot,value:observation.value,
          locator:observation.locator,reason:observation.reason,redacted:observation.redacted,truncated:observation.truncated
        }:undefined}
      appendFileSync('observations.jsonl',JSON.stringify(record)+'\n',{encoding:'utf8',mode:0o600})
      process.stdout.write(JSON.stringify({type:'observation',callId:exec.callId})+'\n')
    })
  }}
}
