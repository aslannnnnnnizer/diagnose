const $ = selector => document.querySelector(selector)
const paths = {
  plus:'M12 5v14M5 12h14', help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 5 2.3c-1.5 1.1-2 1.2-2 2.7M12 17h.01',
  file:'M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h4', search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
  filter:'M3 5h18l-7 8v6l-4 2v-8z',download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  layers:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
  log:'M3 4h18v16H3zM3 9h18M7 13l2 2-2 2M12 17h4',down:'m6 9 6 6 6-6',x:'M6 6l12 12M18 6 6 18',
  target:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 12h.01',
  chain:'M3 3h6v6H3zM15 15h6v6h-6zM9 6h7a2 2 0 0 1 2 2v3M15 18H8a2 2 0 0 1-2-2v-3',
  cube:'m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
  wrench:'M15 4a6 6 0 0 0-6 8L3 18a2.2 2.2 0 0 0 3 3l6-6a6 6 0 0 0 8-7l-4 4-4-4 4-4z',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',right:'M4 12h16m-6-6 6 6-6 6',
  check:'M5 12l5 5L20 7',link:'M10 14l4-4M8 11l-3 3a4 4 0 0 0 6 6l3-3M16 13l3-3a4 4 0 0 0-6-6l-3 3'
}
function icon(name, size=17) {
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[name]}"/></svg>`
}
document.querySelectorAll('[data-icon]').forEach(el => el.outerHTML = icon(el.dataset.icon))
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const short = text => text.length > 86 ? text.slice(0,85) + '…' : text
const display = v => typeof v==='string'?v:JSON.stringify(v,null,2)
const labels = { prep:'准备失败', cancelled:'已停止', ok:'已定位', warn:'证据不足', fail:'失败', running:'调查中', pending:'待处理' }
const errors = { budget:'模型步骤已用尽，保留已查证据', invalid_evidence:'证据编号或调用关联有误', invalid_report:'报告结构或证据校验失败', interrupted:'服务中断', invalid_log:'日志校验失败', not_found:'日志不存在', invalid_row:'样本字段不完整或 JSON 格式错误', prepare_error:'日志准备失败', mismatch:'日志与样本不匹配',
  source_missing:'找不到日志来源', access_denied:'无权访问日志', download_failed:'日志下载失败', parse_failed:'日志解析失败',
  worker_error:'调查过程异常', model_error:'模型调用或返回格式异常', timeout:'调查超时', incomplete:'未取得有效报告',
  request_error:'请求失败，请检查服务或单行数据大小', cancelled:'批次已停止' }
const batches = []
let config, batch, selected, tab, filter, opened, timer
const dialog = $('#dialog')
const item = () => batch.items[selected]
const status = x => x.running?'running':!x.result?'pending':({
  submitted:'ok', insufficient:'warn', invalid_row:'prep', prepare_error:'prep', cancelled:'cancelled'
}[x.result.status] || 'fail')
const badge = x => `<span class="badge ${status(x)}">${labels[status(x)]}</span>`
const refs = keys => keys.map(k => `<button class="ref" data-do="evidence" data-id="${esc(k)}">${esc(k)}</button>`).join(' ')
function notify(message) {
  clearTimeout(timer)
  $('#toast').textContent = message
  $('#toast').hidden = false
  timer = setTimeout(() => $('#toast').hidden = true, 3200)
}
function renderBatch() {
  const b = batch
  const end = b.done === b.items.length
  $('#batch').innerHTML = `<div class="heading">
    <div><h1>${esc(b.name)}</h1>
      <div class="meta"><span>${icon('file',15)}${esc(short(b.file))}</span><span>${icon('layers',15)}${b.level==='basic'?'基础级':'深入级'}</span><span>${icon('clock',15)}${esc(b.time)}</span></div>
    </div>
    <div class="stats">
      <div class="progress"><div class="row"><span>${b.stopped?'已停止':end?'处理完成':'正在归因'}</span><b>${b.done} / ${b.items.length}</b></div><progress value="${b.done}" max="${b.items.length}"></progress>
      ${b.failed?'<div>准备失败 '+b.preparation+' · 调查失败 '+(b.failed-b.preparation)+'</div>':''}</div>
      ${end && b.retryable?'<button data-do="retry">重试未完成</button>':''}
      ${!end && !b.stopped?'<button data-do="stop">停止</button>':''}
      <button data-do="export" ${!b.done?'disabled':''}>${icon('download')}导出结果</button>
    </div></div>`
}
function renderList() {
  const keyword = $('#search').value.trim().toLowerCase()
  const rows = batch.items.map((x,i) => ({x,i})).filter(({x}) =>
    (!filter || status(x) === filter) && (x.id + ' ' + x.query).toLowerCase().includes(keyword))
  $('#count').textContent = rows.length
  $('#filter').classList.toggle('active', !!filter)
  $('#cases').innerHTML = rows.map(({x,i}) => `<button class="sample ${i===selected?'selected':''}" data-do="sample" data-id="${i}" aria-pressed="${i===selected}">
    <strong>${esc(x.query)}</strong><span class="row"><code>${esc(x.id)}</code>${badge(x)}</span></button>`).join('') || '<p class="empty">没有匹配的样本</p>'
}
function filters() {
  if (!batch) return
  $('#menu').innerHTML = [['','全部状态'], ...Object.entries(labels)].map(([key,name]) => `<button data-do="filter" data-id="${key}">${name}${key===filter?icon('check'):''}</button>`).join('')
  $('#menu').hidden = !$('#menu').hidden
}

