# 实验结果

## LIBERO400 主规模基线

在相同的 400 个 LIBERO 初态上，Serial-Full 多成功 4 个回合。Serial-Window 将动作就绪延迟中位数降低了 0.345 秒，平均回合耗时增加了 0.400 秒。P95 和 P99 的配对差值区间均跨过零，尾延迟的变化方向仍有不确定性。

| 方法 | 成功 | 成功率（Wilson 95% 区间） | 平均回合耗时（秒） | 总耗时 / 成功数（秒） | 调用次数 | 模型回复 | 有效动作 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Serial-Full | 277 / 400 | 69.25%（64.56%–73.57%） | 171.638 | 247.853 | 7,934 | 7,910 | 7,884 |
| Serial-Window | 273 / 400 | 68.25%（63.53%–72.62%） | 172.038 | 252.070 | 7,954 | 7,954 | 7,935 |

按任务族、任务 ID 和初态 ID 配对，两组共同成功 270 个，共同失败 120 个。仅 Full 成功的 7 个和仅 Window 成功的 3 个全部来自 LIBERO-10。两组各有 140 个回合进入第 21 轮，Window 从该轮开始压缩历史。[逐初态比较](../results/libero400_3gpu_pairs.csv)

## 从观测就绪到动作就绪

各回合中实际产生的有效动作一起参与统计，包含失败回合中已产生的动作。计时包含图像准备、历史构造、分词、生成和动作解析。单位为秒。差值按 Window 减 Full 计算。

| 指标 | Full | Window | 配对差值 | 差值的 95% 区间 |
| --- | ---: | ---: | ---: | ---: |
| 均值 | 7.366 | 7.454 | +0.088 | [−0.402, 0.647] |
| P50 | 2.641 | 2.296 | −0.345 | [−0.387, −0.291] |
| P95 | 30.014 | 33.578 | +3.564 | [−1.169, 8.203] |
| P99 | 63.618 | 66.984 | +3.367 | [−2.717, 9.202] |

按初态成对有放回抽取 400 个回合对，保留每个回合的全部动作，使用最近秩法计算分位数。重复 2,000 次，使用种子 64 和百分位法估计区间。区间反映本次初态抽样的波动，运行时段与节点负载的系统性差异仍可能影响延迟。[延迟及置信区间](../results/libero400_3gpu_latency.csv)

两组的回合耗时总和分别为 68,655.237 秒和 68,815.039 秒，包含所有失败回合。vLLM 的 prefill 累计耗时分别为 958.752 秒和 1,163.079 秒，decode 为 58,618.610 秒和 59,871.876 秒，约占各自回合总耗时的 85.4% 和 87.0%。这些总量也受模型回复次数和生成长度影响。

## 提前计算能缩短多少等待

在这 800 个仿真回合中，单靠把计算移到上一轮动作执行期间，动作就绪 P95 的理想降幅约为 1%。按 vLLM 报告的 token 数汇总，Full 和 Window 组中延迟达到或超过 P95 的动作，其推理部分分别占输出 token 的 99.49% 和 99.51%。[推理 token 统计](../results/reasoning.csv)

| 指标 | Full | Window |
| --- | ---: | ---: |
| 实测 P95（秒） | 30.014 | 33.578 |
| 假设能用满上一轮执行窗口的 P95（秒） | 29.761 | 33.225 |
| 该假设下 P95 降幅 | 0.85% | 1.05% |
| 全部有效动作的输出长度中位数（token） | 472 | 465 |
| 延迟达到或超过 P95 的动作数 | 395 | 397 |
| 这些动作的输出长度中位数（token） | 10,070 | 10,805 |

复算时读取回合 JSON 的 `events`，对每个有效动作取本轮 `observation_to_action_ready_s` 为 L、上一轮 `simulator_step_and_render_s` 为 W，每回合首轮 W 取零。逐轮计算 `max(0, L - W)`，再合并同一方法的全部有效动作，按最近秩法计算 P95。尾部动作按实测 L 选取，输出长度来自同轮 `output_tokens`。

上界假设轨迹固定，唯一变化是将原本串行的计算移入紧邻的上一轮执行窗口，且提前计算开销为零。实际可提前的工作受新观测依赖限制。该估计适用于当前 CPU 仿真的时间线。真实机器人动作时长和同卡感知争用需要单独测量。

