# 双模型长推理解码协议

2026-12-24 · 以现有 LIBERO400 的双相机图像和本体状态为固定输入。在完整历史组每个任务族首轮生成有效动作的回合中，按输出 token 数和回合名排序，取下中位、最长和次长各一条。12 条输入用于同一模型内的成对比较，选样偏向 TurboRUA 的历史长输出。PEAR 使用自身聊天模板与分词器，单独统计实际生成长度。长输出统计阈值为 4,096 个输出 token。

| 参数 | 原生 | n-gram | DFlash2 |
| --- | --- | --- | --- |
| 生成 | 贪心 | prompt lookup 匹配 3–8 个 token，提议 4 个 token，目标模型验证 | DFlash2 草稿，提议 7 个 token，目标模型验证 |
| 上下文上限 / 输出上限 | 32,768 / 16,384 | 同左 | 同左 |
| 缓存与并发 | 关闭跨请求前缀缓存，单并发，预热 32 token | 同左 | 同左 |
| 对照检查 | 消息、实际 prompt token、输出 token 和解析动作的摘要 | 逐请求配对 | 逐请求配对 |

吞吐为所有请求生成 token 数减去每条请求的首 token，再除以服务端累计解码秒数。请求墙钟包含本地 HTTP 调用。NVML 按约 100 ms 对作业分配的卡采样，利用率按样本加权，峰值显存包含引擎预分配。输出 token 一致的子集用于同输出比较。任务成败由后续仿真闭环测量。

## 复现

在现有 TurboRUA 部署节点运行。PEAR 使用原始 BF16 权重，下载脚本会校验两个分片的 SHA-256。共享目录需包含 `scripts/decode.sbatch`、`scripts/decode-bench.py`、`rua_runtime/*.py` 以及 CPU 作业生成的 `panel/`。输入目录为已完成的 `bench/libero400_3gpu/`。在仓库根目录准备独立批次，先检查节点上已分配及排队的 GPU 作业，确保项目合计最多 2 张。

```bash
hostname
pwd
resources
base="/DATA/sync/$USER/Embodied_Profile"
run=$(mktemp -d "$base/decode.XXXXXXXX")
tar -cf - rua_runtime/*.py scripts/decode* | tar -xf - -C "$run"
panel=$(sbatch --parsable -p h100 -w h100-ksy-01 -c 2 --mem=8G -t 00:35:00 \
  --output="$run/panel-%j.log" --wrap="srun /DATA/disk0/$USER/miniconda3/bin/python $PWD/scripts/decode-panel.py $base/bench/libero400_3gpu $run/panel")
weights=$(sbatch --parsable --chdir="$run" "$PWD/scripts/prepare-pear.sbatch")
turbo=$(sbatch --parsable --kill-on-invalid-dep=yes --dependency="afterok:$panel" --chdir="$run" "$run/scripts/decode.sbatch" turbo)
pear=$(sbatch --parsable --kill-on-invalid-dep=yes --dependency="afterok:$weights:$turbo" --chdir="$run" "$run/scripts/decode.sbatch" pear)
```

两组作业退出后，在已激活的 Conda 环境中汇总。每个 `--pair` 依次指定原生和候选作业根目录。出现中断时，可在 `decode.sbatch` 参数的模型名后追加 `native`、`ngram` 或 `dflash` 以单独恢复对应策略。

```bash
python scripts/summarize-decode.py --pair "$run/turbo-$turbo" "$run/turbo-$turbo" \
  --pair "$run/pear-$pear" "$run/pear-$pear" --out results
cp "$run/panel/reasoning.csv" results/
```

DFlash2 汇总时将候选模式改为 `dflash`，并把包含 native 和 DFlash2 两个子目录的作业根目录作为一组 `--pair` 输入。下面假设 `dflash` 保存该作业的 Slurm ID。

```bash
python scripts/summarize-decode.py --candidate-mode dflash \
  --pair "$run/pear-$dflash" "$run/pear-$dflash" \
  --out results
```

