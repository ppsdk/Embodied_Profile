# 单机器人 VLA 运行时文献目录

更新于 2026-12-15。本库收录 45 篇全文，覆盖 VLA 加速、GPU 数据流与调度、闭环时延。题名链接指向原始来源，PDF 列链接到项目内固定版本。下载来源、版本与校验值见[清单](../literature-local/manifest.json)，选读顺序见[阅读分析](../literature-local/reading-analysis.md#2026-12-15-补充)。

| 编号 | 论文 | 档案版本或出版状态 | 主题 | PDF |
| --- | --- | --- | --- | --- |
| 01 | [Toward Real-Time VLAs: Stage-Aware Two-Step Flow Denoising and System-Level Evaluation](https://arxiv.org/abs/2609.39822v1) | arXiv 2609.39822v1 | 端到端时延、双 Piper 真机、两步去噪 | [本地 PDF](../literature-local/pdfs/01-toward-real-time-vlas.pdf) |
| 02 | [Realtime-VLA V2: Learning to Run VLAs Fast, Smooth, and Accurate](https://openaccess.thecvf.com/content/CVPR2026W/GigaBrainChallenge/html/Yang_Realtime-VLA_V2_Learning_to_Run_VLAs_Fast_Smooth_and_Accurate_CVPRW_2026_paper.html) | CVPR Workshops 2026 | 传感时延标定、轨迹后处理与闭环部署 | [本地 PDF](../literature-local/pdfs/02-realtime-vla-v2.pdf) |
| 03 | [Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment](https://proceedings.mlr.press/v306/zhou26e.html) | ICML 2026 | 跨 XPU 剖析、DP-Cache、V-AEFusion | [本地 PDF](../literature-local/pdfs/03-vla-across-xpus.pdf) |
| 04 | [Where Is VLA Inference Time Spent? Bottlenecks and Optimization Interactions across GPUs](https://arxiv.org/abs/2611.06710v1) | arXiv 2611.06710v1 | GPU 内核、主机开销、优化交互 | [本地 PDF](../literature-local/pdfs/04-where-is-vla-inference-time-spent.pdf) |
| 05 | [How Fast Can I Run My VLA? Demystifying VLA Inference Performance with VLA-Perf](https://arxiv.org/abs/2602.18397v1) | arXiv 2602.18397v1 | 组件级性能建模、设备与部署位置 | [本地 PDF](../literature-local/pdfs/05-vla-perf.pdf) |
| 06 | [vla.cpp: A Unified Inference Runtime for Vision-Language-Action Models](https://arxiv.org/abs/2606.08094v2) | arXiv 2606.08094v2 | 跨后端 C++ runtime、真机与往返耗时 | [本地 PDF](../literature-local/pdfs/06-vla-cpp.pdf) |
| 07 | [EagleVLA: Towards Onboard Real-Time Robot Control via Foresight-Aligned Asynchronous Inference](https://arxiv.org/abs/2607.12659v7) | arXiv 2607.12659v7 | 端侧异步、预测表征、GPU 驻留 | [本地 PDF](../literature-local/pdfs/07-eaglevla.pdf) |
| 08 | [Reflex: Real-Time Vision-Language-Action Control through Streaming Inference](https://arxiv.org/abs/2607.14695v2) | arXiv 2607.14695v2 | 流式推理、环形缓存、PiPer 真机 | [本地 PDF](../literature-local/pdfs/08-reflex.pdf) |
| 09 | [Realtime-VLA FLASH: Speculative Inference Framework for Diffusion-based VLAs](https://openreview.net/forum?id=PI2H51gjoE) | NeurIPS 2026 poster · arXiv v1 | 草稿验证、KV 复用、回退 | [本地 PDF](../literature-local/pdfs/09-realtime-vla-flash.pdf) |
| 10 | [FlashVLA: Streaming Action Decoding for Fast and Asynchronous VLA Inference](https://arxiv.org/abs/2608.27384v1) | arXiv 2608.27384v1 | 多噪声级动作缓冲、流式微调 | [本地 PDF](../literature-local/pdfs/10-flashvla.pdf) |
| 11 | [ActECC: Action Chunk Temporal Harnessing for Edge-Cloud Collaborative VLA Inference System](https://arxiv.org/abs/2603.07949v3) | arXiv 2603.07949v3 | 边云拆分、最晚可行请求 | [本地 PDF](../literature-local/pdfs/11-actecc.pdf) |
| 12 | [Real-Time Execution of Action Chunking Flow Policies](https://openreview.net/forum?id=UkR2zO5uww) | NeurIPS 2025 poster · arXiv v2 | 推理时 RTC、动作块对齐 | [本地 PDF](../literature-local/pdfs/12-rtc.pdf) |
| 13 | [Training-Time Action Conditioning for Efficient Real-Time Chunking](https://arxiv.org/abs/2512.05964v2) | arXiv 2512.05964v2 | 训练时 RTC、延迟条件化 | [本地 PDF](../literature-local/pdfs/13-training-time-rtc.pdf) |
| 14 | [VLALagBench: Understanding When and Why VLA Inference Latency Matters](https://arxiv.org/abs/2611.03103v2) | arXiv 2611.03103v2 | 延迟敏感性、运动目标、真机补充验证 | [本地 PDF](../literature-local/pdfs/14-vlalagbench.pdf) |
| 15 | [React When You Need To: Event-Triggered Asynchronous Inference for VLA Policies](https://arxiv.org/abs/2609.22587v1) | arXiv 2609.22587v1 | 事件触发与动作融合 | [本地 PDF](../literature-local/pdfs/15-react-when-you-need-to.pdf) |
| 16 | [JitterVLA: A Replay Benchmark for Motion Quality in VLA-Driven Human-Robot Manipulation](https://arxiv.org/abs/2610.13628v1) | arXiv 2610.13628v1 | 配对回放、插值与跟踪误差 | [本地 PDF](../literature-local/pdfs/16-jittervla.pdf) |
| 17 | [Running VLAs at Real-time Speed](https://arxiv.org/abs/2510.26742v1) | arXiv 2510.26742v1 | Triton 内核、数据传输、流式执行 | [本地 PDF](../literature-local/pdfs/17-running-vlas-at-real-time-speed.pdf) |
| 18 | [Urgent Actions Go First: Urgency-Aware Denoising for Real-Time VLA Control](https://arxiv.org/abs/2609.37772v1) | arXiv 2609.37772v1 | 动作前段提前发放、异步细化尾部 | [本地 PDF](../literature-local/pdfs/18-urgency-aware-denoising.pdf) |
| 19 | [Acting While Understanding: Asynchronous Semantic-Action Decoupling for Real-Time Vision-Language-Action Models](https://arxiv.org/abs/2606.15285v1) | arXiv 2606.15285v1 | 双速率推理、语义复用、延迟微调 | [本地 PDF](../literature-local/pdfs/19-acting-while-understanding.pdf) |
| 20 | [Beyond LLM Serving: Characterizing Vision-Language-Action Workloads for Embodied AI System Design](https://doi.org/10.1145/3845814.3850089) | ASPLOS 2027 接收稿 · arXiv v2 | batch-1 阶段测量、DVFS、闭环仿真 | [本地 PDF](../literature-local/pdfs/20-beyond-llm-serving.pdf) |
| 21 | [Embodied.cpp: A Portable Inference Runtime of Embodied AI Models on Heterogeneous Robots](https://arxiv.org/abs/2607.02501v2) | arXiv 2607.02501v2 | 可移植部署、模型与设备适配 | [本地 PDF](../literature-local/pdfs/21-embodied-cpp.pdf) |
| 22 | [Analysis of Multi-Client Inference Techniques for Vision-Language-Action Models](https://doi.org/10.1109/iiswc71020.2026.00064) | IISWC 2026 · 作者版 v1 | 阶段共跑、batch、GPU 争用 | [本地 PDF](../literature-local/pdfs/22-multi-client-vla.pdf) |
| 23 | [Scaling VLA Serving Under Robotic Execution Constraints](https://arxiv.org/abs/2611.14969v1) | arXiv 2611.14969v1 | 响应预算、阶段准入、闭环服务 | [本地 PDF](../literature-local/pdfs/23-xinfer.pdf) |
| 24 | [Resource-Aware VLA-MPC Co-Location for Efficient Embodied AI](https://arxiv.org/abs/2611.30177v1) | arXiv 2611.30177v1，ISCA 2027 投稿版本 | VLA 与低层控制共置、资源约束选择 | [本地 PDF](../literature-local/pdfs/24-dubot.pdf) |
| 25 | [WAM-Cache: Staleness-Bounded KV Reuse for Efficient World Action Models](https://arxiv.org/abs/2610.11401v1) | arXiv 2610.11401v1 | 跨块 KV 复用、动作相关刷新、年龄约束 | [本地 PDF](../literature-local/pdfs/25-wam-cache.pdf) |
| 26 | [RAVEL: Asynchronous Rolling Inference for Flow-Based Vision-Language-Action Models](https://arxiv.org/abs/2609.34170v2) | arXiv 2609.34170v2 | 滚动去噪、异步上下文、快速观测路径 | [本地 PDF](../literature-local/pdfs/26-ravel.pdf) |
| 27 | [FluxVLA Engine: A One-Stop VLA Engineering Platform for Embodied Intelligence](https://arxiv.org/abs/2609.17210v2) | arXiv 2609.17210v2 | 配置化部署、推理后端、机器人接口 | [本地 PDF](../literature-local/pdfs/27-fluxvla.pdf) |
| 28 | [A Survey on Efficient Vision-Language-Action Models](https://doi.org/10.1109/TPAMI.2026.3734740) | IEEE TPAMI 2026 · 作者版 v3 | 高效 VLA 分类、训练与推理全景 | [本地 PDF](../literature-local/pdfs/28-efficient-vla-survey.pdf) |
| 29 | [ActionFlow: A Pipelined Action Acceleration for Vision Language Models on Edge](https://doi.org/10.1145/3770743.3804155) | ACM/IEEE DAC 2026 · 作者版 v2 | OpenVLA AR 流水、KV gather | [本地 PDF](../literature-local/pdfs/29-actionflow-dac.pdf) |
| 30 | [VLA-Cache: Efficient Vision-Language-Action Manipulation via Adaptive Token Caching](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f062da1973ac9ac61fc6d44dd7fa309f-Abstract-Conference.html) | NeurIPS 2025 · 正式论文集 | 跨帧视觉 token KV 复用 | [本地 PDF](../literature-local/pdfs/30-vla-cache.pdf) |
| 31 | [FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness](https://proceedings.neurips.cc/paper_files/paper/2022/hash/67d57c32e20fd0a7a302cb81d36e40d5-Abstract-Conference.html) | NeurIPS 2022 · 作者版 v2 | 精确注意力、片上分块与 IO | [本地 PDF](../literature-local/pdfs/31-flashattention.pdf) |
| 32 | [Efficient Memory Management for Large Language Model Serving with PagedAttention](https://doi.org/10.1145/3600006.3613165) | ACM SOSP 2023 · 作者版 v1 | KV 分页、逻辑到物理映射 | [本地 PDF](../literature-local/pdfs/32-pagedattention.pdf) |
| 33 | [DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving](https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin) | USENIX OSDI 2024 · 正式论文集 | prefill/decode 分离、SLO goodput | [本地 PDF](../literature-local/pdfs/33-distserve.pdf) |
| 34 | [Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) | USENIX OSDI 2024 · 正式论文集 | 分块 prefill、抑制解码停顿 | [本地 PDF](../literature-local/pdfs/34-sarathi-serve.pdf) |
| 35 | [Serving DNNs like Clockwork: Performance Predictability from the Bottom Up](https://www.usenix.org/conference/osdi20/presentation/gujarati) | USENIX OSDI 2020 · 正式论文集 | 执行时延预测、截止期调度 | [本地 PDF](../literature-local/pdfs/35-clockwork.pdf) |
| 36 | [vla-hip: Real-Time Vision-Language-Action Inference on an AMD APU with HIP Kernels and Reference-Gated Numerics](https://arxiv.org/abs/2612.13120v2) | arXiv 2612.13120v2 | HIP 后端、少行 GEMM、数值验证 | [本地 PDF](../literature-local/pdfs/36-vla-hip.pdf) |
| 37 | [VLA-HIL: Hardware-Aware Closed-Loop Evaluation of VLA Policies on Embedded Platforms](https://arxiv.org/abs/2612.13613v1) | arXiv 2612.13613v1 | 真实边缘设备与异步仿真闭环 | [本地 PDF](../literature-local/pdfs/37-vla-hil.pdf) |
| 38 | [Real-Time VLAs with World Model Foresight](https://arxiv.org/abs/2612.17132v2) | arXiv 2612.17132v2 | 预测执行时刻观测 | [本地 PDF](../literature-local/pdfs/38-wm4vla.pdf) |
| 39 | [Task-Level Compute Energy of Asynchronous VLA Execution: A Preregistered Real-Robot Study](https://arxiv.org/abs/2612.12567v1) | arXiv 2612.12567v1 | 真机配对、整任务能耗与超时 | [本地 PDF](../literature-local/pdfs/39-async-vla-energy.pdf) |
| 40 | [FlowPAC: Flow-Guided Visual Pruning and Action Caching for Efficient VLA Inference](https://arxiv.org/abs/2611.28256v2) | arXiv v2 · 作者注明 DATE 2027 接收 | 视觉 token 剪枝、去噪残差复用 | [本地 PDF](../literature-local/pdfs/40-flowpac.pdf) |
| 41 | [LongContextVLA: Scaling Robot Memory to Hundreds of Images via Reasoning](https://arxiv.org/abs/2612.03534v1) | arXiv 2612.03534v1 | 跨轮视觉历史、分组解码 | [本地 PDF](../literature-local/pdfs/41-longcontextvla.pdf) |
| 42 | [FocalRoute: Where to Focus, What to Preserve for Visual Token Compression in Vision-Language-Action Models](https://arxiv.org/abs/2612.16444v1) | arXiv 2612.16444v1 | 跨视角特征压缩与联合训练 | [本地 PDF](../literature-local/pdfs/42-focalroute.pdf) |
| 43 | [FlashRT-PAI: Fast Kernels Are Not Fast Pipelines for Physical AI](https://arxiv.org/abs/2610.24349v2) | arXiv 2610.24349v2 | 融合内核、PDL、端到端流水 | [本地 PDF](../literature-local/pdfs/43-flashrt-pai.pdf) |
| 44 | [Fully On-Board: Real-Time Multimodal VLA Navigation on Embedded Hardware](https://arxiv.org/abs/2612.12066v1) | arXiv 2612.12066v1 | Jetson TensorRT、导航行为闸门 | [本地 PDF](../literature-local/pdfs/44-fully-on-board.pdf) |
| 45 | [TinyVLA: Towards Fast, Data-Efficient Vision-Language-Action Models for Robotic Manipulation](https://doi.org/10.1109/LRA.2025.3544909) | IEEE RA-L 2025 · 作者版 v5 | 小型 VLM、扩散动作头 | [本地 PDF](../literature-local/pdfs/45-tinyvla.pdf) |

## 全文待补条目

- *A Robot-Action-Planning FPGA Accelerator With Flow-Predictive Inference and Adaptive Real-Time Chunking for Embodied AI*，IEEE Transactions on Circuits and Systems I: Regular Papers。 [出版记录与 DOI](https://doi.org/10.1109/TCSI.2026.3732698)

- *Orion: Interference-aware, Fine-grained GPU Sharing for ML Applications*，EuroSys 2024。已核对 DOI 和作者仓库，公开作者版待补。 [出版记录](https://doi.org/10.1145/3627703.3629578) · [作者实现](https://github.com/eth-easl/orion/tree/cuda1011_version)
