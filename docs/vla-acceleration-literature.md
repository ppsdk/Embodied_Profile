# VLA 推理加速与 FPGA/ASIC 硬件结合文献整理

整理日期：2026-07-03

范围：直接或间接降低 Vision-Language-Action (VLA) 模型推理延迟、FLOPs、显存、token 数、denoising/ODE steps、激活参数或部署成本的论文。若论文主要通过测试时采样、verifier、memory/retrieval 提升成功率而非降低延迟，单独列入“测试时增强”。

## 文档结构

1. **核心 VLA 推理加速与高效部署**：直接降低 VLA 推理成本的算法、系统和模型结构论文。
2. **相关但非低延迟核心的测试时增强**：主要提升成功率或泛化，不主打低延迟。
3. **WAM / VLM 相邻加速论文**：可迁移到 VLA 的世界模型、VLM token pruning 等相邻工作。
4. **面向 FPGA/ASIC 的硬件结合筛选**：从硬件模块角度筛选最适合做 FPGA/ASIC 加速的论文。
5. **IEEE Xplore 硬件相关论文**：已在 IEEE Xplore 直接确认的 VLA/VLM/ViT 硬件或高效部署条目。
6. **会议与数据库检索记录**：DAC、ICCAD、ISCAS、DATE、HPCA、ISCA、ASP-DAC、ACM、IEEE 的检索状态。

## 创新模块索引

| 创新模块 | 代表论文 | 与 FPGA/ASIC 结合价值 |
|---|---|---|
| 视觉 token pruning / token selection | EfficientVLA, TIES, VLA-Pruner, SAFE-Pruner, ADP, VLA-InfoEntropy | 可映射为 streaming token filter、top-k/排序单元、动态稀疏 attention 和可变序列 GEMM。 |
| 低比特量化与压缩 | QuantVLA, SQAP-VLA | 适合 FPGA 定点化、INT8/INT4 GEMM、DSP/LUT 混合计算和片上存储压缩。 |
| 动态层跳过 / early-exit | DySL-VLA, DeeR-VLA, MoLe-VLA, DeeAD, AVA-VLA | 可形成条件流水、动态调度器和 worst-case latency 受控的稀疏执行硬件。 |
| KV cache / activation cache / 跨帧复用 | VLA-Cache, DySta, OxyGen, KV-Efficient VLA, Sliding-Cache VLA | 直接对应 BRAM/URAM/HBM 管理、cache 压缩、静态背景复用和多任务 serving。 |
| Action head 加速 / diffusion 或 flow step reduction | ProbeFlow, SnapFlow, Mean-Flow, Let It Be Simple, PD-VLA, Spec-VLA | 适合做低延迟 action decoder、ODE/denoising step scheduler、speculative accept/reject 控制器。 |
| 小模型 / 蒸馏 / 轻量 backbone | TinyVLA, SmolVLA, VLA-Adapter, RT-VLA | 可作为 FPGA 原型系统 baseline，降低模型容量、访存和功耗预算。 |
| 硬件系统与 runtime | Characterizing VLA across XPUs, vla.cpp, 102.5-Hz FPGA Robot-Action-Planning Accelerator | 适合作为 FPGA/ASIC 加速问题定义、host runtime、异构 offloading 和 action generation 硬件实现依据。 |

## 核心 VLA 推理加速与高效部署

