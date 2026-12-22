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
const short = (text, limit = 86) => text.length > limit ? text.slice(0, limit - 1) + '…' : text
const display = v => typeof v==='string'?v:JSON.stringify(v,null,2)
const labels = { prep:'准备失败', cancelled:'已停止', ok:'已定位', warn:'证据不足', fail:'失败', running:'调查中', pending:'待处理' }
const errors = { budget:'模型步骤已用尽，保留已查证据', invalid_evidence:'证据编号或调用关联有误', invalid_report:'报告结构或证据校验失败', interrupted:'服务中断', invalid_log:'日志校验失败', not_found:'日志不存在', invalid_row:'样本字段不完整或 JSON 格式错误', prepare_error:'日志准备失败', mismatch:'日志与样本不匹配',
  source_missing:'找不到日志来源', access_denied:'无权访问日志', download_failed:'日志下载失败', parse_failed:'日志解析失败',
  worker_error:'调查过程异常', model_error:'模型调用或返回格式异常', model_unavailable:'批次模型连接不可用',
  context_overflow:'模型上下文容量不足，已保留取得的执行证据',
  strict_tool_unsupported:'当前模型连接不支持调查声明所需的严格工具 Schema', timeout:'调查超时', incomplete:'未取得有效报告',
  request_error:'请求失败，请检查服务或单行数据大小', cancelled:'批次已停止' }
let batches = [], batchHistoryOffset = 0
let config, batch, selected, current, tab, filter, opened, timer
let refreshRequired=false
let page = {items:[], total:0, offset:0, limit:200}
let traceKey, traceFrame, traceLoaded, traceLocator = null, traceSent
const dialog = $('#dialog')
const item = () => current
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
  const end = b.done === b.total
  const levelLabel = b.levelLabel ?? config.levels.find(l=>l.id===b.level)?.label ?? b.level
  $('#batch').innerHTML = `<div class="heading">
    <div><h1>${esc(b.name)}</h1>
      <div class="meta"><span>${icon('file',15)}${esc(short(b.file))}</span><span>${icon('layers',15)}${esc(levelLabel)}</span><span>${icon('clock',15)}${esc(b.time)}</span>
      ${b.budget? `<span>预算 ${esc(b.budget.steps??'不限')} 步 · ${esc(b.budget.seconds??'不限')} 秒</span>`:''}
      ${b.model?`<span>批次配置 · ${esc(config.providers.find(p=>p.id===b.provider)?.name ?? b.provider)} · ${esc(b.model)}</span>`:''}</div>
    </div>
    <div class="stats">
      <div class="progress"><div class="row"><span>${b.stopped?'已停止':end?'处理完成':'正在归因'}</span><b>${b.done} / ${b.total}</b></div><progress value="${b.done}" max="${b.total}"></progress>
      ${b.failed?'<div>准备失败 '+b.preparation+' · 调查失败 '+(b.failed-b.preparation)+'</div>':''}</div>
      ${end && b.retryable?'<button data-do="retry">重试未完成</button>':''}
      ${!end && !b.stopped?'<button data-do="stop">停止</button>':''}
      <button data-do="export" ${!b.done?'disabled':''}>${icon('download')}导出结果</button>
    </div></div>`
}
function renderList() {
  $('#count').textContent = page.total
  $('#filter').classList.toggle('active', !!filter)
  $('#cases').innerHTML = page.items.map(x => `<button class="sample ${x.line===selected?'selected':''}" data-do="sample" data-id="${x.line}" aria-pressed="${x.line===selected}">
    <strong>${esc(x.query)}</strong><span class="row"><code>${esc(x.id)}</code>${badge(x)}</span></button>`).join('') || '<p class="empty">没有匹配的样本</p>'
  const paging = $('#pagination')
  paging.hidden = page.total <= page.limit
  paging.innerHTML = `<button data-do="page-prev" ${page.offset===0?'disabled':''}>上一页</button>
    <span class="note">${page.total ? page.offset+1 : 0}–${Math.min(page.offset+page.items.length,page.total)} / ${page.total}</span>
    <button data-do="page-next" ${page.offset+page.limit>=page.total?'disabled':''}>下一页</button>`
}
function filters() {
  if (!batch) return
  $('#menu').innerHTML = [['','全部状态'], ...Object.entries(labels)].map(([key,name]) => `<button data-do="filter" data-id="${key}">${name}${key===filter?icon('check'):''}</button>`).join('')
  $('#menu').hidden = !$('#menu').hidden
}

