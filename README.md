# Embodied Profile

本研究面向单机器人纯 VLA 推理的体系结构与运行时协同优化。在真机上追踪观测、VLA 阶段、动作块接管和指令下发，从数据依赖、存储层次、阶段流水与尾延迟定位瓶颈，再用闭环对照验证硬件／运行时优化能否改善动作更新时间并维持动作质量。

| 文档 | 内容 |
|---|---|
| [论文主稿](docs/manuscript.docx) | 研究问题、参考链路、端到端测量协议与优化验证思路。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 协议、ActECC 等系统参考、优化决策与前期选题记录。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

当前阶段为纯 VLA 体系结构与运行时协同优化的真机测量设计，GPU profile、片上存储收益和闭环效果待采集。
