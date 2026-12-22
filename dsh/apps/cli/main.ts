/**
 * Diagnose-only launcher. Load the trimmed Base/Headless rows through the
 * vendored Cordis Loader. No profile auto-install or ambient user settings.
 */
import { Context, FiberState } from '@deepseek-ai/cordis'
import Loader from '@deepseek-ai/cordis-plugin-loader'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { catalog, rows } from 'profile:registry'
import { monitor } from '../../../diagnosis/plugins/monitor.ts'

const settings = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const ctx = new Context()
const finished = Promise.withResolvers<number>()
ctx.provide('appExit', (code:number) => finished.resolve(code))
ctx.baseUrl = pathToFileURL(process.cwd()).href+'/'
const {enabled: pruneEnabled, ...pruning} = settings.pruner
const {enabled: repeatEnabled, ...repeat} = settings.repeatToolReminder
const config = {
  'system-prompt': { personaPrefix: settings.prompt },
  'agent-default-model': { provider:settings.providerId, model:settings.model },
  'llm-pi-ai': {
    providers:{[settings.providerId]:settings.provider},
    preferredStrictTools: ['observe', 'enforce'].includes(settings.declarations) ? ['declare_investigation'] : [],
  },
  'session-persistence-jsonl':{root:resolve('sessions')},
  'storage-json':{root:resolve('storage')},
  'storage-domain':{backend:'json'},
  'sandbox-policy': {mode:'read-only',workspaceRoot: process.cwd()},
  approval:{policy:'ask'},
  'skill-filesystem':{includeDefaultRoots:false,customSkillDirs:settings.skills},
  'compaction-basic': settings.compaction,
  'tool-result-pruner': pruning,
  'repeat-tool-reminder': repeat,
  'agent-loop': {maxParallelToolCalls: settings.maxParallelToolCalls},
  'tool-skill': {catalogDescriptionMaxLength: settings.skillCatalogDescriptionMaxLength},
}
const debug = process.env.DIAGNOSE_DEBUG === '1'
try {
  await ctx.plugin(Loader)
  for (const [key,value] of Object.entries(catalog)) ctx.loader.builtins[key]=value
  ctx.loader.builtins.diagnosis=monitor(settings)
  const profile=rows.filter(row => (row.id !== 'tool-result-pruner' || pruneEnabled)
    && (row.id !== 'repeat-tool-reminder' || repeatEnabled))
    .map(row=>({...row,name:'cordis:'+row.name,config:config[row.id]??row.config??{}}))
  const runner=profile.pop()
  await ctx.loader.root.update([...profile,
    {id:'diagnosis',name:'cordis:diagnosis'},
    ...settings.servers.map((server,i)=>({id:'internal-'+i,name:'cordis:@deepseek-ai/dsh-mcp-client',config:server}))])
  await ctx.loader.await()
  for (const [id,entry] of Object.entries(ctx.loader.store)) {
    if (entry.fiber?.state !== FiberState.ACTIVE) throw Error('Inactive plugin '+id+' '+entry.fiber?.state)
  }
  await ctx.loader.root.update([...ctx.loader.root.data, runner])
  await ctx.loader.await()
  if(ctx.loader.store[runner.id]?.fiber?.state!==FiberState.ACTIVE) throw Error('headless did not activate')
  process.exitCode=await finished.promise
} catch(error) {
  if(debug) console.error(error)
  console.log(JSON.stringify({type:'error',message:'DSH launch failed'}))
  process.exitCode=1
} finally {
  await ctx.fiber.dispose()
}
