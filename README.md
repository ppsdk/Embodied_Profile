# Embodied Profile

本研究面向单机器人层级 Robot Agent 的异步预取、VLA 运行时调度与端到端闭环性能。在真机上追踪当前子任务执行、下一子任务预取、VLA 推理、动作块接管和指令下发，从候选命中、废弃、资源争用与尾延迟定位瓶颈，再用闭环对照验证分层预取能否缩短子任务交接并维持当前动作质量。

| 文档 | 内容 |
|---|---|
| [论文主稿](docs/manuscript.docx) | 研究问题、参考链路、端到端测量协议与优化验证思路。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 协议、ActECC 等系统参考、优化决策与前期选题记录。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

当前阶段为层级 Agent 异步预取与 VLA 调度的真机测量设计，候选收益和资源开销待采集。
