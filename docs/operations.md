# 部署与验收

## 单机部署

在仓库根目录执行 [README](../README.md) 中的启动脚本，也可在 moto 环境运行。

```sh
python -m pip install -r requirements.lock
python scripts/build.py
python -m pytest tests -q --basetemp=.diagnose-pytest
python -m backend.app
```

pytest 会清理指定的专用临时目录，勿指向数据目录。构建需要访问依赖源，封闭环境提前准备 npm、pnpm、pip 镜像或缓存。工具链安装至 `.toolchain`，Python 依赖安装至当前解释器。Windows 建议使用短路径。

| 环境变量 | 含义 |
| --- | --- |
| `DIAGNOSE_HOST`, `DIAGNOSE_PORT` | 默认 127.0.0.1、4327；受控部署按需指定 |
| `DIAGNOSE_CONFIG` | 可信配置绝对路径；缺省使用本机合成模型 |
| `DIAGNOSE_DATA` | SQLite 和运行目录，默认 `.runtime` |
| `INTERNAL_MODEL_KEY` | 接入示例使用的模型凭据环境变量 |

一个 SQLite 数据目录由一个服务进程管理，单 Uvicorn worker 启动。

| 配置 | 默认 |
| --- | --- |
| `maxUploadBytes` | null（应用层无字节上限；非空 JSONL，无样本数上限） |
| `concurrency` | 8（全服务同时运行的样本数，正整数） |
| `maxParallelToolCalls` | 20（每个样本同时执行的可并行工具数） |
| `defaultLevel` | basic（可选其他已启用等级） |
| `basic.budget` | 30 步 / 900 秒 |
| `deep.budget` | 60 步 / 1800 秒 |
| `workbench.pageSize`、`workbench.pollIntervalMs` | 200、2000 |
| `database.busyTimeoutSeconds` | 30 |

调查预算的 `steps`、`seconds` 可分别为正整数或 null（不限）。时间包含准备及启动；步数按 DSH 调查步计算，模型重试及启用后的上下文摘要可能增加请求。创建批次时可覆盖预算，重启和重试沿用批次保存的有效值。并发数须结合实际网关、MCP 和硬件承载验收，服务账号须具备启动及终止子进程树的权限。

上传先写入临时文件，接收完整后增量解析并事务入库。工作台轮询批次摘要，分页加载列表并单独读取选中样本的详情。导出全批 JSONL 使用流式响应及一致的数据库快照。

当前为可信内网单机工具，访问者共享批次及操作权限。使用部署网络、受限账号和目录权限保护数据。SQLite 保存原始样本、事件和可展示证据，`runs` 保存运行配置及原生会话，两者均可能包含内部数据。停服后按内部规范备份数据目录及对应快照，清理数据遵循内部保留策略。硬终止服务后核对遗留 Worker 再重启。

## 接口及故障状态

Web 与服务同源。所有 POST 需要 `X-Diagnose: 1` 请求头来限制跨站表单提交。内部部署的访问控制由部署方提供。

| 接口 | 行为 |
| --- | --- |
| `GET /api/config` | 获取模式、解析器、模型、调查等级及默认预算、上传配置、分页配置和演示样本 |
| `POST /api/batches?level=basic&name=test&file=samples.jsonl` | 原始 UTF-8 JSONL。可指定 `provider`、`model`、`steps`、`seconds`；省略预算继承等级，查询值 `null` 解除对应预算 |
| `GET /api/batches` | 批次摘要，最新在前。指定 `offset`、`limit` 时返回 `items,total,offset,limit` 分页对象；无参数保持历史数组 |
| `GET /api/batches/{id}?summary=true` | 轻量摘要；不带 summary 时保留整批历史接口 |
| `GET /api/batches/{id}/samples` | 样本列表，支持 `offset`、`limit`、`query`（ID / Query）、`state`（prep、cancelled、ok、warn、fail、running、pending）及原始行号 `anchor`；返回分页对象 |
| `GET /api/batches/{id}/samples/{line}` | 指定原始行号的完整样本、事件、证据及报告 |
| `POST /api/batches/{id}/stop` 或 `retry` | 停止批次或重试未完成样本；传 `summary=true` 只返回摘要 |
| `GET /api/batches/{id}/export` | 导出全部样本行的 JSONL，包括未完成状态 |

| 状态 | 排查内容 |
| --- | --- |
| `invalid_row`, `prepare_error` | 输入、样本关联、日志获取和准备结果 |
| `worker_error` | 本地 Node、构建产物、启动依赖及 MCP 配置 |
| `model_unavailable`, `model_error` | 模型配置、凭据、Provider 端点和流式工具协议 |
| `strict_tool_unsupported`（历史状态） | 连接或 Schema 的严格解码兼容，现行声明优先尝试并允许回退 |
| `budget`, `timeout` | 步数或时间预算耗尽 |
| `context_overflow` | 模型实际上下文容量不足，已登记观测可复查 |
| `invalid_evidence`, `invalid_report` | 执行观测及报告协议 |
| `interrupted`, `cancelled` | 服务中断或用户停止 |
| `insufficient`, `submitted` | 有效完成的缺证报告或已定位报告 |

## 联调与验收

1. 使用合成配置、准备模块及取证工具运行自动测试，再验证内部模型连接的实际流式工具调用。
2. 依次接入真实准备模块、Trace、业务判据及可用知识库，核对证据编号、快照、缺失状态和原始定位。
3. 使用 [合成 JSONL](../examples/samples.jsonl) 或内部固定样本检查工作台、过程判断、报告、因果图及导出。关闭后重新打开页面核对服务端运行状态及数据恢复。
4. 配置内部解析器，分别核对整条日志的空 `locator` 和证据弹窗的实际位置。
5. 固定样本、快照及模型与资源版本，按[归因方法](diagnosis.md#效果验证)复核业务准确性和调用成本。

自动测试覆盖包清单、原生模型工具目录、Skill、并行调用、长结果裁剪、上下文摘要、证据与因果图、缺证、判词冲突、预算、取消、恢复、重试及导出。CI 在 Ubuntu 和 Windows 上执行同一套合成测试。

### 内部待验收事项

依据 [Issue #1](https://github.com/aslannnnnnnizer/diagnose/issues/1) 的 2026-12-16 台账，当前需要内部验证的事项包括：

- C1 / D5 实际网关的请求扩展开关、流式工具及严格 Schema 兼容。确认关闭思考生效后，在固定样本对照耗时、模型用量和人工复核结果。
- C2 / C3 / C4 / C6 / D2 正式错误类别、主归因口径、因果关系、专项判据读取、查后判断覆盖率、报告及导出质量。
- C5 真实评测模板、人工标注及未知文本的回退，核实原文、分值、理由和评测引用。
- D4 / D6 Trace 插件和内部查看器对 `locator` 的可寻址范围达成一致，补齐字段块锚点，分别核对整轮、过滤或通配结果和深层实例的定位。框架嵌入与精确跳转分别验收。

真实日志、内网认证、实际 MCP 与模型及业务判据由内部验收。已完成及历史事项仍可通过 Git 提交 `dfd7648` 的 `docs/issue-1-tracking.md` 和对应 Issue 追溯。