// Only draw a linear path when every adjacency is explicitly supported.
// Branching and disconnected graphs use an edge list to avoid invented arrows.
function graph(report) {
  const { findings, roots, links, gaps } = report
  const byId = new Map(findings.map((f,i)=>[f.id, { ...f, i }]))
  const order = findings.filter(f => !links.some(l => l.to === f.id))
  let linear = order.length === 1 && links.length + 1 === findings.length
  while (linear && order.length < findings.length) {
    const next = links.filter(l => l.from === order.at(-1).id)
    if (next.length !== 1 || order.some(f => f.id === next[0].to)) linear = false
    else order.push(byId.get(next[0].to))
  }
  const node = f => {
    const root = roots.includes(f.id)
    return `<button class="node ${root?'root':''}" data-do="finding" data-id="${byId.get(f.id).i}">
      <span class="node-top"><span class="symbol">${icon(root?'target':f.id==='tool'?'wrench':'cube',18)}</span>${esc(short(f.label))}
      ${root?'<span class="root-tag">根因</span>':''}</span><small>${esc(short(f.actual))}</small></button>`
  }
  const path = linear && order.length <= 3 ? `<div class="graph">${order.map((f,i) =>
    (i?`<button class="connector" data-do="link" title="查看传播依据" aria-label="查看传播依据" data-id="${links.findIndex(l=>l.to===f.id)}"></button>`:'') + node(f)).join('')}</div>` :
    findings.map(f=>`<div class="block">${node(f)}</div>`).join('') + links.map((l,i)=>`<div><button class="text" data-do="link" data-id="${i}">${esc(short(byId.get(l.from).label))} → ${esc(short(byId.get(l.to).label))}</button></div>`).join('')
  return `<section class="chain"><div class="heading"><h3>${icon('chain',19)}故障因果链</h3>
    <div class="legend">${roots.length?'<span>根因</span>':''}<span>异常发现</span></div></div>
    ${path}${gaps.length?`<div class="notice">证据缺口　${esc(gaps.join(' · '))}</div>`:''}</section>`
}
function evidence(x) {
  const r = x.result
  return `<div class="block"><div class="row"><b>${esc(x.check.target)}</b><span class="target mono">${esc(x.tool)}</span>${r.id?refs([r.id]):''}</div>
    <p>${esc(x.check.question)}</p><pre>${esc(display(r.value ?? r.reason))}</pre>
    <div class="note mono">${esc(r.locator ?? r.status)} ${r.truncated?' · 已截断':''} ${r.redacted?' · 已脱敏':''}</div></div>`
}
function steps(history) {
  return history.map(({check, result, tool, step, kind}, i) => `<div class="step">
    <button class="step-title" data-do="toggle" data-id="${i}" aria-expanded="${opened.has(i)}">
      <span class="num">${i+1}</span><strong>${esc(check.question || check.name || tool)}</strong><code class="target">${esc(check.target || (kind==="rule"?"业务判据":kind==="history"?"历史参考":"执行"))}</code>
      <span class="spacer"></span><span class="badge ${result.id||result.status==='loaded'?'ok':'warn'}">${result.id?'已取证':result.status==='missing'?'缺失':result.status==='loaded'?'已加载':result.status==='ok'?'参考':'不可用'}</span>${icon('down')}
    </button>
    <div class="step-body" ${opened.has(i)?'':'hidden'}>
      <div class="observed"><code class="muted">第 ${esc(step)} 步 · ${esc(tool)}</code><pre>${esc(display(result.value ?? result.reason))}</pre>
        ${result.id?`<button class="text" data-do="evidence" data-id="${esc(result.id)}">${icon('link',14)}证据 ${esc(result.id)}</button>`:''}</div>
      ${result.truncated || result.redacted?`<div class="note">${result.truncated?'已截断 ':''}${result.redacted?'已脱敏':''}</div>`:''}
      ${check.if_yes || check.if_no ? `<div class="branches"><div><span>若是</span>${esc(check.if_yes)}</div><div><span>若否</span>${esc(check.if_no)}</div></div>`:''}
    </div></div>`).join('') || '<p class="empty">本次没有读取记录</p>'
}
function finding(f, report) {
  return `<div class="block"><h3>${esc(f.label)} ${report.roots.includes(f.id)?'<span class="root-tag">根因</span>':''}</h3>
    <p>预期　${esc(f.expected)}</p><p>实际　${esc(f.actual)}</p><p>${f.impact==='supported'?'与问题有关':'影响待核实'}　${refs(f.evidence)}</p></div>`
}
function link(l, report) {
  const label = id => esc(report.findings.find(f=>f.id===id).label)
  return `<div class="block"><b>${label(l.from)} → ${label(l.to)}</b><p>${esc(l.mechanism)}　${refs(l.evidence)}</p></div>`
}
function summary(r) {
  const p = r.report
  const lines = (title, xs) => xs.length?`<div class="block"><h3>${title}</h3>${xs.map(s=>`<p>${esc(s)}</p>`).join('')}</div>`:''
  return (p?lines('问题现象',[p.phenomenon])+lines('调查摘要',[p.summary])+p.findings.map(f=>finding(f,p)).join('')+p.links.map(l=>link(l,p)).join('')+
    lines('证据缺口',p.gaps)+lines('改进建议',p.suggestions):'') + lines('提交校验',r.corrections??[]) +
    `<p class="note">调查 ${r.turns??0} 步 · 快照 ${esc(r.snapshot??'不可用')}</p>`
}
function detail() {
  const x = item(), r = x.result, history = r?.history ?? []
  const evidenceCount = history.filter(h=>h.result.id).length
  const title = `<div class="intro"><div class="heading"><div class="eyebrow"><code>${esc(x.id)}</code>${badge(x)}</div>
    <button data-do="logs" ${r?.snapshot?'':'disabled'}>${icon('log')}DM 日志</button></div>
    <h2>${esc(x.query)}</h2><div class="verdict"><span>评估判词</span>${esc(x.verdict)}</div></div>`
  const failed = !r?.report
  $('#detail').innerHTML = title + (!r ? `<p class="empty">${x.running?'正在调查…':'等待处理'}</p>` :
    (x.running?'<div class="notice">正在调查 · 已记录 '+history.length+' 次调用</div>':failed?`<div class="empty">${esc(errors[r.reason] || errors[r.status] || '处理失败')} ${esc(r.fields?.join('、'))}
      ${config.synthetic && r.status==='prepare_error'?'<p>演示模式只接受配套合成样本。</p>':''}</div>`:graph(r.report)) +
    `<div class="tabs">${['调查过程','归因报告','证据清单'].map((label,i)=>
      `<button class="${tab===i?'current':''}" data-do="tab" data-id="${i}">${label}${i===1?'':` <span class="counter">${i?evidenceCount:history.length}</span>`}</button>`).join('')}</div>
      <div class="content">${tab===0?steps(history):tab===1?summary(r):history.filter(h=>h.result.id).map(evidence).join('')||'<p class="empty">没有证据记录</p>'}</div>`)
}

