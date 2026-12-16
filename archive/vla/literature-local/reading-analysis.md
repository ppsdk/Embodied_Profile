# 单机器人 VLA 运行时文献阅读与定位分析

2026-12-04。围绕单机器人现有 checkpoint 的端到端 trace、推理系统优化和真机验证，对 21 篇论文基于原文做定向核读。每篇列出实际核对的正文、表格或附录位置。页码按本地 PDF 文件的物理页计。图中轨迹的逐点数据、未列出的补充材料及作者实现未逐项复核。PDF 和逐页提取文本按编号对应，下载来源和 SHA-256 见同目录的 manifest.json。

## 与论文定位最接近的工作

| 论文 | 已有证据 | 你的论文需要增加的证据 |
| --- | --- | --- |
| [Toward Real-Time VLAs](https://arxiv.org/abs/2609.39822v1) | π0.5 模型阶段画像、相机与机械时延校准、动作来源、双 Piper 闭环、两步去噪 | 同一控制栈中追踪每次 GPU 提前完成是否提前占到发令时槽。用受控计时与单因素消融解释收益落在哪个环节。 |
| [Beyond LLM Serving](https://arxiv.org/abs/2610.05062v2) | 四款模型的 batch-1 画像、跨设备 roofline、阶段级 DVFS、43,200 次仿真闭环 | 将真实相机读出、并发数据传输、接管裁剪和驱动提交与硬件轨迹对齐。区分资源瓶颈、固有控制等待与优化后转移的瓶颈。 |
| [Reflex](https://arxiv.org/abs/2607.14695v2) | PiPer 真机流式推理、自适应重叠、静态环形缓冲、停顿与反应时延 | 平台和流水都已覆盖。要证明新机制的价值，可要求固定 checkpoint、固定观测采样和接管规则，并验证 CPU/GPU 并发下的尾部发令。 |
| [Characterizing VLA Models across XPUs](https://proceedings.mlr.press/v306/zhou26e.html) | 视觉阶段、动作阶段及硬件访存剖析，旧 KV 启动去噪后换新 KV，双臂真机消融 | 把 V-AEFusion 当重叠对照，检验旧条件时长、单 GPU 争用和实际发令时槽是否决定净收益。 |
| [Realtime-VLA V2](https://openaccess.thecvf.com/content/CVPR2026W/GigaBrainChallenge/html/Yang_Realtime-VLA_V2_Learning_to_Run_VLAs_Fast_Smooth_and_Accurate_CVPRW_2026_paper.html) 与 [Running VLAs at Real-time Speed](https://arxiv.org/abs/2510.26742v1) | 传感和机械链路标定、轨迹后处理、静态 GPU 快路径、流式执行 | 可作为部署和 GPU 基线，用同一帧、同一动作和同一控制频率比较，隔离后处理和加速后端各自的作用。 |

现有论文已经组合过“端到端测量、异步部署、GPU 优化和真机实验”。目前更明确的系统问题是：**在单机器人运行时，GPU 请求缩短了多少，实际发令提前了多少，差额被哪条依赖或哪个控制时槽吸收？** 这是目前可检验的研究问题。能否形成贡献，取决于真实 trace 是否揭示可重复的瓶颈，以及针对该瓶颈的机制能否超过相应基线。

## 逐篇分析

### 01 Toward Real-Time VLAs: Stage-Aware Two-Step Flow Denoising and System-Level Evaluation

π0.5 的全链路时延拆解与两步 Flow 去噪。分别标定 RealSense 图像、关节反馈和机械响应，部署侧解耦采集、推理、动作缓冲和发布，记录动作来源。双 Agilex Piper 执行叠衣，并比较多种接管策略。

**实验与口径。** Table 5 的 61.557→21.956 ms 是 RTX 4090 D 上 10-NFE 与两阶段 2-NFE 的模型推理口径。式 (1) 从主机收到观测起算，将部分排队、缓冲和控制周期量化纳入口径，另测相机读出和下发后机械响应。闭环对比采用各方法调好的 NFE、推理频率与发布频率，适合比较整套方案。Table 7 的两组对照中，2-NFE 虽缩短模型推理，Legato 的任务成功率从 29/30 降至 26/30，Temporal Smoothing 从 23/30 降至 21/30，两组成功回合的平均完成时间也均增加约 5%。

**与你的工作的关系。** 整体定位重合最高。借鉴时间基准、动作来源日志和双层归因。要隔离某个 GPU 改动对发令的增益，应再做固定 checkpoint、去噪步数和控制设置的配对对照。

**核读范围。** §2、§4–5，PDF pp. 4–5、9–15 的正文、配置和关键表项。 [原文](https://arxiv.org/pdf/2609.39822v1)

### 02 Realtime-VLA V2: Learning to Run VLAs Fast, Smooth, and Accurate

测相机曝光、读出与关节反馈的时间关系，用关节状态历史对齐图像。通过动作块缓冲、轨迹平滑与速度调制提高物理任务吞吐。

**实验与口径。** 正式版展示两个真机任务，并以控制与机械跟踪为解释对象。高速轨迹输出、相机采样和 VLA 请求是各自独立的时钟，任务周期时间也包含实际运动。

**与你的工作的关系。** 沿用相机和关节状态时间标定。测系统优化时固定轨迹时间缩放、插值和限幅。要比较后处理机制，再单独控制策略输出，检查跟踪误差和成功率。

**核读范围。** §3–5，PDF pp. 2–5、8 的选段与相关图表文字。 [原文](https://openaccess.thecvf.com/content/CVPR2026W/GigaBrainChallenge/papers/Yang_Realtime-VLA_V2_Learning_to_Run_VLAs_Fast_Smooth_and_Accurate_CVPRW_2026_paper.pdf)

### 03 Characterizing Vision-Language-Action Models across XPUs: Constraints and Acceleration for On-Robot Deployment

跨 GPU、NPU 等 XPU 分析 VLA 阶段瓶颈。DP-Cache 复用去噪计算，V-AEFusion 用上一请求的视觉 KV 启动本轮去噪，在当前 KV 就绪后切换。

**实验与口径。** V-AEFusion 在 JAKA S5 双臂上对微调 π0 做两任务 stale-step 消融。Table 7 每任务每配置 50 次，超过六个 stale steps 时成功率明显下降。作者也报告跨设备的加速差异。

**与你的工作的关系。** 这是旧 KV、新 prefill 和当前去噪重叠的直接基线。比较串行、同 GPU 双流和固定 stale-step 并行，同时报告旧条件持续时间、两阶段重叠收益、资源争用和端到端发令。

**核读范围。** §3–5，尤其 PDF pp. 7–9、Table 7 与附录选段。 [原文](https://raw.githubusercontent.com/mlresearch/v306/main/assets/zhou26e/zhou26e.pdf)

### 04 Where Is VLA Inference Time Spent? Bottlenecks and Optimization Interactions across GPUs

对多模型、多 GPU 区分 kernel 执行与 kernel 之外的主机和运行时开销，比较 CUDA Graph、编译、缓存布局、剪枝、量化和去噪步数之间的交互。

**实验与口径。** 分析边界主要是模型请求和 GPU 执行。某些 graph 对比还改变 KV 布局，算子执行时间可能一并变化。论文中的控制周期或预算用于解释模型时间的意义。

**与你的工作的关系。** 最适合设计 GPU profile 与强基线。先跑 eager、编译或 graph、以及后端支持的组合，再看相机预处理并发时哪些加速保得住。图和 KV 布局一起变化时拆开比较。

**核读范围。** §3–6 的关键定义、表格和优化对照，附录未完整检查。 [原文](https://arxiv.org/pdf/2611.06710v1)

### 05 How Fast Can I Run My VLA? Demystifying VLA Inference Performance with VLA-Perf

用组件抽象与 roofline 估计不同模型、GPU、视觉输入和部署位置的性能，以真实 π0 Triton 模型延迟标定部分预测。

**实验与口径。** 10 Hz 和 100 Hz 是论文分析所用的参考门槛。设备和网络设定的输出属于模型估计，不能直接与物理发令频率或成功率并列。

**与你的工作的关系。** 先用它判断视觉、prefill 或 Action Expert 的可能上限，再用 profiler 测量内核效率、主机提交和传输。把实测与估计差值作为待解释量。

**核读范围。** §3、§4 前段与 Table 1–2，后续全部配置未逐项复算。 [原文](https://arxiv.org/pdf/2602.18397v1)

### 06 vla.cpp: A Unified Inference Runtime for Vision-Language-Action Models

统一 C++ 推理路径、模型格式与后端。请求内复用条件，跨请求保留 graph 和缓冲。使用统一输入、预处理和噪声评估数值对齐。

**实验与口径。** v2 用同步动作块运行 UR10e 和 ALOHA。UR10e 例中控制端以 20 Hz 消费 25 个动作，再等待推理。表中有往返耗时与按墙钟计的实际动作频率，和设备设置的名义频率分别报告。

**与你的工作的关系。** 可复用固定输入与种子的正确性测试。跨后端公平对照需要分别看模型调用、请求往返、控制端等待，以及实际发令。

**核读范围。** §III–V 选段，PDF pp. 2–3、6–7，重点为 Table VII 与真机部署。 [原文](https://arxiv.org/pdf/2606.08094v2)

### 07 EagleVLA: Towards Onboard Real-Time Robot Control via Foresight-Aligned Asynchronous Inference

预测执行时刻的视觉语义特征，用置信度控制刷新和 Action Expert 调用。图复用、GPU 中间缓冲、去噪循环展开用于减少端侧开销。

**实验与口径。** π0.5 用于 LIBERO 等实验。真机主要是 X2-W 三摄、XR-1 与 Jetson Orin 的叠衣任务。论文区分完整推理时间和环境变化后的 reaction time。

**与你的工作的关系。** 反驳把 GPU 驻留、分层推理或动态刷新单列为新机制。可先移植不改 checkpoint 的图和跨组件设备内缓冲，固定输入验证，再看 GPU 并发和发令收益。GPU 显存常驻与片上 SRAM 复用需要分别测。

**核读范围。** §3–4 选段，PDF pp. 3–9、Table 1–3 的相关内容。 [原文](https://arxiv.org/pdf/2607.12659v7)

### 08 Reflex: Real-Time Vision-Language-Action Control through Streaming Inference

将视觉生产者与动作消费者解耦，分区注意力、静态环形缓冲与自适应 lookahead 支撑流式处理。用已下发目标动作近似未来状态。

**实验与口径。** 论文在 AgileX PiPer 做三项操作，Sync、Async-Naive、Reflex 共 180 回合，报告 Reflex 的 101–110 ms 反应延迟和 0% stall。Table 2 含均值与标准差，解读应保留表注口径。分区注意力的等价性在给定输入与固定窗口下成立，未来状态近似另有假设。

**与你的工作的关系。** 平台和并行机制都很近。复现时用实际帧 ID 和命令来源对齐时延，并区分固定窗口缓存的算子等价性、异步引入的条件时差与真实跟踪误差。

**核读范围。** §3、§4.1–4.6、Table 1–2 的关键段，PDF pp. 5–8。 [原文](https://arxiv.org/pdf/2607.14695v2)

### 09 Realtime-VLA FLASH: Speculative Inference Framework for Diffusion-based VLAs

使用上一轮视觉 KV 与最新关节状态产生轻量动作草稿，由 Action Expert 并行检查，触发条件满足时回退完整路径。

**实验与口径。** π0 在 LIBERO 和单臂 UR5 输送带任务验证，真机针对该任务采集 200 条示范做 LoRA。推测命中或回退使请求存在不同路径，平均速度会混合二者。

**与你的工作的关系。** 适合条件流水和旁路的直接对照。若 trace 指向昂贵前端，记录接受长度、回退路径 p95、错误草稿代价及其与全路径 GPU 资源的冲突。

**核读范围。** §3–4，PDF pp. 3–8 的机制、真机配置和表项。 [原文](https://arxiv.org/pdf/2605.13778v1)

### 10 FlashVLA: Streaming Action Decoding for Fast and Asynchronous VLA Inference

在同一缓冲中维护不同噪声级的未来动作子块。一次去噪推进多个在途子块，预热后稳定输出，结合因果掩码与多缓冲联合微调。

**实验与口径。** 在 LIBERO、RoboTwin 2.0 与 Franka 真机评估，报告单 GPU ≥30 Hz 控制。预热后的每动作速度与冷启动、首动作等待、缓冲刷新开销需要分别比较。

**与你的工作的关系。** 这是动作中间态多缓冲流水的直接对照。只有当 Action Expert 多步依赖形成稳定瓶颈，再考虑按其方式微调。真机对比还应测首动作交付、稳态，以及连续观测变化后的恢复。

**核读范围。** §3–4、微调设置选段，PDF pp. 2–5、14 等。 [原文](https://arxiv.org/pdf/2608.27384v1)

### 11 ActECC: Action Chunk Temporal Harnessing for Edge-Cloud Collaborative VLA Inference System

以相对及时重规划参考轨迹的末端偏差界定旧块可用前缀，结合计划更新时延与安全裕量计算最晚可行请求时刻。模型主干放云端、动作生成放边缘。

**实验与口径。** 报告仿真及 π0.5 在 Agilex Piper-X 放橙子和关盖的交互案例。策略的可用范围来自动作偏差估计。边云数据传输与计算节省应按论文各自设置解释。

**与你的工作的关系。** 这是“旧块还能用多久，再何时发请求”的直接先例。借用其调度基线时保留连接延迟和可用性定义。若研究单 GPU 流水，固定触发规则，并让 GPU 排队与控制时槽出现在同一条 trace。

**核读范围。** §III–V，PDF pp. 2–4、Fig. 4 文字和相关表项。 [原文](https://arxiv.org/pdf/2603.07949v3)

### 12 Real-Time Execution of Action Chunking Flow Policies

RTC 在推理时向 flow 去噪注入旧块前缀引导，通过硬权重和软掩码保持跨块策略连续。推理发起时估计延迟，旧块在推理期间继续执行。

**实验与口径。** Kinetix 有 12 个动态任务，真机是 π0.5 的六个双臂任务。软引导是近似约束。预计延迟步数、实测旧块推进步数及接管裁剪是三项可独立记录的量。

**与你的工作的关系。** 直接用作 RTC 开关基线。两组使用相同帧选择、接管、动作步距和去噪步数。记录生成完成与接管之间继续执行的旧动作、接缝误差、hold 或漏发。

**核读范围。** §3–4 与讨论选段，PDF pp. 4–6、真机结果附近。 [原文](https://arxiv.org/pdf/2506.07339v2)

### 13 Training-Time Action Conditioning for Efficient Real-Time Chunking

用已提交前缀对后缀生成条件化。微调时采样延迟并提供动作前缀，部署时通过模型前向接受该条件，降低推理时显式引导开销。

**实验与口径。** 真机用 π0.6、50 Hz 控制及远端 H100，任务包括纸盒组装和做咖啡。该设置中作者报告训练时 RTC 与推理时 RTC 的端到端延迟分别约 108、135 ms。

**与你的工作的关系。** 若 trace 显示 RTC 的引导开销相对显著，这是小规模适配的首选参考。先测现有 checkpoint 的推理时 RTC 净成本，再决定是否配对微调。纸盒任务相同类别本身不足以说明方法相同。

**核读范围。** §IV–V、真机配置和 Fig. 4–5，PDF pp. 2–3。 [原文](https://arxiv.org/pdf/2512.05964v2)

### 14 VLALagBench: Understanding When and Why VLA Inference Latency Matters

通过运动目标任务分析观测陈旧、控制进度和时延对成败的影响，并比较不同异步执行方式。

**实验与口径。** 主要是仿真。Appendix F 用 MolmoAct2、SO-101、前置和腕部相机，在 30 Hz 控制下做抓取和释放实验，变化包括目标速度、延迟和执行模式。

**与你的工作的关系。** 适合设计延迟注入的因果对照。分别在采集后、GPU 后、接管前注入等量延迟，用任务成功和发令尾部区分系统瓶颈与环境变化。各注入位置可能改变策略实际使用的观测，需记录。

**核读范围。** §3、§5、Appendix F 选段，PDF pp. 4、9–10、28 起的真机设置。 [原文](https://arxiv.org/pdf/2611.03103v2)

### 15 React When You Need To: Event-Triggered Asynchronous Inference for VLA Policies

轻量估计器对可修正的外部事件触发新推理，异步生成之后通过动作融合接回旧轨迹。

**实验与口径。** Franka Panda、RealSense、NUC 控制端与 RTX 3090 服务端，在静态与动态真机任务实验。各方法使用的延迟、推理间隔在 Table I 有区别，且作者做了策略微调。

**与你的工作的关系。** 事件触发及动作融合已经有真机对照。可把它作为调度候选，记录检测、请求和新块发令的三段延迟。若 GPU 侧只有一个在途请求，重点测事件发生时的排队和请求合并成本。

**核读范围。** §III–V，PDF pp. 2–5 的方法、Table I 和真机设置。 [原文](https://arxiv.org/pdf/2609.22587v1)

### 16 JitterVLA: A Replay Benchmark for Motion Quality in VLA-Driven Human-Robot Manipulation

对多个动作来源配对回放，比较保持、插值与运动质量，分析 jerk 降低和跟踪偏差之间的折中。

**实验与口径。** 核心对照采用开环回放。UR3 CB3 的 125 Hz 跟踪与加速度计补充实验属于探索性回放，作者说明了测量和重复次数限制。

**与你的工作的关系。** 适合隔离插值与限幅的代价。固定同一动作序列，比较命令级 jerk、实测关节跟踪和发令尾部，然后在实时闭环另测成功率。

**核读范围。** §2–4，PDF pp. 2–5 的 Table 1–3、Fig. 4 及限制文字。 [原文](https://arxiv.org/pdf/2610.13628v1)

### 17 Running VLAs at Real-time Speed

用 CUDA Graph、静态缓冲及手工优化的 Triton 内核缩短 π0 推理路径，并讨论完整流式执行、pinned 内存与相机零拷贝。

**实验与口径。** 两视角、空 prompt、动作块长 63 时，RTX 4090 模型推理为 27.3 ms。30 Hz 指相机流，最高 480 Hz 指轨迹输出。pinned 与零拷贝在文中作为实现注意事项，单项闭环收益未展开。

**与你的工作的关系。** 最贴近固定权重的 GPU 快路径基线。先检查本地后端真正卡在主机提交、内核还是 H2D，再在同一输入和控制设置下复现相应优化。

**核读范围。** §3–4、Table 1–2，PDF pp. 2–5 的关键段与附录选段。 [原文](https://arxiv.org/pdf/2510.26742v1)

### 18 Urgent Actions Go First: Urgency-Aware Denoising for Real-Time VLA Control

同一块中近期动作优先完成并提前发放，未来动作与执行重叠继续细化。用轨迹协调和 ghost correction 处理前后段相互影响。

**实验与口径。** 使用 π0.5 在 Dobot Nova 2 做五项真机任务。Table 2 的 34.3→15.2 ms 是其 action availability latency，定义上对实际消费的多个动作摊还等待，还另报 DiT blocking latency。

**与你的工作的关系。** 若考虑首段先发，这篇是最直接对照。对照完整块时固定控制周期与实际用量，单列首动作时延、每个后段的可用时刻、最终尾部是否赶上，以及接缝和成功率。

**核读范围。** §4–5 与附录真机设置、指标，PDF pp. 7–9、16–17 选段。 [原文](https://arxiv.org/pdf/2609.37772v1)

### 19 Acting While Understanding: Asynchronous Semantic-Action Decoupling for Real-Time Vision-Language-Action Models

低频视觉语义缓存在高频动作路径复用。动作同时使用最新关节状态和执行历史，训练时显式模拟语义陈旧。

**实验与口径。** π0.5 与 UniVLA 有 LIBERO 对比。SO100、Kinova Gen2 的真机异步核心对比是 UniVLA，20 Hz 控制。35.6 Hz 是异步 UniVLA 的服务端动作吞吐。π0.5-Async 的 19.7 Hz 为服务端数据，附录说明该版本未做真机闭环。

**与你的工作的关系。** 为双速率分层、跨帧语义复用和训练补偿提供直接基线。若选择这条路线，要比较 naive reuse、历史条件、延迟微调，并报告相机信息年龄以及真机动作侧等待。

**核读范围。** 方法和真机表述、附录控制与计时，PDF pp. 3–7、15–18 的选段。 [原文](https://arxiv.org/pdf/2606.15285v1)

### 20 Beyond LLM Serving: Characterizing Vision-Language-Action Workloads for Embodied AI System Design

面向单机器人 batch-1 比较四款 VLA、RTX 4090、Jetson AGX Orin 与 Thor，做阶段计时、roofline、频率扫描和动作块重叠。

**实验与口径。** 43,200 次闭环发生在 MuJoCo/LIBERO，推理由目标设备执行。测量另外给出 DVFS 切换成本。分阶段频率方案的部分估计为 transition-free，解读实得收益时须计入频率切换开销。

**与你的工作的关系。** 体系结构定位最接近，连“根据剩余动作步数预取下一块”也已有实现。可借用硬件画像与可控重叠扫参，再用实体相机时钟、调度唤醒、实际接管与驱动提交追踪硬件变化。

**核读范围。** §3–5，尤其 PDF pp. 9–11、13 的 DVFS 口径、配置与局限。 [原文](https://arxiv.org/pdf/2610.05062v2)

### 21 Embodied.cpp: A Portable Inference Runtime of Embodied AI Models on Heterogeneous Robots

统一 C++ 后端和具身交互接口，架构将模型输入输出、执行和设备适配分层，支持多模型与量化。

**实验与口径。** v2 Table 3 给 HY-VLA 与 π0.5 的闭环任务结果、服务端推理时延和摊还环境步延迟。HY-VLA 明示为 RoboTwin。LingBot-VA 只给单 Transformer block 量化微基准，无法支持 WAM 全模型或真机发令结论。

**与你的工作的关系。** 借鉴在 SDK 边界固定数据契约，避免把同一接口实现解释为模型或真机收益。若改设备内缓存，需把单算子、请求与闭环收益分别验证。

**核读范围。** 架构选段与 §4–5、Table 3–4，PDF pp. 7–9。 [原文](https://arxiv.org/pdf/2607.02501v2)

## 七类机制与验证条件

| 方向 | 已有直接对照 | 有证据才推进的条件 | 最小真机对照 |
| --- | --- | --- | --- |
| 缓冲 | 01 动作来源和接管，08 静态环形缓冲，10 多噪声级缓冲 | 旧动作耗尽、陈旧结果积压或同步等待在长尾中实际出现 | 固定接管规则，比较单槽、双缓冲和保留最新就绪块，报告丢弃率、耗尽率、hold、首发时延和接缝。 |
| 流水 | 03 旧 KV 与新 prefill 重叠，08 producer–consumer，10 多阶段去噪，18 先发前段 | trace 出现可重叠的独立工作，且争用后净关键路径缩短 | 串行、同设备双流与固定重叠并行，测当前请求及相邻请求的 stage 时间与实际接管。 |
| 分层 | 07 多速率 VLM/AE、19 语义和动作分层 | 全量前端过慢，而旧语义在实测范围内仍支持动作正确性 | 同步全量、固定低频语义刷新及需要才更新，配对比较时延和扰动后成功率。 |
| 通信 | 11 边云拆分，06 C++ 请求路径，19 真机通信 | 序列化、排队或网络往返在关键路径上占稳定比例 | 固定服务端和输入，比较已有传输和本地路径，分别记录编解码、上下行、有效负载和尾延迟。 |
| 传输 | 17 静态内存、pinned、零拷贝建议，07 GPU 中间缓冲 | 主机复制、H2D/D2H 或隐式同步占长尾，且存在合理重叠 | 比较当前复制路径、预分配 pinned 与异步 H2D，记录每段字节数、实际拷贝重叠和发令。 |
| 复用 | 03 DP-Cache、07 GPU 缓冲、08 分区缓存、19 跨帧语义 | 因重复计算或内存访问出现可量化、可归因的瓶颈 | 请求内复用与跨帧复用分别对照，报告 DRAM 字节、缓存命中及输出差异。若打算做片上缓存，首先测重复访问的工作集、复用距离与带宽敏感性。 |
| 调度 | 12 RTC 延迟预测，11 最晚可行触发，15 事件触发，20 剩余步数阈值 | 固定触发导致旧块耗尽或总是错过关键发令时槽，且这些现象可预测 | 固定周期或固定剩余步数与自适应规则对比，控制 checkpoint、后端、RTC 和接管，报告 p95、漏期、hold、成功率。 |

优先从两层可归因的基线开始。第一层复现当前运行时，以相同设置采集同步执行、朴素异步和异步加推理时 RTC。第二层在确认的 GPU 热点上做单因素优化，以相同 RTC 和接管规则比较；只有热点在 RTC 时才把训练时 RTC 纳入后续对照。多缓冲去噪或语义分层可以从已有 checkpoint 微调，训练成本、时延收益与动作质量需分别实测。对于 BRAM/URAM/HBM，先要有重复访问、驻留策略改变访存和关键路径、且上游下游仍能兑现收益的证据。

## 端到端 trace 的判定方法

- 每条请求绑定实际使用的 frame ID、采集时间和时钟来源，每个动作块及最终提交的命令记录 request ID、目标步号和来源。多摄带每路时间戳和对齐误差，跨主机时钟需估计偏差。多块融合时保留来源与权重，以首次有新块贡献的提交作为时延终点，并另记首次由新块主导的提交。采集到首条新指令下发以驱动提交为结束，机械响应独立报告。
- 一条时间线覆盖第二次采集、请求发起、GPU 首次工作、视觉编码、prefill、逐步去噪、候选就绪、实际接管和提交。并行区段按事件和因果依赖找关键路径，时长相加会重复计算重叠部分。记录旧块在请求到完成和完成到接管各推进多少步、RTC 预测延迟、实际跳过索引和控制空等。对从未接管的块记录失效原因及其比例，尾时延统计同时给出已接管样本数。
- 用固定观测数据和配对噪声检查输出差异，定位 GPU 改动。真机用同任务、相同初始化分布、交错顺序做配对回合；由于动作改变可能影响后续画面，真机对照固定的是观测策略与控制配置，每组均记录实际使用的帧。比较 p50、p95、控制周期错过率、hold 或执行断流、接缝跳变、任务成功率。以回合作为不确定性估计单位，避免把同一回合内请求当成独立重复。
- 在相同控制周期下，GPU 提前 5 ms 若仍落在同一个可接管时槽，发令只能在原时槽发生；若推理有机会赶上前一个时槽，发令可能提前完整的一个周期。先从 trace 看这些请求的比例及其失败原因，再决定优化模型关键路径、数据移动还是控制调度。若主指标的尾部无改善且成功率没有受益，保留该机制为负结果或部署基线。

## 检索与来源覆盖

日期为 2026-12-04。纳入条件是单机器人操作可迁移的实时运行时、时延实证、真机对照或批量为 1 的模型和硬件画像。下面的主题列概括查询词族。

| 平台或来源 | 搜索或查证主题 | 结果和覆盖边界 |
| --- | --- | --- |
| Google Scholar | VLA runtime、real-time inference、action chunk streaming、latency profiling | 返回 HTTP 429。该索引覆盖未完成。 |
| OpenAlex | VLA workload characterization、robot action FPGA accelerator、VLA streaming 与 asynchronous inference | 用于关键词发现与检查开放全文记录。IEEE FPGA 条目未见开放全文。 |
| Crossref | 题名、DOI 与出版元数据核验 | 用于书目信息校验。 |
| IEEE Xplore | VLA、FPGA、robot-action planning、real-time chunking | 已查证 FPGA 条目出版记录。内部检索或取 PDF 遇到 HTTP 418，无法阅读全文。该条目未计入 21 篇。 [出版记录](https://doi.org/10.1109/TCSI.2026.3732698) |
| ACM Digital Library | VLA workload、runtime、ASPLOS 与系统设计 | 内部访问返回 HTTP 403。Beyond LLM Serving 的会议信息以作者接收稿核验。 [DOI](https://doi.org/10.1145/3845814.3850089) |
| CVF、PMLR | Realtime-VLA V2、VLA across XPUs | 核对正式论文页面和 PDF。 |
| arXiv | real-time VLA、edge-cloud、asynchronous chunking、GPU profiling、streaming inference | 批量 API 限流。逐篇取得固定版本 PDF 并核对首页版本。 |

IEEE FPGA 工作只核对到题名、刊物与 DOI，芯片数据流、实际时钟或带宽、FPGA 验证和控制实验均待原文复核。当前应优先完成原有真机设置的连续两块通路 trace，然后按上表选一条能改善实际发令的机制做单因素实验。

## 2026-12-15 补充

本轮补入 24 篇全文。重点覆盖单卡、batch 1、冻结 checkpoint 的流匹配 VLA 加速。表中页码为 PDF 物理页，均为定向核读位置。论文其余章节、附录和实现未全面复核，本文也未复现作者实验。正式出版记录与本地 PDF 版本分别见[文献目录](../docs/vla-runtime-paper-index.md)和[下载清单](manifest.json)。

### 先读哪些

1. **FlashRT-PAI → vla-hip → ICML XPUs。** 先建立强后端基线。FlashRT-PAI 分离了 PDL 单层与整次调用的收益。vla-hip 对照了小矩阵内核、图捕获和数值一致性。ICML XPUs 的 DP-Cache 与 V-AEFusion 是去噪复用及以旧条件启动的直接对照。[FlashRT-PAI pp. 5、7](pdfs/43-flashrt-pai.pdf#page=5) · [vla-hip pp. 3、7](pdfs/36-vla-hip.pdf#page=7) · [ICML XPUs §5](pdfs/03-vla-across-xpus.pdf)
2. **ActionFlow → Multi-Client VLA → XInfer。** 依次读跨请求流水的数据移动、同卡共跑的测量和截止期预算。复用它们的测法，在你的实验中保留同一次观测内逐组发布的依赖、batch 1 和固定控制协议。[ActionFlow pp. 2–5](pdfs/29-actionflow-dac.pdf#page=2) · [Multi-Client VLA pp. 3–4](pdfs/22-multi-client-vla.pdf#page=3) · [XInfer pp. 4–6](pdfs/23-xinfer.pdf#page=4)
3. **NeurIPS RTC → VLA-HIL → 异步 VLA 能耗研究。** 用 RTC 确定动作块接管的控制基线，用真实端侧设备与仿真联动的方案检验延迟传导，用真机能耗研究确定失败回合如何计入统计。[RTC §3](pdfs/12-rtc.pdf) · [VLA-HIL pp. 3–5](pdfs/37-vla-hil.pdf#page=3) · [异步 VLA 能耗研究 pp. 4–5](pdfs/39-async-vla-energy.pdf#page=4)

### 已正式出版的直接参考与系统基础

| 论文 | 核对位置和机制 | 对当前实现的用途 |
| --- | --- | --- |
| [28 高效 VLA 综述](pdfs/28-efficient-vla-survey.pdf) · TPAMI 2026 | pp. 6–7 的推理优化分类和技术地图。 | 组织相关工作，具体机制引用原始论文。 |
| [29 ActionFlow](pdfs/29-actionflow-dac.pdf) · DAC 2026 | pp. 2–3、5，跨连续 OpenVLA 请求混合 AR prefill 与 decode 微请求，配套动态 KV gather 和 FPGA 路径。 | 把流水、访存与控制需求写成同一问题，分别计量本项目的单请求等待、实际搬运和缓存生命周期。 |
| [30 VLA-Cache](pdfs/30-vla-cache.pdf) · NeurIPS 2025 | pp. 4–6、8，选择跨帧静态且非任务关键的视觉 token，按层调整复用。 | 给跨帧近似复用一个正式对照，单独记录动作误差及失效策略。 |
| [31 FlashAttention](pdfs/31-flashattention.pdf) · NeurIPS 2022 | pp. 4–5，分块计算精确 attention，降低 HBM IO。 | 测物理字节、读写效率和中间缓冲，固定 attention kernel 做布局对照。 |
| [32 PagedAttention](pdfs/32-pagedattention.pdf) · SOSP 2023 | pp. 5–6，逻辑块通过块表映射到物理块。 | 为缓冲版本、存储布局与生命周期建模，单独测批量为 1 时的索引开销。 |
| [33 DistServe](pdfs/33-distserve.pdf) · OSDI 2024 | pp. 5–6，测 prefill 与 decode 的相互减速，分设备配置服务阶段。 | 用隔离和共跑计时校准双向干扰，将部署指标换成候选就绪与发令漏期。 |
| [34 Sarathi-Serve](pdfs/34-sarathi-serve.pdf) · OSDI 2024 | pp. 4、6，分块 prefill 控制与 decode 混跑时的停顿。 | 对照固定组边界和逐组放行，分别量组粒度、事件密度及融合损失。 |
| [35 Clockwork](pdfs/35-clockwork.pdf) · OSDI 2020 | pp. 5–6，利用操作时延与资源状态安排有截止期的执行。 | 参考代价表的校准方式，在留出工作负载验证时延预测和错过时槽的比例。 |
| [45 TinyVLA](pdfs/45-tinyvla.pdf) · IEEE RA-L 2025 | pp. 3、7，小型 VLM 接扩散动作头，逐项讨论结构和推理速度。 | 作为轻量模型架构对照，评估时保持模型规模和 checkpoint 改动可辨识。 |

已有的 [09 Realtime-VLA FLASH](pdfs/09-realtime-vla-flash.pdf) 和 [12 RTC](pdfs/12-rtc.pdf) 已补上 [NeurIPS 2026](https://openreview.net/forum?id=PI2H51gjoE) 和 [NeurIPS 2025](https://openreview.net/forum?id=UkR2zO5uww) 的正式接收记录。本地保留原归档的 arXiv 版本。[20 Beyond LLM Serving](pdfs/20-beyond-llm-serving.pdf) 已补 ASPLOS 2027 的 DOI，Crossref 标注会期出版日期在 2027 年 4 月。

### 近期预印本与系统近邻

| 论文 | 本轮定向核读 | 对实验设计的启发 |
| --- | --- | --- |
| [22 Multi-Client VLA](pdfs/22-multi-client-vla.pdf) · IEEE IISWC 2026 作者版 | pp. 3–4，同卡 streams、green contexts 和 DRAM 争用。 | 记录两侧减速与实际启动时间，检验 SM 划分后带宽竞争是否仍存在。 |
| [23 XInfer](pdfs/23-xinfer.pdf) | pp. 4–6，ViT、prefill、Action 的截止期准入与干扰估计。 | 用受保护动作块的剩余时间定准入基线，实验粒度细化到同请求层组。 |
| [24 Dubot](pdfs/24-dubot.pdf) | pp. 5–6，空间分区、块级共置和块内融合。 | 如需引入 MPC 压力，分别测控制与 VLA 的漏期。 |
| [25 WAM-Cache](pdfs/25-wam-cache.pdf) | pp. 4–5，跨块稀疏刷新和陈旧度限制。 | 用于跨块近似复用的参考，冻结权重的单请求实验固定观测来源。 |
| [26 RAVEL](pdfs/26-ravel.pdf) | v2 pp. 3–4，滚动去噪、快速观测通道和流式对齐训练。 | 作为闭环时延优化路线对照，分别计量观测刷新与模型计算。 |
| [27 FluxVLA](pdfs/27-fluxvla.pdf) | v2 pp. 10–11，配置化策略及执行接口。 | 参考后端适配器和动作接口的拆分。 |
| [36 vla-hip](pdfs/36-vla-hip.pdf) | v2 pp. 3、7，AMD APU 上的少行 GEMM、参考数值校验与消融。 | 做同后端强串行对照，分别测内核、图边界、资源忙闲和动作误差。 |
| [37 VLA-HIL](pdfs/37-vla-hil.pdf) | pp. 3–5，Jetson Orin NX 运行 SmolVLA，仿真维护动作队列，测频率、时延和任务。 | 把服务端墙钟、控制时钟和实际使用的动作块纳入同一 trace。 |
| [38 WM4VLA](pdfs/38-wm4vla.pdf) | v2 pp. 4、7，执行时刻的观测预测、蒸馏与编译消融。 | 对照时明确观测来源。4.18 s 到 31.3 ms 是世界模型图像预测路径，VLA 为独立阶段。 |
| [39 异步 VLA 能耗研究](pdfs/39-async-vla-energy.pdf) | pp. 4–5，Jetson Thor／SO101 的配对实验。首次均完成的配对中平均能耗约低 20%，全样本总能耗比区间覆盖 1。 | 把超时、弃用块和额外请求计入测量。 |
| [40 FlowPAC](pdfs/40-flowpac.pdf) | v2 pp. 3–6，视觉 token 剪枝和去噪 attention／FFN 残差复用。DATE 2027 接收状态来自作者说明。 | 作为 training-free 近似计算对照，在同一观测及求解步下检查动作误差。 |
| [41 LongContextVLA](pdfs/41-longcontextvla.pdf) | pp. 5、10，跨轮复用视觉历史及恢复递归状态，含单卡缓存后时延测量。 | 参考持久缓存和临时状态的边界。用于上层 VLM 时，单独计量缓存命中和决策时延。 |
| [42 FocalRoute](pdfs/42-focalroute.pdf) | pp. 4–5，跨视角 token 选择、聚合和联合训练。 | 讨论改变输入 token 数对前缀成本的影响，实验中固定 token 数来隔离布局与发布。 |
| [43 FlashRT-PAI](pdfs/43-flashrt-pai.pdf) | v2 pp. 5、7，配对切换低层 PDL，在保持其他实现的条件下量单层与整次调用。 | 加入优化后端、一致的图切分与延迟发布负控制，核对可读边及真正发生的重叠。 |
| [44 Fully On-Board](pdfs/44-fully-on-board.pdf) | pp. 4–5、7，Jetson 上的导航动作读出与行为检查，AR 消融采用另一个经 AR 训练的 checkpoint。 | 借鉴导出后的行为一致性验证。时延对照按模型与路径分别归档。 |

### 对接当前代码

| 要解决的问题 | 最小对照和输出 |
| --- | --- |
| 布局是否改变提前放行收益 | 固定组界、设备图和同一观测及噪声，测「全前缀放行／逐组放行 × 原生布局／消费端直写」。保留同后端最快整图，记录最终 KV 写入、可读、消费者启动、首轮结束及候选就绪。用逐请求配对差分量布局和放行的交互，同时报告各组 P95。 |
| 共跑是否可取 | 记录隔离与共跑时的两侧 kernel 时长，检查发射等待及 SM、L2、DRAM 指标。插入依赖让相同路径等全前缀后放行，保留图边界和 kernel。若收益因竞争消失，使运行时能够选择串行。 |
| GPU 收益有多少传到机器人 | 从同一请求记录采集、候选就绪、接管及首条新指令，报告错误或弃用的动作块、漏期、观测年龄和任务成功率。 |

### 检索增量与全文缺口

2026-12-15 使用外部 Chrome 的 Google Scholar 检索 `vision-language-action inference runtime GPU latency KV cache`，站内结果用于发现 TPAMI、VLA-Cache、ActionFlow 和 FlowPAC。OpenAlex 按 `vision language action inference acceleration GPU` 检索近一个月，并核对 Orion、IEEE FPGA 两条 DOI 的开放位置。Crossref 用题名和 DOI 核验 TPAMI、DAC、IISWC、ASPLOS、SOSP、EuroSys、RA-L 和 TCSI 的书目。NeurIPS 论文集与 OpenReview 用于确认正式条目，USENIX OSDI 和 PMLR 用于核对正式来源。arXiv 结合 12 月日期窗口、VLA 标题与 inference／acceleration 关键词检索，并核对入库稿的固定版本。

IEEE Xplore 和 ACM Digital Library 的站内查询分别返回 HTTP 418 和 403。对应出版身份以 Crossref、官方记录或作者版本补核，站内索引覆盖仍有缺口。Orion 已核对作者实现及 EuroSys DOI，IEEE FPGA 论文已核对 TCSI DOI。本轮未取得两篇的完整公开 PDF，它们保留在文献目录的全文待补区，未用于方法级的结论。
