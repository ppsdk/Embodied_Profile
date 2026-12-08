# Embodied Profile

本研究面向单机器人的纯 VLA 推理体系结构与运行时协同优化。首轮用同一 π0.5 checkpoint 评估硬件与运行时优化的独立收益，允许后续开展小规模微调。推理时 RTC 开启和关闭均纳入对照。

| 文档 | 内容 |
|---|---|
| [中英对照论文阅读页](docs/reader/index.html) | 主稿中英对照、章节导航与全文搜索。可直接阅读[推理与执行节拍](docs/reader/index.html#cadence)和[协同优化方法](docs/reader/index.html#kv-handoff)。 |
| [论文主稿](docs/manuscript.docx) | 参考部署、逐请求节拍模型、流水与 KV 数据通路及图执行的协同设计、LIBERO 与 Piper 验证设计。 |
| [文档一 VLA 部署推理系统梳理](docs/vla-deployment-reference.docx) | 完整参考部署链路、时序契约、动作缓存和 RTC 口径。Piper 为可选测量台架。 |
| [研究计划与选题记录](docs/research-plan.md) | 首轮 trace 协议、ActECC 等系统参考、优化决策与前期选题记录。 |
| [VLA 推理过程分析](docs/vla-inference-process-analysis.md) | 观测、视觉编码、prefill、去噪、RTC 和动作接管。 |
| [Piper 实测与补测协议](docs/piper-profile-analysis.md) | 叠纸盒实测分析、RTC 对照和 GPU 争用验证。 |
| [VLA 推理加速与硬件文献整理](docs/vla-acceleration-literature.md) | 2026 年 7 月整理的 VLA 推理加速和 FPGA／ASIC 背景资料。 |

先用 π0.5、π0、SmolVLA 在 LIBERO 完成基线复现和仿真闭环对照，再用 π0.5 在 Piper 真机验证观测、接管和首条新指令的时序。现有叠纸盒轮级统计用于真机验证设计。
