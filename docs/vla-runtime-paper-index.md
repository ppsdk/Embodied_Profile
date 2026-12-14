# 单机器人 VLA 运行时文献目录

更新于 2026-12-14。范围包括观测到控制指令的端到端测量、动作块异步接管、模型执行与软硬件协同。PDF 链接指向所列版本。

| 编号 | 论文 | 版本或来源 | 主题 | PDF |
| --- | --- | --- | --- | --- |
| 01 | [Toward Real-Time VLAs: Stage-Aware Two-Step Flow Denoising and System-Level Evaluation](https://arxiv.org/abs/2609.39822v1) | arXiv 2609.39822v1 | 端到端时延、双 Piper 真机、两步去噪 | [PDF](https://arxiv.org/pdf/2609.39822v1) |
| 02 | [Realtime-VLA V2: Learning to Run VLAs Fast, Smooth, and Accurate](https://openaccess.thecvf.com/content/CVPR2026W/GigaBrainChallenge/html/Yang_Realtime-VLA_V2_Learning_to_Run_VLAs_Fast_Smooth_and_Accurate_CVPRW_2026_paper.html) | CVPR Workshops 2026 | 传感时延标定、轨迹后处理与闭环部署 | [PDF](https://openaccess.thecvf.com/content/CVPR2026W/GigaBrainChallenge/papers/Yang_Realtime-VLA_V2_Learning_to_Run_VLAs_Fast_Smooth_and_Accurate_CVPRW_2026_paper.pdf) |
| 03 | [Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment](https://proceedings.mlr.press/v306/zhou26e.html) | ICML 2026 | 跨 XPU 剖析、DP-Cache、V-AEFusion | [PDF](https://raw.githubusercontent.com/mlresearch/v306/main/assets/zhou26e/zhou26e.pdf) |
| 04 | [Where Is VLA Inference Time Spent? Bottlenecks and Optimization Interactions across GPUs](https://arxiv.org/abs/2611.06710v1) | arXiv 2611.06710v1 | GPU 内核、主机开销、优化交互 | [PDF](https://arxiv.org/pdf/2611.06710v1) |
| 05 | [How Fast Can I Run My VLA? Demystifying VLA Inference Performance with VLA-Perf](https://arxiv.org/abs/2602.18397v1) | arXiv 2602.18397v1 | 组件级性能建模、设备与部署位置 | [PDF](https://arxiv.org/pdf/2602.18397v1) |
| 06 | [vla.cpp: A Unified Inference Runtime for Vision-Language-Action Models](https://arxiv.org/abs/2606.08094v2) | arXiv 2606.08094v2 | 跨后端 C++ runtime、真机与往返耗时 | [PDF](https://arxiv.org/pdf/2606.08094v2) |
| 07 | [EagleVLA: Towards Onboard Real-Time Robot Control via Foresight-Aligned Asynchronous Inference](https://arxiv.org/abs/2607.12659v7) | arXiv 2607.12659v7 | 端侧异步、预测表征、GPU 驻留 | [PDF](https://arxiv.org/pdf/2607.12659v7) |
| 08 | [Reflex: Real-Time Vision-Language-Action Control through Streaming Inference](https://arxiv.org/abs/2607.14695v2) | arXiv 2607.14695v2 | 流式推理、环形缓存、PiPer 真机 | [PDF](https://arxiv.org/pdf/2607.14695v2) |
| 09 | [Realtime-VLA FLASH: Speculative Inference Framework for Diffusion-based VLAs](https://arxiv.org/abs/2605.13778v1) | arXiv 2605.13778v1 | 草稿验证、KV 复用、回退 | [PDF](https://arxiv.org/pdf/2605.13778v1) |
| 10 | [FlashVLA: Streaming Action Decoding for Fast and Asynchronous VLA Inference](https://arxiv.org/abs/2608.27384v1) | arXiv 2608.27384v1 | 多噪声级动作缓冲、流式微调 | [PDF](https://arxiv.org/pdf/2608.27384v1) |
| 11 | [ActECC: Action Chunk Temporal Harnessing for Edge-Cloud Collaborative VLA Inference System](https://arxiv.org/abs/2603.07949v3) | arXiv 2603.07949v3 | 边云拆分、最晚可行请求 | [PDF](https://arxiv.org/pdf/2603.07949v3) |
| 12 | [Real-Time Execution of Action Chunking Flow Policies](https://arxiv.org/abs/2506.07339v2) | arXiv 2506.07339v2 | 推理时 RTC、动作块对齐 | [PDF](https://arxiv.org/pdf/2506.07339v2) |
| 13 | [Training-Time Action Conditioning for Efficient Real-Time Chunking](https://arxiv.org/abs/2512.05964v2) | arXiv 2512.05964v2 | 训练时 RTC、延迟条件化 | [PDF](https://arxiv.org/pdf/2512.05964v2) |
| 14 | [VLALagBench: Understanding When and Why VLA Inference Latency Matters](https://arxiv.org/abs/2611.03103v2) | arXiv 2611.03103v2 | 延迟敏感性、运动目标、真机补充验证 | [PDF](https://arxiv.org/pdf/2611.03103v2) |
| 15 | [React When You Need To: Event-Triggered Asynchronous Inference for VLA Policies](https://arxiv.org/abs/2609.22587v1) | arXiv 2609.22587v1 | 事件触发与动作融合 | [PDF](https://arxiv.org/pdf/2609.22587v1) |
| 16 | [JitterVLA: A Replay Benchmark for Motion Quality in VLA-Driven Human-Robot Manipulation](https://arxiv.org/abs/2610.13628v1) | arXiv 2610.13628v1 | 配对回放、插值与跟踪误差 | [PDF](https://arxiv.org/pdf/2610.13628v1) |
| 17 | [Running VLAs at Real-time Speed](https://arxiv.org/abs/2510.26742v1) | arXiv 2510.26742v1 | Triton 内核、数据传输、流式执行 | [PDF](https://arxiv.org/pdf/2510.26742v1) |
| 18 | [Urgent Actions Go First: Urgency-Aware Denoising for Real-Time VLA Control](https://arxiv.org/abs/2609.37772v1) | arXiv 2609.37772v1 | 动作前段提前发放、异步细化尾部 | [PDF](https://arxiv.org/pdf/2609.37772v1) |
| 19 | [Acting While Understanding: Asynchronous Semantic-Action Decoupling for Real-Time Vision-Language-Action Models](https://arxiv.org/abs/2606.15285v1) | arXiv 2606.15285v1 | 双速率推理、语义复用、延迟微调 | [PDF](https://arxiv.org/pdf/2606.15285v1) |
| 20 | [Beyond LLM Serving: Characterizing Vision-Language-Action Workloads for Embodied AI System Design](https://arxiv.org/abs/2610.05062v2) | arXiv 2610.05062v2 · ASPLOS 2027 接收稿 | batch-1 阶段测量、DVFS、闭环仿真 | [PDF](https://arxiv.org/pdf/2610.05062v2) |
| 21 | [Embodied.cpp: A Portable Inference Runtime of Embodied AI Models on Heterogeneous Robots](https://arxiv.org/abs/2607.02501v2) | arXiv 2607.02501v2 | 可移植部署、模型与设备适配 | [PDF](https://arxiv.org/pdf/2607.02501v2) |
| 22 | [Analysis of Multi-Client Inference Techniques for Vision-Language-Action Models](https://arxiv.org/abs/2611.26944v1) | arXiv 2611.26944v1 | 阶段共跑、batch、GPU 争用 | [PDF](https://arxiv.org/pdf/2611.26944v1) |
| 23 | [Scaling VLA Serving Under Robotic Execution Constraints](https://arxiv.org/abs/2611.14969v1) | arXiv 2611.14969v1 | 响应预算、阶段准入、闭环服务 | [PDF](https://arxiv.org/pdf/2611.14969v1) |
| 24 | [Resource-Aware VLA–MPC Co-Location for Efficient Embodied AI](https://arxiv.org/abs/2611.30177v1) | arXiv 2611.30177v1，ISCA 2027 投稿版本 | VLA 与低层控制共置、资源约束选择 | [PDF](https://arxiv.org/pdf/2611.30177v1) |
| 25 | [WAM-Cache: Staleness-Bounded KV Reuse for Efficient World Action Models](https://arxiv.org/abs/2610.11401v1) | arXiv 2610.11401v1 | 跨块 KV 复用、动作相关刷新、年龄约束 | [PDF](https://arxiv.org/pdf/2610.11401v1) |
| 26 | [RAVEL: Asynchronous Rolling Inference for Flow-Based Vision-Language-Action Models](https://arxiv.org/abs/2609.34170v1) | arXiv 2609.34170v1 | 滚动去噪、异步上下文、快速观测路径 | [PDF](https://arxiv.org/pdf/2609.34170v1) |
| 27 | [FluxVLA Engine: A One-Stop VLA Engineering Platform for Embodied Intelligence](https://arxiv.org/abs/2609.17210) | arXiv 2609.17210 | 配置化部署、推理后端、机器人接口 | [PDF](https://arxiv.org/pdf/2609.17210) |

## 硬件方向的全文待查条目

- *A Robot-Action-Planning FPGA Accelerator With Flow-Predictive Inference and Adaptive Real-Time Chunking for Embodied AI*，IEEE Transactions on Circuits and Systems I: Regular Papers。 [出版记录与 DOI](https://doi.org/10.1109/TCSI.2026.3732698)
