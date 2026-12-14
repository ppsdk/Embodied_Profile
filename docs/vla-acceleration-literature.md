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

## 2026-12-09 补充｜同一观测内的 KV 交接与动作块就绪

### 原始证据

| 来源与阅读范围 | 已有结果 | 对单机器人运行时的启发 |
| --- | --- | --- |
| OpKV，arXiv:2612.06975v1。核对 §3–4 的机制、等预算比较、表 2–3 及附录 C 的字节和时延口径。 [方法](https://arxiv.org/html/2612.06975v1#S3) · [附录 C](https://arxiv.org/html/2612.06975v1#A3) | 同一视觉条目可能难以删除，却可以低精度保留。作者用注意力选保留位置，用已有 query 的注意力输出重建误差分配精度。NaVILA 在 R2R-CE 上每次调用的视觉 KV 从 196.00 降至 10.88 MiB，平均预测时间从 0.666 增至 2.019 秒，峰值显存两组都是 17.54 GiB（表 16）。 | 借用同预算替换决策的对照。纯布局实验固定所有 KV 值和模型计算，将生产端额外写入、首次可读、后续消费和整块就绪放到同一条时间线上。可删、可量化属于有损分支，需要另测动作质量。 |
| KerColle，arXiv:2609.22335v1。核对 §2 的执行模型和实卡剖析、调度资源描述及评估所用平台。 [原文](https://arxiv.org/html/2609.22335v1) | 同卡并行第 N 块的动作头与第 N+1 块的 VLM。双流下竞争会拖慢动作头。作者对实际 GPU 做剖析，所提线程块调度器在 Accel-Sim 中评估。 | 在同一观测的生产组和首轮消费组分别测独占与同卡运行时间。标记 KV 就绪后消费者等待发射的时间，以区分数据未到和资源争用。 |
| V-AEFusion，ICML 2026。核对 §5.3 与表 7。 [正式出版](https://proceedings.mlr.press/v306/zhou26e.html) · [方法与实验](https://arxiv.org/html/2604.24447#S5.SS3) | 在当前观测编码期间，用上一观测的 KV 完成早期去噪，再切换到新 KV。作者在 π0 的两项 JAKA 双臂任务中比较旧 KV 步数与成功率。 | 同请求方案只用已从本次观测生成的 KV。标出首轮每组的真实依赖，配置需要保持动作语义。跨帧近似另有质量与时效的权衡。 |
| NVIDIA TensorRT Edge-LLM 的 π0.5 文档，检查 Attention and the K/V pool 段。 [实现说明](https://github.com/NVIDIA/TensorRT-Edge-LLM/blob/main/docs/source/developer_guide/models/pi05.md#attention-and-the-kv-pool) | 在其单 KV head、恒等页表等约束下，前缀塔能将结果直接写入动作塔使用的分页池。 | 先核查实际后端是否已经直写，以及重排在关键路径上的位置。已有直写的串行实现应当进入基线。 |
| Goodfire 技术报告 *Causal analysis improves VLA efficiency*，检查 §4、§6–8。 [报告](https://docs.goodfire.com/assets/reports/vla-interface.html) | 模型间承担动作条件信息的层和输入位置有差异。π0.5 只读第 14–16 层的版本经过微调，在单项 Franka 拾放中与对照各成功 22/25 次。作者对 MolmoBot 给出的运算量估算与设备实测时延采用不同口径。 | 有损压缩可测动作对各组的敏感性。保持模型计算的主线按实际依赖、读取次数和实测争用选择分组。跨模型时重新提取依赖关系。 |

### 哪个实验能显示联合选择的价值

在 π0.5 的同一段观测回放上，固定 checkpoint、图捕获方式、数值精度、去噪步数、初始噪声和 RTC 状态，先测“原生布局／消费者可直接读的布局 × 串行／两个合法层组重叠”。核对每组最后的写入、发布事件、首轮读取及后续去噪的读端成本；计数器复跑与真实并发计时分开。后端已共用同一布局时，先用实际 trace 确认是否还有可区分的数据通路。

对每种布局计算流水相对串行的整块就绪时间差，看两种布局下差值的方向、幅度及配对不确定性。校准时用小范围配置穷举作参考；同样试跑预算下比较固定串行、固定重叠、独立调优和联合选择。冻结选择规则，在 π0 与采用交错注意力的 SmolVLA 上按真实生产消费边测试，报告所选配置相对该模型实测最优配置的 P95 差距，并计入校准耗时。真机用选中观测到首条使用新块的 SDK 指令及错过接管时槽的比例验证收益。这些是待验证的假设和实验设计。[研究计划](research-plan.md) · [SmolVLA §3.1](https://arxiv.org/html/2506.01844#S3.SS1)

OpKV 在分配精度时可使用最后三个提示 query 和首个解码 query。机械臂运行时若要在前缀写出时决定布局，此刻可能尚未生成本次动作头的 query。可行的第一版在离线回放中估计每组提前发布能隐藏的等待，以及多轮读取累计节省的时间；部署时只使用已知形状、当前 RTC 配置和提前测得的代价。若选用当前请求的统计量，要把取样与等待计入时延。两个布局若都同等改善串行和流水、调度排序在各模型上也基本不变，现有证据只支持布局本身的收益。[OpKV §3.4](https://arxiv.org/html/2612.06975v1#S3.SS4)

2026-12-09 检索覆盖。以 OpKV 完整题名、VLA prefix cache、layer-wise pipeline、GPU contention 和 action expert 等关键词检索。OpenAlex 找到 OpKV 与 KerColle，并查验 OpKV 记录的引用关系；Crossref 核对了相关 DAC 论文 ActionFlow 的正式出版信息。机制结论采用 arXiv 原文章节、PMLR 出版记录、作者技术报告和 NVIDIA 实现说明。Google Scholar 本轮访问超时，IEEE Xplore 与 ACM DL 的站内检索分别返回 418 和 403，另做了域名限定检索。未复现论文实验。

### 2026-12-09 补充检索：运行时选择与可迁移数据路径

#### 直接可迁移的运行时思想

| 来源与阅读范围 | 已核验机制 | 对当前研究的具体启发 |
|---|---|---|
| IOS: Inter-Operator Scheduler for CNN Acceleration，MLSys 2021 正式论文；阅读第 3、4.1、7.2 节与算法描述。 [正式论文](https://proceedings.mlsys.org/paper_files/paper/2021/hash/1f8053a67ec8e0b57455713cefdd8218-Abstract.html) | 将 DAG 递归划分为 ending stages。每个 stage 在并发执行和 operator merge 之间直接测硬件时延并择优。论文明确指出不同 batch 和设备的最佳 schedule 不同，GPU 共享资源竞争会使并发变慢。 | 当前问题可以定义为依赖合法的 layer group 划分、KV 发布布局与并发策略的联合硬件选择。直接借用离线枚举候选、设备实测 cost、运行时查表的范式。不能直接照搬 CNN 的算子合并，因为 prefix KV 发布有消费者依赖和动作语义约束。 |
| FlashInfer，MLSys 2025 正式论文；阅读第 3.1、3.3、3.4 节和附录 D–E。 [正式论文](https://proceedings.mlsys.org/paper_files/paper/2025/hash/dbf02b21d77409a2db30e56866a8ab3a-Abstract-Conference.html) · [原文](https://arxiv.org/html/2501.01005v2) | 用 BSR 统一表示分页 KV 和稀疏访问，按工作负载选择 block size 与 CUDA graph，CPU 侧 plan 生成并缓存，GPU 侧 run 执行。附录 E 讨论把 attention 与其他操作放入不同 CUDA stream，并按 SM 数量控制负载。 | 布局应写成消费者访问的 block、stride 和地址映射，而不是抽象的 contiguous 与 non-contiguous 二元选项。运行时记录形状、层组和设备状态，选择已校准的 graph 或 plan。对单机器人 batch 1，重点是发布粒度和首轮消费者等待，而非复制 LLM serving 的 batch scheduler。 |
| Latency-Based Inter-Operator Scheduling for CNN Inference Acceleration on GPU，IEEE TSC 2024。 [DOI](https://doi.org/10.1109/TSC.2023.3345952) | 仅核对书目元数据和参考文献：这一期刊确实刊发过 GPU 推理算子调度论文。未核其全文算法和实验。 | 仅作为 TSC 的投稿先例；具体调度方法的比较采用上文已读的 IOS 原文。 |
| Deploying and Optimizing SmolVLA Base on AMD XDNA 2，技术报告。阅读 v1 第 2.1、5.3–6.3 节，并复核 [v2 §5.3](https://arxiv.org/html/2612.04387v2#S5.SS3) 与 [v2 表 4](https://arxiv.org/html/2612.04387v2#S6.T4)。 | 在 NPU 上以离线回放测试，每个观测的 cross-attention K/V 投影只做一次，供十次去噪复用。表 4 的 2807.691 → 2736.566 ms（2.53%）是 FFN 的 gate/up 至 down 中间缓冲直接交接，省去了下载、host repack 和上传；不是 KV 投影缓存的独立收益。 | SmolVLA 的强基线应有每观测一次投影，且每个新观测刷新 KV 内容。在此基础上比较发布粒度和串并选择。不能用 NPU 数字外推单 GPU，也不能把 FFN 缓冲和 prefix KV 当作同一个对象。 |

#### 对方法边界的修正

SmolVLA 官方实现默认 attention_mode 为 cross_attn、num_vlm_layers 为 16、self_attn_every_n_layers 为 2、use_cache 为 True、num_steps 为 10。前缀预填充建立 DynamicCache；交叉注意力分支读取该层 VLM 的 K/V，随后经过专家自己的 k_proj 和 v_proj。要区分“有 VLM 前缀缓存”与“专家投影也已缓存”。前者不能用来证明后者已经省去。[配置](https://github.com/huggingface/lerobot/blob/83a9ac3d88f7426c9b460449d4e04bc3233c3a15/src/lerobot/policies/smolvla/configuration_smolvla.py) · [读取与专家投影](https://github.com/huggingface/lerobot/blob/83a9ac3d88f7426c9b460449d4e04bc3233c3a15/src/lerobot/policies/smolvla/smolvlm_with_expert.py#L346-L379)

这意味着 π0.5 与 SmolVLA 的跨模型规律不能只写成相同层数的组都有效。更稳妥的候选规律是：以 prefix KV 的真实消费者读取边、每次请求的发布次数、消费者的读取次数，以及并发时的 SM 和显存带宽竞争为状态，预测某个切分和执行关系的整块就绪时间。该规律需要在 π0、π0.5 和 SmolVLA 上用冻结规则对比各自实测最优配置验证。它仍是研究假设，不是已测结果。

#### 三个决定基线的直接对照

| 已查原文章节或固定版本代码 | 已有工作做到哪里 | 当前工作还应验证什么 |
| --- | --- | --- |
| vla.cpp：[v2 §III-B](https://arxiv.org/html/2606.08094v2#S3.SS2)、[§IV-G](https://arxiv.org/html/2606.08094v2#S4.SS7)；另查代码版本 437193e 的 [π0.5](https://github.com/VinRobotics/vla.cpp/blob/437193ee132a8dbcab365fd7b350aff7076b5d1a/src/models/pi05.cpp#L843-L901) 与 [SmolVLA](https://github.com/VinRobotics/vla.cpp/blob/437193ee132a8dbcab365fd7b350aff7076b5d1a/src/models/smolvla.cpp#L1655-L1684) | 同请求复用条件张量，形状不变时还可跨请求复用图和缓冲。公开 π0.5 在适用分支有原位 KV 槽和每层一次的布局转换或已打包路径；SmolVLA 在去噪循环外为交叉注意力层投影一次。论文的 UR10e／ALOHA 实验采用同步块执行。 | 将一次投影与直读路径纳入同后端强基线，也保留最快原生整图。不能从构图循环的源码顺序推断 GPU 上一定串行，须核实际 stream、读写和启动时刻。检验异步控制下，首轮逐组消费是否缩短整个新块就绪和发令。 |
| Where Is VLA Inference Time Spent?，[v1 §5](https://arxiv.org/html/2611.06710v1#S5)，重点核对 §5.1–5.3 | 已在同一模型和平台量过基线、两个单项及联合配置，检验百分比收益与毫秒收益能否沿用。SmolVLA 在 RTX 4090 的编译与减少去噪步数案例中，沿用单项百分比预计 17.4 ms，实测 56.9 ms。这不是布局与流水的实验。 | 四格交互和“优化不相加”本身不足以成为贡献。要操控同一观测的实际发布事件，说明交互由数据可读时间、哪一轮读取或同卡争用引起，并让这条规律在留出模型上选对配置。 |
| ActionFlow，[DAC 2026 出版记录](https://doi.org/10.1145/3770743.3804155) 与 [原文 §3.1](https://arxiv.org/html/2512.20276v1#S3.SS1) | 当前请求的 prefill 与多个历史请求的自回归 decode 打包。这是跨请求的流水与利用率优化。 | 固定 batch 1、同一观测和原动作语义，量单个新动作块何时就绪；跨请求吞吐不能替代该指标。 |

#### 只改变发布时刻的检验

1. **先算流水可能隐藏多少。** 在优化串行 trace 上标出第一组合法可读点、此后剩余的前缀时间和第一轮 Expert 时间。如果只有这两个区段可以重叠，且 kernel 时间、工作量和布局不变，纯重叠节省的上限是两段时长中较短者。这不是预计加速；拆图、等待和同卡争用还会吃掉这部分窗口。后续各轮的布局读取收益另算。若窗口已小于计时噪声，可先转向读端布局。
2. **四格加延迟发布。** π0.5 上固定观测、噪声、精度、去噪步数及 RTC 模式，用相同层组与匹配的图边界，比较原生／消费者直读布局 × 串行／两组重叠。另保留未拆图的优化整图。对同一个逐组实现，再做一次仅将消费者放行依赖推迟到全前缀就绪的对照：保留写入、布局、流、kernel 与缓冲；改设备事件依赖，不在 CPU 上插入 sleep。先核 KV、首轮和最终动作在约定容差内一致，再量最后写入、首组可读、消费者实际启动、整块就绪。每条回放配对分析交互；各配置的就绪 P95 单独报告。如果延迟放行后仍有相同收益，不能把这部分收益归为提前交接。
3. **把规律带到另一种消费者。** 在 π0.5 上冻结规则：输入实际依赖、可隐藏窗口、一次写／转换成本、各轮读取次数及共跑减速；输出布局、组界和串并选择。π0 做同系列复核；SmolVLA 换适配器并保留一次投影基线，只允许预先约定的小额设备校准。用留出回放比较固定策略、等试跑预算的顺序调优以及候选集合内实测最佳；报告所选配置 P95 比最佳慢多少和校准成本。RTC 关／开分别做同算法对照。Piper 逐请求记录实际控制相位、首次使用新块的 SDK 指令、错过接管时槽的比例和任务表现。两组同槽时，设备更快只证明就绪余量增加。

该路线不需要先训练或加入有损压缩。OpKV 表 16 的 196.00 MiB 是在 NaVILA 的 OpKV 调用上按未压缩格式计算的视觉 KV，10.88 MiB 是其压缩格式；两列预测时间则各来自 native 和 OpKV 自身的调用记录，并非逐观测配对。可借其把存储字节、实际读写和整次调用拆开的测量思路，另建同观测配对回放验证自己的因果解释。[表 16 与口径](https://arxiv.org/html/2612.06975v1#A3.T16) 原提案中的 14 ms 仍是算例。

#### 本轮覆盖与缺口

本轮用 LetPub 直接页面和其按 ISSN 查询结果核对 SCIS、FCS、TMC、TCAD、TSC、TETC、T-ASE、T-RO、RA-L、FGCS、JSA、JPDC、TC、TPDS 和 TACO 的投稿反馈或分区字段。论文检索使用 OpenAlex、Crossref、PMLR、arXiv HTML、GitHub 官方实现与作者论文原文。Google Scholar 本轮请求超时，IEEE Xplore 返回 418，ACM DL 返回 403，IEEE/ACM 内部检索仍是覆盖缺口。未复现任何论文实验，也未执行本项目 GPU 或真机实验。

同日续核：在 LetPub 按 ISSN 检索 TII、RCIM、TECS 并读取各刊详情，分区和周期见[投稿对照](vla-submission-venues.md)。定向查询 vla.cpp 的 observation reuse、SmolVLA 的 cross-attention projection 和 VLA optimization interactions；核对上述 arXiv 版本、GitHub 固定提交、Crossref 的 ActionFlow DOI 和 MLSys 出版记录。以上只覆盖注明的章节、表格及实现分支；未审计全后端或补充材料，不据此主张不存在更接近的实现。

### OpKV 的可迁移设计：同一组 KV 对不同操作有不同价值

**原文依据。** [OpKV v1 §3.1–3.4](https://arxiv.org/html/2612.06975v1#S3) 的离线实验固定导航状态及高精度模型产生的参考动作，逐组量删除损失 D、降精度损失 Q 和恢复较高精度的收益 R。三者以不同背景缓存为参照，不是可相加的损失项。[表 1](https://arxiv.org/html/2612.06975v1#S4.T1)在相同操作数和字节数下比较不同分配，逐操作使用实测排序的离线参照在三个框架、两个预算上都优于共用一个排序；相对最强共享排序的 NLL 改善在六个条件中三个通过 Holm 校正。[附录 A 表 6](https://arxiv.org/html/2612.06975v1#A1.T6)刻意把给一种操作的排序换给另一种作对照。实际部署不调用该离线参照：首次解码 query 的注意力用于保留视觉位置，已算出的 query 的注意力输出重建误差用于分配精度。[附录 D](https://arxiv.org/html/2612.06975v1#A4)还报告，其 47 项生成前特征拟合的排序在所测留出场景迁移较弱。这不证明 GPU 时延不可预测。

**可直接迁移：在同一目标上测不同操作的边际价值。** 对同一次观测、每个合法连续层组分别量三项：保持布局、图和其余组不变，只推迟本组的放行，整块晚多少；保持串行依赖不变，只换本组的物理布局，一次写入或转换多花多少、后续去噪共少读多少和快多少；对同一合法的生产／消费算子对，只改串行或共跑，实际重叠和争用分别是多少。这些量依赖背景配置，不能相加当作端到端加速。同一组逻辑 KV 可以很早可读，但消费者还在等上一组；另一组可能对首轮不敏感，后续各轮擅长读取的布局却更有价值。由合法依赖决定能否启动，由实测代价决定值不值得重叠。

**一个值得试的实现。** 保持 KV 数值和精度，给运行时三个候选：全程保留生产端布局；生成时直写后续消费者布局；首轮从原布局直接读取，随后把仍要多轮重用的组转换一次，供余下各轮读取。第三种仅在首轮 kernel 确实支持原布局、缓冲寿命合法且能保留原有依赖时成立。是否值得转换取决于余下读取实际节省的关键路径时间能否超过未被隐藏的转换、同步和共跑减速；没有正收益时保留单布局。计入临时双份缓冲和真实 DRAM 流量，不能用逻辑张量字节代替；不预设分阶段布局胜过已有原位直读。该候选是从论文抽取的系统假设，不是 OpKV 中的方法或本项目的已测结果。

**有区分力的对照。** 先用 π0.5 的同观测配对回放，冻结 checkpoint、噪声、步数和精度，在每个 RTC 模式内校验首轮及最终动作一致。挑两个或三个依赖合法的候选分界，限制可用内存、转换或发布次数与试跑预算；在可行候选间交换“优先放行哪组”与“哪组采用读友好布局”的分配，不打乱层计算顺序。对照最快原生整图、优化串行直读、固定重叠、按单一分数分配、分别估计操作收益后联合选配置，以及该小候选集的离线实测最佳。按请求检查哪次启动被真正提前，并在留出回放报告各配置的整块就绪 P95。若离线最佳与固定策略在计时误差内，或交叉分配不改变结果，没有理由再引入复杂选择器。若有稳定余量，才在 π0.5 冻结规则，按等预算短校准迁移到 π0 与 SmolVLA，最后用 Piper 测更早发出新块指令的比例。

**有损压缩是独立扩展。** 只在确认重复读取受带宽或容量限制后，考虑固定字节预算、按层组比较删除、量化及保高精度。流匹配动作不能直接沿用导航的离散 action-token NLL：先固定同一观测、噪声和求解步数，在相同去噪状态比较速度场误差，再跑完求解器比较最终动作块偏差，最后看闭环成功率、动作连续性和错过接管时槽的比例。首轮尚未生成的动作 query 不能作为前缀写入时的特征；可以用校准回放离线选格式，或在首轮读后决策并计入延迟。[OpKV 表 16](https://arxiv.org/html/2612.06975v1#A3.T16)的约 18 倍是视觉 KV 存储压缩，不能外推操作模型的整机显存、时延或动作质量。

**相近工作及范围。** [KV-Efficient VLA §3](https://arxiv.org/html/2509.21354#S3.SS1)已经聚合历史序列块并用 LSTM 选择保留；[OxyGen §3.2](https://arxiv.org/html/2603.14371#S3.SS2)与[算法 1](https://arxiv.org/html/2603.14371#A1.SS3)在动作和语言任务之间共享完整 prefill，并跨帧组批语言 decode。与两者比较，本文拟验证的是同一新观测内的首次可读与后续重复读取；读的是原文所列节段，未复现。2026-12-09 以 OpenAlex 的 VLA KV quantization、KV-Efficient VLA 等检索补查上述邻近工作；OpKV 的关键结论核对 arXiv v1 方法、表 1、6、16 和附录 C、D 指定部分，延续前述数据库覆盖限制。

## 2026-12-11 补充｜同一观测的逐组交接与有争用的调度

| 原始来源与本轮核读范围 | 已核对的机制与设置 | 对本项目的比较边界 |
| --- | --- | --- |
| [Analysis of Multi-Client Inference Techniques for Vision-Language-Action Models，v1 §II、§IV-B、§V、表 II](https://arxiv.org/html/2611.26944v1) | ViT、VLM 和动作专家的分段测量。用 CUDA streams 和 green contexts 共跑 VLM 与动作专家，报告设备间差异、长 GEMM 对动作 kernel 的发射阻塞，以及 SM 切分后仍在的 DRAM 竞争。 | 多客户端共跑及争用已有直接证据。当前要验证单机器人同一观测下，真实 KV 发布边与布局改变何时使同卡共跑值得执行。 |
| [Scaling VLA Serving Under Robotic Execution Constraints，v1 §2.3、§3.3、§4.1–4.4、§6.3](https://arxiv.org/html/2611.14969v1) | XInfer 以剩余服务时间、响应预算与预计干扰决定阶段准入。每个请求等 Prefill 提供条件后进入 Action，可同时执行另一请求的前端。多机器人场景已区分响应预算、RTC 接管预算与请求周期。 | 用阶段级干扰预测和截止期准入作最近对照。单请求内部逐组交接、物理布局和实际发令时槽是进一步要检验的变量。 |
| [Efficient Block-Layer Parallel Inference for Vision-Language-Action on Hybrid Architectures，v1 §IV-C–D](https://arxiv.org/html/2608.14586v1) | 自动驾驶中，前一帧 LLM 后缀在 CPU 执行，下一帧前缀在 GPU 执行；只搬一个分界 hidden state，按设备负载和积压调整分界。 | 动态分层和跨帧流水已有先例。当前工作测同观测内的多组 KV，且同卡执行共享 SM、L2 和 DRAM。原文其余实验未逐项复核。 |
| [SR-VLA，v1 §III-C、表 II](https://arxiv.org/html/2611.22356v1#S3.SS3) | 以真实观测与预测的差异、夹爪动作或连续复用次数决定接受预测动作，或局部修复 KV 后重新生成动作。 | 预测及修复属于改变条件的路线。该论文的部署外推与补充实验未逐项复核。 |
| [V-AEFusion §5.3、表 7–9](https://arxiv.org/html/2604.24447#S5.SS3)、[Reflex v2 §3.1、§3.3–3.4、附录 B.2](https://arxiv.org/html/2607.14695v2#S3)、[FlashRT v2 §3.2–3.4、§4 测量协议](https://arxiv.org/html/2610.24349v2)、[TensorRT Edge-LLM 的 π0.5 KV 池](https://github.com/NVIDIA/TensorRT-Edge-LLM/blob/main/docs/source/developer_guide/models/pi05.md#attention-and-the-kv-pool) | 复核旧观测 KV、流式缓存与控制重叠、低层提前启动与缓存写入融合，以及单 KV head 与恒等页表时的直写实现。 | 将强串行整图、直写、后端已有的 kernel 提前启动及原有控制规则纳入对照。论文其余实验、附录和实现分支未全面复核。 |

**检索覆盖。** 2026-12-11。Google Scholar 的外部 Chrome 与内置浏览器访问均超时，未获得站内结果。OpenAlex API 用 vision language action real-time inference streaming robot、vision-language-action inference GPU pipeline KV cache 检索，并抽查 Reflex 的参考文献与施引文献来扩展索引。Crossref 核验 RTC 正式书目和 ActionFlow 的 ACM/IEEE DAC 出版记录。IEEE Xplore 与 ACM DL 站内结果页无法访问，另做了域名限定检索。定向查询包括 same observation、layer-wise KV、stage co-execution、GPU contention、deadline 和 VLA；原始证据来自 arXiv 正文、PMLR 出版记录及 NVIDIA 实现文档。表中为定向核读范围。未复现实验。未覆盖的数据库和实现分支仍限制新颖性结论。

## 2026-12-14 补充｜主线收敛与新增近邻

| 原始来源与本轮核读范围 | 已核对的机制与设置 | 对本项目的影响 |
| --- | --- | --- |
| [Beyond LLM Serving，arXiv 2610.05062v2 摘要、§IV–V](https://arxiv.org/html/2610.05062v2) | 对四类 VLA 在边缘 GPU 与 SoC 上做 batch-1 阶段画像、roofline、DVFS 和闭环部署，指出没有跨平台统一的瓶颈或 Pareto 配置。 | 支持把平台状态和控制路径纳入选择器。当前工作还需测同一观测内的 KV 发布与重复消费。 |
| [Resource-Aware VLA–MPC Co-Location，arXiv 2611.30177v1 摘要、§4–5](https://arxiv.org/html/2611.30177v1) | Dubot 根据依赖、QoS 和硬件资源，在空间分区、块级共置和块内融合之间为 VLA 与 MPC 选择共置方案。 | 外部控制负载的资源准入已有直接近邻。当前主线保留纯 VLA，将 MPC 共置作为压力测试或扩展。 |
| [WAM-Cache，arXiv 2610.11401v1 摘要、§4](https://arxiv.org/html/2610.11401v1) | 在 WAM 中跨块保留分层 KV，根据动作专家注意力、潜在变化和年龄上限选择刷新集合。单纯视觉变化不能充分预测动作质量。 | 为 KV 失效、年龄约束和动作相关性提供相邻证据。它改变跨块信息新鲜度，与当前同观测布局实验分开。 |
| [RAVEL，arXiv 2609.34170v1 摘要、§3–4](https://arxiv.org/html/2609.34170v1) | 通过滚动去噪、异步上下文更新和快速观测路径降低首条动作时延，覆盖仿真与真机。 | 需要把滚动动作和异步观测纳入强对照，说明当前方法保持原动作语义时对设备数据流的新增作用。 |
| [FluxVLA Engine，arXiv 2609.17210](https://arxiv.org/abs/2609.17210) | 提供配置化的训练、仿真、推理后端和机器人接口，强调跨组件的可审计部署契约。 | 可作为接口和可复现性的工程背景，不能替代同卡 KV 交接与争用实验。 |

**本轮定位结论。** “VLA 需要软硬件协同”已经有工作从 workload、跨设备、服务准入和 VLA—MPC 共置等角度提出。当前方向应把主张收窄到同一观测内的 KV 生产—消费接口，并证明布局、发布粒度和执行关系会共同改变动作块的关键路径。跨模型贡献应表述为冻结选择规则和依赖适配器的迁移能力，不能预先假定层号或布局可直接复用。

**隐含假设审计。** 近期工作普遍需要重新核对以下条件。平均推理时延是否跨过控制时槽，旧条件是否在接触动作上仍可用，离线计时是否能预测在线共跑，直写布局是否满足单 KV head 和掩码约束，图捕获是否覆盖动态形状，候选动作是否最终被控制线程采用。当前工作已把这些条件转成文档中的测量字段和负控制。上述论文只核读摘要和指定章节，未复现结果，不能据此形成完整的新颖性结论。

**检索覆盖。** 2026-12-14。使用通用网络检索、arXiv 正文和摘要页、OpenAlex 发现结果，以及本地已有的 PMLR、官方 GitHub 和 NVIDIA 文档记录。Google Scholar、IEEE Xplore 和 ACM Digital Library 的内部检索延续前次访问限制，未将其计为本轮已覆盖。新增定向词包括 VLA-MPC co-location、WAM KV reuse、rolling inference、control QoS、resource-aware scheduling 和 action-conditioned refresh。未复现实验，未通读新增论文的全部附录和代码。