## 长推理解码可行性首测

三个作业（81359、81596、81626）均在 `h200-ali-01` 上单卡执行，Slurm 资源类型为 `h200`，各作业的 `device.json` 均报告 NVIDIA L20X。每组使用同一作业内的原生解码作对照。

在 12 个冻结的 LIBERO 双相机初始观测上，TurboRUA 4B 的原生贪心解码与 vLLM n-gram 投机解码使用同一输入、上下文上限和 16,384 token 输出上限。投机解码使用 3–8 token prompt lookup 和 4 token 草稿长度。结果是负对照，不能作为闭环加速方法。

| 指标 | 原生 | n-gram |
| --- | ---: | ---: |
| 请求数 | 12 | 12 |
| 总生成 token | 70,777 | 49,158 |
| 服务端 decode 时间 | 241.16 s | 267.01 s |
| 服务端有效 token 吞吐 | 293.4 token/s | 184.1 token/s |
| 请求墙钟总和 | 242.51 s | 268.39 s |
| 可解析动作 | 12/12 | 8/12 |
| 输出 token 一致的请求 | 0/12 | 0/12 |
| 投机接受率 | — | 39.18% |
| 平均 GPU 利用率 | 98.4% | 45.3% |
| 峰值显存 | 44.34 GiB | 44.84 GiB |

n-gram 产生的输出没有与原生输出保持一致，部分请求达到输出上限，且投机模式的有效 token 吞吐更低。当前证据不支持把通用 n-gram 草稿直接用于 TurboRUA 的长推理闭环。需要目标模型专用的草稿模型或验证阶段适配，才能继续讨论投机解码收益。[TurboRUA 解码汇总](../results/turbo_decode_summary.csv) · [逐请求记录](../results/turbo_decode_requests.csv)

PEAR 27B 的 BF16 权重在同样的 12 条输入上完成了原生和 n-gram 对照。作业 81596 逐条执行请求，使用 3–8 token prompt lookup 和 4 token 草稿长度。

| 指标 | 原生 | n-gram |
| --- | ---: | ---: |
| 请求数 | 12 | 12 |
| 总生成 token | 58,416 | 58,067 |
| 服务端 decode 时间 | 891.28 s | 865.04 s |
| 服务端有效 token 吞吐 | 65.53 token/s | 67.11 token/s |
| 请求墙钟总和 | 893.20 s | 867.11 s |
| 可解析动作 | 12/12 | 11/12 |
| 输出 token 一致的请求 | 0/12 | 0/12 |
| 动作哈希一致的请求 | 1/12 | 1/12 |
| 投机接受率 | — | 19.83% |
| 平均 GPU 利用率 | 99.61% | 87.52% |
| 峰值显存 | 89.07 GiB | 89.05 GiB |

PEAR 上的通用 n-gram 使服务端有效 token 吞吐提高 2.42%，请求墙钟总和减少 2.92%，同时动作解析率从 12/12 降到 11/12，输出 token 没有逐请求一致，动作哈希仅 1/12 一致。GPU 利用率降到 87.52%，显存峰值基本不变。当前结果支持继续验证 PEAR 的目标模型草稿方案，但不支持把通用 n-gram 作为可直接部署的闭环加速方案。[PEAR 解码汇总](../results/pear_decode_summary.csv) · [逐请求记录](../results/pear_decode_requests.csv)

