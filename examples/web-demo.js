import { readFileSync } from 'node:fs'
import base from './plugin.js'

// Additional synthetic cases for exploring the UI. The paired CLI fixtures stay intact.
const extras = [
  ['打开蓝牙', '设备打开了无线网络', '蓝牙', '无线网络', 'wifi_on', '快捷设置'],
  ['把音量调到 30%', '音量被调到 80%', '30%', '80%', 'volume_set(80)'],
  ['明早七点叫我起床', '设备创建了倒计时', '闹钟', '倒计时', 'timer_start', '计时器'],
  ['关闭客厅的灯', '设备关闭了卧室的灯', '客厅', '卧室', 'light_off(bedroom)', '灯光控制'],
  ['暂停播放音乐', '设备切换到了下一首', '暂停', '下一首', 'music_next', '音乐播放']
]
const paired = readFileSync(new URL('./samples.jsonl', import.meta.url), 'utf8').trim().split(/\r?\n/).map(JSON.parse)
export const samples = [paired[0], ...extras.map(([query, verdict], i) => ({
  id: 'case-' + (4 + i), query, verdict, dm_log_path: 'synthetic/' + (4 + i)
})), ...paired.slice(1)]

async function prepare(row, signal) {
  const match = samples.find(s => s.id === row.id && s.query === row.query && s.verdict === row.verdict && s.dm_log_path === row.dm_log_path)
  if (!match) throw Error('only bundled synthetic fixtures are available')
  const fixture = extras[Number(row.id.slice(5)) - 4]
  if (!fixture) return base.prepare(row, signal)
  const [, , expected, actual, call, skill] = fixture
  const snapshot = 'demo-v1-' + row.id
  return {
    snapshot,
    views: [{ id: 'execution', description: '工具执行和请求目标' }, { id: 'caller', description: '调用来源' }],
    async read(target) {
      if (target === 'caller' && !skill) return { status: 'missing', reason: '缺少参数来源，无法判断偏差产生在哪一环。' }
      const value = target === 'caller' ? skill + ' -> ' + call : JSON.stringify({ expected, actual, call })
      return { status: 'ok', value, locator: snapshot + '#/' + target, truncated: false, redacted: false }
    }
  }
}

async function choose(request) {
  const input = JSON.parse(request.messages.find(m => m.role === 'user').content)
  if (input.views[0].id !== 'execution') return base.choose(request)
  const [exec, caller] = request.messages.filter(m => m.role === 'tool').map(m => JSON.parse(m.content))
  if (!exec) return { name: 'read_trace', arguments: { target: 'execution', question: '工具执行目标与请求一致吗？',
    if_yes: '一致则复核设备反馈', if_no: '不一致则追查调用来源' } }
  if (!caller) return { name: 'read_trace', arguments: { target: 'caller', question: '能否确认直接发起调用的技能？',
    if_yes: '核对技能发出的调用', if_no: '保留现象，记录上游证据缺口' } }
  const { expected, actual, call } = JSON.parse(exec.value)
  const known = caller.status === 'ok'
  return { name: 'submit_report', arguments: {
    findings: [{ id: 'call', label: '工具调用错误', fact: '预期为' + expected + '，实际执行' + call + '，结果为' + actual,
      evidence: known ? [exec.id, caller.id] : [exec.id], impact: 'supported' }],
    links: [], roots: known ? ['call'] : [], gaps: known ? [] : [caller.reason],
    suggestions: known ? ['检查技能对目标和调用参数的映射。'] : []
  } }
}

export default { version: '1.0', prepare, choose }