## 论文主线评测 · Rule shield + Offline CQL Scheduler

上面的 12 条固定输入只用于后端可行性和显存预算预检，不能作为论文主结果。主线方法在每个模型请求开始时选择合法的 backend 和 runtime 组合。规则层屏蔽版本失效、显存不足、不可满足 freshness budget 和后端不可用的动作。离线 CQL scheduler 只在剩余动作中选择，TurboRUA 和 PEAR 权重保持冻结。

训练数据由多行为策略自动采集，包括 native、不同 DFlash2 草稿长度、n-gram、slack heuristic、随机合法动作和 prefix-cache。按任务和初态划分训练、验证和测试，同一初态的不同策略轨迹必须处于同一分区。完整轨迹记录动作就绪延迟、GPU 时间、显存、接受长度、过期动作、回退和后续任务结果。

论文主结果需要覆盖三个负载层面。

| 层面 | 数据或负载 | 模型 | 作用 |
| --- | --- | --- | --- |
| 具身闭环 ID | LIBERO400 四个 suite | TurboRUA、PEAR | 训练分布内闭环收益 |
| 具身闭环 OOD | LIBERO-Plus、LIBERO-Para | 优先 PEAR，随后 TurboRUA | 扰动和未见状态迁移 |
| 系统压力 | 从真实闭环轨迹生成的 trace replay，扫描到达间隔、并发、上下文长度和 freshness budget | 两个模型后端 | serving 延迟与 GPU 资源效率 |

主比较至少包含 Native、固定 DFlash2、固定 heuristic、contextual bandit、IQL、CQL、Rule+CQL 和离线 oracle。Online PPO 作为仿真中的样本效率对照。Rule-only、CQL-without-shield 和 Rule+CQL 需要同时出现，用于分离规则约束与离线 RL 的作用。

主要指标为成功率、动作就绪 P50/P95/P99、完整回合耗时、GPU 时间、deadline miss、过期动作率、回退率、GPU 利用率和峰值显存。所有闭环结果使用相同初态配对，报告 Wilson 区间和配对 bootstrap 区间。系统压力测试报告中位数、P95、P99，并固定随机种子和 trace。

## 调度器数据集与回放

当前阶段先构建可审计的数据集，不训练 CQL。构建器把闭环 episode JSON 转成原生 action 的 transition，并把固定输入 decode CSV 作为同状态的 backend outcome 补充。它不会把反事实成功率写入固定输入行，`task_success` 和 `reward` 在这类行中保持 `null`。同一 `input_hash` 的 native 与 DFlash2 行共享 `state_key`。闭环 trace 优先使用真实 observation hash，只有没有 trace 时才回退到 nominal index，因此 coverage 中的 `same_state_multi_action` 只把 exact-match 状态计入。

```bash
/DATA/disk0/$USER/miniconda3/bin/python scripts/build-scheduler-dataset.py \
  --episodes /DATA/sync/$USER/Embodied_Profile/bench/libero400_3gpu \
  --decode-csv native=results/pear_decode_requests.csv \
  --decode-csv dflash=results/pear_dflash_decode_requests.csv \
  --out /tmp/scheduler-dataset.jsonl
/DATA/disk0/$USER/miniconda3/bin/python scripts/replay-scheduler.py \
  /tmp/scheduler-dataset.jsonl --json
```

schema version 2 的每行包含 `state`、`action`、`next_state_key`、`done`、`task_success`、`reward`、`observed_outcome` 和 `outcome`。`state` 只允许决策时可见的特征，例如模型、suite、prompt 长度、历史长度、freshness budget、版本有效性和后端可用性。动作完成后才能知道的 `output_tokens`、`action_ready_s`、`model_request_s`、decode/GPU 时间和显存全部位于 `outcome`，避免把结果泄漏到离线策略输入。replay 工具仍接受 schema version 1 作为旧数据的兼容读取路径。

