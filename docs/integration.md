# 内部接入与开发边界

## 开发边界

Diagnose 框架维护方负责可复用的归因能力，内部团队负责具体业务与真实数据。日常接入在独立内部仓库进行，两侧分别维护及发布版本。部署时记录所用框架提交号。

```text
workspace/
├── diagnose/                # 通用框架
└── diagnose-internal/
    ├── preparation/         # 日志准备与样本关联
    ├── trace/               # 日志解析及定位
    ├── mcp/                 # Trace、专项工具及知识库
    ├── skills/              # 业务排查经验
    ├── prompts/             # 业务背景及错误判据
    ├── viewer/              # 内部日志解析页
    └── config/              # 模型及资源配置
```

| 需求 | 内部团队 | 框架维护方 |
| --- | --- | --- |
| 样本与日志 | 校验、下载、关联、快照及真实字段提取 | 上传、调度、重试、持久化及准备契约 |
| 查询与知识 | 内部 MCP、Skills、知识库、错误类别及排查经验 | DSH 原生装配、事件采集、工具隔离及升级 |
| 模型与资源 | 使用已有协议、凭据、模型及资源级别 | Provider 装配、配置读取和默认等级 |
| 结果与证据 | 业务复核、原始日志查看器、访问控制 | 报告 Schema、证据校验、工作台及消息契约 |

复制 [配置模板](../examples/internal.config.json) 到内部仓库，将 `DIAGNOSE_CONFIG` 指向其绝对路径。内部资源路径相对配置文件解析，模型凭据由服务环境传入。`DIAGNOSE_DATA` 指向独立受控数据目录。缺省配置使用本地合成服务。

遇到通用接口缺口时，记录框架版本、当前行为、期望行为、影响及合成复现，由框架维护方确定协议变更。升级时提供必要的版本、样例、测试和迁移说明，内部用固定快照验收。协作约定见 [AGENTS.md](../AGENTS.md)。

`examples/demo.json`、`samples.jsonl`、`prepare.py`、`mcp.py`、`model.py`、`categories.json` 和设备 Skill 支持可运行演示及契约测试。`internal.config.json`、`prepare_template.py` 和 `viewer.html` 提供内部复制模板。

## 样本与日志准备

输入每行一个 JSON 对象，`id` 为非空字符串或整数，`query` 为非空字符串，`verdict` 为非空字符串或原始判词对象。现网描述可放在 `verdict` 中，可附 `dm_log_path`、`dm_log_url` 及内部字段。批次内 ID 唯一。

复制 [prepare_template.py](../examples/prepare_template.py) 为内部模块，配置 `preparation` 指向该文件。后端使用同一 Python 解释器启动独立进程调用 `prepare(row)`。普通 Python 模块名和依赖由内部负责。优先验证可信本机路径，必要时使用内部脚本下载 URL，校验样本关联及日志结构，生成不可变快照。内部限制上传路径、地址、重定向、超时和体积。

成功返回 `{"snapshot":"batch17.case23.rev4","context":"必要的安全背景"}`。snapshot 长度为 1–256 个 ASCII 字符，允许字母、数字和 `._:-`，稳定标识日志及解析版本。context 放允许进入模型上下文的必要背景。失败返回 `{"error":"mismatch"}`，可选原因 `not_found`、`download_failed`、`invalid_log`、`mismatch`，其他异常统一记为准备失败。

准备模块可附加 `present_verdict(row)`。按判词自身识别评测模板，来源标记可省略。人工或未知内容返回 `None`，框架保留原文和换行。结构化展示支持以下形态，评测分值及引用用于复核问题线索。参考 [合成转换函数](../examples/prepare.py)。

```json
{"kind":"decision","passed":false,"items":[{"label":"整项任务","reason":"预期结果缺失"}]}
{"kind":"scores","items":[{"label":"完成度","score":2,"maxScore":5,"reason":"结果不完整","references":["评测片段 1"]}]}
{"kind":"checks","passed":false,"items":[{"label":"目标匹配","passed":false}]}
```

## MCP 与观测

使用 DSH 原生 MCP Client 连接 stdio 或 streamable-http。每个服务使用唯一 `serverName`，名称避免双下划线。共用服务放入 `servers`，深入级服务放入 `deep.servers`，资源级别在建立批次时选择。参考[合成 stdio 服务](../examples/mcp.py)。

- `command` 为 `@python` 时，框架替换为本服务的 Python 路径，`args` 第一项按配置目录解析。其他命令使用绝对路径或受控 PATH。每次启动注入 `DIAGNOSE_SNAPSHOT`、`DIAGNOSE_RUN`。
- HTTP 连接收到 `X-Diagnose-Snapshot`、`X-Diagnose-Run` 请求头，服务端自行认证及限制范围。快照由服务绑定。
- `sources` 按服务器指定 `kind`，包括 `execution`、`rule`、`history`。不同信任级别分别注册。`visibleArgs` 列出允许展示的参数。原生工具名如 `mcp__trace__read`。
- 执行工具建议支持 `question`，可选 `if_yes`、`if_no`，工具实际查询参数由内部服务校验。执行观测需要可见的证据编号，使用 `structuredContent` 或单个 text 块的 JSON 内容。

```json
{"status":"ok","id":"run17-trace-3","snapshot":"batch17.case23.rev4","value":{"selected":"sound"},"locator":"$.device.service","truncated":false,"redacted":true}
```

