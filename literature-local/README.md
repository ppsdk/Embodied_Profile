# RUA 推理加速文献

检索日期 2026-12-17（北京时间）。围绕 hiAgent + 多 RUA Direct Action 适配，关注多轮视觉历史的缓存、单流解码，以及从观测就绪到动作可执行的关键路径。TurboRUA 4B RL 是首个实现锚点，PEAR 和其他 RUA 用于迁移验证。[PDF 来源与校验值](manifest.json)

文献结论已经落实为可执行的 [Direct Action 文献与 Benchmark 协议](../docs/benchmark-protocol.md)。主实验只比较不改变模型和动作语义的运行时方法。TurboRUA 官方评估 README 已核对其 400 回合 LIBERO 子集、2,000 回合完整 LIBERO、500 回合 LIBERO-Long、280 回合 LIBERO-Plus 和 259 回合 LIBERO-Para object-reference 配置。Lento、SpecRUA、Fast-RUA、PyRUA 和 FlashRUA 改变了接口、训练或动作组织方式，当前作为机制参照和后续迁移对照，不与纯运行时方法直接排名。

## 优先阅读

2026-12-22 补检 · [PEAR-Go 精读与 SPAR 系统对照](pear-go.md)。两篇都属于 Direct Action。建议把历史策略与运行时调度分开比较，区分输出缩短、输入改写和实际缓存命中。