| 论文标题 | 时间 | 创新方向/模块 | 链接 | 摘要 | 来源备注 |
|---|---:|---|---|---|---|
| EfficientVLA: Training-Free Acceleration and Compression for Vision-Language-Action Models | 2025-06 | 全链路训练无关压缩 | https://arxiv.org/abs/2506.10100 | 提出训练无关的 VLA 全链路加速框架，同时剪枝语言模块层、压缩任务相关视觉 token，并缓存 diffusion action head 的中间特征。CogACT/SIMPLER 上报告 1.93x 推理加速，FLOPs 降到 28.9%，成功率仅小幅下降。 | 本地已有 PDF；核心基线 |
| Beyond Attention Magnitude: Leveraging Inter-layer Rank Consistency for Efficient Vision-Language-Action Models | 2026-03 | 视觉 token pruning | https://arxiv.org/abs/2603.24941 | 提出 TIES，用 inter-layer token ranking consistency 动态选择视觉 token，指出单纯依赖 attention magnitude 会误选任务无关区域。CogACT/SIMPLER 上 token 使用量降低约 78%，平均成功率反而提升。 | 本地已有 PDF |
| ProbeFlow: Training-Free Adaptive Flow Matching for Vision-Language-Action Models | 2026-03 | Flow/action head step skipping | https://arxiv.org/abs/2603.17850 | 面向 flow-matching action head 的训练无关动态 ODE step scheduler，用 lookahead velocity cosine similarity 判断轨迹曲率并跳过冗余求解步。MetaWorld 上 action decoding 约 14.8x 加速，端到端约 2.8x。 | 本地已有 PDF |
| Global Prior Meets Local Consistency: Dual-Memory Augmented Vision-Language-Action Model for Efficient Robotic Manipulation | 2026-02 | 生成式 action head prior | https://arxiv.org/abs/2602.20200 | OptimusVLA 用 Global Prior Memory 替代纯高斯噪声起点以缩短生成路径，并用 Local Consistency Memory 约束动作时序一致性。论文报告真实任务中约 2.9x 推理加速，同时提升成功率。 | 本地已有 PDF |
| VLA-Adapter: An Effective Paradigm for Tiny-Scale Vision-Language-Action Model | 2025-09 | 轻量架构 | https://arxiv.org/abs/2509.09372 | 通过 0.5B 级 backbone 和 Bridge Attention policy 降低大 VLM 依赖，强调小模型 VLA 的训练与推理效率。更适合作为轻量架构路线，而不是对现有大模型的 drop-in 加速。 | 本地已有 PDF；AAAI-26 标注 |
| VLA-Cache: Efficient Vision-Language-Action Manipulation via Adaptive Token Caching | 2025-02 | 时序 token cache | https://arxiv.org/abs/2502.02175 | 利用连续机器人控制步之间的视觉冗余，自适应缓存稳定视觉 token，减少重复视觉-语言推理。适合闭环控制中相邻帧变化有限的场景。 | 外部补充 |
| Sliding-Cache VLA: Training-Free Acceleration of Vision Language Action Models via Foreground-Background Decoupling | 2026-05 / ICASSP 2026 | 前景-背景解耦 cache | https://ieeexplore.ieee.org/document/11464271/ | IEEE Xplore 详情页显示该文通过 foreground-background decoupling 把计算资源集中在动态前景，并缓存静态背景 activation；再结合带指数衰减的 sliding-window 过滤任务无关变化，在无需额外训练的情况下降低 VLA 实时部署延迟。 | IEEE ICASSP 2026；DOI: 10.1109/ICASSP55912.2026.11464271 |
| Bridging the Semantic-Action Gap in Visual Token Pruning for Efficient VLA Inference / VLA-Pruner | 2025-11 | 语义-动作双层 token pruning | https://arxiv.org/abs/2511.16449 | 针对 VLA 中语义 token 重要性和动作 token 重要性不一致的问题，结合 semantic prefill attention 与 action decode attention 做双层视觉 token 剪枝。目标是插件式降低 VLA 推理成本。 | 外部补充 |
| SAFE-Pruner: Semantic Attention-Guided Future-Aware Token Pruning for Efficient Vision-Language-Action Manipulation | 2026-05 | Future-aware token pruning | https://arxiv.org/abs/2605.29662 | 用 future-layer attention cue 预测深层 token saliency，在保持动作成功率的同时进行视觉 token pruning。核心价值是把未来层的注意力信息提前用于 token 决策。 | 外部补充 |
| Action-aware Dynamic Pruning for Efficient Vision-Language-Action Manipulation | 2025-09 | Action-aware token pruning | https://arxiv.org/abs/2509.22093 | 根据近期动作和状态动态调整视觉 token 保留率，使 token pruning 与动作生成需求对齐。适合作为动作感知 token 剪枝路线的代表。 | 外部补充 |
| Efficient Long-Horizon Vision-Language-Action Models via Static-Dynamic Disentanglement / DySta | 2026-02 | 静态/动态 token cache | https://arxiv.org/abs/2602.03983 | 将视觉 token 分为静态和动态两类，对静态 token 复用 KV cache，对动态 token 重点更新，从而服务长时程 VLA 推理。论文报告仿真和真实任务均有约 2x 量级加速。 | 外部补充 |
| SemanticVLA: Semantic-Aligned Sparsification and Enhancement for Efficient Robotic Manipulation | 2025-11 | 语义稀疏化 | https://arxiv.org/abs/2511.10518 | 结合语义对齐稀疏化、hierarchical feature fusion 和 action coupler，在降低 OpenVLA 类模型推理延迟的同时缓解性能下降。属于语义引导 token/pruning 路线。 | 外部补充 |
| FastDriveVLA: Efficient End-to-End Driving via Plug-and-Play Reconstruction-based Token Pruning | 2025-07 | 驾驶 VLA token pruning | https://arxiv.org/abs/2507.23318 | 面向自动驾驶 VLA 的 token pruning，用重建目标保留前景/任务相关 token。虽然不是机械臂 manipulation，但属于 VLA 推理 token 压缩。 | 外部补充；驾驶 VLA |
| DeeR-VLA: Dynamic Inference of Multimodal Large Language Models for Efficient Robot Execution | 2024-11 | Early-exit | https://arxiv.org/abs/2411.02359 | 使用多出口 early-exit，根据任务状态提前终止 MLLM 层计算。重点降低 VLA 中大语言/多模态主干的推理开销。 | 外部补充 |
| MoLe-VLA: Dynamic Layer-skipping Vision Language Action Model via Mixture-of-Layers | 2025-03 | 动态 layer skipping | https://arxiv.org/abs/2503.20384 | 将 LLM 层视为 expert，通过 router 动态选择需要激活的层，减少每次推理的实际计算。属于稀疏激活和动态层跳过路线。 | 外部补充 |
| DySL-VLA: Efficient Vision-Language-Action Model Inference via Dynamic-Static Layer-Skipping | 2026-02 | Dynamic-static layer skipping | https://arxiv.org/abs/2602.22896 | 把网络层划分为始终保留的信息层和可动态跳过的增量层，用 dynamic-static layer skipping 加速 VLA 推理。论文标注 DAC 2026，是目前检到的明确 EDA/体系结构会议 VLA 加速论文。 | DAC 2026；ACM/IEEE DAC 相关；暂未检到稳定 ACM DL 页面 |
| HyperVLA: Efficient Inference in VLA Models via Hypernetworks | 2025-10 | Hypernetwork 小策略 | https://arxiv.org/abs/2510.04898 | 训练时保留模型容量，推理时由 hypernetwork 生成或激活小型 task-specific policy，从而降低 test-time activated parameters。适合多任务 VLA 的轻量推理。 | 外部补充 |
| TinyVLA: Toward Fast, Data-Efficient Vision-Language-Action Models for Robotic Manipulation | 2024-09 / 2025-04 | 小模型 VLA | https://ieeexplore.ieee.org/document/10900471/；https://arxiv.org/abs/2409.12514 | 提出 compact VLA family，用高速 multimodal model 初始化 policy backbone，并结合 diffusion policy decoder，目标是比 OpenVLA 更快、更省数据。IEEE Xplore 摘要明确指出当前 VLA 推理慢且依赖大量机器人预训练数据，TinyVLA 以更快推理和更高数据效率为核心目标。 | IEEE Robotics and Automation Letters；DOI: 10.1109/LRA.2025.3544909 |
| SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics | 2025-06 | 小模型 + 异步推理 | https://arxiv.org/abs/2506.01844 | 450M 级开源小型 VLA，结合 flow matching 和 asynchronous inference，使训练和部署可在消费级硬件上完成。属于小模型和异步推理部署路线。 | 外部补充 |
| Think Less, Act Early: Latent-Reasoning Action Policy for Efficient Embodied Instruction Following / AVA-VLA | 2026-06 | Latent reasoning + early-exit | https://arxiv.org/abs/2606.15099 | 用 latent reasoning 替代显式 Chain-of-Thought，并通过 early-exit 提前输出动作。目标是在保留推理能力的同时减少显式语言推理带来的延迟。 | 外部补充 |
| DeeAD: Dynamic Early Exit of Vision-Language Action for Efficient Autonomous Driving | 2025-11 | 驾驶 VLA early-exit | https://arxiv.org/abs/2511.20720 | 面向自动驾驶 VLA 的动态 early-exit 方法，用 action-aware 信号决定是否跳过后续层。虽然场景是驾驶，但方法与 VLA 推理加速相关。 | 外部补充；驾驶 VLA |
| PD-VLA: Accelerating Vision-Language-Action Models Integrated with Action Chunking via Parallel Decoding | 2025-03 | Parallel action decoding | https://arxiv.org/abs/2503.02310 | 将 autoregressive action decoding 改写为并行 fixed-point iteration，减少 action chunk 生成时间。适合离散动作 token 或 chunked action VLA。 | 外部补充 |
| Fine-Tuning Vision-Language-Action Models: Optimizing Speed and Success / OpenVLA-OFT | 2025-02 | Action chunking + parallel decoding | https://arxiv.org/abs/2502.19645 | 重新设计 OpenVLA fine-tuning recipe，引入 parallel decoding、action chunking、continuous action 和 L1 objective，同时优化速度与成功率。 | 外部补充 |
| FAST: Efficient Action Tokenization for Vision-Language-Action Models | 2025-01 | 频域 action tokenization | https://arxiv.org/abs/2501.09747 | 用频域 action tokenization 压缩动作序列表示，使长动作片段更适合 VLA 自回归建模。重点降低 action token 长度和训练/推理负担。 | 外部补充 |
| Spec-VLA: Speculative Decoding for Vision-Language-Action Models with Relaxed Acceptance | 2025-07 | Speculative action decoding | https://arxiv.org/abs/2507.22424 | 将 speculative decoding 引入 VLA action token 生成，并使用 relaxed acceptance 提升接受长度。目标是减少自回归动作解码开销。 | 外部补充 |
| SnapFlow: One-Step Action Generation for Flow-Matching Vision-Language-Action Models | 2026-04 | 一步 flow action generation | https://arxiv.org/abs/2604.05656 | 通过 progressive self-distillation 将 flow-matching VLA 的多步 action generation 压缩到 1-NFE。面向 pi0/pi0.5 类连续动作模型的 action head 加速。 | 外部补充 |
| Mean-Flow based One-Step Vision-Language-Action | 2026-03 | 一步 flow action generation | https://arxiv.org/abs/2603.01469 | 使用 Mean-Flow 训练一步动作生成模型，减少 flow/diffusion action head 的多步采样成本。适合低延迟连续控制。 | 外部补充 |
| Let It Be Simple: One-Step Action Generation for Vision-Language-Action Models | 2026-06 | 一步 action generation | https://arxiv.org/abs/2606.05737 | 探索不依赖复杂蒸馏的一步动作生成路线，通过 velocity prediction 和 high-noise-biased training 逼近多步策略效果。 | 外部补充 |
| QuantVLA: Scale-Calibrated Post-Training Quantization for Vision-Language-Action Models | 2026-02 | PTQ 量化 | https://arxiv.org/abs/2602.20309 | 面向 VLA 的训练无关 post-training quantization，覆盖 language backbone 和 DiT action head。重点是低比特部署和显存节省。 | CVPR 2026 |
| SQAP-VLA: Synergistic Quantization-Aware Pruning for High-Performance Vision-Language-Action Models | 2025-09 | 量化 + pruning | https://arxiv.org/abs/2509.09090 | 将量化与 token pruning 协同设计，避免单独量化或单独剪枝导致的精度损失。属于模型压缩和推理加速结合路线。 | 外部补充 |
| KV-Efficient VLA: RNN-Gated Chunked KV Cache | 2025-09 | 历史 KV cache 压缩 | https://arxiv.org/abs/2509.21354 | 用 chunked KV cache 和 RNN gate 压缩长程历史上下文，降低 VLA 长时序推理的 KV memory 与计算。适用于需要历史观测的 VLA。 | 外部补充 |
| OxyGen: Unified KV Cache Management for Vision-Language-Action Models under Multi-Task Parallelism | 2026-03 | 多任务 KV cache serving | https://arxiv.org/abs/2603.14371 | 面向多任务并行 VLA serving 的 KV cache 管理框架，支持跨任务 KV sharing 和 cross-frame continuous batching。更偏系统部署。 | 外部补充 |
| Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment | 2026-04 | 硬件/系统协同 | https://arxiv.org/abs/2604.24447 | 对 VLA 在 GPU、NPU 等 XPU 上的瓶颈进行系统表征，并提出 DP-Cache、V-AEFusion 等部署优化。适合作为硬件/系统相关 work。 | 外部补充；硬件协同 |
| Reasoning-aware Speculative Decoding for Efficient Vision-Language-Action Models in Autonomous Driving | 2026-06 | 驾驶 VLA speculative decoding | https://arxiv.org/abs/2606.31160 | 面向自动驾驶 VLA 的 reasoning-aware speculative decoding，把 routine 和 deliberative reasoning 分开以减少推理开销。 | 外部补充；驾驶 VLA |
| VLA-InfoEntropy: A Training-Free Vision-Attention Information Entropy Approach for VLA Models Inference Acceleration and Success | 2026-04 / ICME 2026 | 信息熵 token selection | https://arxiv.org/abs/2604.05323 | 用图像熵、注意力熵和 timestep 信息动态选择空间、语义和时间相关 token，减少冗余并加速推理。arXiv 页面注明 accepted to IEEE ICME 2026。 | IEEE ICME 2026；后续可补 IEEE Xplore 链接 |
| RT-VLA: Real-Time Vision-Language-Action Models via Knowledge Distillation | 2026-06 | 知识蒸馏实时 VLA | https://arxiv.org/abs/2606.14010 | 通过知识蒸馏构建实时 VLA，使较小学生模型继承强 VLA 的策略能力并降低推理延迟。适合作为实时部署/蒸馏路线参考。 | 外部补充 |
| vla.cpp: A Unified Inference Runtime for Vision-Language-Action Models | 2026-06 | 推理 runtime | https://arxiv.org/abs/2606.08094 | 提出统一 VLA 推理 runtime，关注不同 VLA 架构的部署、执行调度和 runtime 开销。更偏系统实现和工程化推理。 | 外部补充；系统部署 |