构建器输出的 coverage 必须在进入 CQL 前检查。`same_state_multi_action` 过低时只能做行为策略或 contextual bandit 分析，不能宣称已有足够的长期 offline RL coverage。固定输入 decode 行的 `observed_outcome` 为 false，不能用于闭环成功率统计。

### Contextual bandit 与离线 oracle

多行为轨迹由同一 LIBERO-40 development panel 在相同 checkpoint、任务、初态和采样种子下分别运行 `native` 与 `ngram-4`。每条 trace 在 `config.behavior_policy` 中记录行为策略，builder 优先使用 `observation_ready` 中由状态和相机帧生成的 observation hash。缺少 hash 的旧 trace 才使用 `suite:task_id:trial_id:decision_index` 作为兼容索引。独立行为策略在第一个动作后通常会进入不同状态，因此正式实验需要在同一观测版本上做分支 rollout。

```bash
/DATA/disk0/$USER/miniconda3/bin/python scripts/evaluate-scheduler-baselines.py \
  results/scheduler-dataset.jsonl \
  --train-split train --eval-split test \
  --out results/scheduler-baselines.json
```

分析脚本报告三类结果。Native 是固定行为策略基线。Contextual bandit 在训练 split 上按离散状态上下文估计 action utility，并且只在测试状态实际观测到所选 action 时计入 support-matched 结果。Offline oracle 逐状态选择已观测 utility 最高的 action，因此只代表 observed-outcome 上界，不能作为可部署策略。`same_state_multi_action`、`support_fraction` 和 `unsupported_states` 必须与收益一起报告。

utility 默认使用 `10 × terminal_success - normalized_latency`。这只是 coverage 分析的统一标尺，不是最终 CQL reward。若 oracle 相对 Native 没有稳定上界，或 bandit 已达到 oracle，停止扩展 CQL，收窄为规则/状态条件路由问题。只有在多 action coverage 足够、oracle 有上界且 bandit 留出表现低于 oracle 时，才进入 CQL。

### Active-history 机制对照

QCC 的最小迁移在本项目中定义为 prompt-level active history。它不改变模型权重、动作 schema 或完整 trace，只改变下一次请求中哪些历史 turn 以原文和图像形式保持 active。首轮指令、当前 observation、最近动作以及最新 milestone 保留，较早历史使用已有 compact message 表示。该模式通过 `--context active` 进入运行时。

active history 是机制对照和候选 scheduler action，不直接等同于 QCC 的 attention kernel。论文主结果必须单独报告 full history、fixed window 和 active history，避免把减少 prompt tokens 误写成 GPU KV compression。只有在同初态配对中同时降低 action-ready tail、保持 parse success 和 task success 后，才把它纳入 Rule+CQL 的主方法。

2026-12-25 的首轮 TurboRUA-4B LIBERO-40 采集得到 80 条真实回合。Native 成功 27/40，ngram-4 成功 12/40。Native 记录 6 次 invalid-model-action 和 2 次 model-request-failed，ngram-4 记录 23 次 invalid-model-action 和 1 次 model-request-failed。调度数据集包含 1,037 个 transition、993 个 exact-observation 状态和 44 个严格同状态多 action 状态。测试 split 的 support-matched contextual bandit 覆盖 95/160 个状态，bandit 与 state-wise observed oracle 的共同支持集平均动作就绪时间分别为 5.31 秒和 5.14 秒。这个 oracle 只表示逐状态的 observed-outcome 上界，不能拼接成一条真实长期回合，也不能作为 CQL 已经有效的证据。原始汇总保存在 `results/scheduler_behavior_collection.json`、`results/scheduler_behavior_baselines_nominal.json` 和正式 exact-match 汇总 `results/scheduler_behavior_baselines.json`。

