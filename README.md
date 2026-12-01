# Embodied Profile

本研究面向具身 VLA 运行时的端到端性能剖析与优化。先在真机上追踪观测、VLA 推理、动作块接管和指令下发，从关键路径与尾延迟定位瓶颈，再优化对应的推理或执行环节。用相同任务和动作质量约束下的闭环对照，检查优化是否真正改善了动作更新时间。

| 文档 | 内容 |
|---|---|
| [论文主稿](docs/manuscript.docx) | 研究问题、参考链路、端到端测量协议与优化验证思路。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 协议、ActECC 等系统参考、优化决策与前期选题记录。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

当前阶段为测量设计，真机 trace 待采集，优化机制将据实测确定。
