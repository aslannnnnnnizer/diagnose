# 部署与验收

## 单机部署

在仓库根目录执行 README 的脚本。也可在 moto 中依次运行以下命令。

```sh
python -m pip install -r requirements.lock
python scripts/build.py
python -m pytest tests -q --basetemp=.diagnose-pytest
python -m backend.app
```

pytest 会清理指定的专用临时目录，勿指向数据目录。构建需要能访问依赖源，封闭环境请提前准备对应平台的 npm、pnpm、pip 镜像或缓存。源码压缩包不含 node_modules 或模型。工具链只安装到 .toolchain，Python 依赖安装至当前解释器。Windows 建议使用短路径。

| 环境变量 | 含义 |
| --- | --- |
| DIAGNOSE_HOST、DIAGNOSE_PORT | 默认 127.0.0.1、4327。仅在可信内网按需指定服务地址 |
| DIAGNOSE_CONFIG | 可信配置文件绝对路径。未提供时使用本机回环模拟模型 |
| DIAGNOSE_DATA | SQLite 和运行目录，默认仓库的 .runtime |
| INTERNAL_MODEL_KEY | 接入示例使用的内部模型凭据变量 |

仅运行一个服务进程管理一个 SQLite 目录。不能开多个 uvicorn workers 或热重载。默认并发 2，通过配置 concurrency 调整。basic.budget 和 deep.budget 可以覆盖 steps 和 seconds，默认分别为 10 步 / 180 秒、25 步 / 600 秒。时间含准备及启动，步骤按 DSH 调查步计算，重试和摘要可能额外请求模型。服务进程需具备创建子进程和终止其进程树的权限。

本版没有用户权限与租户隔离。仅授权内部成员访问，使用防火墙、受限账号和目录权限保护数据。除了 SQLite 中的原始样本、事件及展示证据，runs 下还有本次配置和原生会话。日志、提示或完整返回可能包含敏感数据。不要把这些目录当静态内容对外开放。停服后按内部规范备份整个数据目录及对应快照，清理由内部保留策略决定。硬终止服务后先确认没有遗留 Worker 再重启。

## 接口及故障状态

Web 和服务同源。所有 POST 需要 X-Diagnose 请求头，值为 1，用于限制跨站表单提交，不提供用户身份验证。

| 接口 | 行为 |
| --- | --- |
| GET /api/config | 获取模式、显示名称、解析器、可选模型和演示样本 |
| POST /api/batches?level=basic&name=test&file=samples.jsonl | 请求体为原始 UTF-8 文件，最多 10 MiB 和 500 条非空行。可同时指定 `provider` 与 `model`，省略时使用部署默认值 |
| GET /api/batches | 批次摘要，最新在前 |
| GET /api/batches/{id} | 样本、事件、证据和报告 |
| POST /api/batches/{id}/stop 或 retry | 停止或重试未完成样本 |
| GET /api/batches/{id}/export | 导出当前全部行的 JSONL，未完成行也保留状态 |

invalid_row / prepare_error 在业务调查前发生，检查关联和下载。worker_error 检查本地 Node、构建产物、启动依赖及 MCP 配置。model_unavailable 检查所选连接的配置和凭据。strict_tool_unsupported 表示 enforce 模式所选连接或 Schema 无法启用严格工具解码，按接入指南验收网关或使用 observe。model_error 检查 Provider 地址和流式工具协议。budget 与 timeout 分别为步数和时间耗尽。invalid_evidence / invalid_report 检查可展示观测和报告约定。interrupted / cancelled 分别表示服务中断、用户停止。insufficient 是有效的缺证报告，submitted 表示有根因的报告通过结构校验。

## 验收清单

自动测试覆盖包清单、模型工具目录、技能与并行工具调用、长结果裁剪、上下文摘要、错误证据、错误图、成对样本和独立异常、证据缺失、判词冲突、预算与超时、取消、恢复、重试及导出。CI 在 Ubuntu 和 Windows 上执行同一套合成测试。

人工验收可上传 examples/samples.jsonl 选择深入级，关闭页面后重新打开，检查三条结果、故障图、阶段判断和证据弹窗。刷新应保留所选样本。配置示例 HTML 后，核对直接打开 trace视图发送空位置，从证据弹窗进入时发送实际字段。重启服务后在批次记录中查看已完成结果。真实模型、内网认证、HTTP MCP、解析器实际跳转和定位质量由内部环境验收。
