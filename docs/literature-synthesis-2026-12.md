# 文献核验与主线决策

**检索日期** 2026-12-26（北京时间）  
**项目范围** 长推理 Direct-Action Robot-Use Agents 的推理调度与 serving runtime  
**证据边界** 下表只把正式论文集、DOI 元数据、ACL Anthology、OpenAlex 书目记录和本地已核读 PDF 作为身份依据。方法判断来自可访问摘要或已核读章节。ACM、IEEE 部分全文页面有访问限制，未把未读全文的细节写成结论。

## 先给判断

**已核验的领域状态**表明，固定 token 预算、按难度分配推理、异步规划、缓存复用、SLO 感知 speculative decoding 和 KV 重配置都已有近期工作。仅以“Rule Shield + CQL scheduler + deadline-aware adaptive inference”作为创新点，区分度不够。

**当前最有机会的研究问题**是一个尚待验证的交集

> 在 Direct-Action RUA 中，候选后端的速度、动作解析可靠性、观测版本有效性和长时回合结果同时变化。调度器能否在动作新鲜度预算下，选择长期可执行的计算路径，而不是只选择单次最快的请求。

这里的“长期可执行”必须由同一初态的分支轨迹、动作有效率、过期动作和最终任务成功共同证明。它目前是研究假设，不是已建立的文献空白。

## 最近的相邻顶会工作

### 2026 年会务页面新增核验

