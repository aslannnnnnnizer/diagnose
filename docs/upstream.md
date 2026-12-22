# DSH 基线与升级记录

基线为 deepseek-ai/deepseek-harness 0.3.0-rc.2 的 `5cbf6b8d614020bb10f4c1343b0f26c61a40767f`。原始上游仓库独立保留。初始取舍结合源码地图、实际导入、CLI 运行和模型收到的工具清单。

| 范围 | 实际处理 |
| --- | --- |
| 工作区 476 包 | 81 保留，4 修改，38 源码隔离，353 删除。逐包见 [清单](inventory.md) |
| dsh/apps/cli/main.ts | 以单任务入口取代通用启动入口。只装配选定 Cordis 内置模块，拒绝失活依赖。配置化原生工具并行、Skill 目录、重复调用提醒及上下文策略，默认关闭自动压缩和工具裁剪。无自动安装、用户配置发现或交互模式 |
| dsh/packages/bundle/{base,headless}/cordis.patch.yml | 缩减基础插件，固定 stdin 与 JSON，按配置额外挂载 MCP Client。Headless 的 src 沿用上游 |
| dsh 下保留包的 src | 按上游目录复制源码。78 个包在 dsh/paths.json 中提供源码入口，其中包含 Headless。外加平台二进制家族按锁文件选择 |
| dsh/packages/llm/llm-pi-ai | Provider 配置加入 `requestBodyExtras`。适配器可为指定工具优先启用或强制启用 pi-ai 的严格 JSON Schema 解码 |
| diagnosis/plugins | 记录观测、调查声明、裁剪关联和步骤预算。通过 DSH 会话事件和工具执行前钩子核对声明与调用 |
| scripts/build.mjs | esbuild 从两个 profile 生成静态插件表，工作区模块映射到本地源码。未纳入映射的 DSH 包导入即失败。输出 build/worker.mjs 和实际输入 build/sources.json |
| 根依赖 | 仅对活动代码安装外部运行依赖，保留上游 pi-ai 补丁和平台原生依赖。隔离包不携带独立安装和产品构建步骤 |

## 取舍

原生 Session、工具、模型、上下文、压缩、技能按需加载和重试随 Worker 运行。使用独立工作目录和只读沙箱策略。permission-presets 依赖 Shell，随执行器隔离。底层审批、文件系统、子进程和查询定义仍服务会话、Skill、MCP 和沙箱。受信任的 MCP 进程权限需由部署方约束。

默认无 Shell、任意文件操作、子 Agent、跨样本历史、PTC、后台作业等模型入口。Skill 资料通过专用只读工具读取。隔离源码供后续评估，重新启用时需要恢复对应依赖和权限测试。通用 Provider 库仍含多种模型协议和厂商元数据，每个 Worker 装配所选连接。

## 更新步骤

1. 在单独上游仓库核实提交和许可证。比较旧、新提交的 workspace、Base、Headless、事件字段、模型与 MCP、补丁及依赖。先记录行为影响。
2. 在干净的临时工作副本中更新 scripts/vendor.mjs 的 rev、使用包与隔离规则。保留专用入口和两份 profile，从空的上游源码目录重建，避免复制过程残留旧文件。用项目 Node 运行 `node scripts/vendor.mjs ../deepseek-harness`，然后重新应用或移植 `llm-pi-ai` 的请求扩展和严格工具配置。常规构建直接使用已裁剪的源码。
3. 复核清单、paths.json、锁文件和许可证。构建后检查 sources.json，运行合成测试，检查模型实际工具清单及压缩后的证据。若原生协议发生变化同步修改接入示例并标明版本。
4. 内部在固定快照上对照上一版，确认后升级框架版本。保留内部配置、工具及业务仓库。