## 相关但非低延迟核心的测试时增强

| 论文标题 | 时间 | 创新方向/模块 | 链接 | 摘要 | 来源备注 |
|---|---:|---|---|---|---|
| Verifier-Free Test-Time Sampling for Vision-Language-Action Models / MG-Select | 2025-10 / ICLR 2026 | Test-time sampling | https://arxiv.org/abs/2510.05681 | 通过多候选动作采样和条件遮蔽分布的 KL confidence 选择动作，提升精细操作成功率。该类方法通常用更多测试时计算换性能，不属于低延迟加速核心。 | 本地已有 PDF |
| E-TTS: A New Embodied Test-Time Scaling Framework for Robotic Manipulation | 2026-06 | Test-time scaling | https://arxiv.org/abs/2606.27268 | 将 reasoning-action joint sampling、verifier 和 history buffer 结合，做闭环 test-time scaling。主要贡献是成功率提升和环境适应性，不是降低推理成本。 | 本地已有 PDF |
| Retrieve-then-Steer: Online Success Memory for Test-Time Adaptation of Generative VLAs | 2026-05 | Online memory steering | https://arxiv.org/abs/2605.10094 | 将成功轨迹片段存入在线记忆，在后续推理中检索并注入 generative sampler，提升 frozen VLA 的稳定性。属于非参数测试时适应，而非主打加速。 | 本地已有 PDF |
| VLA-Pro: Cross-Task Procedural Memory Transfer for Vision-Language-Action Models | 2026-05 | Procedural memory transfer | https://arxiv.org/abs/2605.29562 | 在训练阶段保存 task-specific LoRA procedural memories，推理时检索并融合相关记忆以提升跨任务泛化。主要目标是泛化和成功率。 | 本地已有 PDF |

