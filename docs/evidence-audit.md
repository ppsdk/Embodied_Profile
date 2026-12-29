# 实验结果与证据链审计

审计范围包括 `paper/adaptive-inference-draft.md`、`docs/experimental-results.md`、`docs/research-plan.md`、`docs/benchmark-protocol.md`、`results/*.csv`、`results/*.json`，以及调度器数据集和汇总脚本。数值复核使用仓库中的结果文件和共享盘逐回合报告。本文档记录当前证据边界，不把计划中的实验写成已完成结果。

## 当前判断

现有结果足以支持三项结论。

1. TurboRUA 的长回合中 decode 占主要墙钟时间，Full 与 Window 的配对结果没有显示稳定的 P95 改善。
2. PEAR 官方 DFlash2-7 在固定输入和 LIBERO-40 闭环面板上显著降低动作就绪延迟，但动作数量和生成内容发生变化，不能把吞吐增益直接归因于本项目的调度器。
3. active-history 降低 prompt token 和峰值显存，但当前面板没有降低动作就绪尾延迟。
4. PEAR 的固定后端配对分析显示 DFlash2-7 的回合 P95 动作就绪时间平均降低 58.4 秒，成功率差异的 bootstrap 区间跨过零。

现有结果不足以支持 CQL 的长期收益、Rule+CQL 的主结果、真实机器人控制周期保证，或 prefix KV、取消恢复和阶段级抢占已经带来收益的表述。

## Claim-evidence matrix

| Claim | Evidence | Status | Required wording |
| --- | --- | --- | --- |
| TurboRUA Full/Window 在 400 个配对初态上分别成功 277/400 和 273/400 | `results/libero400_3gpu_summary.csv`, `results/libero400_3gpu_latency.csv` | 支持 | 说明这是历史配对基线，并披露该批次使用四个并发 GPU shard |
| Full/Window 的动作就绪 P50/P95 为 2.641/30.014 秒和 2.296/33.578 秒 | `results/libero400_3gpu_latency.csv` | 支持 | P95 配对区间跨过零，不能写成 Window 稳定改善或稳定恶化 |
| 理想化上一轮执行窗口只能降低 P95 约 0.85% 和 1.05% | `docs/experimental-results.md`, `results/reasoning.csv` | 支持但范围受限 | 仅适用于当前 CPU 仿真时间线，不能外推真实机器人 |
| PEAR DFlash2-7 固定输入吞吐为 native 的约 3.69 倍 | `results/pear_dflash_decode_summary.csv` | 支持 | 归因于官方草稿 checkpoint 与 vLLM 集成测量，不归因于本项目 scheduler |
| PEAR DFlash2-7 闭环成功 23/40，native 成功 22/40，动作就绪 P50/P95 分别为 3.935/25.590 秒和 9.665/93.068 秒 | `results/scheduler_pear_baselines.json`, `docs/experimental-results.md` | 支持 | 同时报告 DFlash2 有效动作 405 对 native 424，以及 invalid/request-failure 回合 |
| PEAR bandit 接近 oracle | `results/scheduler_pear_baselines.json` | 部分支持 | 只在 bandit action 被观测的 66 个测试状态上比较平均单步动作就绪延迟。native 只覆盖其中 16 个状态，不能形成三方匹配比较 |
| active-history 降低 prompt token 和显存 | `results/active_history_panel.json` | 支持 | 这是 prompt admission 与显存消融。当前面板的 P50/P95 为 active 10.08/96.15 秒、full 9.61/94.64 秒 |
| DFlash2-7 在相同初态上降低回合 P95 等待 | `results/pear_paired_tradeoff.json` | 支持固定策略 trade-off | 回合均值差为 −58.415 秒，95% paired bootstrap 区间为 [−72.016, −45.247] 秒。该结果没有证明 adaptive routing |
| CQL 或 Rule+CQL 提升长期闭环回报 | 无 CQL 训练或部署结果，`cql_status` 为 `not_started` | 未支持 | 论文只能写成待验证门槛和下一轮实验 |
| prefix reuse、取消恢复、KV 搬运或阶段级抢占已实现并带来收益 | 当前结果没有对应闭环测量 | 未支持 | 作为计划中的调度动作或系统扩展，不进入已完成结果 |

## Numeric consistency findings

- 论文中的 TurboRUA 成功率、P50/P95、decode 占比、PEAR 固定输入吞吐和 active-history 数值与当前 CSV/JSON 一致。
- PEAR support-matched 分析存在一个容易误读的分母问题。bandit 和 oracle 都覆盖 66 个测试状态，native 只在其中 16 个状态有记录。论文和实验结果页已改为只把 13.280 秒与 13.255 秒作为 bandit-oracle 的单步诊断，并明确 48.161 秒不能作为三方匹配均值。
- `results/scheduler_behavior_baselines_nominal.json` 的 297 个 multi-action 状态来自旧 nominal-index 对齐。正式 exact observation 分析应使用 `results/scheduler_behavior_baselines.json` 的 44 个状态。PEAR 正式分析使用 43 个状态。旧 nominal 结果不能出现在主结果表。

## Protocol and configuration findings

- PEAR native 与 DFlash2-7 闭环面板使用同一 40 个初态、同一模型 revision、seed 64、temperature 0、top-p 1、32,768 上下文上限、16,000 请求输出上限和关闭跨请求 prefix cache。该比较可作为后端可行性基线。
- TurboRUA LIBERO400 的历史运行条件包含四个并发 GPU shard，与当前项目最多两张 GPU 的预算不同。该结果仍可用于同初态配对的动机和长尾分析，不能写成当前预算下的系统主结果。
- 仓库的 `RuleShield`、动作 schema、observation hash 和 active-history 选择器已有单元测试。CQL 训练、部署和长期闭环评估尚未发生。

## Citation and source coverage

论文参考文献目前以 Markdown URL 维护，没有独立 BibTeX 和逐条引用上下文审计。本轮只核对了项目本地文献核验记录与论文中使用的机制边界，没有重新打开每篇外部论文全文。涉及相邻工作的细粒度性能或机制描述应继续沿用 `docs/literature-synthesis-2026-12.md` 的已核验范围。

## Severity and repair priority

**Critical**

- 在完成同一 observation version 的分支 rollout 前，不得把 CQL、Rule+CQL 或离线 oracle 写成长期策略结果。

**Material**

- 保持 PEAR support-matched 比较的分母说明，避免把 native 的 16 个状态均值与 bandit/oracle 的 66 个状态均值直接并列。
- 在论文中披露 TurboRUA400 的四 GPU 历史运行条件，并把它定位为配对动机基线。
- 把 prefix reuse、取消恢复、IQL 和 CQL 等未执行比较从“已完成主表”改为计划项。

**Minor**

- 固定输入解码结果应继续保留动作分歧、解析率和峰值显存，避免只突出吞吐倍率。

## Next decision

下一轮先做可靠行为策略和状态对齐，不训练 CQL。对 PEAR 40 个开发初态中的每个决策点，从同一 observation version 分叉执行 native 与 DFlash2-7，保留相同历史、seed、模型 revision 和控制器状态。先检查覆盖率、动作解析率、请求完成率和后续状态一致性，再在留出初态上比较 static-fast、slack heuristic、support-matched bandit 与 native。只有 bandit 在同一支持集上仍留下可重复的长期回报缺口，才启动 CQL。
