# 内部接入指南 v1

复制 [internal.config.json](../examples/internal.config.json) 到独立内部目录，设置环境变量 DIAGNOSE_CONFIG 为配置文件绝对路径。内部资源路径相对配置文件解析，模型密钥由服务环境传入。保持 DIAGNOSE_DATA 与演示数据目录分开。只有未指定配置时才使用合成服务。

## 1　数据准备

输入每行一个 JSON 对象，id 为非空字符串或整数，query 和 verdict 为非空字符串。现网问题描述可放在 verdict 中。还可以传递 dm_log_path、dm_log_url 及内部字段。[合成示例](../examples/samples.jsonl) 只识别合成引用，不访问实际文件或 URL。

复制 [prepare_template.py](../examples/prepare_template.py) 为 prepare.py，按本地规则实现所引用的内部函数。配置 preparation 指向该模块。后端用同一 Python 解释器启动独立进程，调用 `prepare(row)`。脚本需使用普通 Python 模块名，依赖由内部安装。优先验证同机路径，不可用时以内部脚本下载 URL，校验关联关系和日志结构，生成不可变快照。对上传内容实施目录范围、目标地址、重定向、超时、体积与关联校验。

成功返回 `{"snapshot":"batch17.case23.rev4","context":"必要的安全背景"}`。snapshot 最长 256 个 ASCII 字符，可用字母、数字及点、横线、下划线、冒号。需稳定标识本次日志及解析版本。不要携带密钥、原始路径或整条日志。失败返回 `{"error":"mismatch"}`，可选 not_found、download_failed、invalid_log、mismatch。其他异常统一记为准备失败。

## 2　MCP 与观测

用 DSH 原生 MCP Client 连接 stdio 或 streamable-http。每个服务使用唯一 serverName，名称不要包含双下划线。共用服务放在 servers，深入级附加服务放在 deep.servers。首版允许分级配置，不自动升级。接入普通 MCP 工具无需修改 Worker。可先参考 [合成 stdio 服务](../examples/mcp.py)。

- command 为 @python 时框架替换为本服务的 Python 路径，args 第一项按配置目录解析。其它命令使用绝对路径或受控 PATH。每次启动注入 DIAGNOSE_SNAPSHOT、DIAGNOSE_RUN。
- HTTP 连接收到 X-Diagnose-Snapshot 和 X-Diagnose-Run 请求头。服务端须自行认证并限制请求范围。模型参数不能覆盖快照绑定。避免把密钥放在配置明文或工具结果里。
- sources 按服务器指定 kind，execution 表示本次执行，rule 表示业务判据，history 表示历史参考。不同信任级别分开注册。visibleArgs 仅列允许在看板展示的参数。工具名由原生客户端生成，例如 mcp__trace__read。
- 建议工具参数包含 target、question、if_yes、if_no，参数必须由内部端再次校验。普通 MCP 工具仍可调用。需要被报告引用的工具应返回以下对象，放入 structuredContent 或单个 text 块的 JSON 内容，确保模型也能看到证据编号。

```json
{"status":"ok","id":"run17-trace-3","snapshot":"batch17.case23.rev4","value":{"selected":"sound"},"locator":"$.device.service","truncated":false,"redacted":true}
```

id 在调查内唯一，建议加运行标识前缀。locator 是解析器能还原的字符串。value 只能包含获准展示的观测。工具完成脱敏与截断并如实提供标志。缺失示例为 `{"status":"missing","snapshot":"batch17.case23.rev4","reason":"未记录该字段"}`。错误快照或不完整的执行观测不可引用。仅检查可展示字段不能替代工具端脱敏，原生 Session 可能保留完整工具响应。

## 3　技能、模型与业务背景

skills 列表放受信任的技能根目录，子目录提供带 name、description 的 SKILL.md，见 [示例](../examples/skills/device-check/SKILL.md)。默认不扫描用户目录。业务背景、错误类型定义等通过 prompts 文件追加，专项技能通过 deep.skills 加入。无知识库时删除 deep.servers 里的示例配置。

provider 直接交给原生 llm-pi-ai。配置兼容 API 类型、明确的 baseURL、apiKeyEnv 和 models，model 必须匹配模型 ID。模板以 OpenAI Chat Completions 为例，要求支持流式工具调用。将 INTERNAL_MODEL_KEY 设为实际凭据。只给受信任服务配置必要的 passEnv。检查上下文窗口、保留输出和 headroomTokens 的和是否合理。内部配置的 compaction、pruner 可覆盖原生策略。

## 4　日志解析器

viewer 设为内部页面的固定 HTTP(S) URL，建议独立来源。参考 [viewer.html](../examples/viewer.html) 将 dashboardOrigin 改为实际工作台来源。解析页允许该工作台嵌入，监听消息时同时校验 origin、source、type、version 及字段类型。看板向固定目标来源发送以下消息。

```json
{"type":"diagnose.open","version":1,"sampleId":"case-1","snapshot":"batch17.case23.rev4","locator":"$.device.intent"}
```

点击 DM 日志时 locator 为 null。解析器自行鉴权、读取快照和跳转字段。未配置时仅显示已保存片段。

## 5　联调顺序

先用 demo.json 的合成工具和本地端点运行自动测试。再用内部模型配合合成准备模块、MCP 与技能单独验证 Provider，随后依次替换准备模块和 Trace 服务，核对证据是否可回查，最后加入知识库和解析页。固定内部配置版本、框架提交及快照做新旧版对照。