## WAM / VLM 相邻加速论文

| 论文标题 | 时间 | 创新方向/模块 | 链接 | 摘要 | 来源备注 |
|---|---:|---|---|---|---|
| Fast-WAM: Do World Action Models Need Test-time Future Imagination? | 2026-03 | 去除 test-time future imagination | https://arxiv.org/abs/2603.16666 | 保留训练时 video co-training，但推理时取消 future video generation，直接从当前 latent world representation 预测动作。对象是 WAM，不是标准 VLA，但对去除 test-time imagination 很有参考价值。 | 本地已有 PDF；WAM |
| Flash-WAM: Modality-Aware Distillation for World Action Models | 2026-06 | WAM step distillation | https://arxiv.org/abs/2606.05254 | 针对 WAM 的 video/action 双模态 denoising 做 modality-aware step distillation，将推理压缩到一步并保持成功率。属于 WAM diffusion distillation。 | 本地已有 PDF；WAM |
| Light-WAM: Efficient World Action Models with State-Fusion Action Decoding | 2026 | WAM action decoding | 无稳定链接 | 使用 state-fusion action decoding 降低 WAM 动作生成成本。可借鉴到 action decoder 设计，但不是 VLA-specific。 | 本地已有 PDF；WAM |
| DCP: Dual-Cue Pruning for Efficient Large Vision-Language Models | 2025 | LVLM token pruning | 无稳定链接 | 面向 LVLM 的双线索视觉 token pruning，可迁移到 VLA 的视觉 token 压缩，但缺少 action/policy 约束。 | 本地已有 PDF；VLM |

## 面向 FPGA/ASIC 的硬件结合筛选

筛选原则：优先选择能转化为确定硬件模块或软硬件协同机制的工作，包括 token pruning/top-k、低比特量化、layer skipping/early-exit、KV cache 管理、action decoding 并行化、flow/diffusion step reduction、runtime scheduling。`ASIC` 方向可优先关注稳定数据流、低比特矩阵计算、片上存储层级和固定 action-generation pipeline；`FPGA` 方向更适合快速验证动态 token/cache/条件执行机制。

