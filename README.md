# Embodied Profile

当前研究 **Adaptive Inference for Long-Reasoning Direct-Action Agents**。核心方向是 rule shield 加自适应 runtime scheduler，重点是动作新鲜度预算下的计算分配、投机验证、版本化 KV 缓存和过期请求取消。离线 CQL 仍处于待验证阶段。以 TurboRUA 4B 和 PEAR 27B 为双模型适配对象，在 LIBERO、扰动任务和 trace-driven serving 负载上测量动作就绪延迟、GPU 利用率、显存、无效计算和任务成功率。模型权重与动作策略保持固定，目标是用基础设施优化降低闭环推理的端到端 P95 延迟。

| 入口 | 内容 |
| --- | --- |
| [TurboRUA 闭环实验结果](docs/experimental-results.md) | LIBERO400 同初态配对，Serial-Full 成功 277/400，Serial-Window 成功 273/400。包含动作就绪延迟、停止原因和 40 初态精度对照 |
| [长推理解码运行时计划](docs/research-plan.md) | 截止期调度、投机解码、KV 状态管理和闭环验证 |
| [双模型解码协议](docs/benchmark-protocol.md) | 实验配置、运行命令和判定标准 |
| [调度器数据集工具](docs/benchmark-protocol.md#调度器数据集与回放) | 从闭环轨迹和固定输入解码日志构建可审计的 offline scheduler JSONL |
| [Bandit/Oracle 分析](docs/benchmark-protocol.md#contextual-bandit-与离线-oracle) | 在支持匹配的状态上比较行为策略、contextual bandit 和离线 oracle |
| [首轮调度分析结果](results/scheduler_behavior_baselines.json) | 真实 observation 对齐后的 LIBERO-40 baseline 汇总 |
| [实验结果与证据链审计](docs/evidence-audit.md) | 当前主张、数值一致性、未支持结论和下一轮判别实验 |
| [PEAR 调度器基线](results/scheduler_pear_baselines.json) | PEAR native 与官方 DFlash2-7 的 LIBERO-40 支持匹配分析 |
| [PEAR 闭环作业记录](results/scheduler_behavior_jobs.json) | PEAR native 与官方 DFlash2 的两卡闭环强基线作业 |
| [Linux 单机运行说明](docs/cloud-run.md) | 在一台云服务器上自托管模型、运行仿真与首组对照 |
| [研究文献](literature-local/README.md) | 多 RUA Direct Action、框架源码与相邻工作 |
| [文献核验与主线决策](docs/literature-synthesis-2026-12.md) | 近期顶会相邻工作、重叠风险、机会地图与下一轮判别实验 |
| [顶会对标定位](docs/top-conference-positioning.md) | 系统论文叙事、主表结构、实验门槛与投稿收敛条件 |
| [论文初稿](paper/adaptive-inference-draft.md) | English content-first draft with verified results and pending evidence gates |
| [历史归档](archive/vla/README.md) | 原 VLA 主稿、双语阅读页、原型和 45 篇文献 |

`python -m rua_runtime.libero` 运行一个 TurboRUA LIBERO 回合并输出 JSON 摘要。加上 `--trace runs/episode.jsonl` 可保存逐事件时间线、相机输入、原始回复和动作。随后运行 `python -m rua_runtime.replay runs/episode.jsonl`，离线重建请求并核对动作与控制顺序。[采集与回放说明](docs/cloud-run.md#采集与回放固定轨迹)

调度器数据集和摘要工具只做 CPU 数据处理，不会启动模型或 GPU 作业。数据集构建会跳过 `.replay.json`，并用 episode/state hash 固定 train、valid、test 划分。

```bash
/DATA/disk0/$USER/miniconda3/bin/python scripts/build-scheduler-dataset.py \
  --episodes /DATA/sync/$USER/Embodied_Profile/bench/libero400_3gpu \
  --decode-csv native=results/pear_decode_requests.csv \
  --decode-csv dflash=results/pear_dflash_decode_requests.csv \
  --out results/scheduler-dataset.jsonl
/DATA/disk0/$USER/miniconda3/bin/python scripts/replay-scheduler.py \
  results/scheduler-dataset.jsonl --json
```
