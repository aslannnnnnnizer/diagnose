# 内部接入指南

## 你们内部要做的事

1. **关联样本与执行。** 给每次调查提供样本 ID、query、判词和最终输出。把 trace 读取器绑定到这次运行的固定快照。样本和执行有歧义时，先在输入侧保留这项缺口。
2. **封装已有解析器。** 盘点能独立读取的模块、调用和 loop。目录提供短描述及可稳定打开的视图 ID；按需返回实际片段及其原始位置。建议先支持能覆盖手工验证案例的视图。
3. **接入内部模型和经验。** 实现模型回调，传入当前错误类型 ID 和定义。业务规则相关的记录可以随视图提供；只有定义时就从定义开始。类型目录可按内部版本管理。
4. **验证、保存与升级。** 按验证手册运行。调用方决定日志、模型输入和调查结果的留存位置。内部项目固定框架提交或版本，每次升级先跑合成契约测试，再回放代表性内部样本。

## 插件契约 v1

| 方法或数据 | 约定 |
| --- | --- |
| `TraceReader.index() → TraceIndex` | 回传同一个样本 ID、固定快照 ID 和短视图目录。 |
| `TraceReader.read(view_id) → TraceRead` | 回传请求的视图和同一快照。可在 `related_views` 中提供发现的关联视图，供模型后续打开。 |
| `Evidence(id, source, content)` | ID 在快照内稳定唯一，相同 ID 内容保持一致。`source` 是内部能回查的定位，如调用标识和字段位置；`content` 是实际观测。建议把原始观测和解析器推断的结论分开呈现。 |
| `TraceRead.status` | `available` 至少包含一条带出处的观测；完整视图中只看到空值，也用带出处的观测表达。`partial` 标明截断、脱敏等覆盖限制，可包含已有证据；`unavailable` 给出未采集或无法读取等原因。 |
| `Model(messages)` | 由内部调用模型并返回一个 JSON 对象，或只有该对象的 JSON 字符串。框架传入角色和文本消息，内部负责对应模型格式。 |
| `Investigation` | 包含报告、实际请求与返回、证据、快照 ID、模型调用次数和停止原因。返回值在内存中，可由调用方用 `dataclasses.asdict` 转成结构化数据。 |

每次读取消耗一次预算，包括重复读取和未知视图请求。重复已读视图使用本次缓存。读取器负责把预期的采集缺口变成带原因的返回值；合同错误会抛出 `TraceContractError`。模型动作或报告校验失败时回传一次纠错机会，再失败则抛出 `ModelOutputError`。应在内部区分这类运行失败与正常的“证据不足”归因结果。

## 接线模板

下面的 `internal_adapters` 代表你们自己维护的模块。仓库里的 `trace_agent.demo` 有完整可执行的合成实现。

```python
from dataclasses import asdict
from trace_agent import Case, ErrorType, PLUGIN_API_VERSION, investigate
from internal_adapters import build_trace_reader, call_model

assert PLUGIN_API_VERSION == 1
case = Case(sample_id, query, verdict, final_output)
trace = build_trace_reader(case, dm_log)
error_types = tuple(ErrorType(item.id, item.definition) for item in configured_types)
result = investigate(case, trace, call_model, error_types=error_types, max_reads=6)
report_record = asdict(result)
```

框架本身没有模型 SDK、日志上传或默认持久化。把框架部署在能够访问内部日志和获准模型的环境里。通用仓库里使用合成日志和通用视图；私有项目持有字段映射、真实样本、模型凭证、内部业务资料和真实调查结果。