function select(i) {
  selected=i
  tab=0
  localStorage.setItem('diagnose-selection',JSON.stringify([batch.id,i]))
  opened=new Set([item().result?.history?.[0]?.tool==='skill'?1:0])
  renderList()
  detail()
}
function show(b) {
  batch = b
  $('#search').value = filter = ''
  $('#cases').scrollTop = $('#cases').scrollLeft = 0
  renderBatch()
  select(0)
}
async function api(path, options) {
  const r=await fetch('/api/'+path,{...options,headers:{'X-Diagnose':'1'}})
  if(!r.ok) throw Error((await r.json()).detail || '请求失败')
  return r.json()
}
let revision=0
async function loadBatch(id, index=0) {
  const seq=++revision
  const b=await api('batches/'+id)
  if(seq!==revision) return
  show(b)
  if(index>0 && b.items[index]) select(index)
}
async function refresh(action) {
  if (!batch || (!action && batch.done===batch.total)) return
  const seq=++revision
  const b=await api('batches/'+batch.id+(action?'/'+action:''),action?{method:'POST'}:undefined)
  if(seq!==revision) return
  const changed=JSON.stringify(item())!==JSON.stringify(b.items[selected])
  batch=b
  renderBatch()
  renderList()
  if(changed) {
    if(item().result?.history?.length>1 && opened.size===1 && opened.has(0)
       && item().result.history[0].tool==='skill') opened=new Set([1])
    detail()
  }
}
function failure(e) { notify(e.message || '刷新失败') }
async function poll() {
  try { await refresh() } catch(e) { failure(e) }
  setTimeout(poll,1400)
}
function modal(title, html, footer='', wide=false) {
  dialog.classList.toggle('wide',wide)
  dialog.innerHTML = `<div class="modal-head"><h2 id="modal-title">${esc(title)}</h2>
    <button class="plain" data-do="close" aria-label="关闭">${icon('x',20)}</button></div><div class="modal-body">${html}</div>
    ${footer?`<div class="modal-foot">${footer}</div>`:''}`
  if (!dialog.open) dialog.showModal()
  dialog.scrollTop=0
}
dialog.addEventListener('close',()=>dialog.replaceChildren())
function download(data, name) {
  const a=document.createElement('a')
  const url=URL.createObjectURL(new Blob([data],{type:'application/x-ndjson'}))
  a.href=url
  a.download=name
  a.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
}
function newBatch() {
  if (!config) return
  modal('新建批次',`<label for="file">样本文件 · JSONL</label><input id="file" type="file" accept=".jsonl,.ndjson">
    <p class="note">UTF-8 编码，最多 500 条、10 MiB。每行包含 id、query、verdict 和日志来源。</p>
    ${config.synthetic?'<div class="notice">演示模式只识别合成样本。<button class="text" data-do="template">下载示例文件</button></div>':''}
    <label for="name">批次名称</label><input id="name" maxlength="90" placeholder="默认使用文件名">
    <label for="level">调查等级</label><select id="level"><option value="basic">基础级 · 样本 Trace</option><option value="deep">深入级 · Trace 与已配置的扩展工具</option></select>
    <p class="note">任务在服务器执行，批次和证据对本服务的所有用户可见。</p><p role="alert" class="fail" id="issue"></p>`,
    '<button data-do="close">取消</button><button class="primary" data-do="run">开始归因</button>')
}
async function upload(button) {
  const file=$('#file').files[0]
  const issue=$('#issue')
  if (!file || file.size>10*1024*1024) { issue.textContent='请选择 10 MiB 以内的样本文件';return }
  button.disabled=true
  try {
    const name=$('#name').value.trim() || file.name.replace(/\.jsonl$/i,'')
    const params=new URLSearchParams({name,file:file.name,level:$('#level').value})
    const b=await api('batches?'+params,{method:'POST',body:file})
    dialog.close()
    await loadBatch(b.id)
  } catch(e) { issue.textContent=e.message || '读取失败，请检查文件' }
  finally { button.disabled=false }
}
function logs(id) {
  const x=item(), r=x.result
  const matched=id?r.history.filter(h=>h.result.id===id):r.history
  const locator=id?matched[0]?.result.locator:undefined
  const header=`<p class="note">${esc(x.id)} · ${esc(r.snapshot)}</p>`
  const embedded=config.viewer && (!id || matched[0]?.kind==='execution')
  modal(id?'证据 '+id:'DM 日志',header + (embedded?
    '<iframe title="内部 DM 日志解析器" sandbox="allow-scripts allow-same-origin" referrerpolicy="no-referrer"></iframe>':
    (!id?'<div class="notice">尚未接入内部 HTML 解析器，当前展示本次调查已读取的片段。</div>':''))
    + (id?matched:matched.filter(h=>h.kind==='execution')).map(evidence).join(''),
    id?'<button data-do="logs">查看本次 DM 日志</button>':'',embedded)
  if (!embedded) return
  const iframe=dialog.querySelector('iframe')
  const origin=new URL(config.viewer).origin
  iframe.addEventListener('load',()=>{
    iframe.contentWindow?.postMessage({ type:'diagnose.open', version:1, sampleId:x.id, snapshot:r.snapshot, locator:locator??null },origin)
  })
  iframe.src=config.viewer
}
async function history() {
  batches.splice(0,batches.length,...await api("batches"))
  modal('批次记录','<p class="note">服务器共享记录 · 按创建时间倒序</p>'+batches.map((b,i)=>
    `<div class="block"><div class="heading"><b>${esc(b.name)}</b><button data-do="open" data-id="${i}">查看</button></div>
    <p class="note">${esc(b.time)} · ${b.done} / ${b.total} 条 · 失败 ${b.failed} 条 ${b.stopped?' · 已停止':''}</p></div>`).join(''))
}
function help() {
  if (!config) return
  modal('使用说明',`<div class="block"><h3>新建批次</h3><p>上传 JSONL 后选择调查等级。服务器后台执行，刷新后可继续查看。导出结果包含证据片段，请按内部数据保管。</p></div>
    <div class="block"><h3>看懂两条链</h3><p>故障因果链展示有依据的传播方向，点击节点或箭头查看证据。调查过程按 Agent 的检查顺序记录问题、判断条件与实际观测。</p></div>
    <div class="block"><h3>复查日志</h3><p>点击证据编号或 DM 日志。内部解析页${config.viewer?'已配置':'尚未配置，默认只显示已读取的片段'}。</p></div>
    ${config.synthetic?'<p class="notice">当前使用模拟模型和合成日志，仅用于验证流程。</p>':''}`)
}
document.addEventListener('click',e=>{
  const button=e.target.closest('[data-do]')
  if (!e.target.closest('.filters')) $('#menu').hidden=true
  if (!button) return
  const {do:action,id}=button.dataset
  const i=Number(id)
  const report=batch && item()?.result?.report
  switch(action) {
    case 'close':dialog.close();break
    case 'home': window.scrollTo({top:0,behavior:'smooth'});break
    case 'demo':
      button.disabled=true
      api('batches?name='+encodeURIComponent('设备控制归因验证'),{method:'POST',body:config.samples.map(x=>JSON.stringify(x)).join('\n')})
        .then(b=>loadBatch(b.id)).catch(e=>{button.disabled=false;failure(e)})
      break
    case 'new':newBatch();break
    case 'help':help();break
    case 'history':history().catch(failure);break
    case 'run':upload(button);break
    case 'template':download(config.samples.map(x=>JSON.stringify(x)).join('\n')+'\n','samples.jsonl');break
    case 'open':dialog.close();loadBatch(batches[i].id).catch(failure);break
    case 'stop':
    case 'retry':refresh(action).catch(failure);break
    case 'export':location.href='/api/batches/'+batch.id+'/export';break
    case 'sample':select(i);break
    case 'tab':tab=i;detail();break
    case 'toggle':
      if(opened.has(i)) opened.delete(i);else opened.add(i)
      button.setAttribute('aria-expanded',String(opened.has(i)))
      button.nextElementSibling.hidden=!opened.has(i)
      break
    case 'finding':modal('异常发现',finding(report.findings[i],report));break
    case 'link':modal('传播依据',link(report.links[i],report));break
    case 'evidence':logs(id);break
    case 'logs':logs();break
    case 'filters':filters();break
    case 'filter':filter=id;$('#menu').hidden=true;renderList();break
  }
})
$('#search').oninput=()=>batch && renderList()
async function init() {
  config=await fetch('/api/config').then(r=>{if (!r.ok) throw Error();return r.json()})
  $('#mode').textContent=config.synthetic?'演示模式':'内部模式'
  const all=await api('batches')
  let keep=[]
  try { keep=JSON.parse(localStorage.getItem("diagnose-selection") || "[]") } catch {}
  setTimeout(poll,1400)
  if(all.length) return loadBatch(...(all.some(b=>b.id===keep[0])?keep:[all[0].id]))
  if(config.synthetic){
    $('#detail').innerHTML='<div class="empty"><h2>用三条合成样本体验归因</h2><p>同样的亮度调节问题，比较不同执行路径和证据缺口。</p><button class="primary" data-do="demo">运行示例批次</button></div>'
    return
  }
  $('#detail').innerHTML='<div class="empty"><h2>还没有调查样本</h2><p>新建批次，上传 JSONL 文件开始归因。</p></div>'
}
init().catch(()=>$('#detail').innerHTML='<p class="empty">加载失败，请检查服务并刷新页面。</p>')
