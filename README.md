# Diagnose 1.0

面向内部问答问题样本的批量归因工作台。上传 UTF-8 JSONL，服务端准备固定快照，每个样本启动独立的 DSH Headless 调查。看板把工具检查过程、报告中的因果关系和原始证据定位分开展示。

## 内部接入前必读

**内部业务开发请在独立的 `diagnose-internal/` 仓库进行，日常接入将本仓库视为只读。** 建议把两个仓库放在同一父目录下。

| 维护方 | 负责内容 |
| --- | --- |
| Diagnose 框架维护方 | DSH 裁剪与升级、Python 产品后端、看板、通用归因提示、报告结构与校验、构建脚本 |
| 内部业务团队 | 日志准备与 Trace 解析、MCP 工具、Skills、错误判据、业务提示、模型配置、日志解析页 |

将 [配置模板](examples/internal.config.json) 复制到内部仓库，用 `DIAGNOSE_CONFIG` 指向副本的绝对路径。遇到接口缺口，请提供脱敏需求或合成示例给框架维护方，避免在内部副本中直接修改框架。

[开发边界与升级流程](docs/development-boundary.md) · [内部接入指南](docs/integration.md) · [AI 编程助手约定](AGENTS.md)

**首次体验用合成数据。** 本地模型端点按脚本产生工具调用，DSH 实际执行模型请求、Skill 加载、MCP、会话持久化和上下文管理。演示用来核对工程链路，不能衡量真实模型的定位准确率。

## 快速启动

准备 x64 Windows 或 Linux、Python 3.10 的 moto 环境，以及带 npm 的 Node 引导环境。构建时下载项目专用 Node 24.22.3、pnpm 11.28.5 及锁定依赖。无需旁边的 DSH 仓库。

Windows PowerShell

```powershell
conda activate moto
.\scripts\build.ps1
.\scripts\start.ps1
```

Linux

```sh
conda activate moto
sh scripts/build.sh
sh scripts/start.sh
```

打开 [归因工作台](http://127.0.0.1:4327)，选择「运行示例批次」或在「新建批次」上传 [samples.jsonl](examples/samples.jsonl)。三条问题表象相同，分别演示意图错误传播、工具调用错误和上游缺证。点击因果图中的箭头查看依据，再点击证据编号查看定位。刷新或关闭浏览器不会停止服务端批次。

## 接入与维护

| 目标 | 入口 |
| --- | --- |
| 理解职责、批次生命周期与隔离边界 | [架构](docs/architecture.md) |
| 内部并行开发准备模块、工具、技能、模型和解析器 | [接入指南](docs/integration.md) · [配置模板](examples/internal.config.json) |
| 核对归因要求与报告校验 | [业务规范](docs/diagnosis.md) · [v2 提交 Schema](diagnosis/schemas/report-v2.json) |
| 检查 476 个上游包与实际构建范围 | [裁剪清单](docs/inventory.md) · [上游差异](docs/upstream.md) |
| 部署、验收、排障 | [操作手册](docs/operations.md) |

默认仅监听本机。全体访问者共享上传记录、观察结果及操作权限。内部部署请用受限网络、受控服务账号和独立数据目录。**禁止将真实日志、内部地址、密钥、判据或运行目录提交到本仓库。**

DSH 来自 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness/tree/5cbf6b8d614020bb10f4c1343b0f26c61a40767f)，上游 [MIT 许可证](dsh/LICENSE) 和 [第三方声明](dsh/THIRD_PARTY_NOTICES.md) 随源码保留。
