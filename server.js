import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import { diagnose } from './src/worker.js'
import demo, { samples } from './examples/web-demo.js'

const assets = new Map([['/', 'index.html'], ['/app.js', 'app.js'], ['/style.css', 'style.css'], ['/mark.svg', 'mark.svg']])
const types = { html: 'text/html', js: 'text/javascript', css: 'text/css', svg: 'image/svg+xml' }

function trustedPage(value) {
  if (!value) return null
  const url = new URL(value)
  const local = ['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)
  if (url.username || url.password || !(url.protocol === 'https:' || local && url.protocol === 'http:'))
    throw Error('Use an approved HTTPS viewer or a loopback development server')
  return url
}

export function dashboard({ plugin = demo, viewer, publicOrigin } = {}) {
  const page = trustedPage(viewer)
  const external = publicOrigin ? trustedPage(publicOrigin).origin : null
  const synthetic = plugin === demo
  if (page && page.origin === external) throw Error('Host the viewer on its own origin')
  return createServer(async (req, res) => {
    const port = req.socket.localPort
    const origins = external ? [external] : ['http://127.0.0.1:' + port, 'http://localhost:' + port]
    const viewerPage = page && !origins.includes(page.origin) ? page : null
    const json = (status, body) => {
      res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' })
      res.end(JSON.stringify(body))
    }
    res.setHeader('Cache-Control', 'no-store')
    res.setHeader('X-Content-Type-Options', 'nosniff')
    res.setHeader('Referrer-Policy', 'no-referrer')
    res.setHeader('Content-Security-Policy', "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; frame-src " + (viewerPage?.origin ?? "'none'"))
    if (!origins.some(o => new URL(o).host === req.headers.host) ||
        req.headers.origin && !origins.includes(req.headers.origin) ||
        req.headers['sec-fetch-site'] === 'cross-site') return json(403, { error: '来源未获允许' })
    try {
      if (req.method === 'GET' && assets.has(req.url)) {
        const file = assets.get(req.url)
        const data = await readFile(new URL('./web/' + file, import.meta.url))
        res.writeHead(200, { 'Content-Type': types[file.split('.').pop()] + '; charset=utf-8' })
        return res.end(data)
      }
      if (req.method === 'GET' && req.url === '/api/config') {
        return json(200, { synthetic, samples: synthetic ? samples : [], viewer: viewerPage?.href ?? null })
      }
      if (req.method !== 'POST' || req.url !== '/api/run') return json(404, { error: '未知接口' })
      if (req.headers['content-type'] !== 'application/json' || req.headers['x-diagnose'] !== '1')
        return json(415, { error: '请求格式错误' })
      const chunks = []
      let bytes = 0
      for await (const chunk of req) {
        bytes += chunk.length
        if (bytes > 1024 * 1024) return json(413, { error: '单行超过 1 MiB' })
        chunks.push(chunk)
      }
      const { row, level } = JSON.parse(Buffer.concat(chunks).toString('utf8')) ?? {}
      if (!['basic', 'deep'].includes(level)) return json(400, { error: '未知调查等级' })
      const result = await diagnose(row, plugin, { level })
      return json(200, result)
    } catch (error) {
      return json(error instanceof SyntaxError ? 400 : 500, { error: '处理失败，请核对样本和插件' })
    }
  })
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { DIAGNOSE_PLUGIN, DIAGNOSE_VIEWER, DIAGNOSE_ORIGIN, PORT = '4317' } = process.env
  const plugin = DIAGNOSE_PLUGIN ? (await import(pathToFileURL(DIAGNOSE_PLUGIN).href)).default : demo
  if (!plugin?.prepare || !plugin.choose || plugin.version !== '1.0') throw Error('需要 v1.0 插件')
  const server = dashboard({ plugin, viewer: DIAGNOSE_VIEWER, publicOrigin: DIAGNOSE_ORIGIN })
  server.listen(Number(PORT), '127.0.0.1', () => console.log('Diagnose  http://127.0.0.1:' + server.address().port))
}
