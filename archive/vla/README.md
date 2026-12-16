# Embodied Profile

本研究面向单机器人的纯 VLA 推理体系结构与运行时协同优化。当前主线把 KV 写入布局、发布粒度、层组边界、串行或重叠关系和控制时槽纳入同一个配置选择问题，以 π0.5 为原型并检验向 π0 和 SmolVLA 的迁移。首轮使用同一 checkpoint，推理时 RTC 开启和关闭均纳入对照，Piper 用于验证首条新指令和观测新鲜度的闭环传导。

| 文档 | 内容 |
|---|---|
| [中英对照论文阅读页](docs/reader/index.html) | 主稿中英对照、章节导航与全文搜索。可直接阅读[推理与执行节拍](docs/reader/index.html#cadence)和[协同优化方法](docs/reader/index.html#kv-handoff)。 |
| [论文主稿](docs/manuscript.docx) | 参考部署、逐请求节拍模型、流水与 KV 数据通路及图执行的协同设计、LIBERO 与 Piper 验证设计。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 具身推理计算问题、KV 交接接口、配置选择器、隐含假设、验证顺序与停止条件。 |
| [VLA 推理过程分析](docs/vla-inference-process-analysis.md) | 观测、视觉编码、prefill、去噪、RTC 和动作接管。 |
| [Piper 实测与补测协议](docs/piper-profile-analysis.md) | 叠纸盒实测分析、RTC 对照和 GPU 争用验证。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | VLA 推理加速、KV 复用、GPU 争用、控制时限与硬件背景资料。 |
| [单机器人 VLA 运行时文献目录](docs/vla-runtime-paper-index.md) | 按机制整理的实时 VLA 推理、服务和软硬件协同工作。 |
| [优先阅读与实验对照](literature-local/reading-analysis.md#2026-12-15-补充) | 45 篇本地全文，包含重点段落、近邻机制与对应实验。 |
| [VLA KV 交接运行时原型](runtime/README.md) | 无模型权重依赖的四格布局—发布—执行关系模拟器与配置选择器。 |

先在 π0.5 上完成逐请求 trace、四格布局—并行对照和延迟发布负控制，再冻结选择规则，在 π0、SmolVLA 上检验迁移，最后用 π0.5 在 LIBERO 和 Piper 验证观测、接管和首条新指令的时序。现有叠纸盒轮级统计用于真机验证设计。
