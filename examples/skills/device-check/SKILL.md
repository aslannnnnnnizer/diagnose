---
name: device-check
description: 合成设备的亮度与声音执行判据
---

屏幕亮度应由 display 服务调用 brightness。sound 服务调节音量。区分路由和执行时，检查实际接收的上游决定。

怀疑上游选择错误时，按需读取 `references/routing.md`。核对目标设备是否执行时，可以读取 `references/execution.md`。
