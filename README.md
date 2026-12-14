# diagnose · DM 日志归因 Worker

给一条问题样本，Agent 根据当前证据选择下一次检查，提交带出处的归因。提供网页工作台、单样本函数和 JSONL 批跑入口。日志解析和模型服务由内部插件对接。

## 启动网页

使用 Node.js 24，在仓库根目录运行。

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm start
```

访问 [归因工作台](http://127.0.0.1:4317)。默认跑 8 条合成样本，点击故障节点、传播箭头或调查步骤查看证据。点「新建批次」可下载样例并上传。批次仅保留在当前页面，刷新前请导出。

[部署与 HTML 日志解析器接入](docs/web.md) · [插件契约](docs/integration.md) · [解析器接收示例](examples/viewer.html)

## 先跑合成样例

Windows 或 Linux，Node.js 24。安装使用 npm 或内部镜像，运行样例无需凭据和网络。

```sh
npm test
npm run demo
```

三条样本都是「调亮度却调了音量」。实际使用 DSH Agent Loop，模型由可重复的测试程序代替。测试程序根据工具结果选下一步，业务路径仅存在于 [examples/plugin.js](examples/plugin.js)。

| 样本 | 实际检查顺序 | 报告 |
| --- | --- | --- |
| case-1 | tool → skill → route | 意图错误传播到技能和工具 |
| case-2 | tool → skill | 显示技能选错工具 |
| case-3 | tool → skill → route 缺失 | 两处异常，根因留空 |

## 内部分工

| 谁先开工 | 对接点 | 可独立完成的验收 |
| --- | --- | --- |
| 样本和日志 | `prepare(row, signal)` | 本地读取、下载回退、错配拒绝、固定快照 |
| trace 工具 | `read(target, signal)` | 同一视图可复查，缺失和截断可区分 |
| 模型 | `choose(request, signal)` | 用合成 trace 驱动内部模型，逐次返回一个工具调用 |
| 知识库、MCP、Skill | `extensions` | 深入级可查，参考资料不能冒充本次执行证据 |
| 平台与看板 | `diagnose(row, plugin, options)` | 按状态统计，分开展示检查记录和业务因果链 |

**从 [内部接入指南](docs/integration.md) 开始**，模板在 [examples/internal.mjs](examples/internal.mjs)。第一版契约为 `1.0`。实际插件和样本保留在内部项目。设计范围、取舍和升级方法见 [DSH 基线](docs/design.md)。