| 优先级 | 论文标题 | 可结合的 FPGA 模块 | 适合原因 | 注意点 |
|---|---|---|---|---|
| 高 | EfficientVLA | LLM layer gating、视觉 token pruning top-k、diffusion action head cache、低比特矩阵计算 | 覆盖 VLA 三个主要瓶颈：视觉 token、语言 backbone、action head；适合做“算法-硬件协同全链路加速”主线。 | 模块较多，硬件实现需先定 VLA baseline，如 CogACT/OpenVLA/pi0 类架构。 |
| 高 | TIES / Beyond Attention Magnitude | Inter-layer rank consistency 计算、动态 token selector、top-k/排序单元 | 创新点集中在 token 选择，容易映射到 FPGA 的 streaming token pruning 或 early token filter。 | Kendall rank consistency 的硬件代价要控制，可近似化。 |
| 高 | VLA-Pruner / SAFE-Pruner / ADP | Action-aware token importance、future-aware token saliency、动态 token sparsifier | 都是视觉 token 压缩方向，和 FPGA 上 token-level sparse attention、可变序列长度 GEMM 很匹配。 | 动态 token 数会带来控制流和 padding/packing 开销。 |
| 高 | QuantVLA / SQAP-VLA | INT8/INT4/PTQ、混合精度矩阵乘、量化感知 pruning | FPGA 对低比特定点、DSP/LUT 混合计算友好；适合作为硬件论文的基础压缩路线。 | 需要验证 action head 和 language backbone 对量化误差的敏感性。 |
| 高 | DySL-VLA / DeeR-VLA / MoLe-VLA | Dynamic layer skipping、early-exit controller、conditional compute scheduler | 条件执行和跳层能直接减少 FPGA 推理周期和片外访存；DySL-VLA 已标注 DAC 2026，硬件/EDA 叙事最直接。 | 动态分支会影响流水稳定性，需要做调度和 worst-case latency 设计。 |
| 高 | KV-Efficient VLA / OxyGen / DySta / VLA-Cache | KV cache compression、chunked cache、静态 token cache、跨帧 cache reuse | FPGA 的片上 BRAM/URAM/HBM 管理是核心问题，cache 压缩与复用能形成硬件贡献。 | 更适合长时序闭环 VLA 或多任务 serving 场景。 |
| 高 | Sliding-Cache VLA / 102.5-Hz FPGA Robot-Action-Planning Accelerator | foreground-background activation cache、sliding-window cache、Diffusion Transformer action-generation accelerator | Sliding-Cache VLA 给出训练无关的静态背景缓存算法；102.5-Hz FPGA 工作直接把 VLA 第二阶段 diffusion action generation 放到边缘 FPGA 加速，是目前 IEEE Xplore 中最直接的 FPGA+VLA 硬件结合条目。 | 前者偏算法缓存，后者偏硬件实现；可组合成“VLA action head + cache”的软硬件协同路线。 |
| 中高 | PD-VLA / Spec-VLA / OpenVLA-OFT / FAST | Parallel action decoding、speculative decoding、action token compression | action decoding 端可做并行解码器、固定点迭代单元或 speculative accept/reject 控制器。 | 对离散 action token / autoregressive VLA 更适合；对 flow-matching VLA 需要改写。 |
| 中高 | ProbeFlow / SnapFlow / Mean-Flow One-Step / Let It Be Simple | ODE step scheduler、one-step action head、denoising NFE reduction | 减少 action head 迭代次数可显著降低 FPGA 上重复推理开销，适合连续控制低延迟目标。 | 若 action head 仍很大，需要结合量化/裁剪才能落到边缘 FPGA。 |
| 中 | Characterizing VLA Models across XPUs | FPGA/NPU/GPU profiling、module-level bottleneck characterization | 适合作为硬件加速问题定义和 profiling 依据，能帮助选择 FPGA 优先加速的模块。 | 本身偏系统表征，不一定给出 FPGA RTL/HLS 方案。 |
| 中 | vla.cpp | VLA runtime、operator fusion、调度接口 | 可作为 FPGA host runtime 或 heterogeneous offloading 的软件栈参考。 | 需要将 runtime 抽象和 FPGA kernel 接口对齐。 |
| 中 | VLA-Adapter / TinyVLA / SmolVLA | 小模型 backbone、轻量 policy head、异步推理 | 小模型更适合 FPGA 容量和功耗预算，可作为 FPGA 原型系统 baseline。 | 论文创新不一定是硬件友好的压缩模块，更多是架构选型。 |

适合写 FPGA/ASIC 硬件加速论文的组合路线：

1. **Token pruning + 低比特注意力/GEMM**：TIES / VLA-Pruner / SAFE-Pruner + QuantVLA / SQAP-VLA。
2. **动态层跳过 + 条件流水**：DySL-VLA / DeeR-VLA / MoLe-VLA。
3. **KV cache/跨帧复用 + 片上存储管理**：VLA-Cache / DySta / KV-Efficient VLA / OxyGen。
4. **Action head 低延迟解码**：ProbeFlow / SnapFlow / PD-VLA / Spec-VLA。
5. **VLA action-generation 硬件原型**：Sliding-Cache VLA + 102.5-Hz FPGA Robot-Action-Planning Accelerator + ProbeFlow/SnapFlow。
6. **完整系统原型**：EfficientVLA + Characterizing VLA across XPUs + vla.cpp。

## IEEE Xplore 硬件相关论文

结论：截至 2026-07-03，在 IEEE Xplore 中已经检到若干与 VLA/VLM 硬件或高效部署直接相关的条目，但分布不均：**端到端 VLM/LVLM 本身的 FPGA/ASIC 加速仍不多见**；更明确的是 **VLA 小模型/缓存加速**、**VLA action-generation FPGA 加速**、**ViT/视觉编码器 FPGA 加速**、以及 **Transformer/LLM 组件加速**。这些可以作为 VLA 的视觉编码器、token pruning、低比特 GEMM、action head 和多模态 runtime 的硬件参考。

IEEE Xplore 直检状态：在 IEEE Xplore 页面内直接检索标题/关键词后，已确认 `TinyVLA`、`Sliding-Cache VLA`、`UbiMoE`、`LL-ViT`、`A 102.5-Hz Real-Time FPGA Robot-Action-Planning Accelerator` 有稳定 document 页面；`VLA-InfoEntropy`、`TRINE`、`A-VL` 暂未检到稳定 IEEE Xplore document 页面。

