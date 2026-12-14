# 内部接入 · 契约 1.0

先用合成样例分别联调。私有项目固定框架提交和 lockfile。复制 `examples/internal.mjs` 到 `private/plugin.mjs`，按需实现同目录的 `ports.mjs`。也可以直接提供默认导出 `{ version: '1.0', prepare, choose }`。插件是服务端可信代码，上传者只提供数据。

## 1　样本和日志准备

第一版交换格式为 UTF-8 JSONL。上传模块可自行适配 Excel 等来源。每行的 `id` 是平台分配的样本标识，`verdict` 是评测判词或现网问题描述。额外字段仅交给准备模块。完整样例见 [samples.jsonl](../examples/samples.jsonl)。

```json
{"id":"case-1","query":"调高屏幕亮度","verdict":"设备调高了音量","dm_log_path":"synthetic/1","dm_log_url":"https://example.invalid/1"}
```

- `prepareWith` 先调用 `local(path, signal)`。路径不可用时返回 undefined，才会调用 `download(url, signal)`。未提供路径可直接走下载。两者都没有可用来源则返回 source_missing。
- 路径和 URL 均来自上传文件。内部只允许指定根目录、授权主机和协议，校验真实路径、重定向、大小和超时。下载脚本使用独立参数。拒绝访问时抛出 `new PreparationError('access_denied')`，不会回退。框架不主动打开文件或下载。
- `verifyAndOpen(row, source, signal)` 做必要解析，用内部执行标识确认同一次请求，不能只比 query。对应不明时拒绝交给模型。可抛出 mismatch、parse_failed、download_failed。原始异常不传给模型，内部另存排障记录。准备未成功时由插件清理已打开的资源。
- 成功返回下列对象。snapshot 是固定版本的脱敏标识，不能放带签名的 URL。目录按模块、调用或循环切片，由插件决定粒度。只把必要信息交给模型。

```js
{
  snapshot: 's1-v3',
  views: [{ id: 'call.7', description: '第 7 次技能调用的输入输出' }],
  async read(target, signal) {
    return { status: 'ok', value: 'display -> volume_up', locator: 's1-v3#/calls/7',
             truncated: false, redacted: false }
  },
  extensions: [],   // 可选
  async close() {}  // 可选，释放临时文件和句柄
}
```

无记录返回 `{status:'missing', reason:'该批未记录'}`，不可用返回 `{status:'unavailable', reason:'权限不足'}`。value 为非空文本，结构化数据先序列化。上限 8000 字符，超长应在内部切片并声明截断。视图 ID 唯一，限 80 位英数或 _ . -，目录 1 至 64 项。一般文本含 query 和 verdict 限 2000 字符。准确校验见 [contracts.js](../src/contracts.js)。

**不接模型验收**　从项目根目录运行这段 ES 模块代码，把 demo.prepare 换成自己的函数，使用对应合成行与已知可读视图。它会检查两次读取能否重现，业务对应关系另用错配样本验证。

```js
import { verifyReader } from './src/verify.js'
import demo from './examples/plugin.js'
const row = { id:'case-1', query:'调亮度', verdict:'调错', dm_log_path:'synthetic/1' }
console.log(await verifyReader(demo.prepare, row, 'tool'))
```

## 2　接模型

`choose({messages, tools}, signal)` 每轮收到完整消息和本轮允许的工具定义。返回一个 `{ name, arguments }`，arguments 是对象。示例检查如下。

```json
{"name":"read_trace","arguments":{"target":"call.7","question":"显示技能是否选错工具？","if_yes":"若调用音量工具，核实实际执行结果","if_no":"若技能本身是音频，向上核实分发"}}
```

模型按当轮 schema 调用 submit_report。消息采用文本及 function tool_calls，工具定义为 name、description、parameters。兼容 Chat Completions 的内网网关可用 [modelWith](../src/model.js) 包装 `complete(body, signal)`，返回非流式响应。无默认地址、模型和凭据。网关需支持单轮一个工具调用。自定义模型可直接实现 choose。先用 `{...demo, choose: yourChoose}` 驱动三条样例。

## 3　Tool、MCP、Skill

每个只读扩展为 `{ name, description, read(target, signal) }`，返回同一观测格式。名称用小写字母开头，后接小写英数或下划线，最多 48 位。target 为字符串，工具描述写清可接受的值。禁止由模型指定服务端点、任意方法或本机路径。所有回调应响应 AbortSignal，框架超时后会停止等待，同进程插件需要自行终止后台任务。

- 自定义工具直接写 read。查询本样本的证据应注册为 trace 视图，底层也可调用内部 MCP。
- [mcpReader](../src/extensions.js) 绑定一个已授权客户端和固定的服务端方法，传入 `{target}`，decode 把结果转为观测。连接、鉴权和返回脱敏由内部负责。
- skillReader 接收版本化 ID 到手册正文的映射，按需读文本。可放 22 类错误的定义和判据。首版不执行 Skill 脚本。

## 4　交给批跑平台

```sh
node cli.js examples/samples.jsonl examples/plugin.js basic
node cli.js private/input.jsonl private/plugin.mjs deep > private/results.jsonl
```

平台也可直接导入 [diagnose](../src/worker.js)。默认 basic 允许 6 次读取、9 次模型调用、90 秒，deep 为 14 次、18 次、240 秒。第三个参数可传 `{level:'basic', limits:{reads:3}}`。最后一轮只开放提交。上限可调，应用内部样本测算。CLI 顺序执行，忽略空行，每条输出携带行号，任一行未提交则退出码为 1。输出含日志片段，按内部数据管理。

- submitted 表示报告通过结构校验，允许根因未知。history 是检查顺序、判别条件和观测，report.findings 是异常，links 是有证据的传播方向，roots 是发现 ID，gaps 是缺口。引用需结合本行 snapshot 和 history 回查，E1 等 ID 只在本次调查有效。R 前缀为参考资料。
- invalid_row、prepare_error 单独统计。model_error、worker_error、timeout、incomplete 不计为已完成归因。cleanupFailed 表示清理失败。不要把出错当作业务异常。
- 真实验收固定同批快照，对比内部单次调用。盲测同表象异因、关键证据缺失、增加中性片段三种情形。人工核查读到的字段是否足以支持传播、是否会随无关证据改判，并记录成功率、耗时和调用次数。
