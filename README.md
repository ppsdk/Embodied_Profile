# Embodied Profile

本研究面向单机器人 VLA 闭环运行时的端到端性能剖析与优化。在真机上追踪观测、VLA 推理、动作块接管和指令下发，从关键路径与尾延迟定位瓶颈，再用同一任务的闭环对照验证流水线优化能否改善动作更新时间并维持动作质量。

| 文档 | 内容 |
|---|---|
| [论文主稿](docs/manuscript.docx) | 研究问题、参考链路、端到端测量协议与优化验证思路。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 协议、ActECC 等系统参考、优化决策与前期选题记录。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

当前阶段为测量设计，真机 trace 待采集，优化机制将据实测确定。
