// Run against a clean, pinned checkout. Copy implementation sources without
// upstream test/build workspaces. The CLI manifest is generated separately.
import fs from 'node:fs'
import path from 'node:path'
import { execFileSync } from 'node:child_process'
import { parse } from 'yaml'
const root = path.resolve(process.argv[2])
const rev = '5cbf6b8d614020bb10f4c1343b0f26c61a40767f'
if (execFileSync('git', ['-C', root, 'rev-parse', 'HEAD'], {encoding:'utf8'}).trim() !== rev) throw Error('unexpected DSH revision')
const read = p => fs.readFileSync(path.join(root,p),'utf8')
const copy = p => fs.cpSync(path.join(root,p),path.join('dsh',p),{recursive:true})
const modules = {}
for (const glob of parse(read('pnpm-workspace.yaml')).packages) {
  for (const p of fs.globSync(glob+'/package.json',{cwd:root})) {
    const m = JSON.parse(read(p))
    modules[m.name] = {m,dir:path.dirname(p).replaceAll('\\','/')}
  }
}
const used = new Set(["@deepseek-ai/cordis-plugin-timer","@deepseek-ai/dsh-llm","@deepseek-ai/dsh-session-store","@deepseek-ai/dsh-agent","@deepseek-ai/dsh-agent-default-model","@deepseek-ai/dsh-llm-retry","@deepseek-ai/dsh-llm-pi-ai","@deepseek-ai/dsh-session-persistence-jsonl","@deepseek-ai/dsh-session-data-persisted","@deepseek-ai/dsh-attachment-local","@deepseek-ai/dsh-working-directory","@deepseek-ai/dsh-session-projection","@deepseek-ai/dsh-storage","@deepseek-ai/dsh-storage-json","@deepseek-ai/dsh-storage-domain","@deepseek-ai/dsh-subprocess-local","@deepseek-ai/dsh-sandbox-local","@deepseek-ai/dsh-sandbox-policy","@deepseek-ai/dsh-user-approval","@deepseek-ai/dsh-skill","@deepseek-ai/dsh-skill-filesystem","@deepseek-ai/dsh-tool-skill","@deepseek-ai/dsh-token-meter","@deepseek-ai/dsh-compaction-basic","@deepseek-ai/dsh-tool-call-timeout-policy","@deepseek-ai/dsh-session-checkpoint-policy","@deepseek-ai/dsh-compaction-tool-result-pruner","@deepseek-ai/dsh-repeat-tool-reminder","@deepseek-ai/dsh-mcp-resources","@deepseek-ai/dsh-tools","@deepseek-ai/dsh-tool-registry-native","@deepseek-ai/dsh-system-prompt","@deepseek-ai/dsh-agent-loop","@deepseek-ai/dsh-fs-sandbox","@deepseek-ai/dsh-headless","@deepseek-ai/dsh-mcp-client","@deepseek-ai/cordis-plugin-loader","@deepseek-ai/dsh-timeout","@deepseek-ai/schemastery","@deepseek-ai/cordis","@deepseek-ai/dsh-error","@deepseek-ai/dsh-util-values","@deepseek-ai/cosmokit","@deepseek-ai/dsh-session","@deepseek-ai/dsh-scope","@deepseek-ai/dsh-brand","@deepseek-ai/dsh-session-format-catalog","@deepseek-ai/dsh-session-data","@deepseek-ai/dsh-fs-local","@deepseek-ai/dsh-launch-environment","@deepseek-ai/dsh-session-persistence","@deepseek-ai/dsh-credentials","@deepseek-ai/dsh-sandbox","@deepseek-ai/dsh-attachment","@deepseek-ai/dsh-fs","@deepseek-ai/dsh-typert-protocol","@deepseek-ai/dsh-compaction","@deepseek-ai/dsh-sandbox-windows-acl","@deepseek-ai/dsh-fs-exec-host","@deepseek-ai/dsh-util-bwrap","@deepseek-ai/dsh-home-paths","@deepseek-ai/dsh-util-file-operations","@deepseek-ai/dsh-lazy-require","@deepseek-ai/dsh-subprocess","@deepseek-ai/dsh-session-query","@deepseek-ai/dsh-win32-process","@deepseek-ai/dsh-fs-patch","@deepseek-ai/dsh-util-crypto","@deepseek-ai/dsh-session-title","@deepseek-ai/dsh-session-format","@deepseek-ai/dsh-session-format-v3-to-v4","@deepseek-ai/dsh-http-proxy","@deepseek-ai/dsh-session-format-v2-to-v3","@deepseek-ai/dsh-session-format-v0-to-v1","@deepseek-ai/dsh-session-format-v1-to-v2","@deepseek-ai/dsh-compaction-image-offload","@deepseek-ai/dsh-output-retention","@deepseek-ai/dsh-util-time"])
const preserve = new Set('shell fs subagent team session-query ptc-runtime workflow jobs'.split(' '))
const extra = new Set('experimental-session-search tool-session-query permission-presets tool-registry-ptc agent-instructions experimental-worktree llm-mock'.split(' '))
const labels = {}
const trim = n => n.replace('@deepseek-ai/dsh-', '')
for (const [name,{m,dir}] of Object.entries(modules)) {
  const key = trim(name)
  const group = dir.split('/')[1]
  let decision = '删除', why = '未进入目标运行依赖，排除专属产品或开发模块'
  if (used.has(name)) {
    decision = '保留'
    why = ({'session-query':'会话存储共享查询定义，不挂载跨样本检索工具','credentials':'原生模型凭据类型和读取，无登录入口','fs-local':'技能与会话文件访问','subprocess-local':'原生宿主和沙箱依赖，不注册命令工具','sandbox-local':'宿主执行约束','llm-pi-ai':'原生模型适配器','compaction-basic':'原生上下文压力管理'})[key] || '打包入口或其源码依赖'
  } else if (name.startsWith('@deepseek-ai/node-addon-system') && !name.endsWith('workspace')) {
    decision = '保留'
    why = '平台二进制依赖，按 npm 锁文件选择'
  } else if (['subagent-acp','subagent-claude-code','subagent-codex','subagent-dsh-sdk','session-log-export'].includes(key)) {
    why = '移除外部接入、SDK 或会话导出专用实现'
  } else if (preserve.has(group) || extra.has(key)) {
    decision = '隔离'
    why = '仅保留源码供后续启用，不进入运行注册表'
  }
  if (key==='headless'||key==='base'||dir==='apps/cli') {
    decision = '修改'
    why = dir==='apps/cli' ? '用专用入口代替通用 CLI' : '收窄 profile，保留原生任务执行器'
  }
  if (key==='llm-pi-ai') {
    decision = '修改'
    why = '复用原生模型适配器，增加 Chat Completions 请求体扩展'
  }
  if (used.has(name)||decision==='隔离') {
    for (const leaf of ['src','LICENSE','LICENSE.md','NOTICE']) {
      if (fs.existsSync(path.join(root,dir,leaf))) copy(dir+'/'+leaf)
    }
    const exports={}
    for(const [sub,spec] of Object.entries(m.exports||{})){
      const file=spec.default||spec.import||spec
      if(typeof file!=='string'||!file.includes('/lib/')) continue
      exports[sub]=file.replace('./lib/types/','./lib/').replace('./lib/','src/').replace(/\.m?js$/,'.ts')
    }
    Object.assign(modules[name], {exports})
  }
  labels[name] = {dir,decision,why}
}
for(const file of ['LICENSE','THIRD_PARTY_NOTICES.md','patches/@earendil-works__pi-ai@1.10.0.patch'])copy(file)
const manifest = Object.fromEntries([...used].sort().map(k=>[k,{dir:modules[k].dir,exports:modules[k].exports}]))
fs.writeFileSync('dsh/paths.json', JSON.stringify(manifest,null,2)+'\n')
const rows = Object.keys(modules).sort().map(name=>{
  const {m}=modules[name], {dir,decision,why}=labels[name]
  const deps = (...sets)=>[...new Set(sets.flatMap(s=>Object.keys(s||{})))].filter(n=>modules[n]).map(trim).sort().join(', ')
  return ['| '+trim(name),dir,decision,why,deps(m.dependencies,m.optionalDependencies),deps(m.peerDependencies)].join(' | ')+' |'
})
fs.mkdirSync('docs',{recursive:true})
fs.writeFileSync('docs/inventory.md','# DSH 源码裁剪清单\n\n'+rev+' · 共 '+rows.length+' 个工作区包。依赖两栏记录上游工作区内的声明，实际打包由源码导入图决定。隔离目录无生产入口。\n\n| 包 | 目录 | 处理 | 原因 | 运行及可选依赖 | peer |\n|---|---|---|---|---|---|\n'+rows.join('\n')+'\n')
console.log(rows.length, 'upstream packages;', used.size, 'source packages')