| 论文标题 | 时间 | 链接 | IEEE Xplore 直检状态 | 与 VLM/VLA 的关系 | 硬件价值 |
|---|---:|---|---|---|---|
| TRINE: A Token-Aware, Runtime-Adaptive FPGA Inference Engine for Multimodal AI | 2026-03 / DAC 2026 | https://arxiv.org/abs/2603.22867 | 未检到稳定 IEEE Xplore document 页面 | 不是单一 VLM，但面向 ViT、CNN、GNN、Transformer NLP 混合的 multimodal stack；和 VLA 的视觉+语言+结构化模块异构执行非常接近。 | 单 bitstream FPGA、runtime-adaptive engine、in-stream token pruning、INT8、DALO 调度；适合作为 VLA FPGA runtime/多模块统一执行参考。 |
| A 102.5-Hz Real-Time FPGA Robot-Action-Planning Accelerator with Velocity-Estimation-Driven Behavior Prediction for Embodied Artificial Intelligence | 2025-11 / A-SSCC 2025 | https://ieeexplore.ieee.org/document/11349515/ | 已确认 IEEE Xplore document；DOI: 10.1109/A-SSCC67472.2025.11349515 | 摘要明确以 VLA 为背景，把 VLA 拆成语义推理和 diffusion-based action generation 两阶段，并聚焦边缘侧低延迟 action generation。 | 目前最贴近“VLA + FPGA 硬件推理加速”的 IEEE 条目；可作为 action head/DiT 迭代加速、速度估计驱动预测、边缘实时控制的硬件参考。 |
| UbiMoE: A Ubiquitous Mixture-of-Experts Vision Transformer Accelerator With Hybrid Computation Pattern on FPGA | 2025-05 / ISCAS 2025 | https://ieeexplore.ieee.org/document/11043956/；https://arxiv.org/abs/2502.05602 | 已确认 IEEE Xplore document；DOI: 10.1109/ISCAS56072.2025.11043956 | 加速 MoE-ViT，属于 VLM/VLA 视觉编码器侧的硬件基础。 | Streaming attention kernel、reusable linear kernel、两阶段硬件参数搜索；ZCU102/U280 上报告吞吐和能效提升，可迁移到 VLA 视觉 backbone。 |
| LL-ViT: Edge Deployable Vision Transformers with Look Up Table Neurons | 2025-12 / ICFPT 2025 | https://ieeexplore.ieee.org/document/11363877/；https://arxiv.org/abs/2511.00812 | 已确认 IEEE Xplore document；DOI: 10.1109/ICFPT67023.2025.00013 | 加速 ViT，不是 VLM 端到端，但可作为 VLM/VLA 视觉编码器的 FPGA 低功耗设计。 | LUT neuron 替代部分 MLP/channel mixer，减少权重和乘法；摘要报告去除 60%+ 权重、50% 乘法，并相对整数量化 ViT accelerator 提升能效/降低延迟。 |
| A-VL: Adaptive Attention for Large Vision-Language Models | 2024-09 | https://arxiv.org/abs/2409.14846 | 未检到稳定 IEEE Xplore document 页面 | 直接面向 LVLM 推理的 adaptive attention，但不是硬件论文。 | 可作为 FPGA 上分模态 attention/cache 策略的算法依据，视觉 token 与文本 token 分开管理。 |

对“IEEE 上有没有 VLM/VLA 本身硬件推理加速”的判断：

- **严格意义的端到端 VLM/LVLM FPGA/ASIC 加速论文：仍未检到特别稳定的主流 IEEE Xplore 条目。**
- **VLA 本身与 FPGA 硬件结合：已经检到直接条目。** 代表是 A-SSCC 2025 的 `A 102.5-Hz Real-Time FPGA Robot-Action-Planning Accelerator`，其摘要直接描述 VLA 语义推理 + diffusion action generation，并聚焦边缘侧 action generation 加速。
- **VLM/VLA 视觉编码器硬件基础：已确认 IEEE Xplore 条目。** 代表是 `UbiMoE` (ISCAS 2025) 和 `LL-ViT` (ICFPT 2025)，适合作为 ViT/MoE-ViT 侧 FPGA 加速参考。

## 会议与数据库检索记录

| 来源/会议 | 是否检到直接 VLA 推理加速论文 | 结论 |
|---|---|---|
| DAC | 是 | `DySL-VLA` 标注 DAC 2026；属于 ACM/IEEE DAC 相关，但暂未检到稳定 ACM DL 页面。 |
| IEEE / IEEE Xplore | 是，且有硬件相关条目 | 已确认 `TinyVLA` (IEEE RA-L 2025, 10900471)、`Sliding-Cache VLA` (ICASSP 2026, 11464271)、`A 102.5-Hz Real-Time FPGA Robot-Action-Planning Accelerator` (A-SSCC 2025, 11349515)、`UbiMoE` (ISCAS 2025, 11043956)、`LL-ViT` (ICFPT 2025, 11363877)。`VLA-InfoEntropy` 虽标注 IEEE ICME 2026，但本次 IEEE Xplore 直检未检到 document 页面。 |
| ACM / ACM Digital Library | 暂未检到稳定页面 | 未检到稳定的直接 VLA-specific ACM DL 页面。可迁移方向包括 ASPLOS/ISCA/SOSP/EuroSys 中的通用 LLM serving、KV cache、speculative decoding、Transformer/attention accelerator、GPU scheduling。 |
| ICCAD | 暂未检到 | 未检到直接以机器人 VLA 推理加速为对象的正式论文。 |
| ISCAS | 检到相关硬件基础 | 未检到直接 VLA-specific 推理加速论文；已确认 `UbiMoE` 为 ISCAS 2025 IEEE Xplore 条目，属于 MoE-ViT FPGA accelerator，可作为 VLA/VLM 视觉编码器硬件参考。 |
| DATE | 暂未检到 | 未检到直接 VLA-specific 推理加速论文；可继续追踪通用 LLM/VLM accelerator。 |
| HPCA | 暂未检到 | 未检到直接 VLA-specific 推理加速论文；更可能相关的是通用 LLM inference、attention、memory/PIM 加速。 |
| ISCA | 暂未检到 | 未检到直接 VLA-specific 推理加速论文；相关方向多为通用模型推理系统和硬件架构。 |
| ASP-DAC | 暂未检到 | 未检到直接 VLA-specific 推理加速论文；更常见的是 LLM-aided EDA 或通用 AI accelerator。 |