// Only draw a linear path when every adjacency is explicitly supported.
// Branching and disconnected graphs use an edge list to avoid invented arrows.
function graph(report) {
  const { findings, roots, links } = report
  if (!links.length) return ''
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
      ${root?'<span class="root-tag">根因</span>':''}</span><small>${esc(short(f.actual))}</small>${root?category(f.id, report):''}</button>`
  }
  const path = linear && order.length <= 3 ? `<div class="graph">${order.map((f,i) =>
    (i?`<button class="connector" data-do="link" title="查看传播依据" aria-label="查看传播依据" data-id="${links.findIndex(l=>l.to===f.id)}"></button>`:'') + node(f)).join('')}</div>` :
    findings.map(f=>`<div class="block">${node(f)}</div>`).join('') + links.map((l,i)=>`<div><button class="text" data-do="link" data-id="${i}">${esc(short(byId.get(l.from).label))} → ${esc(short(byId.get(l.to).label))}</button></div>`).join('')
  return `<section class="chain"><div class="heading"><h3>${icon('chain',19)}故障因果链</h3>
    <div class="legend">${roots.length?'<span>根因</span>':''}<span>异常发现</span></div></div>
    ${path}</section>`
}
function categoryEntry(id, report) {
  return report.findingCategories?.find(c => c.findingId === id) ?? report.rootCategories?.find(c => c.rootId === id)
}
const categoryLabel = entry => entry?.name || (entry ? '类别待确认' : '类别未记录')
function category(id, report) {
  const entry = categoryEntry(id, report)
  return `<span class="category-tag"${entry?.reason?` title="${esc(entry.reason)}"`:''}>${esc(categoryLabel(entry))}</span>`
}
function conclusions(report) {
  const roots = new Set(report.roots)
  const groups = new Map()
  for (const finding of report.findings) {
    const entry = categoryEntry(finding.id, report)
    const key = entry?.categoryId ? `id:${entry.categoryId}` : categoryLabel(entry)
    if (!groups.has(key)) groups.set(key, {label:categoryLabel(entry), findings:[]})
    groups.get(key).findings.push({finding, entry})
  }
  const rootText = report.findings.filter(f => roots.has(f.id)).map(f =>
    `<li><strong>${esc(f.label)}</strong> ${category(f.id, report)}</li>`).join('')
  const categories = [...groups.values()].map(group =>
    `<li><strong>${esc(group.label)}</strong><ul>${group.findings.map(({finding, entry}) =>
      `<li>${esc(finding.label)}${roots.has(finding.id)?' <span class="root-tag">根因</span>':''}${entry?.reason?` <span class="note">${esc(entry.reason)}</span>`:''}</li>`).join('')}</ul></li>`).join('')
  return `<section class="block report-conclusions"><h3>根因结论</h3>
    ${rootText?`<ul>${rootText}</ul>`:'<p>根因待确认</p>'}
    ${categories?`<h3>涉及的错误类别</h3><ul>${categories}</ul>`:'<p class="note">暂无确认的错误发现</p>'}</section>`
}
function clipping(x, r) {
  const pruned = (r.events ?? []).filter(e => e.phase === 'context_pruned' && e.callId === x.callId)
  const cut = pruned.map(e => [e.step > 0 ? `第 ${e.step} 轮` : '',
    Number.isFinite(e.time) ? new Date(e.time).toLocaleTimeString('zh-CN') : '', `会话事件 ${e.seq}`].filter(Boolean).join(' · '))
  return [x.result.truncated ? '工具返回时已截断' : '', ...cut.map(t=>`模型上下文已裁剪 · ${t}`),
    x.result.redacted?'已脱敏':''].filter(Boolean).map(t=>`<span class="clip-label">${esc(t)}</span>`).join(' ')
}
function evidence(x, result) {
  const r = x.result
  return `<div class="block"><div class="row"><b>${esc(x.check.target || x.tool)}</b><span class="target mono">${esc(x.tool)}</span></div>
    <p>${esc(x.check.question)}</p><pre class="proof-text" tabindex="0">${esc(display(r.value ?? r.reason))}</pre>
    <div class="note mono">${esc(r.locator ?? r.status)} ${clipping(x,result)}</div></div>`
}
function steps(run) {
  const history = [...(run.history ?? [])].sort((a,b)=>a.step-b.step || (a.order ?? 0)-(b.order ?? 0))
  const rounds = new Map()
  const byCall = new Map(history.map((h,i)=>[h.callId,i]))
  const notes = new Map()
  for (const judgment of run.judgments ?? []) {
    const indexes = judgment.callIds.map(id=>byCall.get(id)).filter(i=>i!==undefined)
    if (!indexes.length) continue
    const i = Math.min(...indexes)
    const entries = notes.get(i) ?? []
    entries.push({judgment, indexes})
    notes.set(i,entries)
  }
  history.forEach((h,i)=>{
    if (!rounds.has(h.step)) rounds.set(h.step,[])
    rounds.get(h.step).push([h,i])
  })
  const row = (h, i) => {
    const {check, result, tool, kind} = h
    const checkStatus = result.id?'已取证':({
      missing:'缺失',loaded:'已加载',ok:'参考',error:'调用失败',not_executed:'未执行',
      running:'等待结果',interrupted:'已中断',
    }[result.status] ?? '不可用')
    const judgments = (notes.get(i) ?? []).map(({judgment,indexes})=>`<div class="judgment"><b>判断</b> ${esc(judgment.text)}
      ${refs(judgment.evidenceIds)}${indexes.length>1?` <span class="note">关联检查 ${indexes.map(n=>n+1).join('、')}</span>`:''}</div>`).join('')
    const audited = kind==='execution' && run.investigationDeclarations && run.investigationDeclarations!=='off'
    const purpose = (typeof check.question==='string' && check.question.trim()) || h.intent
    const observation = result.value ?? result.reason ?? ''
    const observationText = typeof observation === 'string' ? observation : JSON.stringify(observation)
    const observed = short(observationText, 180)
    const {if_yes, if_no, ...args} = check
    const hasAssessment = (run.judgments ?? []).some(judgment=>judgment.callIds.includes(h.callId))
    const awaitingAssessment = audited && !hasAssessment &&
      !['running','interrupted','not_executed'].includes(result.status)
    const expanded = opened.has(h.callId)
    return `<div class="step">
    <div class="step-title">
      <span class="num">${i+1}</span><strong>${esc(purpose || check.name || check.path || tool)}</strong><code class="target">${esc(check.target || check.topic || (kind==="rule"?"业务判据":kind==="history"?"历史参考":"执行"))}</code>
      <span class="spacer"></span><span class="badge ${result.id||result.status==='loaded'?'ok':'warn'}">${checkStatus}</span>
    </div>
    <div class="step-body">
      ${audited && !purpose?'<p class="note">检查目的未记录</p>':''}
      <div class="observed"><strong>查询结果</strong><pre>${esc(observed)}</pre>
        ${result.id?`<button class="text" data-do="evidence" data-id="${esc(result.id)}">${icon('link',14)}证据 ${esc(result.id)}</button>`:''}</div>
      ${clipping(h,run)}
      ${judgments}${awaitingAssessment?'<p class="note">查后判断未记录</p>':''}
      <button class="text step-toggle" data-do="toggle" data-id="${esc(h.callId)}" aria-expanded="${expanded}"
        aria-controls="check-details-${i}">调用细节 ${icon('down',14)}</button>
      <div class="step-details" id="check-details-${i}" ${expanded?'':'hidden'}>
        <code class="muted">${esc(tool)}</code>
        ${h.intent && h.intent!==purpose?`<p>${esc(h.intent)}</p>`:''}
        ${Object.keys(args).length?`<pre>${esc(display(args))}</pre>`:''}
        ${if_yes || if_no ? `<div class="branches"><div><span>若是</span>${esc(if_yes)}</div><div><span>若否</span>${esc(if_no)}</div></div>`:''}
        ${!result.id && observed!==observationText?`<pre>${esc(display(observation))}</pre>`:''}
      </div>
    </div></div>`
  }
  const timeline = [...rounds.entries()].map(([step, entries])=>
    `<section class="round"><h3>${step > 0 ? `第 ${esc(step)} 轮` : '准备阶段'} <span class="note">${entries.length} 项调用</span></h3>${entries.map(([h,i])=>row(h,i)).join('')}</section>`
  ).join('')
  const notices = (run.investigationNotices ?? []).filter(n =>
    !history.some(h=>h.callId===n.callId && h.result.status==='not_executed'))
  const assessed = new Set((run.judgments ?? []).flatMap(j=>j.callIds))
  const completed = history.filter(h=>h.kind==='execution' && !['running','not_executed','interrupted'].includes(h.result.status))
  const coverage = run.investigationDeclarations && run.investigationDeclarations!=='off' && completed.length
    ? `<p class="note">查后判断覆盖 ${completed.filter(h=>assessed.has(h.callId)).length} / ${completed.length} 项检查</p>` : ''
  return coverage + (timeline || '<p class="empty">本次没有读取记录</p>') + (notices.length ?
    `<div class="block"><h3>调查声明提示</h3><ul>${notices.map(n=>`<li>第 ${esc(n.step)} 轮 · ${esc(n.message)}</li>`).join('')}</ul></div>` : '')
}
function finding(f, report) {
  return `<div class="block"><h3>${esc(f.label)} ${report.roots.includes(f.id)?'<span class="root-tag">根因</span>':''}${category(f.id,report)}</h3>
    <p>预期　${esc(f.expected)}</p><p>实际　${esc(f.actual)}</p><p>${f.impact==='supported'?'与问题有关':'影响待核实'}　${refs(f.evidence)}</p></div>`
}
function link(l, report) {
  const label = id => esc(report.findings.find(f=>f.id===id).label)
  return `<div class="block"><b>${label(l.from)} → ${label(l.to)}</b><p>${esc(l.mechanism)}　${refs(l.evidence)}</p></div>`
}
function summary(r) {
  const p = r.report
  const lines = (title, xs) => xs.length?`<div class="block"><h3>${title}</h3>${xs.map(s=>`<p>${esc(s)}</p>`).join('')}</div>`:''
  return (p?conclusions(p)+graph(p)+lines('问题现象',[p.phenomenon])+lines('调查摘要',[p.summary])+p.findings.map(f=>finding(f,p)).join('')+p.links.map(l=>link(l,p)).join('')+
    lines('证据缺口',p.gaps)+lines('改进建议',p.suggestions):'') + lines('提交校验',r.corrections??[]) +
    `<p class="note">调查 ${r.turns??0} 步 · 快照 ${esc(r.snapshot??'不可用')}</p>`
}
function verdict(x, originalOpen) {
  const view = x.result?.verdictView
  const raw = `<div class="verdict-raw">${esc(x.verdict)}</div>`
  if (!view) return `<div class="verdict"><h3>评估判词</h3>${raw}</div>`
  const badgeText = view.kind==='decision' ? (view.passed?'通过':'未通过') : (view.passed?'未发现严重问题':'存在严重问题')
  const items = view.items.map(entry=>`<li><div class="row"><b>${esc(entry.label)}</b>
    ${view.kind==='scores'?`<span class="badge warn">${esc(entry.score)} / ${esc(entry.maxScore)}</span>`:''}
    ${view.kind==='checks'?`<span class="badge ${entry.passed?'ok':'warn'}">${entry.passed?'是':'否'}</span>`:''}</div>
    ${entry.reason?`<p class="verdict-raw">${esc(entry.reason)}</p>`:''}
    ${entry.references?.length?`<details><summary>评测引用</summary><ul>${entry.references.map(ref=>`<li class="verdict-raw">${esc(ref)}</li>`).join('')}</ul></details>`:''}</li>`).join('')
  return `<div class="verdict"><div class="row"><h3>评估判词</h3>
    ${view.kind==='scores'?'':`<span class="badge ${view.passed?'ok':'warn'}">${badgeText}</span>`}</div>
    ${items?`<ul class="verdict-items">${items}</ul>`:''}
    <details id="original-verdict" ${originalOpen?'open':''}><summary>查看原文</summary>${raw}</details></div>`
}
function detail() {
  const x = item()
  if (!x) {
    $('#detail').innerHTML='<p class="empty">请选择样本</p>'
    traceFrame=null
    traceKey=null
    return
  }
  const r = x.result, history = r?.history ?? []
  if (!$('#detail-main')) {
    $('#detail').innerHTML = '<div id="detail-main"></div><div class="content" id="trace-panel" hidden></div>'
  }
  const main = $('#detail-main')
  const originalOpen = main.dataset.sample === `${batch.id}/${selected}` && $('#original-verdict')?.open
  main.dataset.sample = `${batch.id}/${selected}`
  const title = `<div class="intro"><div class="heading"><div class="eyebrow"><code>${esc(x.id)}</code>${badge(x)}</div>
    <button data-do="logs" ${r?.snapshot?'':'disabled'}>${icon('log')}DM 日志</button></div>
    <h2>${esc(x.query)}</h2>${verdict(x,originalOpen)}</div>`
  const failed = !r?.report
  main.innerHTML = title + (!r ? `<p class="empty">${x.running?'正在调查…':'等待处理'}</p>` :
    (x.running?'<div class="notice">正在调查 · 已记录 '+history.length+' 次调用</div>':failed?`<div class="empty">${esc(errors[r.reason] || errors[r.status] || '处理失败')} ${esc(r.fields?.join('、'))}
      ${r.status==='model_unavailable' && r.reason?`<p>${esc(r.reason)}</p>`:''}
      ${config.synthetic && r.status==='prepare_error'?'<p>演示模式只接受配套合成样本。</p>':''}</div>`:'') +
    `<div class="tabs">${['调查过程','归因报告','trace视图'].map((label,i)=>
      `<button class="${tab===i?'current':''}" data-do="tab" data-id="${i}" aria-pressed="${tab===i}">${label}${i===0?` <span class="counter">${history.length}</span>`:''}</button>`).join('')}</div>
      ${tab===2?'':`<div class="content">${tab===0?steps(r):summary(r)}</div>`}`)
  renderTrace(x, r)
}

function renderTrace(x, r) {
  const panel = $('#trace-panel')
  panel.hidden = !r || tab!==2
  const key = JSON.stringify([batch.id, x.id, r?.snapshot ?? null])
  if (key!==traceKey) {
    traceKey = key
    traceFrame = null
    traceSent = undefined
    panel.replaceChildren()
  }
  if (panel.hidden) return
  if (!config.viewer || !r.snapshot) {
    panel.innerHTML = `<p class="empty">${config.viewer?'本次调查没有可查看的日志快照':'尚未配置 trace 解析器'}</p>`
    return
  }
  const send = () => {
    if (!traceLoaded || traceSent===traceLocator) return
    traceFrame.contentWindow.postMessage({type:'diagnose.open',version:1,sampleId:x.id,
      snapshot:r.snapshot,locator:traceLocator},new URL(config.viewer).origin)
    traceSent = traceLocator
  }
  if (!traceFrame) {
    const iframe = document.createElement('iframe')
    traceFrame = iframe
    traceLoaded = false
    iframe.title = '内部 DM 日志解析器'
    iframe.setAttribute('sandbox','allow-scripts allow-same-origin')
    iframe.referrerPolicy = 'no-referrer'
    iframe.addEventListener('load',()=>{
      if (traceFrame!==iframe) return
      traceLoaded = true
      traceSent = undefined
      send()
    })
    iframe.src = config.viewer
    panel.replaceChildren(iframe)
  } else {
    send()
  }
}

async function api(path, options) {
  const r=await fetch('/api/'+path,{...options,headers:{'X-Diagnose':'1'}})
  if(!r.ok) throw Error((await r.json()).detail || '请求失败')
  return r.json()
}
let revision=0
function applySelection(x) {
  const line = x?.line ?? null
  const reset = line !== selected || !current || !x
  const changed = reset || JSON.stringify(current)!==JSON.stringify(x)
  selected = line
  current = x ?? null
  if (reset) {
    tab=0
    traceLocator=null
    opened=new Set()
  }
  if (x) localStorage.setItem('diagnose-selection-v2',JSON.stringify([batch.id,line]))
  renderList()
  if (changed) detail()
}
function samplePage(id, offset=0, anchor=null) {
  const params=new URLSearchParams({offset,limit:config.workbench.pageSize,query:$('#search').value.trim(),state:filter||''})
  if(anchor!==null) params.set('anchor',anchor)
  return api(`batches/${id}/samples?${params}`)
}
function sampleDetail(id,line) {
  return line == null ? Promise.resolve(null) : api(`batches/${id}/samples/${line}`)
}
async function select(line) {
  const seq=++revision, id=batch.id
  const x=await sampleDetail(id,line)
  if(seq===revision) applySelection(x)
}
async function loadBatch(id, line=null, legacyIndex=null) {
  const seq=++revision
  $('#search').value = filter = ''
  const legacyOffset = legacyIndex===null?0:Math.floor(legacyIndex/config.workbench.pageSize)*config.workbench.pageSize
  const [b,p]=await Promise.all([api(`batches/${id}?summary=true`),samplePage(id,legacyOffset,line)])
  if(seq!==revision) return
  const target = p.items.find(x=>x.line===line) ?? p.items[legacyIndex===null?0:legacyIndex-p.offset] ?? p.items[0]
  const x=await sampleDetail(id,target?.line)
  if(seq!==revision) return
  batch=b; page=p; selected=null; current=null; refreshRequired=false
  $('#cases').scrollTop = $('#cases').scrollLeft = 0
  renderBatch()
  applySelection(x)
}
async function loadPage(offset) {
  if (!batch) return
  const seq=++revision, id=batch.id
  const p=await samplePage(id,offset)
  if(seq!==revision) return
  const target=p.items.find(x=>x.line===selected) ?? p.items[0]
  const x=await sampleDetail(id,target?.line)
  if(seq!==revision) return
  page=p
  $('#cases').scrollTop=0
  applySelection(x)
}
async function refresh(action) {
  if (!batch || (!action && !refreshRequired && batch.done===batch.total)) return
  const seq=action?++revision:revision, id=batch.id, line=selected
  let b
  if(action) {
    b=await api(`batches/${id}/${action}?summary=true`,{method:'POST'})
    if(batch?.id===id) {
      batch=b
      refreshRequired=true
      renderBatch()
    }
  } else {
    b=await api(`batches/${id}?summary=true`)
  }
  const p=await samplePage(id,page.offset)
  if(seq!==revision || selected!==line) return
  const target=p.items.find(x=>x.line===line) ?? p.items[0]
  const x=await sampleDetail(id,target?.line)
  if(seq!==revision || selected!==line) return
  batch=b; page=p; refreshRequired=false
  renderBatch()
  applySelection(x)
}
function failure(e) { notify(e.message || '刷新失败') }
async function poll() {
  try { await refresh() } catch(e) { failure(e) }
  setTimeout(poll,config.workbench.pollIntervalMs)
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
    <p class="note">UTF-8 编码，样本数量不限。${config.maxUploadBytes===null?'文件大小不限。':`文件上限 ${esc(config.maxUploadBytes)} 字节。`}每行包含 id、query、verdict 和日志来源。</p>
    ${config.synthetic?'<div class="notice">演示模式只识别合成样本。<button class="text" data-do="template">下载示例文件</button></div>':''}
    <label for="name">批次名称</label><input id="name" maxlength="255" placeholder="默认使用文件名">
    <label for="provider">模型来源</label><select id="provider"><option value="" disabled>请选择模型来源</option>${config.providers.map(p=>
      `<option value="${esc(p.id)}" ${p.available?'':'disabled'}>${esc(p.name)}${p.available?'':' · 缺少服务端凭据'}</option>`).join('')}</select>
    <label for="model">模型</label><select id="model"></select>
    <label for="level">调查等级</label><select id="level">${config.levels.map(l=>`<option value="${esc(l.id)}">${esc(l.label)}${l.description?' · '+esc(l.description):''}</option>`).join('')}</select>
    <label for="steps">最大调查步数（留空为不限）</label><input id="steps" type="number" min="1" step="1" placeholder="不限">
    <label for="seconds">最长调查时间（秒，留空为不限）</label><input id="seconds" type="number" min="1" step="1" placeholder="不限">
    <p class="note">任务在服务器执行，批次和证据对本服务的所有用户可见。</p><p role="alert" class="fail" id="issue"></p>`,
    '<button data-do="close">取消</button><button class="primary" data-do="run">开始归因</button>')
  const source = $('#provider')
  const level = $('#level')
  level.value=config.defaultLevel
  const showBudget=()=>{
    const budget=config.levels.find(l=>l.id===level.value).budget
    $('#steps').value=budget.steps??''
    $('#seconds').value=budget.seconds??''
  }
  level.addEventListener('change',showBudget)
  showBudget()
  source.value = config.providers.find(p=>p.available && p.id===config.defaultModel.provider)?.id ?? ''
  const showModels = () => {
    const models = config.providers.find(p=>p.available && p.id===source.value)?.models ?? []
    $('#model').innerHTML = models.map(m=>`<option value="${esc(m.id)}">${esc(m.name)}</option>`).join('')
    if (source.value===config.defaultModel.provider) $('#model').value = config.defaultModel.model
    $('#model').disabled = !models.length
    dialog.querySelector('[data-do="run"]').disabled = !models.length
    $('#issue').textContent = models.length ? '' : (config.providers.some(p=>p.available)
      ? '默认模型来源不可用，请手动选择其他来源' : '没有可用的模型连接')
  }
  source.addEventListener('change', showModels)
  showModels()
}
async function upload(button) {
  const file=$('#file').files[0]
  const issue=$('#issue')
  if (!file) { issue.textContent='请选择样本文件';return }
  if (config.maxUploadBytes!==null && file.size>config.maxUploadBytes) { issue.textContent='文件超过配置的上传大小上限';return }
  if (['steps','seconds'].some(k=>!$('#'+k).validity.valid)) { issue.textContent='预算须为正整数，留空表示不限';return }
  button.disabled=true
  try {
    const name=$('#name').value.trim() || file.name.replace(/\.jsonl$/i,'')
    const params=new URLSearchParams({name,file:file.name,level:$('#level').value,provider:$('#provider').value,model:$('#model').value})
    const defaults=config.levels.find(l=>l.id===$('#level').value).budget
    for(const key of ['steps','seconds']){
      const value=$('#'+key).value
      if(value!==String(defaults[key]??'')) params.set(key,value||'null')
    }
    const b=await api('batches?'+params,{method:'POST',body:file})
    dialog.close()
    await loadBatch(b.id)
  } catch(e) { issue.textContent=e.message || '读取失败，请检查文件' }
  finally { button.disabled=false }
}
function showEvidence(id) {
  const r = item().result
  const match = r.history.find(h=>h.result.id===id)
  if (!match) return
  const trace = config.viewer && match.kind==='execution' && match.result.locator
  modal(`证据 ${id}`, evidence(match,r), trace?
    `<button data-do="trace-evidence" data-id="${esc(id)}">在 trace 视图中查看</button>`:'',true)
}
function openTrace(id) {
  traceLocator = id ? item().result.history.find(h=>h.result.id===id)?.result.locator ?? null : null
  if (dialog.open) dialog.close()
  tab=2
  detail()
}
async function history(offset=0) {
  const result=await api(`batches?offset=${offset}&limit=${config.workbench.pageSize}`)
  batches=result.items
  batchHistoryOffset=result.offset
  modal('批次记录','<p class="note">服务器共享记录 · 按创建时间倒序</p>'+batches.map((b,i)=>
    `<div class="block"><div class="heading"><b>${esc(b.name)}</b><button data-do="open" data-id="${i}">查看</button></div>
    <p class="note">${esc(b.time)} · ${b.done} / ${b.total} 条 · 失败 ${b.failed} 条 ${b.stopped?' · 已停止':''}</p></div>`).join(''),
    `<button data-do="history-prev" ${offset===0?'disabled':''}>上一页</button><span class="note">${result.total?offset+1:0}–${offset+batches.length} / ${result.total}</span><button data-do="history-next" ${offset+batches.length>=result.total?'disabled':''}>下一页</button>`)
}
function help() {
  if (!config) return
  modal('使用说明',`<div class="block"><h3>新建批次</h3><p>上传 JSONL 后选择调查等级。服务器后台执行，刷新后可继续查看。导出结果包含证据片段，请按内部数据保管。</p></div>
    <div class="block"><h3>调查与归因</h3><p>调查过程按检查顺序展示理由、结果和判断。归因报告汇总错误类别、根因与故障因果链，点击节点或箭头可查看证据。</p></div>
    <div class="block"><h3>复查日志</h3><p>点击证据编号查看观测片段。${config.viewer?'可从证据切换到 trace视图。':'当前可查看已保存的片段。'}</p></div>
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
    case 'sample':select(i).catch(failure);break
    case 'page-prev':loadPage(Math.max(0,page.offset-page.limit)).catch(failure);break
    case 'page-next':loadPage(page.offset+page.limit).catch(failure);break
    case 'history-prev':history(Math.max(0,batchHistoryOffset-config.workbench.pageSize)).catch(failure);break
    case 'history-next':history(batchHistoryOffset+config.workbench.pageSize).catch(failure);break
    case 'tab':if(i===2) openTrace();else {tab=i;detail()}break
    case 'toggle':
      if(opened.has(id)) opened.delete(id);else opened.add(id)
      button.setAttribute('aria-expanded',String(opened.has(id)))
      button.nextElementSibling.hidden=!opened.has(id)
      break
    case 'finding':modal('异常发现',finding(report.findings[i],report));break
    case 'link':modal('传播依据',link(report.links[i],report));break
    case 'evidence':showEvidence(id);break
    case 'trace-evidence':openTrace(id);break
    case 'logs':openTrace();break
    case 'filters':filters();break
    case 'filter':filter=id;$('#menu').hidden=true;loadPage(0).catch(failure);break
  }
})
let searchTimer
$('#search').oninput=()=>{
  clearTimeout(searchTimer)
  if(batch) searchTimer=setTimeout(()=>loadPage(0).catch(failure),200)
}
async function init() {
  config=await fetch('/api/config').then(r=>{if (!r.ok) throw Error();return r.json()})
  document.title = config.displayName
  $('#brand-name').textContent = config.displayName
  $('.brand').setAttribute('aria-label',config.displayName)
  $('nav [data-do="home"]').textContent = config.displayName
  $('#mode').textContent=config.synthetic?'演示模式':'内部模式'
  const latest=await api('batches?offset=0&limit=1')
  let keep=[]
  let legacy=[]
  try {
    keep=JSON.parse(localStorage.getItem("diagnose-selection-v2") || "[]")
    if(!keep.length) legacy=JSON.parse(localStorage.getItem("diagnose-selection") || "[]")
  } catch {}
  setTimeout(poll,config.workbench.pollIntervalMs)
  if(latest.items.length) {
    try {
      if(keep.length) return await loadBatch(keep[0],keep[1])
      if(legacy.length) return await loadBatch(legacy[0],null,legacy[1])
    } catch {}
    return loadBatch(latest.items[0].id)
  }
  if(config.synthetic){
    $('#detail').innerHTML='<div class="empty"><h2>用三条合成样本体验归因</h2><p>同样的亮度调节问题，比较不同执行路径和证据缺口。</p><button class="primary" data-do="demo">运行示例批次</button></div>'
    return
  }
  $('#detail').innerHTML='<div class="empty"><h2>还没有调查样本</h2><p>新建批次，上传 JSONL 文件开始归因。</p></div>'
}
init().catch(()=>$('#detail').innerHTML='<p class="empty">加载失败，请检查服务并刷新页面。</p>')
