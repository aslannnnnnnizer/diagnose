import { execFile } from 'node:child_process'
import { open, realpath } from 'node:fs/promises'
import { isAbsolute, relative, resolve, sep } from 'node:path'
import { ToolArgsError } from '@deepseek-ai/dsh-tools'
import type { ToolDefinition } from '@deepseek-ai/dsh-tools'

const resourceSizeLimit = 1024 * 1024
const readWindow = 4_000
const id = { type: 'string', minLength: 1, maxLength: 128 }
export const checkPrefix = 'DIAGNOSE_CHECK_ID='

interface ResourceRead {
  skill?: unknown
  path?: unknown
  offset?: unknown
}

function output(render: (value: any) => string): ToolDefinition['output'] {
  return { schema: { type: 'object', additionalProperties: true },
    render: (_args, value) => [{ type: 'text', text: render(value) }] }
}

function validateReport(settings, report, signal: AbortSignal): Promise<any> {
  const data = JSON.stringify({ report, snapshot: settings.snapshot, catalog: settings.catalog })
  return new Promise((resolveResult, reject) => {
    const child = execFile(settings.python, ['-m', 'backend.submit', resolve('observations.jsonl')], {
      cwd: settings.root, signal, maxBuffer: 8 * 1024 * 1024, windowsHide: true,
    }, (error, stdout) => {
      if (error) { reject(new Error('报告校验进程未能完成')); return }
      try { resolveResult(JSON.parse(stdout)) } catch { reject(new Error('报告校验响应不可用')) }
    })
    child.stdin?.on('error', () => {})
    child.stdin?.end(data)
  })
}

function containsPath(directory: string, path: string) {
  const offset = relative(directory, path)
  return offset === '' || (!isAbsolute(offset) && offset !== '..' && !offset.startsWith('..' + sep))
}

async function readResource(args: ResourceRead | undefined, roots: string[], skills: Map<string, string>, signal: AbortSignal) {
  const base = typeof args?.skill === 'string' ? skills.get(args.skill) : undefined
  const path = args?.path
  const offset = args?.offset ?? 0
  if (!base || typeof path !== 'string' || path.length > 512 || isAbsolute(path) || /[:\0]/.test(path)
    || path.split(/[\\/]/).includes('..') || !/\.(md|txt)$/i.test(path)
    || typeof offset !== 'number' || !Number.isSafeInteger(offset) || offset < 0) {
    throw new ToolArgsError(['请选择已加载 Skill 中的 Markdown 或文本资料，并使用相对路径'])
  }
  try {
    const directory = await realpath(base)
    const allowed = await Promise.all(roots.map(root => realpath(root).catch(() => null)))
    const actual = await realpath(resolve(base, path))
    if (!allowed.some(root => root && containsPath(root, directory)) || !containsPath(directory, actual)) {
      throw new ToolArgsError(['资料超出该 Skill 的目录'])
    }
    signal.throwIfAborted()
    const file = await open(actual, 'r')
    try {
      const stat = await file.stat()
      if (!stat.isFile() || stat.size > resourceSizeLimit) throw new ToolArgsError(['资料类型或大小超出读取范围'])
      const bytes = Buffer.alloc(stat.size + 1)
      let count = 0
      while (count < bytes.length) {
        signal.throwIfAborted()
        const { bytesRead } = await file.read(bytes, count, bytes.length - count, count)
        if (!bytesRead) break
        count += bytesRead
      }
      if (count !== stat.size) throw new ToolArgsError(['资料已变更，请重新读取'])
      const content = Array.from(new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, count)))
      if (offset > content.length) throw new ToolArgsError(['读取偏移超出资料范围'])
      return { text: content.slice(offset, offset + readWindow).join(''),
        nextOffset: offset + readWindow < content.length ? offset + readWindow : null }
    } finally {
      await file.close()
    }
  } catch (error) {
    if (error instanceof ToolArgsError || signal.aborted) throw error
    throw new ToolArgsError(['无法读取该 Skill 资料，请核对相对路径及 UTF-8 编码'])
  }
}

export function registerTools(ctx, settings, skills: Map<string, string>,
  correction: (callId: string, message: string) => void) {
  ctx.tools.register({
    name: 'submit_report', host: 'independent', description: '提交实际调查后的最终归因报告。证据不足时保留已核实发现和不确定性，填写 roots=[] 及具体 gaps，同样可以有效完成调查。按反馈修正报告，校验通过时结束调查。',
    parameters: { type: 'object', properties: { report: settings.reportSchema }, required: ['report'], additionalProperties: false },
    output: output(() => '报告已通过校验。'),
    async execute(args, exec) {
      if (!args || typeof args !== 'object' || !Object.hasOwn(args, 'report')) {
        throw new ToolArgsError(['需要提供 report 对象'])
      }
      const result = await validateReport(settings, (args as {report: unknown}).report, exec.signal)
      if (result.error) {
        correction(exec.callId, result.error)
        throw new ToolArgsError([result.error])
      }
      exec.concludeTurn()
      return result
    },
  } satisfies ToolDefinition)
  if (settings.skills.length) ctx.tools.register({
    name: 'read_skill_resource', host: 'independent', description: '按相对路径分页读取已加载 Skill 的 Markdown 或文本资料。',
    parameters: { type: 'object', properties: {skill: id, path: {type: 'string', maxLength: 512},
      offset: {type: 'integer', minimum: 0}}, required: ['skill', 'path'], additionalProperties: false },
    output: output(value => value.text + (value.nextOffset === null ? '' : `\n[资料未读完，下一次 offset=${value.nextOffset}]`)),
    async execute(args, exec) { return readResource(args as ResourceRead, settings.skills, skills, exec.signal) },
  } satisfies ToolDefinition)
}
