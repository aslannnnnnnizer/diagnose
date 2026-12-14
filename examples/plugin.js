import { skillReader } from '../src/extensions.js'

// In-memory fixtures only. No file or network access.
const fixtures = new Map([
  ['case-1', { tool: 'volume_up', skill: 'audio', route: 'volume' }],
  ['case-2', { tool: 'volume_up', skill: 'display', route: 'brightness' }],
  ['case-3', { tool: 'volume_up', skill: 'audio' }]
])

export async function prepare(row, signal) {
  signal.throwIfAborted()
  const data = fixtures.get(row.id)
  if (!data || row.dm_log_path !== 'synthetic/' + row.id.at(-1)) throw Error('unmatched sample')
  const snapshot = 'demo-v1-' + row.id
  return {
    snapshot,
    views: [
      { id: 'tool', description: '实际执行成功的工具' },
      { id: 'skill', description: '选定技能及它发起的调用' },
      { id: 'route', description: '分发意图及它直接选定的技能' }
    ],
    async read(target, signal) {
      signal.throwIfAborted()
      if (!Object.hasOwn(data, target)) return { status: 'missing', reason: '该批次未记录分发' }
      const values = { tool: data.tool, skill: data.skill + ' -> ' + data.tool, route: data.route + ' -> ' + data.skill }
      return { status: 'ok', locator: snapshot + '#/' + target, value: values[target], truncated: false, redacted: false }
    },
    extensions: [skillReader({ 'display-v1': '亮度请求应操作显示设置。先核对实际生效的工具。' })]
  }
}

// Deterministic stand-in for a model. It sees only the actual model request.
export async function choose({ messages, tools }) {
  const results = messages.filter(m => m.role === 'tool').map(m => JSON.parse(m.content))
  const [tool, skill, route] = results
  const canRead = tools.some(t => t.name === 'read_trace')
  const read = (target, question, if_yes, if_no) => ({ name: 'read_trace', arguments: { target, question, if_yes, if_no } })
  if (canRead && !tool) return read('tool', '是否实际执行了音量工具？', '若是则查调用方', '若否需复核端侧现象')
  if (canRead && tool?.value === 'volume_up' && !skill)
    return read('skill', '显示技能是否选错工具？', '显示技能调用音量工具支持选工具错误', '音频技能发起时继续查路由')
  if (canRead && skill?.value === 'audio -> volume_up' && !route)
    return read('route', '音量意图是否直接选中音频技能？', '支持意图错误传播', '应保留技能选择异常，不能确认意图错误')

  const report = { findings: [], links: [], roots: [], gaps: [], suggestions: [] }
  function finding(id, label, fact, ...evidence) {
    report.findings.push({ id, label, fact, evidence, impact: 'supported' })
  }
  if (tool?.value === 'volume_up') finding('tool', '工具选择错误', '亮度请求实际执行 volume_up，改变了音量', tool.id)
  if (skill?.value === 'display -> volume_up') {
    report.roots.push('tool')
    report.suggestions.push('检查显示技能的工具映射')
  } else if (skill?.value === 'audio -> volume_up') {
    finding('skill', '技能选择错误', '亮度请求交由音频技能处理', skill.id)
    report.links.push({ from: 'skill', to: 'tool', mechanism: '音频技能直接调用音量工具', evidence: [skill.id, tool.id] })
    if (route?.value === 'volume -> audio') {
      finding('intent', '意图错误', '亮度被识别为音量并分发至音频技能', route.id)
      report.links.push({ from: 'intent', to: 'skill', mechanism: '分发记录显示音量意图直接选择音频技能', evidence: [route.id] })
      report.roots.push('intent')
      report.suggestions.push('检查亮度与音量意图的区分判据')
    }
  }
  if (!report.roots.length) report.gaps.push(route?.reason ?? '尚无足够上游证据确认根因')
  return { name: 'submit_report', arguments: report }
}

export default { version: '1.0', prepare, choose }