ICML 2026 的 **VLA-ATTC** 使用不确定性触发的 cognitive clutch，在需要时生成候选动作并由 Relative Action Critic 选择，摘要报告 LIBERO-LONG 失败率下降。它把自适应计算放在候选动作和相对评价上，项目的差异需要落在冻结 Direct-Action RUA 的 runtime backend、观测版本有效性和动作新鲜度约束。[ICML 官方页面](https://icml.cc/virtual/2026/poster/61157) · [OpenReview](https://openreview.net/forum?id=tAqHcMkhy7)

ICML 2026 的 **AdaNav** 通过 Action Entropy 触发不确定性自适应推理，并采用 Heuristics-to-RL 训练 difficulty-aware reasoning policy。它说明“启发式初始化再用 RL 调整推理开关”已有具身推理先例，项目需要用长期闭环 return 和 support-matched bandit 证明 runtime scheduler 的额外价值。[ICML 官方页面](https://icml.cc/virtual/2026/poster/61535) · [OpenReview](https://openreview.net/forum?id=p8vZ7TuyKm)

ICML 2026 的 **SpecPrune-VLA** 使用空间时间一致性、动作级静态剪枝和层级动态剪枝，摘要报告 LIBERO 仿真最高 1.57 倍加速。它是视觉 token 计算削减的强邻居，不能直接替代对后端选择、动作解析可靠性和过期动作的系统评测。[ICML 官方页面](https://icml.cc/virtual/2026/poster/64525) · [OpenReview](https://openreview.net/forum?id=MjE62ZnpRH)

ICLR 2026 的 **SP-VLA** 将模型调度和 token pruning 结合，**OneTwoVLA** 在同一模型内自适应切换显式推理与动作生成。两项工作都把自适应性放入模型或视觉 token 路径，项目需要固定模型权重，把贡献边界保持在 serving runtime 和闭环 freshness 账本。[SP-VLA 官方页面](https://iclr.cc/virtual/2026/poster/10009455) · [OpenReview](https://openreview.net/forum?id=RwdGIIjPlC) · [OneTwoVLA 官方页面](https://iclr.cc/virtual/2026/poster/10006973) · [OpenReview](https://openreview.net/forum?id=tWMfhoP3as)

| 工作 | 正式来源 | 已核验机制 | 对本项目的含义 |
|---|---|---|---|
| **OREO** | Findings of ACL 2025， [ACL Anthology](https://aclanthology.org/2025.findings-acl.464/) | Offline RL 同时学习策略和值函数，摘要报告了 GSM8K、MATH 和 ALFWorld，多步稀疏奖励是主要动机 | “offline RL 用于长推理或具身任务”本身不能作为新意。需要把 RL 对象限定为冻结 RUA 上的 runtime action，并证明长期闭环收益 |
| **Fast ECoT** | ICRA 2026， [DOI](https://doi.org/10.1109/icra57385.2026.11695789)， [arXiv](https://arxiv.org/abs/2506.07639) | 摘要报告高层思考缓存、模块化思考并行和异步调度，模型无需改动或额外训练 | 直接覆盖“具身推理缓存加异步调度”。本项目不能把 cache 或 async scheduler 单独写成贡献，必须加入观测版本失效、后端可靠性和动作级闭环验收 |
| **TimelyLLM** | MobiSys 2026， [DOI](https://doi.org/10.1145/3745756.3809203) | 面向 Physical-I/O limited agents，利用生成与物理执行之间的间隙，做 segmented generation 和 scheduling | “物理执行有 slack，所以需要 deadline-aware serving”已经有强邻文。差异只能放在 Direct-Action JSON、单请求长思考、观测失效和候选后端切换，并且要用真实闭环测量 |
| **AgenticCache** | MLSys 2026， [正式论文](https://proceedings.mlsys.org/paper_files/paper/2026/hash/c66a9db149261435664284a20b6f1d42-Abstract-Conference.html) | 缓存常见 plan transition，后台 LLM 异步校验和更新，报告多具身 benchmark 上的成功率、延迟和 token 变化 | 计划缓存、后台校验和过期状态处理已有系统先例。本项目应避免把语义 plan cache 当作核心，改测模型后端动作的 freshness 和 parse risk |
| **ReCA** | ASPLOS 2025， [DOI](https://doi.org/10.1145/3676641.3716016) | 面向 cooperative embodied agents 的算法和系统协同加速，包含本地模型处理和双层记忆 | 说明 embodied inference runtime 可以进入体系结构与系统会议。项目需要给出可复现的 GPU 阶段、显存、队列和无效计算测量，不能只展示 HTTP 路由 |
| **AdaServe** | EuroSys 2026， [DOI](https://doi.org/10.1145/3767295.3769315) | 把多 SLO speculative decoding 形式化为约束优化，按请求延迟目标构造 speculation tree，并动态调整参数 | SLO-conditioned speculation 已有强系统基线。项目的投机长度或 backend routing 必须绑定动作有效率和长时成功，而不只是 token 吞吐 |
| **OrbitFlow** | PVLDB 2026， [DOI](https://doi.org/10.14778/3796195.3796214) | 用轻量 ILP 在运行时决定各层 KV 是否留在 GPU，并根据反馈重配置以满足 latency SLO | “SLO-aware KV reconfiguration”已有工作。项目的 KV 贡献若要成立，需要展示观测版本绑定、失效尾部回收和重新计算成本 |
| **SelfBudgeter** | Findings of ACL 2026， [ACL Anthology](https://aclanthology.org/2026.findings-acl.1063/) | 让模型预测所需 reasoning budget，再用 budget-guided GRPO 控制输出长度 | 按问题难度分配 token 已经拥挤。项目应保持模型冻结，把决策变量放在 runtime backend、请求阶段和动作新鲜度 |
| **SGLang** | NeurIPS 2024， [正式论文](https://papers.nips.cc/paper_files/paper/2024/hash/724be4472168f31ba1c9ac630f15dec8-Abstract-Conference.html) | RadixAttention 和结构化程序执行提供共享前缀与 KV 复用基础 | 这是 serving 后端基线，不是项目贡献。任何缓存收益都要与实际命中、重算和显存占用分开报告 |
| **Sarathi-Serve** | OSDI 2024， [USENIX](https://www.usenix.org/conference/osdi24/presentation/agrawal) | 通过 chunked prefill 调整吞吐与延迟权衡 | 可作为多阶段 GPU 争用的系统基线。它不处理具身观测版本或动作成功，因此仍留下闭环测量空间 |

### 需要谨慎使用的线索

- **QCC / O(1) KV Cache** 是 2026-12-19 的公开项目与 alphaXiv 页面，当前可核验的是项目说明和代码仓库。它将完整历史与活跃 GPU prompt state 分离，并从 host memory 召回页面。本项目只迁移这个抽象到 prompt-history admission，暂不把其 kernel、压缩倍率或 serving 数字写成已复现实验。[GitHub](https://github.com/Marchematics/qcc-transformer) · [alphaXiv](https://www.alphaxiv.org/abs/2612.qcc)

- **Sutradhara** 的 DOI 元数据对应 ASPLOS 2027，项目本地 PDF 已核读其工具执行期间的 prefill、句柄续算和 KV 优先级。它是很近的体系结构参照，正式发表年份和完整实验范围应按论文集页面再次确认。
- **Adaptive Test-Time Compute Allocation via Constrained Policy Optimization**（[arXiv:2604.14853](https://arxiv.org/abs/2604.14853)）把平均 compute budget 约束分解成 oracle action，再学习轻量分类器。它进一步说明“oracle 生成标签再训练小路由器”是常见范式，不能单独当作 CQL 的新意。
- **Hard and Soft Real-Time DNN Inference Scheduling**（[arXiv:2610.29503](https://arxiv.org/abs/2610.29503)）采用 learned scheduler 加 deterministic safety layer 的结构。它是 Rule Shield 设计的直接相邻模式，目前不是已核验的正式顶会论文。

## 机会地图

| 方向 | 文献覆盖情况 | 项目可以保留的研究问题 |
|---|---|---|
| 按难度分配 token 或 reasoning budget | 拥挤，OREO、SelfBudgeter、SAT、IBPO 类工作已经覆盖 | 把模型保持冻结，转向后端与阶段级计算选择，并证明选择依据来自运行时状态 |
| 物理执行 slack、异步规划和缓存 | 拥挤，TimelyLLM、Fast ECoT、AgenticCache、Sutradhara 已覆盖重要部分 | 研究 Direct-Action 结果对观测版本、动作过期和解析失败的敏感性 |
| SLO、speculation、KV serving | 拥挤，AdaServe、SLOs-Serve、OrbitFlow、Sarathi-Serve 已覆盖通用 serving | 把 freshness budget 变成闭环可观测约束，并同时优化成功率、动作就绪 P95 和无效 GPU 工作 |
| offline RL scheduler | 算法已有，OREO、offline dispatch 和 delay-constrained scheduling 提供先例 | 只有在 CQL 超过 support-matched bandit 且收益来自跨决策的长期结果时，才保留 RL 主张 |
| Direct-Action RUA 的系统评测 | 仍有空间，但需要严谨协议 | 同一初态分支、真实 parser、观测版本、过期动作、失败恢复、GPU 利用率和显存放在同一主表 |

## 当前数据怎样改变决策

**已复核的本地结果**

- 首轮 nominal 对齐曾报告 297 个 multi-action 状态。加入真实 observation hash 后，严格 exact-match 只剩 44 个，993 个状态中仅 4.43% 有两种闭环动作。旧汇总保存在 `results/scheduler_behavior_baselines_nominal.json`，正式分析以 `results/scheduler_behavior_baselines.json` 为准。
- exact-match 分析中的 support-matched contextual bandit 在测试状态覆盖 95/160。
- common support 上 bandit 的平均动作就绪时间约 5.43 秒，native 约 5.42 秒，state-wise observed oracle 约 4.77 秒。
- ngram-4 闭环成功率为 12/40，native 为 27/40。ngram-4 平均 GPU 利用率约 37.5%，native 约 87.5%。它适合作为失败和低利用率的负对照，不适合作为主要成功行为策略。
- 当前结果没有证明 CQL 的长期收益。逐状态 observed oracle 也不能拼接成真实 episode。

**一个需要立即修复的证据问题**

`scripts/build-scheduler-dataset.py` 已改为优先读取 trace 中的真实 observation hash，并保留 nominal-index 兼容路径。当前严格 exact-match coverage 只有 44 个状态，说明两条独立闭环轨迹在动作发生后很快分叉。下一轮必须采集同一观测版本的分支 rollout，不能继续把独立整回合按 decision index 视为 counterfactual coverage。

## 下一步的最小可判别实验

### 第一优先级

先不训练 CQL，完成**可靠行为策略和状态对齐**。

1. 从 trace 读取真实 observation hash，保留 nominal key 作为索引，不能把它当作状态等价证明。当前严格 exact-match 只有 44 个状态，因此下一批数据必须做同一观测版本的分支 rollout。
2. 在 TurboRUA 上保留 native 作为主线，ngram-4 作为负对照。新增一种动作格式可靠的策略。优先选 PEAR 的 native 与官方 DFlash2，避免继续投入解析率很低的 ngram 路线。
3. 每个策略使用相同初态、相同 seed、相同模型 revision、相同模板和最多两张卡。记录 parse success、request failure、freshness miss、action-ready P50/P95、episode success、GPU util、峰值显存和无效 token。

### 第二优先级

在 exact-match 状态上先做四个非 RL 对照

`native`、`static fast backend`、`slack heuristic`、`support-matched contextual bandit`。

同时保留 state-wise observed oracle 作为单步上界，但禁止把 oracle 拼接成长期 episode。只有当 bandit 仍然明显落后于 oracle，且不同状态的最优动作在留出任务上稳定变化，才值得实现 CQL。

### CQL 的保留条件

CQL 只在下面三个条件同时成立时进入主实验。

1. exact-match coverage 足以覆盖至少两种可靠动作，且每种动作的 parse 和 request completion 不低于预先设定阈值。
2. contextual bandit 在同样支持集上不能解释大部分收益，CQL 在 held-out task 或第二个模型上仍有长期 return 优势。
3. Rule Shield 能排除版本失效、显存水位、后端不可用和明显 deadline miss，CQL 不得通过放弃动作换取低延迟。

如果 bandit 已接近 oracle，论文应收敛为 **risk-aware freshness-constrained adaptive routing**，CQL 作为消融。这个收敛不会损害 MLSys 故事，反而能避免一个没有必要的 RL 模块。

## 建议的主线标题和投稿取舍

**主线标题保持**
*Adaptive Inference for Long-Reasoning Direct-Action Agents*

freshness、动作可靠性和 runtime routing 是这条主线下的机制与实验维度，不替换研究题目。它们用来避开已经被覆盖的“缓存加异步”与“固定 token 预算”组件叙事。

**投稿判断**

- 当前证据更接近 MLSys、ASPLOS 或 RTAS 的系统论文雏形。需要真正的运行时机制和压力实验。
- ICML 只有在 CQL 对 bandit 的长期收益、跨模型迁移和留出任务泛化成立后才值得保留。仅有 offline CQL 的实现、逐状态 oracle 和单 benchmark 不能支撑 ICML。
- ICCAD 需要进一步下沉到 GPU 阶段、显存带宽、抢占或加速器协同。HTTP 外层调度不够。

## 检索记录

检索使用了 arXiv API、ACL Anthology、Crossref、OpenAlex、Semantic Scholar 元数据和项目本地 PDF。Google Scholar 在本轮未稳定返回结果，ACM DL 和 IEEE Xplore 的部分全文页面有访问限制。已核验的正式身份优先使用 ACL Anthology、DOI、USENIX、NeurIPS proceedings 和 MLSys proceedings。未访问到全文的论文只用于标题、摘要和书目信息，不用于更细的实验结论。
