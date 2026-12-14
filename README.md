# DM 日志归因 Agent

围绕一条现网或评估发现的问题样本，读取必要的 trace 片段，记录有哪些错误、它们之间有什么证据支持的关系、根因能追到哪里。模型每轮选择下一项检查或提交报告，程序读取并回传观测结果。调查路径随证据变化。

仓库提供通用调查框架、提示词、合成示例和接口验证。真实 DM 日志、trace 解析、内部模型调用和业务判据由内部适配项目提供。框架在调用方的环境中运行。

## 跑通合成示例

在 `moto` 环境的 Python 3.10 或更高版本中，从仓库根目录运行。示例和测试只使用标准库。

```powershell
python -B -m trace_agent.demo wrong-intent
python -B -m trace_agent.demo wrong-selector
python -B -m trace_agent.demo missing-intent
python -B -m unittest discover -s tests -v
```

前两个案例都调用了音量工具。第一个沿分发追到错误意图，第二个追到亮度 skill 内部的工具选择。第三个缺少分发意图的记录，报告保留已确认的故障和证据缺口。这些示例用固定模型替身验证程序的调查循环和证据校验。

## 接入路线

1. 读[基本认识与设计](docs/design.md)，了解任务边界和框架取舍。
2. 用[定位能力验证手册](docs/validation.md)在现有内部模型上手动回填证据。
3. 按[内部接入指南](docs/internal-integration.md)实现 trace 和模型适配器，再用同一批样本验证自动取证。

插件接口版本为 `1`。内部项目可固定依赖 `dm-trace-agent` 的发行版本或仓库提交。框架通过显式注入接收适配器。