`id` 在本次调查内唯一，建议使用运行标识前缀。`locator` 为原始解析记录可寻址的字符串。`value` 只包含获准展示的观测，服务端完成必要的脱敏与截断并如实填写标志。缺失示例为 `{"status":"missing","snapshot":"batch17.case23.rev4","reason":"未记录该字段"}`。有效证据资格见[归因与证据](diagnosis.md)。DSH 原生 Session 可能保留完整工具响应，工具输出在进入会话前即需符合内部展示和保留要求。

## 业务知识与分类

`skills` 配置受信任的技能根目录，子目录提供带 `name`、`description` 的 SKILL.md。参考[合成 Skill](../examples/skills/device-check/SKILL.md)。框架只扫描配置目录。业务背景和公共判据通过 `prompts` 追加，专项技能可通过 `deep.skills` 配置。无对应知识库时删除 `deep.servers` 中的示例服务。

加载 Skill 后，模型可用 `read_skill_resource` 按 Skill 名及相对路径读取其中的 `.md` 或 `.txt`。每个文件最多 1 MiB，按字符偏移分页。主文档可列出 `references/routing.md` 等资料索引。

`categoryCatalog` 可指向内部 JSON，现行每项支持 `id`、`name`、可选 `description`，见[合成类别目录](../examples/categories.json)。批次创建时固定目录和内容版本，报告关联类别 ID。分类、共享检查和判据的组织方法见[归因方法](diagnosis.md#业务分类与调查经验)。

## 模型与资源

`providers` 是命名连接表，`defaultModel` 用 `provider`、`model` 指定默认连接。每份连接列出 `models` 和服务端凭据环境变量 `apiKeyEnv`。配置键与 DSH 内置供应商同名时可继承原生端点和协议，自定义连接明确 `api`、`baseURL`。当前适配 `openai-completions`、`openai-responses`、`anthropic-messages`、`google-generative-ai`，按实际网关选择并核对流式工具调用。

Chat Completions 连接可用 `requestBodyExtras` 追加网关字段。例如 `{"enable_thinking":false}` 或 `{"extra_body":{"enable_thinking":false}}`。框架保护模型、消息、工具和流式参数。内部可配置 `compaction`、`pruner` 覆盖原生策略，`displayName` 设置部署名称。资源预算和部署环境见[操作手册](operations.md)。

## 调查声明

部署配置 `investigationDeclarations` 决定检查目的及查后判断的记录行为。

| 模式 | 行为 |
| --- | --- |
| `off`（默认） | 基本取证及报告流程 |
| `observe` | 缺少执行检查目的时记录提示并继续调用 |
| `enforce` | 缺少非空 `question` 的执行检查返回未执行 |

`observe` 和 `enforce` 开放 `declare_investigation` 以登记新增判断。每项 `assessments[]` 包含 `callIds` 和 `text`，复制工具结果中的 `DIAGNOSE_CHECK_ID` 短编号（如 `C01`）。每条判断至少关联一项尚未判断的已完成执行检查，可合并相关检查，证据编号由框架关联。全部已判断时动态移除工具。Skill、规则和历史参考作为调查材料。

查后判断缺失仍可提交有效报告。有声明模式时，提交报告的回复若同时安排其他新调用，先处理其他调用。工作台显示查前理由、调用状态、观测摘要、查后判断和证据编号，调查结束时尚未返回的调用标为中断。

两种开启模式均优先使用严格 Schema 解码，连接缺少支持时允许回退。经验证的 Chat Completions 或 Responses 网关可在 `compat` 配置 `supportsStrictMode: true`，Anthropic Messages 对应 `supportsStrictTools`。内部核对实际模型的工具列表及查后判断后选择适用模式。

## Trace 查看器

`viewer` 配置为内部页面的固定 HTTP(S) URL，建议使用独立来源。参考 [viewer.html](../examples/viewer.html)，将 dashboardOrigin 改成实际工作台来源。解析页面允许指定工作台嵌入，监听消息时核对 origin、source、type、version 和字段类型。

```json
{"type":"diagnose.open","version":1,"sampleId":"case-1","snapshot":"batch17.case23.rev4","locator":"$.device.intent"}
```

直接打开 Trace 视图或整条 DM 日志时 `locator` 为 `null`，从证据弹窗进入时携带实际原始位置。解析器自行鉴权、读取快照、定位字段并反馈命中状态。

## 迁移

停服备份数据目录后启动新版，SQLite 自动加入批次选择字段，历史报告按原版本读取。旧 `provider`、`model` 配置仍可作为默认连接。旧批次首次重新执行时绑定当前默认连接，之后沿用该选择。新批次重试若连接定义已变更，恢复原定义或另建批次。服务端凭据可独立轮换。

批次配置用于调度，本次实际运行的连接和模型在 `result.provider`、`result.model` 保存。JSONL 导出的行级 `provider`、`model` 取自样本结果，来源未知的历史记录省略相应字段。

从报告 v2 升级时，消费者按 `result.report.version` 读取。v2 的 `rootCategories[].rootId` 关联根因，v3 的 `findingCategories[].findingId` 关联任意发现并结合 `roots` 筛出根因及类别。历史报告及 `judgments` 原样读取。

调查声明 v2 使用 `assessments[].callIds` 与 `text`。更新历史内部 Prompt 中的 `record_judgment`、`intents`、每轮强制声明、调用序号和旧 `evidenceIds` 字段要求。框架仍兼容历史原生调用号及旧 `evidenceIds` 引用，每项新判断须关联尚未判断的执行检查。历史 `intent`、`judgments.callIds` 原样读取。切换 `enforce` 前先确认执行工具支持 `question`。

联调顺序及内部验收见[部署与验收](operations.md)。