作业 81626 使用 vLLM 0.28.0 的通用 `dflash` 路径和 PEAR 官方 DFlash2 草稿模型，每步提议 7 个 token。两组请求的目标模型温度均为 0。原生与 DFlash2 的 vLLM 显存预算比例分别为 0.64 和 0.72，峰值显存包含引擎预分配。[草稿模型](https://huggingface.co/mit-han-lab/Qwen3.8-27B-PEAR-DFlash2/tree/25ecb81d5f895f0787e3d4c4cda836e064a2867f)

| 指标 | 原生 | DFlash2 |
| --- | ---: | ---: |
| 请求数 | 12 | 12 |
| 总生成 token | 58,416 | 63,591 |
| 服务端 decode 时间 | 876.70 s | 258.68 s |
| 服务端有效 token 吞吐 | 66.62 token/s | 245.79 token/s |
| 请求墙钟总和 | 878.72 s | 260.69 s |
| 可解析动作 | 12/12 | 12/12 |
| 输出 token 一致的请求 | 0/12 | 0/12 |
| 动作哈希一致的请求 | 0/12 | 0/12 |
| 投机接受率 | — | 53.25% |
| 平均 GPU 利用率 | 99.55% | 98.61% |
| 峰值显存 | 89.07 GiB | 99.28 GiB |

DFlash2 的服务端有效 token 吞吐达到原生的 3.69 倍，decode 时间减少 70.49%。12 条请求的墙钟耗时均缩短，合计减少 70.33%。生成 token 数增加 8.86%，峰值显存增加约 10.22 GiB。各对请求生成的内容均有变化，倍率描述的是这批实际输出的汇总吞吐。[PEAR DFlash2 解码汇总](../results/pear_dflash_decode_summary.csv) · [逐请求记录](../results/pear_dflash_decode_requests.csv)

**归因边界**。这个 3.69× 是 PEAR 官方 DFlash2 草稿 checkpoint 与 vLLM `dflash` 实现，在本项目固定输入和单卡环境中的复现实测结果。它不能作为本项目新解码算法带来的增益。当前项目的工程贡献是完成 PEAR 模型、DFlash2 草稿、vLLM 服务和 GPU 监控的集成，建立了可复现的配对协议，并识别出动作分歧问题。

两次 PEAR 原生运行的 12 条输出 token 序列逐条相同。DFlash2 的 12 条动作都可解析，且每条动作的平移指令均有变化。对每个初态取两组回复中 `arm.x/y/z` 的差向量，欧氏长度中位数为 4.93 cm，范围为 2.83–11.31 cm。这里测量的是首轮指令差，实际执行轨迹和任务成功率待闭环验证。vLLM 日志显示草稿模型使用文本输入，未直接接收外部多模态嵌入。动作分歧的原因仍待定位。

下一项应在相同 LIBERO 控制协议上做原生与 DFlash2 的闭环成功率、动作延迟和失败原因配对，重点检查多模态草稿输入和基座 checkpoint 的兼容性。[PEAR 部署说明](https://github.com/mit-han-lab/pear/blob/ee0deca897028af5979226733fbb47ee6135cf7b/examples/models/qwen3_8_27b_pear/deploy/README.md)

## PEAR 闭环行为策略面板

在同一 LIBERO-40 初态面板、同一 PEAR 权重、同一聊天模板和同一随机种子下，分别运行 PEAR 原生后端与官方 DFlash2-7 后端。两种策略均使用一张 H200 分区 GPU，服务端并发为 1，关闭跨请求 prefix cache，记录真实 observation hash、动作解析、请求完成、动作就绪时间和 NVML 采样。补齐了 DFlash2 面板中一个零字节的第 5 条结果文件，并以原子写入后的完整 JSONL 重新计算摘要。

| 行为策略 | 完整回合 | 成功 | 有效动作 | 动作无效回合 | 请求失败回合 | 动作就绪 P50（秒） | 动作就绪 P95（秒） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PEAR native | 40 | 22 | 424 | 14 | 3 | 9.665 | 93.068 |
| PEAR DFlash2-7 | 40 | 23 | 405 | 12 | 3 | 3.935 | 25.590 |

真实 observation hash 对齐后得到 861 个 transition、818 个状态和 43 个严格同状态多行为状态。测试划分包含 130 个状态，support-matched contextual bandit 覆盖 66 个状态。在这 66 个状态上，bandit 的平均动作就绪时间为 13.280 秒，逐状态 observed oracle 为 13.255 秒。native 只在其中 16 个状态有记录，因此其 48.161 秒均值不能与前两者组成三方匹配比较。oracle 只使用每个状态已经观测到的结果，不能拼接成一条长期闭环轨迹。Bandit 与 oracle 的接近说明 PEAR 面板目前主要证明了后端选择信号，尚未提供 CQL 长期收益证据。[PEAR 调度器基线](../results/scheduler_pear_baselines.json)

该面板满足继续做受支持集约束的路由分析，尚不满足把 offline CQL 作为主结果的证据门槛。进入 CQL 前需要在同一观测版本上增加分支 rollout，维持两种后端的可解析动作和请求完成率，并在留出初态或第二个模型上比较 episode return、freshness miss、P95 动作就绪时间和 GPU 资源占用。

### Active-history 机制面板

PEAR active-history 使用与 `pear-native` 相同的 40 个 LIBERO 初态、模型 revision、seed、单卡 H200、关闭跨请求 prefix cache 和 16,000 token 请求上限。运行入口为 `--context active`，结果目录为 `bench/scheduler_runs/pear-active/<job-id>/`，完成后用 `scripts/summarize-history-panel.py` 汇总 prompt tokens、保留 turn 数、动作就绪分位数、解析失败、成功率、GPU 利用率和峰值显存。

作业 86399 在第 2 个回合完成后因回放器没有读取 active-history 模式而失败，不能作为实验结果。回放器现已从 trace header 读取 `history_mode`，作业 86435 已使用修复后的代码完成同一面板。active-history 的正式摘要保存在 `results/active_history_panel.json`。

作业 86435 已完成 40/40 回合，全部 trace replay 通过。PEAR native 与 active-history 的逐初态结果如下。

| history mode | 成功 | 有效动作 | 调用次数 | 每调用 prompt token | 动作就绪 P50/P95（秒） | invalid action 回合 | request failure 回合 | GPU 利用率 | 峰值显存（GiB） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| full | 22/40 | 424 | 441 | 12,125 | 9.61 / 94.64 | 14 | 3 | 93.73% | 91.35 |
| active | 24/40 | 454 | 468 | 11,576 | 10.08 / 96.15 | 13 | 1 | 93.87% | 90.83 |

每调用 prompt token 减少 4.5%，峰值显存降低约 0.52 GiB，GPU 利用率基本不变。动作就绪 P50 和 P95 没有降低，active-history 的成功差异来自两个 active-only 成功回合，配对结果中没有 full-only 成功回合。由于 active-history 改变了后续观测和回合长度，不能把这两个成功回合解释成历史策略的因果提升。该结果支持把 active-history 保留为轻量 prompt admission 与显存消融，暂不把它写成主要加速来源，也不把 QCC 的 kernel 或 KV 压缩收益归因到本项目。

### PEAR 后端的逐初态 trade-off 分析

使用 `scripts/analyze-pear-paired-tradeoff.py` 对 native 与 DFlash2-7 的 40 个相同 `(suite, task_id, trial_id)` 初态进行 episode-level 配对。每个回合的 P50、P95 和平均动作就绪时间先在回合内计算，再做按初态重采样的 paired bootstrap。差值按 DFlash2 减 native 计算，结果保存在 [pear_paired_tradeoff.json](../results/pear_paired_tradeoff.json)。

| 指标 | Native 回合均值 | DFlash2-7 回合均值 | DFlash2 − Native | 95% bootstrap 区间 |
| --- | ---: | ---: | ---: | ---: |
| 成功率 | 55.0% | 57.5% | +2.5 pp | [−7.5, 12.5] pp |
| 回合 P50 动作就绪（秒） | 16.011 | 6.127 | −9.884 | [−14.207, −6.374] |
| 回合 P95 动作就绪（秒） | 84.235 | 25.819 | −58.415 | [−72.016, −45.247] |
| 回合平均动作就绪（秒） | 25.854 | 8.605 | −17.250 | [−21.775, −13.315] |
| 有效动作数 | 10.600 | 10.125 | −0.475 | [−1.475, 0.475] |
| 回合墙钟（秒） | 268.753 | 88.406 | −180.347 | [−213.328, −147.389] |

两种后端共同成功 20 个初态，native-only 成功 2 个，DFlash2-only 成功 3 个。该分析支持固定快速后端带来显著等待收益，同时伴随动作轨迹和终局结果变化。它仍然是固定策略的配对分析，没有训练或部署 adaptive scheduler，也没有把单步 oracle 拼接为 episode。

## 回合停止原因

| 方法 | 环境结束 | 动作无效 | 请求失败 | 调用预算耗尽 |
| --- | ---: | ---: | ---: | ---: |
| Serial-Full | 350 | 26 | 24 | 0 |
| Serial-Window | 380 | 19 | 0 | 1 |

Full 的 24 次请求失败都发生在生成前的上下文检查。23 次发生在第 51 轮，服务端记录了 23 次 `/tokenize` HTTP 400。完整历史每轮增加两张图像，第 51 轮共 102 张，已超过部署配置的 100 张上限。日志只记录了 HTTP 状态码，具体拒绝原因仍需响应正文确认。另 1 次在第 45 轮耗尽上下文，剩余生成预算为零。Window 在这 24 个初态中成功 1 个。所有停止原因都计入成功率分母。[分任务族统计](../results/libero400_3gpu_summary.csv)

## 按任务族拆分

| 方法 | suite | 成功率 | 回合数 | 平均回合耗时（秒） |
| --- | --- | ---: | ---: | ---: |
| Serial-Full | libero_goal | 63.75% | 80 | 179.718 |
| Serial-Full | libero_spatial | 87.50% | 80 | 67.987 |
| Serial-Full | libero_object | 96.25% | 80 | 62.202 |
| Serial-Full | libero_10 | 49.38% | 160 | 274.142 |
| Serial-Window | libero_goal | 63.75% | 80 | 191.456 |
| Serial-Window | libero_spatial | 87.50% | 80 | 67.964 |
| Serial-Window | libero_object | 96.25% | 80 | 63.380 |
| Serial-Window | libero_10 | 46.88% | 160 | 268.694 |

## RTA 精度开发面板

作业 80617 取每个任务的首个初态，使用完整历史，每回合最多调用 60 次。三组各跑了 40 个回合，mlp4 与 bf16 相差 1 个成功回合。这组数据仅用于开发期的精度对照。汇总表中空白的阶段耗时和回复数表示源分片没有对应字段。[初态清单](../configs/subset_40.json) · [精度对照](../results/rta40_summary.csv)

| 方法 | 成功 | 成功率 |
| --- | ---: | ---: |
| bf16 | 29 / 40 | 72.50% |
| mlp4 | 30 / 40 | 75.00% |
| all4 | 28 / 40 | 70.00% |

## 运行条件与复核

LIBERO400 使用 TurboRUA 官方清单。模型为 `336labs/Qwen3.5-4B-TurboRUA-RL`，版本 `3bb3181240c1289d6ff1eb8726b625e2a1b71ec8`。采样起始 seed 64，temperature 1.0，top-p 0.95。每回合最多 80 次调用，单轮最多生成 64,000 token，按 260,096 token 的上下文余量动态缩减。vLLM 0.28.0 开启 prefix cache，每个分片内跨回合共用服务。GPU 运行模型，LIBERO 在 CPU 上仿真。[官方清单](https://github.com/Littleor/TurboRUA/blob/ad52e0e4eb92aebdc8c2e28c71e3942529e300df/turborua/envs/libero/configs/subset_400.json) · [本地清单](../configs/subset_400.json)

Slurm 在 `h200-ali-01` 上先执行 Full（80609），再执行 Window（80612），每组各 3 个单卡分片。Slurm 资源类型为 `h200`，运行时 `device.json` 报告 NVIDIA L20X。北京时间 2026 年 12 月 23 日 22:55 至 24 日 05:26，单卡 RTA40 与 Full 重叠，共分配 4 张卡，超过本项目当前最多 2 张卡的限制。这是历史运行条件的记录，不能作为当前受限预算下的主结果。两组的时段和并发负载有差异。更新后的提交脚本按作业依赖顺序执行两项评估。[Slurm 提交说明](cloud-run.md#在-slurm-上提交配对基线)

首批 9 条 GPU 闭环轨迹覆盖两个初态和多种预算设置，记录 187 次调用。首次部署的记录见[逐回合表](../results/pilot_summary.csv)和[逐轮表](../results/pilot_turns.csv)。

从共享盘的分片 CSV 和回合 JSON 复算下列表格。原始 JSONL、回放记录与服务指标保存在各分片目录。使用已激活的 Conda 环境，在项目根目录运行。

```bash
bench="/DATA/sync/$USER/Embodied_Profile/bench"
python scripts/summarize-results.py --libero-root "$bench/libero400_3gpu" \
  --rta-root "$bench/rta40" --with-latency --output-dir results
```