首轮结果同时暴露了 ngram-4 的动作协议风险。后续正式主线需要增加一个可用的后端行为策略，或把 ngram-4 限定为 latency-only coverage 行，而不是直接把它作为闭环成功策略。只有在至少两种行为策略都具有可接受的动作解析率和请求完成率后，才用长期 return 比较 CQL 与 contextual bandit。

多行为采集使用单张 GPU 的 Slurm 作业，最多同时运行一张卡。提交前需确认用户已有作业不会使项目总 GPU 超过 2 张。TurboRUA 4B 采集服务把 vLLM 显存水位设为 0.88，保留少量运行时余量，并通过 NVML 记录实际利用率和峰值显存。显存水位是可用上限，不把预分配显存误报为实际 GPU 利用率。

```bash
tar -cf /DATA/sync/$USER/Embodied_Profile/stage/scheduler-behavior-project.tar \
  rua_runtime scripts/run-libero.sh scripts/scheduler-behavior.sbatch configs/subset_40.json
sbatch scripts/scheduler-behavior.sbatch native
sbatch scripts/scheduler-behavior.sbatch ngram-4
# PEAR 27B 的闭环强基线，分别使用一张 H200
sbatch scripts/scheduler-behavior.sbatch pear-native
sbatch scripts/scheduler-behavior.sbatch pear-dflash-7
```

`pear-native` 与 `pear-dflash-7` 使用 PEAR 官方权重和 DFlash2 草稿，当前关闭 prefix cache 以先隔离后端差异。它们是 TimelyLLM、Fast ECoT、AdaServe 和 OrbitFlow 机制对比前的闭环可行性基线。提交两个 PEAR 作业前必须确认没有其他调度实验占用 GPU，项目总 GPU 不超过 2 张。

---

# 历史协议 · Direct Action RUA 调度

更新日期：2026-12-17（北京时间）

本文冻结第一版比较方法、benchmark、数据划分、指标和停止条件。它服务于本项目的核心问题：**在保持多个 Direct Action RUA 各自的观测内容、动作语义和控制器不变的情况下，统一的反馈时间感知状态驻留与推理调度能否降低真实控制关键路径的尾延迟，并通过 RUA 适配器迁移到其他 RUA 和真机。**

## 1. 文献证据与使用边界

### 1.1 直接相关工作

