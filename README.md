# Embodied Profile

本研究从真机端到端 trace 出发，追踪一条新观测如何经过 VLA 推理、动作块接管和指令下发。首轮测量保留实际的模型、控制频率和执行配置。取得 trace 后，依据关键路径和尾延迟定位值得深入的 GPU 阶段或其他系统环节。

| 文档 | 内容 |
|---|---|
| [论文主稿](docs/manuscript.docx) | 研究问题、参考链路、端到端测量协议与 GPU 侧决策依据。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 采集与分析流程，以及接触窗口、GPU 片上缓存和相关文献的前期记录。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

当前阶段为测量设计，端到端 trace 和 GPU 剖析待采集。
