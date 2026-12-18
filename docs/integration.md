# 内部接入指南 v2

复制 [internal.config.json](../examples/internal.config.json) 到独立内部目录，设置环境变量 DIAGNOSE_CONFIG 为配置文件绝对路径。内部资源路径相对配置文件解析，模型密钥由服务环境传入。保持 DIAGNOSE_DATA 与演示数据目录分开。只有未指定配置时才使用合成服务。

## 1　数据准备

输入每行一个 JSON 对象，`id` 为非空字符串或整数，`query` 为非空字符串，`verdict` 为非空字符串或原始判词对象。现网问题描述可放在 `verdict` 中。还可以传递 `dm_log_path`、`dm_log_url` 及内部字段。[合成示例](../examples/samples.jsonl) 只识别合成引用。

复制 [prepare_template.py](../examples/prepare_template.py) 为 prepare.py，按本地规则实现所引用的内部函数。配置 preparation 指向该模块。后端用同一 Python 解释器启动独立进程，调用 `prepare(row)`。脚本需使用普通 Python 模块名，依赖由内部安装。优先验证同机路径，不可用时以内部脚本下载 URL，校验关联关系和日志结构，生成不可变快照。对上传内容实施目录范围、目标地址、重定向、超时、体积与关联校验。

成功返回 `{"snapshot":"batch17.case23.rev4","context":"必要的安全背景"}`。snapshot 最长 256 个 ASCII 字符，可用字母、数字及点、横线、下划线、冒号。需稳定标识本次日志及解析版本。不要携带密钥、原始路径或整条日志。失败返回 `{"error":"mismatch"}`，可选 not_found、download_failed、invalid_log、mismatch。其他异常统一记为准备失败。

准备模块可附加 `present_verdict(row)`。按判词内容识别评测模板，来源标记可以省略。函数返回下列结构之一，人工或未知内容返回 `None`。框架保留原始判词和换行，支持在结构化展示下展开原文。评分及引用用于评测展示，归因报告使用执行工具提供的证据编号。参考 [合成转换函数](../examples/prepare.py)。

```json
{"kind":"decision","passed":false,"items":[{"label":"整项任务","reason":"预期结果缺失"}]}
{"kind":"scores","items":[{"label":"完成度","score":2,"maxScore":5,"reason":"结果不完整","references":["评测片段 1"]}]}
{"kind":"checks","passed":false,"items":[{"label":"目标匹配","passed":false}]}
```

## 2　MCP 与观测

用 DSH 原生 MCP Client 连接 stdio 或 streamable-http。每个服务使用唯一 serverName，名称不要包含双下划线。共用服务放在 servers，深入级附加服务放在 deep.servers。首版允许分级配置，不自动升级。接入普通 MCP 工具无需修改 Worker。可先参考 [合成 stdio 服务](../examples/mcp.py)。

- command 为 @python 时框架替换为本服务的 Python 路径，args 第一项按配置目录解析。其它命令使用绝对路径或受控 PATH。每次启动注入 DIAGNOSE_SNAPSHOT、DIAGNOSE_RUN。
- HTTP 连接收到 X-Diagnose-Snapshot 和 X-Diagnose-Run 请求头。服务端须自行认证并限制请求范围。模型参数不能覆盖快照绑定。避免把密钥放在配置明文或工具结果里。
- sources 按服务器指定 kind，execution 表示本次执行，rule 表示业务判据，history 表示历史参考。不同信任级别分开注册。visibleArgs 仅列允许在看板展示的参数。工具名由原生客户端生成，例如 mcp__trace__read。
- 执行取证工具建议提供 `question` 用于框架记录检查目的，`if_yes`、`if_no` 可在有明确二值假设时提供。`enforce` 模式要求非空的 `question`，业务服务可只消费实际查询参数。工具参数仍由内部端校验，普通 MCP 工具仍可在 `observe` 或 `off` 模式调用。需要被报告引用的工具应返回以下对象，放入 structuredContent 或单个 text 块的 JSON 内容，确保模型也能看到证据编号。

```json
{"status":"ok","id":"run17-trace-3","snapshot":"batch17.case23.rev4","value":{"selected":"sound"},"locator":"$.device.service","truncated":false,"redacted":true}
```

id 在调查内唯一，建议加运行标识前缀。locator 是解析器能还原的字符串。value 只能包含获准展示的观测。工具完成脱敏与截断并如实提供标志。缺失示例为 `{"status":"missing","snapshot":"batch17.case23.rev4","reason":"未记录该字段"}`。错误快照或不完整的执行观测不可引用。仅检查可展示字段不能替代工具端脱敏，原生 Session 可能保留完整工具响应。

## 3　技能、模型与业务背景

skills 列表放受信任的技能根目录，子目录提供带 name、description 的 SKILL.md，见 [示例](../examples/skills/device-check/SKILL.md)。默认不扫描用户目录。业务背景、错误类型定义等通过 prompts 文件追加，专项技能通过 deep.skills 加入。无知识库时删除 deep.servers 里的示例配置。

模型加载已配置的 Skill 后，可使用 `read_skill_resource` 按 Skill 名及相对路径读取它的 `.md` 或 `.txt` 资料。每个文件最多 1 MiB，读取结果按字符偏移分页。资料必须位于该 Skill 目录下。主文档可列出参考路径，譬如 `references/routing.md`。运行记录保存读取路径和状态，资料作为业务规则进入上下文。

`providers` 是命名连接表，`defaultModel` 用 `provider` 和 `model` 指定默认值。每份连接明确列出 `models` 和服务端凭据环境变量 `apiKeyEnv`。配置键与 DSH 内置目录相同（例如 `openai`）时，可以继承原生端点和协议。自定义连接应明确配置 `api` 和 `baseURL`，现有 `openai-completions`、`openai-responses`、`anthropic-messages`、`google-generative-ai` 按实际端点选择。模型须支持流式工具调用。通过模板中的 `displayName` 设置部署显示名。

