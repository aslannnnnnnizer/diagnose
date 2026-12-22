# Diagnose

面向内部问答问题样本的批量归因框架。基于固定日志快照，使用 DSH Headless 原生调查、业务知识和执行工具，形成带因果关系及证据定位的可复核归因报告。

## 快速启动

准备 x64 Windows 或 Linux、Python 3.10 的 moto 环境，以及带 npm 的 Node 引导环境。构建脚本安装项目专用 Node 24.22.3、pnpm 11.28.5 和锁定依赖。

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

打开 [归因工作台](http://127.0.0.1:4327)，运行示例批次或上传 [合成样本](examples/samples.jsonl)。示例覆盖上游意图错误、工具调用错误及上游缺证。工作台支持调查过程、因果图和原始证据定位的复查。合成模型用于验证工程链路，真实归因效果由内部样本验收。

## 内部接入

内部业务开发在独立 `diagnose-internal/` 仓库进行。复制 [配置模板](examples/internal.config.json)，设置 `DIAGNOSE_CONFIG` 指向内部配置的绝对路径，`DIAGNOSE_DATA` 指向受控数据目录。详见[内部接入与开发边界](docs/integration.md)及 [AGENTS.md](AGENTS.md)。

## 项目文档

| 文档 | 内容 |
| --- | --- |
| [总体架构](docs/architecture.md) | 归因架构、单样本示例及运行职责 |
| [归因方法与证据协议](docs/diagnosis.md) | 调查方法、业务知识组织、证据与报告 |
| [内部接入与开发边界](docs/integration.md) | 配置、数据、工具、Skills 及迁移 |
| [部署与验收](docs/operations.md) | 部署、接口、排障和验收 |
| [DSH 上游记录](docs/upstream.md) · [裁剪清单](docs/inventory.md) | 上游基线、裁剪范围及升级流程 |

默认仅监听本机。访问者共享上传记录、观察结果及操作权限。内部部署使用受限网络和受控服务账号，真实日志、内部地址、密钥、业务判据及运行数据留在内部仓库和受控数据目录。

DSH 来自 [deepseek-ai/deepseek-harness](https://github.com/deepseek-ai/deepseek-harness/tree/5cbf6b8d614020bb10f4c1343b0f26c61a40767f)，[MIT 许可证](dsh/LICENSE) 和[第三方声明](dsh/THIRD_PARTY_NOTICES.md)随源码保留。