| 工作 | 已核对版本与范围 | 本项目吸收的设计 | 不能直接当作本项目结果的部分 |
| --- | --- | --- | --- |
| [TurboRUA](https://arxiv.org/abs/2612.21840v1) | arXiv v1、作者版、官方评估 README、LIBERO 评估配置 | 固定的 4B Direct Action、JSON 动作、上下文窗口和官方 LIBERO 评估路径 | 作者报告的速度和成功率依赖其 RTX 5090、vLLM、采样和完整评估配置，不能替代本项目云端或真机测量 |
| [Lento 1.0 / RUAInfer](https://arxiv.org/abs/2612.18627v1) | v1，阅读正文 §5、图 11–12、附录 F.1.3–F.1.4、表 17 | 追加式历史、可替换观测尾部、观察器与推理共驻留、上下文布局消融 | 它改变了执行接口、Python 历史和 Observer。其联合收益不能直接归因于本项目的调度器 |
| [RUAcc-3D](https://arxiv.org/abs/2612.11103v1) | v1，阅读 §2、§4.1、§4.3–4.5 | 用实测未命中输入量和输出量拆分 prefill、decode 与带宽瓶颈 | 3D 堆叠芯片和架构仿真结果不能外推到本项目 GPU |
| [SpecRUA](https://arxiv.org/abs/2612.14929v1) | v1，阅读 §2、§3.2、§4.1–4.2、表 1、附录 B.1 | 只读工作提前提交、运动窗口和新观测后的结果校验 | 其草稿模型和工具调用假设不适用于未经改造的 TurboRUA JSON Direct Action |
| [Sutradhara](https://arxiv.org/abs/2601.12967v3) | v3，阅读 §4.1–4.3、表 1 | 已知前缀提前 prefill、句柄续算、KV 优先级 | 原工作是 tool-based agent。这里作为最接近的“始终提前并保留”对照，不作为等价实现 |
| [Fast-RUA](https://arxiv.org/abs/2612.06021v3) | v3，阅读方法和延迟定义 | 记录模型输出、感知和工具等待的独立时间 | 训练和模型输出长度改变了策略本身，属于模型/策略对照，不属于纯运行时对照 |
| [PyRUA-Lean](https://arxiv.org/abs/2610.01939v2) 与 [PyRUA-Coder](https://arxiv.org/abs/2612.17172v1) | v2、v1，阅读接口和效率段 | 将调用边界、程序内反馈和上下文保留作为后续跨接口实验 | Code 接口改变模型决策跨度，不能与 Direct Action 的成功率和延迟直接混为主结果 |

### 1.2 系统和评估方法

| 工作 | 发表或版本状态 | 用法 |
| --- | --- | --- |
| [SGLang](https://papers.nips.cc/paper_files/paper/2024/hash/724be4472168f31ba1c9ac630f15dec8-Abstract-Conference.html) | NeurIPS 2024 正式论文 | RadixAttention 和共享前缀作为 prefix cache 的系统背景。实验中以实际服务端命中量为准 |
| [Sarathi-Serve](https://www.usenix.org/conference/osdi24/presentation/agrawal) | USENIX OSDI 2024 正式论文 | 分块 prefill 与 decode 争用的 GPU 压力对照 |
| [CacheBlend](https://doi.org/10.1145/3689031.3696098) | EuroSys 2025 | 选择性重算和 KV 加载重叠的机制参考。视觉历史需要单独做等价性验证 |
| [LMCache](https://arxiv.org/abs/2510.09665v2) | arXiv v2 | KV 本地驻留、显存外搬运和重新计算的三路对照 |
| [PPD Disaggregation](https://arxiv.org/abs/2603.13358v2) | arXiv v2 | 区分首次 prefill、追加 prefill 和 decode 争用。原论文多请求、多设备的结论不直接外推 |
| [RUIBench](https://arxiv.org/abs/2611.31115v1) | arXiv v1 | 决策粒度、反馈点和接口比较的实验设计参考 |
| [RoboClock](https://arxiv.org/abs/2611.32233v1) | arXiv v1 | 用 block-and-replay 计入模型延迟和控制时序，区分仿真器开销 |
| [LIBERO](https://arxiv.org/abs/2306.03310) | 公开 benchmark 与官方代码 | 主仿真任务、固定初始状态和稀疏成功判定 |

检索覆盖包括 Google Scholar（结果页可访问但本轮结果树读取受限）、arXiv API、Crossref、NeurIPS 官方论文页、USENIX 官方会务页、MLSys 正式论文页和相关 GitHub 官方仓库。ACM Digital Library 与 IEEE Xplore 本轮站内访问分别受到 403 和 418 限制，因此没有把它们标成已完成覆盖。当前 PDF 的章节级核读记录保存在 [`literature-local/README.md`](../literature-local/README.md)，未逐页复核所有补充材料和作者内部日志。

## 2. 比较方法冻结

### 2.1 主实验方法

每个 RUA 的主实验固定其 checkpoint、聊天模板、采样参数、推理引擎、GPU、控制器和初始状态。RUA 内比较只改变调度器。跨 RUA 比较不要求 token 或 KV 格式相同，而要求各 RUA 使用通过等价性测试的适配器，并冻结统一调度器的策略和决策特征。

| 编号 | 方法 | 是否使用未来信息 | 作用 |
| --- | --- | --- | --- |
| M0 | **Serial-Full** | 否 | 完整历史，等观测到齐后串行请求。验证总开销和长上下文代价 |
| M1 | **Serial-Window** | 否 | TurboRUA 官方滑动窗口，保留首轮、最近轮和关键轮。验证已有训练无关上下文压缩基线 |
| M2 | **Serial-Prefix** | 否 | 不改变历史，只使用引擎原生 prefix cache。估计后端已经能消除的重算 |
| M3 | **Always-Eager** | 否 | 动作执行期间尽早提交所有已知历史块，前台请求到达时停止无效后续块。对应 Sutradhara 式提前准备 |
| M4 | **Static-Chunk** | 否 | 固定小块和固定大块两组。只改变块大小，不读取反馈时间预测 |
| M5 | **Action-Window** | 否 | 只根据当前动作执行窗口选择提前或串行，不考虑下一次反馈的实际使用时间 |
| M6 | **Proposed-FARS** | 否 | Feedback-Aware Residency Scheduling。联合使用反馈窗口、状态有效性、KV 容量、搬运成本、GPU 争用和取消 |
| M7 | **Offline-Oracle** | 是，仅作上界 | 读取完整未来时间线选择最优块和驻留策略。不能作为在线方法，只用于判断可达到的上限 |

主结果至少报告 M0、M1、M2、M3、M4、M6。M5 和 M7 用于证明反馈时间和在线可达性是否真的重要。

### 2.2 多 RUA 适配层次

主 RUA 与迁移 RUA 承担不同职责，不能用迁移 RUA 的结果替代主 RUA 的机制消融。

| 层次 | RUA | 目的 | 允许变化 |
| --- | --- | --- | --- |
| 开发与完整消融 | TurboRUA 4B RL | 冻结方法、调度器和资源账本 | 只调开发集上的块大小、驻留水位和设备参数 |
| 第一迁移 | PEAR 27B | 验证同类 Direct Action 接口的跨 RUA 适配 | RUA 适配器、tokenizer、KV 参数和设备校准 |
| 后续迁移 | 其他 Direct Action RUA | 验证不同 RUA 接口和模型结构下的规律 | RUA 适配器、KV 参数和设备校准 |

统一调度器不能读取 RUA 名称来选择一套手工规则。RUA 标签只用于分层报告。在线决策读取反馈期限、状态成本、显存余量、GPU 争用和设备校准量。RUA 适配器负责协议差异，并用固定回放核对动作和首步 logits 的等价性。

### 2.3 不放入主表的外部方法

Fast-RUA、PyRUA-Lean、PyRUA-Coder、FlashRUA、ChunkAct、Lento 和 SpecRUA 可能改变模型、训练、动作队列、程序接口或反馈内容。它们应放入相关工作和补充实验，不与 M6 组成同一主表的“纯优化方法”排名。

如果后续要比较它们，必须另开 **接口/模型对照表**，至少报告模型参数、训练状态、动作接口、每次模型调用覆盖的动作数、反馈内容、控制器和 GPU 配置。否则“更快”无法判断来自运行时、输出长度还是决策粒度。

### 2.4 消融冻结

| 消融 | 去掉的机制 | 要回答的问题 |
| --- | --- | --- |
| A1 | 不读反馈窗口，只读历史长度 | 收益是否只是长上下文收益 |
| A2 | 不做 KV 驻留，允许提前计算但立即释放 | 驻留是否改变关键路径 |
| A3 | 固定块大小 | 动态分块是否必要 |
| A4 | 不做 GPU 争用估计 | 共驻留时是否会伤害反馈 P95 |
| A5 | 不取消后台块 | 新观测到达后无效工作是否造成尾延迟 |
| A6 | 不做动作新鲜度监督 | 安全层是否是实时闭环必要条件 |
| A7 | 只允许同一个 GPU stream | 收益是否来自真实重叠，还是来自请求准备优化 |

## 3. Benchmark 分层

### B0 · 固定轨迹和内核回放

目标是先证明机制，不让模型随机性和任务成功率掩盖因果关系。

- 输入：保存真实回合的观测、token、模型回复、动作、传感器时间戳和控制器事件。
- 干预：只改变后台块提交时间、块大小、KV 驻留、GPU 共驻留负载和新观测到达时间。
- 保持：模型回复、动作、视觉输入、控制顺序和总预计算预算不变。
- 输出：每个事件的关键路径时间线、实际命中块、读写字节、峰值显存、取消比例和前台阻塞时间。
- 通过条件：在固定输入下，状态恢复后首步 logits、解析动作和控制器接收顺序与串行基线一致，或明确记录不等价边界。

B0 只证明“提前计算是否有可隐藏空间”，不能证明任务成功率提升。

### B1 · LIBERO 主闭环

使用 TurboRUA 官方评估口径。官方配置给出 LIBERO 快速子集 400 回合、完整 LIBERO 2,000 回合和 LIBERO-Long 500 回合。官方仓库同时公开 LIBERO-Spatial、Object、Goal 和 LIBERO-100/LIBERO-10 任务组织。项目采用以下顺序。

| 集合 | 用途 | 建议规模 |
| --- | --- | ---: |
| LIBERO400 | 开发、调参、快速筛选 | 400 回合，固定官方 subset_400 |
| LIBERO full | 主结果 | 2,000 回合，使用官方 libero_all.json |
| LIBERO-Long | 长历史和窗口触发压力 | 500 回合，使用官方 libero_long.json |
| LIBERO-Goal / Spatial / Object | 分布拆解 | 从上述官方配置按 suite 汇总，不另造初始状态 |

每个方法使用同一 episode 清单和同一初始状态。开发集只允许选择块大小、显存水位和调度阈值。最终主结果冻结阈值后运行，不根据最终回合重新调参。

### B2 · 鲁棒性闭环

使用 TurboRUA 官方公开的 LIBERO-Plus 280 回合子集和 LIBERO-Para object-reference 259 回合作为次级集。它们用来检查历史处理和动作解析是否在扰动、指令改写下失效，不作为实时调度的唯一证据。

必须分开报告：

- 全部回合成功率
- 共同成功回合的延迟
- 无效动作、截断、超时和安全降级
- 过期 KV 或观测版本不匹配次数

### B3 · GPU 争用和反馈时序压力

在固定 B0 轨迹上构造不改变任务语义的负载。

1. 无共驻留负载。
2. 视觉编码共驻留。
3. 小批量感知 kernel 共驻留。
4. 大块 prefill 共驻留。
5. 新观测提前、按时、延后到达。
6. 控制执行窗口短、中、长三档。

每档都比较 M0、M3、M4 和 M6。若只有人为极端负载才出现策略切换，结果应标为硬件敏感性，不写成自然任务普遍规律。

### B4 · 硬件在环

在真实传感器、真实控制器和真实 GPU 上运行，但先使用录制传感器或不接触环境的安全动作。

- 传感器输出带单调时间戳。
- 控制器接收真实动作并执行限幅，环境交互可先由回放器提供。
- 测量传感器曝光到可用、观测可用到动作接收、动作接收到控制周期完成的分段时间。
- 注入模型超时、断帧、错误 JSON、版本失配和后台取消，验证安全监督器。
- 不把硬件在环成功率当作真实任务成功率。重点是时序、安全和降级行为。

### B5 · 真实机器人

由于当前仓库没有固定机器人型号，真实机器人 benchmark 先按任务族定义，待硬件确认后绑定具体平台和控制频率。

最低配置为 5 个任务族，每族 20 个配对初始状态，每种方法至少 20 次执行。任务族覆盖接近、抓取、搬运、放置和失败恢复。若机器人无法安全执行某类任务，保留任务定义但标记为未测，不用其他任务补齐。

真实机器人主表必须包含：

- 任务成功率和失败类型
- 观测到控制器接收有效动作的 P50、P95、P99
- 控制周期超时次数和动作间隔抖动
- 过期动作比例、后台取消比例和安全停机次数
- 人工接管次数与恢复时间
- 每成功任务耗时和能耗（可测时）

## 4. 统计与公平性

### 4.1 配对原则

- 同一 episode、同一初态、同一环境随机种子按方法配对。
- 方法交错运行，避免 GPU 温度、缓存和系统负载只偏向某一方法。
- 每次对照前清空或记录 prefix cache，报告冷启动和热启动两种条件。
- 模型采样固定 `N=1`、`temperature=1.0`、`top_p=0.95`、seed 64。若方法需要不同采样，单列接口对照。
- 仿真动作时长和推理墙钟分开记录。仿真暂停推理时，不能把暂停时间写成真实机器人控制延迟。

### 4.2 统计报告

主延迟使用按回合聚类的 bootstrap 95% 置信区间，报告 P50、P95、P99 和均值。成功率报告 Wilson 95% 区间或按回合 bootstrap 区间。每个方法保留全部失败回合，不只统计共同成功样本。

同时报告两种效率口径。

1. **系统口径**：全部回合的动作就绪尾延迟、整回合时间和失败率。
2. **任务口径**：每成功任务的总耗时、成功率和恢复时间。

如果 M6 降低了延迟却降低成功率，不能用共同成功子集掩盖它。此时结论应是调度收益未转化为可用机器人性能。

### 4.3 资源账本

每个回合至少记录：

- 输入和输出 token、命中 token、最长公共前缀
- prefill、decode、视觉编码、JSON 解析和控制器时间
- KV 写入、读取、搬运字节和峰值显存
- GPU 利用率、显存、stream、后台块提交与取消
- 观测版本、动作版本、动作失效时间和控制器接收顺序

## 5. 结果判定和推进门槛

### 第一阶段继续条件

进入真实 prefix KV 引擎适配前，必须同时满足：

1. B0 证明至少有一组轨迹存在可隐藏的历史重建时间。
2. M6 在没有未来信息的情况下，较 M3/M4 降低动作就绪 P95，且没有增加版本错误、过期动作和后台阻塞。
3. B3 中反馈时序或 GPU 争用改变策略选择，或者 M6 明确退化为静态策略并通过负对照证明这种退化是合理的。
4. 状态恢复的动作语义等价性已经在固定回放中核对。

### 否证和收敛

- 如果 M3 在所有负载下稳定最好，论文主张收敛为简单的提前流水线。
- 如果 M6 与打乱反馈时间的负对照没有差异，撤回“反馈感知”主张。
- 如果 prefix KV 搬运和校验抵消重算收益，转向历史布局或请求准备，不继续宣传 KV 驻留。
- 如果仿真有效但 B4 不能保持动作新鲜度和安全降级，停止真实机器人部署主张。
- 如果只在单一 TurboRUA 上有效，贡献收窄为 TurboRUA Direct Action 的运行时优化，不声称跨 RUA 迁移。
- 如果 PEAR 或其他 RUA 只需要更新适配器和设备校准就能复现收益，才声称多 RUA Direct Action 运行时。

## 6. 推荐执行顺序

1. 在 B1 的 LIBERO400 上完成 M0–M4 的基线和资源账本。
2. 用 B0 固定轨迹实现 M6 的决策模拟器，先不接 prefix KV。
3. 用 B3 负载矩阵验证反馈窗口、块大小和争用是否真的改变最优策略。
4. 冻结调度规则，在 LIBERO full 和 LIBERO-Long 上运行 M6 与主基线。
5. 接入 prefix KV，做状态等价、取消、搬运和显存压力测试。
6. 运行 B4 硬件在环，完成安全监督器和 watchdog 验证。
7. 确定机器人型号后运行 B5，最后才做 Tool Call 与 Code 的迁移实验。

当前最重要的下一步不是继续增加论文数量，而是完成 B0 的逐事件 trace 和 M0–M4 的可重复基线。没有这条时间线，无法判断收益来自 prefix KV、窗口压缩、请求准备还是简单地减少了模型输出。