Chat Completions 连接可用 `requestBodyExtras` 追加请求体字段。例如 `{"enable_thinking":false}` 发送顶层键，`{"extra_body":{"enable_thinking":false}}` 发送嵌套对象。采用网关实际需要的结构。框架保留模型、消息、工具和流式参数的控制权。密钥由服务环境提供，内部 `compaction` 和 `pruner` 可覆盖原生策略。

错误类别目录可用 `categoryCatalog` 指向部署侧 JSON，格式见 [合成目录](../examples/categories.json)。内部提供各类别的稳定编号、正式名称和简短判据。创建批次时保存当时的目录及其内容版本。模型通过 `submit_report` 提交 [v3 报告](../diagnosis/schemas/report-v3.json)，给每项已核实发现标类别，用 `roots` 单独标记根因。

### 调查声明接入（v2）

在部署配置里设置 `investigationDeclarations`。旧配置默认 `off`，沿用基本取证与报告流程。设置 `observe` 后，缺少取证目的时记录提示并继续执行。设置 `enforce` 后，缺少非空 `question` 的执行取证返回未执行。两种开启模式都允许跨多次取证合并判断，过程判断缺失不影响有效报告提交。提交报告的回复若同时安排新查询，则先处理查询并暂缓提交。

`declare_investigation` 只承载 `assessments[]`，每项包含 `callIds` 和 `text`。复制执行工具结果中的 `DIAGNOSE_CHECK_ID` 短编号（如 `C01`）。每条判断须关联至少一项尚未记录判断的执行检查，可同时关联之前的已返回检查；框架解析原生调用号并自动关联证据编号，部分无效引用产生提示。依据 `sources.kind = execution` 记录待判断检查，有新观测或仍有待判断检查时开放工具，全部已判断后移除。Skill、判据和历史参考不会产生待判断执行检查。

`observe` 和 `enforce` 均优先使用严格 Schema 解码，连接不支持时可继续调查。兼容 Chat Completions 或 Responses 的网关可能需要在连接的 `compat` 里显式设定 `supportsStrictMode: true`，Anthropic Messages 对应 `supportsStrictTools`，只对已验证支持的网关开启。使用实际模型和网关核对动态工具列表及按需判断行为，再根据业务需求切换 `enforce`。

最终在内部用同一条实际样本核对会话、调查过程、归因报告和 JSONL 导出。核对查前理由、缺失或失败取证的判断、根因与其他发现的类别，以及证据引用。框架的合成用例验证协议及执行行为，语义准确性以内部复核为准。

调查过程默认展示查前理由、结果摘要和查后判断。调用参数及预设判断条件可展开查看，完整观测可点证据编号复查。工具开始执行便保存调用和来由，调查结束时尚未返回的调用标为已中断。

## 4　日志解析器

viewer 设为内部页面的固定 HTTP(S) URL，建议独立来源。参考 [viewer.html](../examples/viewer.html) 将 dashboardOrigin 改为实际工作台来源。解析页允许该工作台嵌入，监听消息时同时校验 origin、source、type、version 及字段类型。看板向固定目标来源发送以下消息。

```json
{"type":"diagnose.open","version":1,"sampleId":"case-1","snapshot":"batch17.case23.rev4","locator":"$.device.intent"}
```

直接打开「trace视图」或点击 DM 日志时 `locator` 为 `null`。从证据弹窗跳入时使用证据的准确字段位置。解析器自行鉴权、读取快照、定位字段并反馈是否精确命中。内部解析器的配置和该消息协议可沿用。

## 5　联调顺序

先用 demo.json 的合成工具和本地端点运行自动测试。再用内部模型配合合成准备模块、MCP 与技能单独验证 Provider，随后依次替换准备模块和 Trace 服务，核对证据是否可回查，最后加入知识库和解析页。固定内部配置版本、框架提交及快照做新旧版对照。

## 6　迁移

停服备份数据目录后启动新版。SQLite 自动加入批次选择字段，已有报告继续按原版本读取。仍可使用旧 `provider` 和 `model` 配置，新版本会将它们用作默认连接。旧批次首次重新执行时按当前默认连接绑定，之后沿用已保存的选择。新批次重试时若连接定义已变更，需要恢复原定义或另建批次。服务端环境变量中的密钥可以独立轮换。

批次配置用于调度。样本进入调查后，`result.provider` 和 `result.model` 记录本次调查使用的连接和模型。JSONL 导出的行级 `provider` 和 `model` 取自该行结果，无法确定来源的历史记录省略这两个字段。

从 v2 升级时，下游导出消费者按 `result.report.version` 读取。v2 的 `rootCategories[].rootId` 关联根因。v3 的 `findingCategories[].findingId` 关联任意发现，结合 `roots` 可筛出根因及其类别。旧报告与已保存的 `judgments` 继续原样读取，无需改写数据库。清理内部提示中对 `record_judgment` 或旧提交格式的要求，开启调查声明时改用 `declare_investigation`。

调查声明 v2 移除 `intents`，模型只提交 `assessments[].callIds`（检查短编号）与 `text`，证据编号由框架关联。清理内部提示中每轮强制声明、调用序号及 `evidenceIds` 的要求。框架仍可解析旧调用号及旧 `evidenceIds` 引用，但每条判断都须关联尚待判断的新执行检查。历史 `intent` 和已保存或导出的 `judgments.callIds` 原样读取，v3 报告及数据库无需迁移。两种开启模式均可使用不支持严格解码的连接；切换 `enforce` 前确认执行工具支持 `question`。
