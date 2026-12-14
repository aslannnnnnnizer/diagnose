import { createReadStream } from 'node:fs'
import { createInterface } from 'node:readline'
import { pathToFileURL } from 'node:url'
import { once } from 'node:events'
import { diagnose } from './src/worker.js'

const [input, adapter, level = 'basic'] = process.argv.slice(2)
const demo = input === '--demo'
if (!demo && (!input || !adapter)) {
  console.error('node cli.js <input.jsonl> <trusted-plugin.js> [basic|deep]')
  process.exit(2)
}
const plugin = (await import(demo ? './examples/plugin.js' : pathToFileURL(adapter).href)).default
const file = demo ? new URL('./examples/samples.jsonl', import.meta.url) : input
const lines = createInterface({ input: createReadStream(file, { encoding: 'utf8' }), crlfDelay: Infinity })
let line = 0
for await (const text of lines) {
  line++
  if (!text.trim()) continue
  let row
  try { row = JSON.parse(text.trim()) } catch { row = null }
  const result = await diagnose(row, plugin, { level })
  if (result.status !== 'submitted') process.exitCode = 1
  if (!process.stdout.write(JSON.stringify({ line, ...result }) + '\n')) await once(process.stdout, 'drain')
}
