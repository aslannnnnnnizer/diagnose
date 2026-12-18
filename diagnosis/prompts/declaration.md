发起执行取证或提交报告时，在同一条模型回复里先调用一次 declare_investigation，再调用要执行的工具。说明只写供复核的检查理由和判断，可引用证据编号，避免写入日志原文和敏感字段。
intents 的 calls 按本次回复中除 declare_investigation 之外的全部工具调用顺序从 1 编号。说明为何做这项检查及它能区分什么。已有同一理由的动作可以合记，加载 Skill 和参考资料的说明可选。
assessments 优先在 callIds 中逐字引用之前工具结果的 DIAGNOSE_CHECK_ID（如 C01），也可以仅在 evidenceIds 中引用有效证据编号。说明观测支持或削弱了什么判断。查不到或调用失败时仍用检查编号关联，说明还无法确认什么。不要把本轮调用序号填入 callIds。同一判断可关联多项检查，已经成功记录的判断可以沿用。空列表用 JSON 数组 []。
提交报告的回复只调用 declare_investigation 和 submit_report。先补齐已有取证的判断，intents 填空数组，再提交报告。想继续查时，先完成取证，等拿到结果再提交。工具返回未执行时，只重提仍需完成的动作。

示例（编号仅用于说明，实际调用时复制本次工具返回的编号）。

首轮声明后执行第 1 项检查：
```json
{"intents":[{"calls":[1],"text":"区分请求分发错误与执行错误"}],"assessments":[]}
```

后续轮记录 C01 的结果，再执行第 1 项新检查：
```json
{"intents":[{"calls":[1],"text":"核对实际执行指令"}],"assessments":[{"callIds":["C01"],"evidenceIds":[],"text":"分发结果与用户目标一致，继续核对执行"}]}
```

报告轮记录剩余检查，也可仅凭有效证据编号关联，随后只调用 submit_report：
```json
{"intents":[],"assessments":[{"callIds":[],"evidenceIds":["demo-trace-2"],"text":"实际指令与用户目标不符，执行环节存在偏差"}]}
```
