# 归因工作台和内部 HTML 解析器

## 两个独立的接入点

- **Worker 查证据**。在内部插件内把已有工具包装成 [prepare 和 read](integration.md)。日志读取、下载、解析、缓存写入和释放都可沿用内部工具。保存快照由内部准备模块负责，Agent 只查询该次固定版本。快照标识需要在 close 后仍能由解析器解析，不能指向已删除的临时文件。
- **人看日志**。将已有 HTML 部署在单独的内部站点，配置 DIAGNOSE_VIEWER。未配置时「DM 日志」只展示本样本已查的 trace 片段。点击证据编号时也可定位到单条出处。知识库和手册引用不会发给日志页。

## 服务端配置

Node.js 24，依赖安装和默认演示见 [README](../README.md)。生产接入时使用内部的可信插件路径，不能从上传内容动态加载代码。以下地址是占位示例。可以单独配置模型插件或解析页。

```powershell
$env:DIAGNOSE_PLUGIN = "./private/plugin.mjs"
$env:DIAGNOSE_VIEWER = "https://logs.example.internal/viewer/"
npm start
```

```sh
DIAGNOSE_PLUGIN=./private/plugin.mjs DIAGNOSE_VIEWER=https://logs.example.internal/viewer/ npm start
```

默认监听 127.0.0.1:4317，端口可用 PORT 修改。服务器共享使用时，前置带身份认证和访问控制的反向代理，设置 DIAGNOSE_ORIGIN 为工作台对外完整来源（例如 https://diagnose.example.internal），保留 Host，代理读取超时覆盖单次调查。服务自身不含用户鉴权。上传的路径和 URL 只交给内部准备模块，做好访问授权、允许列表和内容限制。

## HTML 页面接收协议 v1

工作台通过 iframe 加载固定页面。仅允许 HTTPS 或回环 HTTP 开发地址。解析器与工作台需要不同源，并允许工作台嵌入。iframe 开启脚本和自身源权限。请在解析器页面 load 完成前注册 [示例监听器](../examples/viewer.html)，将 dashboardOrigin 改为工作台的精确来源，保留来源和父窗口检查。

每次 iframe 加载完成，工作台向指定来源发送一次 postMessage。示例消息如下。

```json
{"type":"diagnose.open","version":1,"sampleId":"case-1","snapshot":"demo-v1-case-1","locator":"demo-v1-case-1#/route"}
```

「DM 日志」入口的 locator 为 null。单条证据入口使用 read 返回的 locator。解析器自行鉴权，通过 sampleId 和 snapshot 查对应日志，必要时滚动到 locator。所有标识都应脱敏，不能作为访问凭证。工作台不在 URL 中拼接日志，不向解析页发送原始日志、判词或下载地址。

## 首版范围

- 默认演示是合成日志和模拟模型，只能处理配套数据。内部模式默认空白，需上传 JSONL。每批最多 500 行非空样本、10 MiB，每次接口请求最多 1 MiB。
- 浏览器逐行调用 POST /api/run，调查记录在单样本完成后展示。停止按钮在当前样本结束后生效。刷新或关闭页面会丢失批次和后续任务，当前请求可能继续运行。批次记录仅当前页面可见，导出 JSONL 含 query、判词和观察片段，按内部数据管理。没有服务端持久队列。
- 故障因果链依据 report.links，调查过程依据 history。多分支、并列异常或长链用节点与关系清单显示。点击箭头可看传播依据。条件描述来自取证请求，展示模型提出的检查和已记录的观察。根因未知时保留缺口。