备注：Google Scholar 方向已经尝试以 `vision-language-action FPGA accelerator`、`vision-language-action ASIC accelerator`、`robot-action-planning FPGA accelerator`、`diffusion action generation FPGA VLA` 等关键词检索，但内置浏览器访问 `scholar.google.com` 多次超时，未形成可复核的新条目；当前文档只保留 IEEE Xplore、arXiv、本地 PDF 和已确认网页信息。

## 多阶 action chunk 缓存、异步推理与流式解码：定向补充

检索日期：2026-11-17（Asia/Shanghai）。本节只核对相关机制，未复现性能。工作假设：多阶指多个未来 chunk 处于不同生成/去噪阶段；若指已完成 chunk 的多级队列或层间 feature/KV cache，需另作比较。

| 文献 | 来源与状态 | 实际阅读范围 | 核验的机制及与当前问题的关系 |
|---|---|---|---|
| FlashVLA: Streaming Action Decoding for Fast and Asynchronous VLA Inference | arXiv:2608.27384v1；作者项目页标注 CoRL 2026。[正文](https://arxiv.org/html/2608.27384v1)；[项目页](https://z-lab.ai/projects/flashvla/) | §3.1–3.3，附录 A.4 的实现与算法文字；未完整精读实验、图像与补充材料，未检查代码运行 | 维护 N 个错开噪声水平的未来 chunk；每轮共同推进，稳态每次前向弹出一个可执行 chunk，尾部加入新噪声。chunk-wise causal attention 让远期 noisy chunk 关注近端 cleaner chunk。需要微调适配。与多阶段 chunk buffer + 异步执行 + 流式解码高度接近。 |
| Streaming Diffusion Policy: Fast Policy Synthesis with Variable Noise Diffusion Models（SDP） | arXiv:2406.04806；作者项目页标注 ICRA 2025。[正文](https://arxiv.org/html/2406.04806)；[项目页](https://streaming-diffusion-policy.github.io/) | §III-A–C 的动作缓存、采样与训练；§IV 真实执行段落。未完整阅读全部实验和图表 | persistent action buffer 分成 h 个 chunk，噪声随未来距离递增；每轮 N/h 次去噪后执行头部 chunk，删除头部并补入尾部噪声。重要限制：真实机器人段落明确说明采用同步 rollout，采样期间暂停运动，不能称为已实现完整异步部署。 |
| Real-Time Execution of Action Chunking Flow Policies（RTC） | NeurIPS 2025 正式论文记录；正文 arXiv:2506.07339v2。[正文](https://arxiv.org/html/2506.07339)；[会议记录](https://proceedings.neurips.cc/paper_files/paper/2025/hash/300ccb2187dedd4edcc07f7e76d8e553-Abstract-Conference.html) | §2、§3.1–3.3 与 Algorithm 1 相关文字；未完整审计实验和附录 | 在后台生成下一 chunk，同时执行当前 chunk；通过 freezing / inpainting / soft mask 保持新旧轨迹连续。保存当前轨迹及其未执行后缀，不等同于多噪声阶段 chunk 流水缓存。无需重训。 |
| StreamingVLA: Streaming Vision-Language-Action Model with Action Flow Matching and Adaptive Early Observation | arXiv:2603.28565v1。[正文](https://arxiv.org/html/2603.28565) | 引言、§4.1 的基础建模段落和式(5)–(6)及动作输出说明；未完整阅读扩展推导、全部实现与实验 | 将 flow 状态更新转成可即时执行的动作，并采用 adaptive early observation 做阶段重叠。是相邻的逐动作流式方案；不是多 chunk 错层噪声缓存，不能仅凭名称视为相同机制。 |

### 本轮检索覆盖与缺口

| 平台 | 查询/路径 | 日期 | 实际访问与结果 |
|---|---|---|---|
| 通用 Web / arXiv | robot action chunk streaming diffusion asynchronous；streaming diffusion policy；FlashVLA streaming buffer | 2026-11-17 | 找到候选，相关方法已在原文核验。非穷尽搜索。 |
| Google Scholar | 直接访问 scholar 查询 streaming action diffusion；另用 site:scholar.google.com 查询 Streaming Diffusion Policy | 2026-11-17 | 直接工具访问失败；域名搜索未恢复有效结果。未完成 Scholar 内部检索或引用链覆盖。 |
| IEEE Xplore | 直接访问站内查询 streaming action diffusion；Web 域名检索 Streaming Diffusion Policy | 2026-11-17 | 直接访问失败；未恢复可用论文页。SDP 的 ICRA 状态由作者官方页面确认，不称为本轮 Xplore 内部核验。 |
| ACM DL | 直接访问站内查询 streaming action diffusion；Web 域名检索 streaming diffusion robot action / diffusion asynchronous robot | 2026-11-17 | 直接访问失败；回退查询未取得可用相关条目，不代表数据库中不存在。 |
| NeurIPS 正式论文集 | Real-Time Execution of Action Chunking Flow Policies；Diffusion Forcing | 2026-11-17 | RTC 的正式记录已核验。Diffusion Forcing 仅检索到正式摘要/论文入口，未作本轮方法级比较。 |
| 作者项目页 | FlashVLA、Streaming Diffusion Policy | 2026-11-17 | 可访问，交叉核对论文身份、声明的会议状态与方法说明。 |

当前判断：若多阶缓存指跨多个未来 chunk 的错层去噪，FlashVLA 是本轮最直接的比较对象，SDP 是更早的重要前序。仅这几个模块的组合不足以声明新颖性；应先明确缓存对象、更新规则及相对 FlashVLA 的实质差别。若目标仍是 OFT 的 L1 动作头，上述多噪声阶段去噪机制不能原样套用。

## 数字芯片机制迁移到 VLA：定向构思证据

日期：2026-11-17。范围：流水线之外的机制迁移建议；未实施、未测量，未完成全面新颖性审查。主线候选是未来动作缓存的依赖与有效性管理，其余为可比较的迁移入口。

| 芯片机制 | VLA 中的操作映射（提案） | 可保持的性质与必要适配 |
|---|---|---|
| 缓存一致性、版本与失效传播 | 给视觉/KV/动作中间态绑定观测、任务、动作前缀版本；发生相关变化后失效并重算依赖项 | 保持依赖信息版本相容。神经模型依赖通常稠密且近似，不能把 CPU 的精确 coherence 保证直接搬来；需要验证失效信号和依赖粒度。 |
| 推测执行与 ROB 顺序提交 | 提前生成未来 chunk；结果先进入待提交区，提交前检查，按动作时间顺序放行；取消未提交计算 | 区分计算完成与物理生效。已经执行的物理动作不能按寄存器回滚处理。 |
| Scoreboard / 依赖感知发射 | 标记各 chunk、观测编码和精化任务的 ready 状态，优先完成临近 deadline 的有效动作 | 计算调度可变化，物理动作顺序保留。必须遵守 chunk-wise attention 的依赖；动态 GPU 调度和小任务开销需计入。 |
| Ready/valid、credit 与背压 | 用可执行动作余量控制未来 chunk 的投机深度，拥塞时停止无价值的远期生成，缺额时优先补足近期动作 | 有界缓冲和流量控制。机器人控制时钟不能因 ready/valid 而任意停顿；需按真实执行 deadline 设计。 |
| Clock/operand gating、多速率模块 | 按任务阶段决定视觉/语言主干与动作头的更新频率和是否重算 | 在不需要更新时减少计算。软件跳过神经模块不是逻辑等价的硬件时钟门控，收益与控制质量须验证。 |
| 近似计算、混合精度 | 远期块低成本粗算，临近执行再用更高精度/更多精化修正 | 改变质量—成本分配。量化和粗算误差可能积累，低精度中间态须能正确进入后续精化。 |

### 本轮核验的来源及阅读边界

- [RISCV-BOOM ROB 文档](https://docs.boom-core.org/en/latest/sections/reorder-buffer.html)：检查 ROB 状态、Commit Stage、Exceptions and Flushes；提交后才让 store 对内存可见。作为硬件机制源，不证明 VLA 的对应方案有效。
- [RISCV-BOOM Issue Unit](https://docs.boom-core.org/en/latest/sections/issue-units.html)：检查操作数 ready、功能单元可用性、age-ordered issue；作为依赖调度来源。
- [Arm Cache Coherency Fundamentals](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/extended-system-coherency---part-1---cache-coherency-fundamentals)：检查 stale data / invalidation 的基本说明。
- [AMD AXI handshake](https://docs.amd.com/r/en-US/pg141-dds-compiler/Basic-Handshake?contentId=m2gHCi6GupMFz8hN2RK6~A)：检查 ready/valid/backpressure 相关资料。 [AMD XAPP790](https://docs.amd.com/api/khub/documents/i_i9zRGrTpJ0IT5S4Vw3yQ/content)：检查 clock-gating 机制说明，未作硬件实现分析。
- [Spec-VLA](https://arxiv.org/html/2507.22424)，arXiv:2507.22424v2；[EMNLP 2025 正式论文](https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-main.1367.pdf)：检查 §4 的 draft、并行验证和 relaxed acceptance 相关文字；这是已有 AR action-token 推测解码，不等于跨多个未来时间段的 chunk 失效管理。未完整审计实验。
- [PACT-VLA](https://arxiv.org/html/2610.28019)：检查 §3.1–3.2；从旧信息生成固定候选池，以提交前观测进行 FlowRes 验证和选择，候选本身不随新观测修改。因此“执行前再验证”已有直接先例；未全文精读、未检验实验。
- [VLA-Cache](https://arxiv.org/html/2502.02175)：检查 §3.2 的静态视觉 token 选择与 KV 复用；[NeurIPS 2025 记录](https://proceedings.neurips.cc/paper_files/paper/2025/hash/f062da1973ac9ac61fc6d44dd7fa309f-Abstract-Conference.html)。复用方向已存在，不能凭 coherence 名称主张创新。未审计全部实现与实验。
- [ActionCache](https://arxiv.org/html/2607.06370)，v2：检查 §3.2–3.3 的多模态 key、检索命中、动作中间态 warm start 和成功回合后入主缓存；未完整审计实验。
- [ElegantVLA](https://arxiv.org/html/2605.29438)：检查 §3.1 与 §3.3 的调度框架和主干/动作头分支说明。已有按阶段分配计算、复用稳定表示的相近工作；未完整阅读调度推导、实验和附录。
- [Algorithm–Architecture Co-Design for Efficient VLA Inference via Speculative Inference and Verification](https://arxiv.org/html/2608.15636)：检查 §3.2.2 与 speculative dataflow / rollback 相关段落；存在 sVLA 验证与补偿运动的方案，本文宣称的物理回滚适用性未独立验证，本轮不将其作为普适可回滚证据。

### 检索覆盖补充

本轮 Web 查询包括 VLA speculative execution / cache consistency / out of order / deadline scheduling，以及 mechanism aliases。IEEE Xplore、ACM DL、Google Scholar 使用明确标记的 Web 域名回退检索；未进入它们的内部索引。IEEE 域名检索恢复部分摘要记录，但未用于主要方法结论。ACM/Scholar 未取得直接支持当前机制差异的记录。另检查 NeurIPS 正式论文集、ACL Anthology、作者原文、BOOM/Arm/AMD 官方文档。沿用上一节直接访问三库失败的记录，不将域名检索说成站内检索。

建议的最小下一步（未执行）：在固定总 NFE、缓存深度和观测预算下，比较固定更新缓存与带版本/失效管理的缓存；在物体移动或前序轨迹改变时，检查旧动作执行率、首次动作纠正延迟及任务成功率。若只减少过期动作但重算导致更严重的供给空缺或成功率下降，应收窄或修改机制；不能以缓存命中率单独证明控制价值。
