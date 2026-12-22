# 设计边界

被观测系统执行用户 Query 并产出 dm_log。评测系统观察真机截屏、录屏和结果，也可能比较产品。定位系统只接收问题样本，来自评测或现网反馈。判词说明观察到的差异，可能与实际执行冲突。Trace 是内部解析工具对固定日志的可查询投影。解析版本、原始定位与缺失状态决定哪些结论可以复查。

## 架构图

![Diagnose 端到端架构](architecture-images/diagnose-architecture.png)

以下汇报视图从不同角度呈现同一套架构，可按场景选用。

| 视图 | 关注重点 |
| --- | --- |
| [A · 结果漏斗](architecture-images/a-outcome-funnel.png) | 从问题线索收敛为有效归因报告 |
| [B · 双层解耦](architecture-images/b-layered-contracts.png) | 通用框架和内部业务的职责与接入契约 |
| [C · 证据闭环](architecture-images/c-evidence-loop.png) | 自主调查、执行证据与报告校验反馈 |
| [D · 极简总览](architecture-images/d-executive-overview.png) | 问题来源、核心调查和业务交付 |

[四版架构图对比](architecture-images/comparison.png)

### 领域归因能力视图

这一组视图聚焦领域知识、取证工具、System Prompt 与自主调查编排。

| 视图 | 关注重点 |
| --- | --- |
| [A · 能力分层](architecture-images/domain-core/a-capability-layers.png) | 领域能力分层与核心资产协同 |
| [B · 调查编排](architecture-images/domain-core/b-investigation-loop.png) | 自主调查机制和证据反馈 |
| [C · 业务闭环](architecture-images/domain-core/c-business-cycle.png) | 样本准备、归因、复核与经验迭代 |
| [D · 核心资产](architecture-images/domain-core/d-assets-overview.png) | 四项核心能力与业务交付 |

[领域归因能力四版对比](architecture-images/domain-core/comparison.png)

### 资源转化与演进视图

这一组视图展现专业资源如何转化为归因能力。研究增强与优化假设验证的待接入、待集成路径采用虚线标识。

| 视图 | 关注重点 |
| --- | --- |
| [A · 能力转化](architecture-images/resource-architecture/a-resource-transformation.png) | 资源沉淀、能力转化与归因交付 |
| [B · 可信归因](architecture-images/resource-architecture/b-evidence-engine.png) | 领域知识、执行证据、调查编排与结果校验 |
| [C · 双闭环](architecture-images/resource-architecture/c-diagnosis-optimization.png) | 现有归因链路与规划中的优化假设验证 |

[资源转化与演进三版对比](architecture-images/resource-architecture/comparison.png)

### 可信归因优化视图

两种布局均以可复核归因报告为单样本交付，批后整体优化意见为待集成能力。

- [A · 横向资源分层](architecture-images/evidence-refinement/a-horizontal.png)
- [B · 纵向资源通道](architecture-images/evidence-refinement/b-resource-channels.png)

[两版优化图对比](architecture-images/evidence-refinement/comparison.png)

### 单样本调查与资源调用示例

以下采用合成样本展示自主调查过程。实际检查顺序、轮次及资源调用由本次观测决定。

- [自主调查 Loop 单样本运行示例](architecture-images/sample-investigation/sample-investigation-loop.png)
- [核心资源驱动的自主归因运行链路](architecture-images/sample-investigation/sample-resource-consumption.png) — 按调查阶段展现原始资源的转化形态、装载、调用及作用。

## 一次调查

1. Web 上传原始 JSONL 并选择模型连接。FastAPI 在 SQLite 中一次性写入批次、选择的模型、类别目录快照和各行。批次内 id 唯一，行号保留。无效行单独记错。判词展示可由内部准备模块提供。
2. 默认两个后台线程用 SQLite 写事务领取等待行。独立准备进程接收完整行，输出快照和安全背景。准备失败的样本不会调用模型。每个尝试由新的 run 标识关联。
3. 后端生成受信任的配置和独立目录，将 query、verdict、snapshot、context 通过 stdin 交给 Node。日志地址和原始记录只交给准备进程。每个 Worker 有独立 DSH_HOME、存储、Session 和 MCP 连接。
4. CLI 在 Cordis 中装配裁剪后的 Base，等待原生插件和指定的 MCP 启动，再装载 Headless。模型根据工具、判据和当前观测决定下次操作，可以并行检查。Agent Loop、上下文、Skill、Provider、重试和工具注册均由上游包提供。Python 不拆解或规划调查步骤。
5. 观察插件监听原生工具结果和会话事件。检查目的来自执行工具的 `question`，有尚待判断的执行检查时开放调查声明工具，模型可合并记录查后判断。按部署模式检查取证目的，过程判断缺失不影响有效报告提交。后端保存允许展示的观测及裁剪位置。`submit_report` 校验报告，成功后用 DSH 原生机制结束调查。看板按模型轮次展示过程，归因报告内展示类别、根因和因果图，证据弹窗和 trace视图用于复查。
6. 停止批次会取消等待任务并终止运行进程树。重启时等待行继续，已接收的有效报告可恢复，其他运行行标为中断。整批结束后可用同一个连接和类别目录重试失败、中断、取消的样本，原尝试存入 attempts。已提交、证据不足和格式错误行保持原样，文件修订后另建批次。

## 维护约束

框架维护 Web、Python 调度、上游裁剪、通用调查提示、报告约定和合成契约测试。内部独立维护真实数据、模型、工具、判据、日志解析器和访问控制。两侧分别固定版本。升级只替换框架源码和锁定依赖。改变协议时同时更新样例、测试及迁移说明。

不引入第二套 Agent SDK。新增业务工具优先在内部 MCP 注册。只有确实需要进程内事件等能力时才开发原生 Cordis 插件，并审查其注入、构建范围和数据出口。