| 论文 | 机制、计时与适用边界 | 核读范围 |
| --- | --- | --- |
| **PEAR-Go**，[arXiv v1](https://arxiv.org/abs/2612.29072v1) · [PDF](pdfs/pear-go.pdf) | 原子任务训练与逐轮思考额度缩短生成。推理时可选 ACD 在夹爪事件处裁剪历史。LIBERO 的 6.3 s 是生成时间估计。适合验证事件触发的历史改写与提前恢复。 | 正文 §1–7、附录 A–D、图 1–8、表 1–11，另核作者 ACD、agent loop、评估脚本及模型配置。 |
| **SPAR**，[arXiv v2](https://arxiv.org/abs/2612.22941v2) · [PDF](pdfs/spar.pdf) | 对齐递归状态与 KV、周期视觉压缩、后缀投机和融合内核。9B 的 92 ms 为 LIBERO 稳态单步 P50。适合检验短输出场景下的额外调度价值。 | 重点核读 §4、§5.6、表 10、图 7/14 文字与图注、官方部署说明。未全读训练及附录，未复现。 |
| **TurboRUA — Think Faster, Act Better**，arXiv v1。[论文](https://arxiv.org/abs/2612.21840v1) · [PDF](pdfs/turborua.pdf) | RGB 与本体状态直接输出 JSON 增量动作。超过 20 轮后，保留初始轮、最近 3 轮和最多 4 个关键轮完整历史，压缩其他中间轮。单 RTX 5090、vLLM、单请求、混合精度、无投机解码。RL 在 LIBERO 的观测到可解析动作均值 8.62 s、P95 31.05 s，成功率 74.7%。适合作为固定权重和动作协议的主基线。 | §4.3、§5.1、推理效率段及表 4。作者版与 arXiv v1 都是 34 页，提取正文除首页差异外一致。归档使用作者版。 |
| **Lento 1.0 / RUAInfer**，arXiv v1。[论文](https://arxiv.org/abs/2612.18627v1) · [PDF](pdfs/lento-ruainfer.pdf) | 最接近联合优化。将历史 Python 动作与执行回执放入追加式前缀，将当前状态和图像放到可替换尾部，依靠语义图替代旧图像，超长回合按分块水位压缩。共驻留的 Policy、Observer 与感知模块共享帧。8×H100 的 LIBERO-10 上，表 17 报告上下文布局消融中均值 prefill 0.521→0.277 s、单轮 1.705→1.444 s、整回合 81.97→77.97 s。单 B300 的图 12 报告中位相邻动作间隔 0.57 s，计时排除模拟动作时长，使用多项联合加速。Python、语义图和 Observer 改变了 TurboRUA 的输入与执行契约。 | §5、图 11–12 的正文和图注、附录 F.1.3–F.1.4、表 17。附录 F.1.3 的跨基准命中率高于摘要性描述中的上限，引用时按基准与表位报告。 |
| **RUAcc-3D**，arXiv v1。[论文](https://arxiv.org/abs/2612.11103v1) · [PDF](pdfs/ruacc-3d.pdf) | 研究单机器人 batch-1 decode 的带宽上限和工具卸载。以 API 速度及实测本地阶段重计 ORA 轨迹，追加式历史的命中率为 92.4%／94.1%，decode 占估算整回合时间的 81%／79%。3D 堆叠芯片性能来自架构仿真。可迁移的诊断是测实际未命中输入量、输出量和服务速度，在各自硬件上重算 prefill 与 decode 的分界。 | §2、§4.1、§4.3–4.5 选段，含式 (1) 和图 1 的正文与图注。 |
| **SpecRUA**，arXiv v1。[论文](https://arxiv.org/abs/2612.14929v1) · [PDF](pdfs/specrua.pdf) | 草稿模型并行发起只读工具查询，并在机器人运动中准备下一轮要查询的内容，到新观测后再求结果。目标模型继续决定动作。相对 ORA，LIBERO-Pro 与 RoboTwin 的估算整回合均值降低 19.0%／17.8%，附录另报原始墙钟。依赖工具回合、运动期间的准备窗口与独立草稿算力。对直接输出 JSON 的 TurboRUA，能迁移的是提前准备与实际观测之间的依赖划分。 | §2、§3.2、§4.1–4.2、表 1、附录 B.1 计时公式及墙钟表。 |
| **Fast-RUA**，arXiv v3。[论文](https://arxiv.org/abs/2612.06021v3) · [PDF](pdfs/fast-rua.pdf) | 以 SFT 和 RL 学习简短决策，使用 3D 感知和机器人控制工具。文中亚秒指提交当前观测至收到完整工具调用，物理运动在此之后。可作为缩短输出推理路线的对照。固定提交中的公开评估启动脚本使用 vLLM，默认 `SPEC_METHOD=dflash`，同时支持 `mtp` 和 `none`。该默认值属于公开脚本，论文亚秒数字所用的具体启动配置仍待核对。[启动脚本](https://github.com/roboterax/Fast-RUA/blob/51f1db0f397e14f58b8ea71bb647a7cfe8ed28bd/examples/eval/start_eval_server.sh) | 方法与实验选段，含 §4 的延迟定义和 CoT 长度消融。 |

## 决策粒度与本地运行时

2026-12-16 补检。以下三篇与项目的粒度对照和缓存调度直接相关。核读范围限于表中所列正文、表格与方法选段，尚未复核全部图示、训练设置、补充材料和作者代码。

| 论文 | 原文提供的对照 | 在本项目中的用法 |
| --- | --- | --- |
| [RUIBench](https://arxiv.org/abs/2611.31115v1) · [PDF](pdfs/ruibench.pdf) | §3.2、§4、§5.3 和表 4。六类动作抽象与两种交互形式交叉，另设自由选择。比较逐动作、无中途观测的序列、可读取反馈和分支的程序。仿真在每次模型回复时推进固定 8 秒，真机使用墙钟。 | 把原语抽象、动作组合与反馈检查分开。进一步以单机实测延迟研究不同调度器对同一次检查的影响。 |
| [PyRUA-Lean](https://arxiv.org/abs/2610.01939v2) · [PDF](pdfs/pyrua-lean.pdf) | v2 §3.2–3.5 及表 3 选段。固定规划器、原语和任务，代码可自行检查并选择反馈，变量可跨单元保存。主要效率比较包含共同成功样本的模型调用数、累计输入 token 和估算费用。 | 用同一组原语构建 Tool Call / Code 对照，额外分离回执内容、程序内变量复用和调用边界，报告本机处理、搬运与等待。 |
| [Sutradhara](https://arxiv.org/abs/2601.12967v3) · [PDF](pdfs/sutradhara.pdf) | §4.1–4.3、表 1。已知前缀可在工具执行期提前 prefill，随后用句柄续算。还有流式工具派发、语义标记和 KV 优先级。 | 作为立即提前并优先保留的强对照。检验同卡视觉检查与模型共用显存和带宽时，延后、缩小分块或减少驻留何时更优。 |

外部 Chrome 在 Google Scholar 搜索 `"robot-use agents" "tool calling" code granularity`，返回 3 项，并沿 RUIBench 的被引链接查到 RoboAgentLab。arXiv API 核对版本，PyRUA-Lean 采用 v2。以 `agent serving KV cache tool execution` 补查，ACM DL 返回 403，IEEE Xplore 返回 418，OpenAlex 返回 429。Crossref 按 RUIBench 题名查询未得到匹配条目。三篇均按所读 arXiv 版本记录，完整发表信息及更广的迁移工作仍待补查。

## 调度、执行接口与计时

| 论文 | 与项目的关系及核读范围 |
| --- | --- |
| **FlashRUA**，arXiv v4。[论文](https://arxiv.org/abs/2612.13580v4) · [PDF](pdfs/flashrua.pdf) | §3.1–3.2 使用动作队列、复用动作库、轻量视觉监视和低层快速中止，压缩慢规划器唤醒次数。核对 §5 协议和局限，主结果使用 sim-paused 预算，另有不同场景的 RL 和插件设置。v4 使用 *Slow-Early, Fast-Late* 题名。 |
| **RA-RT**，arXiv v1。[论文](https://arxiv.org/abs/2611.40946v1) · [PDF](pdfs/ra-rt.pdf) | 已查调度方法、表 1 与实验设置。执行器依据条件释放预排队技能，20 Hz 连续仿真下评估墙钟预算。涉及训练规划器与 VLA 技能，适合作为异步调度和计时参照。 |
| **RoboClock**，arXiv v1。[论文](https://arxiv.org/abs/2611.32233v1) · [PDF](pdfs/roboclock.pdf) | 已查 §3.1 与图 3 时序。用 block-and-replay 将模型延迟及固定控制接口延迟计入环境时间，同时剔除渲染等仿真器开销，可参考其动态场景评估方式。 |
| **PyRUA-Coder 1.0**，arXiv v1。[论文](https://arxiv.org/abs/2612.17172v1) · [PDF](pdfs/pyrua-coder.pdf) | 已查 §5.1 开头的部署与 token 数据。以 Python 程序替代长自然语言推理，作者在 LIBERO 报告平均每轮 154 个输出 token，PEAR 为 2,850。涉及后训练和控制接口改变，完整部署消融待读。 |
| **APXInf-RACE**，arXiv v1。[论文](https://arxiv.org/abs/2612.20788v1) · [PDF](pdfs/apxinf-race.pdf) | 已查 §V、§VI 的指标与失败回合分析。搜索端云路由策略，把固定工具参数移交给运行时。成功回合与全部回合可得出不同速度判断，27B 规划器的全回合均值在 LIBERO-Pro 和 RoboCasa365 分别增加 88.6% 和 84.7%。底层依赖 VLA，可借鉴接口压缩方法与失败统计。 |
| **ChunkAct**，arXiv v1。[论文](https://arxiv.org/abs/2610.18874v1) · [PDF](pdfs/chunkact.pdf) | 核对表 2 与相邻正文，将多条原语合成一段，在任务成功率约束下比较规划调用与 token 数。表 2 的效率指标是调用和 token，墙钟加速还需另测。 |
| **AgenticCache**，**MLSys 2026**。[正式论文](https://proceedings.mlsys.org/paper_files/paper/2026/hash/c66a9db149261435664284a20b6f1d42-Abstract-Conference.html) · [PDF](pdfs/agenticcache.pdf) | 已查 §3.2、§4.3–4.4 和 §5 的结果选段。缓存的是语义计划转移，后台 LLM 负责校验和更新。适合比较减少规划调用的收益及使用过期状态的代价。 |

## KV 数据路径与系统基线

2026-12-16 补查了 agent 历史改写与前缀失效。用 arXiv API 按编号和 `agent AND "tool execution" AND prefill` 检索。CanonKV 所在论文 *Residency Is Not Enough* 的 v2 第 3、6 页讨论请求路径和 SWE-agent 分批推进历史替换边界的办法。读到了系统及批量改写选段，尚未核查整套实验和补充材料。该工作提示需要区分引擎驱逐和请求内容变化引起的失效，单纯按多轮间隔压缩已有相邻方案。[论文](https://arxiv.org/abs/2612.11419v2)

| 论文 | 与项目的关系及核读范围 |
| --- | --- |
| **SGLang**，**NeurIPS 2024**。[正式论文](https://papers.nips.cc/paper_files/paper/2024/hash/724be4472168f31ba1c9ac630f15dec8-Abstract-Conference.html) · [PDF](pdfs/sglang.pdf) | 已查 §3、§4 的 RadixAttention 与消融选段。按共享前缀复用 KV，适合作为原生前缀缓存的机制参考。具体后端对多模态和混合递归状态的支持以部署版本为准。 |
| **CacheBlend**，**EuroSys 2025**。[正式论文](https://doi.org/10.1145/3689031.3696098) · [PDF](pdfs/cacheblend.pdf) | 已查 §4.3–4.4 选段。融合非前缀 RAG 片段的缓存时进行选择性重算，并重叠逐层 KV 加载与计算。可参考缓存重算和搬运的临界条件。用于 TurboRUA 前需验证视觉位置、注意力上下文和递归状态的一致性。 |
| **LMCache**，arXiv v2。[论文](https://arxiv.org/abs/2510.09665v2) · [PDF](pdfs/lmcache.pdf) | 已查缓存传输设计与卸载延迟选段。适用于显存装不下或需跨实例搬运 KV 的阶段，比较 GPU 本地命中、取回缓存和重新计算。 |
| **PPD Disaggregation**，arXiv v2。[论文](https://arxiv.org/abs/2603.13358v2) · [PDF](pdfs/ppd-disaggregation.pdf) | 已查问题定义和 §6 选段。区分首次 prefill 与命中历史后追加的 prefill，研究它们与 decode 的干扰。可用于设计共驻留压力实验，原论文为多请求、多设备服务设定。 |
| **Sarathi-Serve**，**USENIX OSDI 2024**。[正式论文](https://www.usenix.org/conference/osdi24/presentation/agrawal) · [PDF](pdfs/sarathi-serve.pdf) | 参考分块 prefill 与 decode 的调度，构造多流争用对照。正式会务页与原文机制选段已核对，硬件、负载和全套消融待复查。 |
| **PagedAttention / vLLM**，**ACM SOSP 2023**。[正式论文](https://doi.org/10.1145/3600006.3613165) | 原文机制选段和 Crossref 已核对。分页分配与共享为基线，GPU 内布局、跨轮前缀命中和闭环延迟各自需要测量。 |
| **LongContextVLA**，arXiv v1。[论文](https://arxiv.org/html/2612.03534v1#S3.SS3) · [已归档 PDF](../archive/vla/literature-local/pdfs/41-longcontextvla.pdf) | §3.3、图 3 和时延实验将历史视觉作为追加式前缀，恢复卷积及递归状态并移除临时决策计算。适合借鉴混合模型的状态复用与验证，动作协议和注意力路径应以 TurboRUA 实现为准。 |

## 云端对照

1. 固定官方 TurboRUA RL checkpoint、聊天模板和 JSON 动作协议。用相同轨迹跑 `完整历史／官方窗口 × 原生前缀缓存开／关`。逐轮记录最长公共前缀、后端实际命中 token、未命中视觉与文本 token、视觉编码、prefill、decode、JSON 就绪和显存。在第 20 轮前后及关键轮变化处为同一输入做配对。若端点不报告某项，保留缺失并从服务端插桩。
2. 用 RUAcc-3D 的分界式作为诊断。设未命中输入为 `U`、输出为 `O`，实测相应速率为 `P` 与 `D`。比较 `U/P` 与 `O/D`，视觉编码、排队和 JSON 验证单独计时。Lento 已覆盖追加式前缀与可替换尾部，新增的研究问题是带关键视觉轮与固定动作协议时，历史改写的缓存失效、重算和记忆保留如何共同决定 P95。
3. 若窗口改写引起的重算可重复影响 P95，再比较事件触发与分块压缩。若 decode 居首，则比较原生与适配草稿模型后的 token 级投机解码，记录接受长度、校验开销、动作有效率和成功率。有实际并行任务时才进入串行与重叠对照，记录 GPU 争用和观测新鲜度。闭环统一报告全部配对回合、共同成功子集、成功率及失败原因。

## 检索与来源

| 平台 | 查询及覆盖 |
| --- | --- |
| Google Scholar | 外部 Chrome 站内搜索 `"robot-use agents" inference latency acceleration`，返回约 20 条。用结果和 SpecRUA 等论文的引用补查 AgenticCache、RA-RT、ChunkAct。 |
| arXiv | API 查询 RUA 题名、摘要及关键词，补查 `AgenticCache OR ChunkAct OR RA-RT`，再按 ID 核对题名和版本。近期 RUA 系统以当前查到的预印本版本列出。Episod、Emerge-ICL、PLAMI、DFlash 属于下一层候选，未进入核心对照。 |
| OpenAlex | 关键词发现，含 `robot use agents asynchronous realtime AgenticCache ChunkAct`，该组合返回 SpecRUA。 |
| Crossref 和官方论文集 | 核对 CacheBlend 的 EuroSys DOI 与扩展期刊版 [ACM TOCS](https://doi.org/10.1145/3790254)，按同一研究主线去重。核对 PagedAttention 的 SOSP DOI、SGLang 的 NeurIPS 论文页、AgenticCache 的 MLSys 论文页、Sarathi-Serve 的 OSDI 论文页。 |
| ACM DL、IEEE Xplore、OpenReview | 站内查询分别返回 403、418 和验证挑战。正式出版查证由 Crossref 和各官方论文集补充，仍存在覆盖缺口。 |

阅读基于上述 PDF 的提取文本和标注的章节、表格及图注。未逐页核读训练附录、原始日志、图像细节及所有补充材料。表内数字对应各自的计时起止、硬件和动作接口。

hiAgent 接入沿用自定义 agent 的 `run_episode` 契约与已有 API 后端。[自定义 agent 文档](https://github.com/humanoidintelligence/hiAgent/blob/fea9c93a127b349507914510aaf22d97a2da521d/docs/custom-agent.md)

TurboRUA 下载与运行记录基于作者发布版本。[发布页](https://littleor.github.io/TurboRUA/) · [固定版本代码](https://github.com/Littleor/TurboRUA/tree/ad52e0e4eb92aebdc8c2e28c71e3942529e300df) · [RL checkpoint](https://huggingface.co/336labs/Qwen3.5-4B-TurboRUA-RL/tree/3bb3181240c1289d6ff1eb8726b625e2a1b71ec8) · [历史 VLA 文献目录](../archive/vla/docs/vla-runtime-paper-index.md)
