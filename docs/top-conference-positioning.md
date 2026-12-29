# 顶会对标定位与论文重构记录

本轮对标围绕 **Adaptive Inference for Long-Reasoning Direct-Action Agents** 的现有主线展开。对标对象分为系统论文和具身运行时论文两组，避免把通用 LLM serving 的结果直接当作 Direct-Action 证据。

## 对标对象与核读范围

| 工作 | 类型 | 核读材料 | 可借鉴的叙述或实验结构 |
| --- | --- | --- | --- |
| SGLang, NeurIPS 2024 | LLM systems | 官方 proceedings PDF 的摘要、Introduction、架构图和 runtime 优化段落 | 先给 multi-call structured workload 的两个具体瓶颈，再给前端/runtime 设计，最后用多模型、多任务和多后端验证系统收益 |
| Sarathi-Serve, OSDI 2024 | LLM systems | USENIX 官方 PDF 的摘要、Figure 1、Introduction 和 scheduler 设计 | 用 prefill/decode 的可测 trade-off 建立问题，提出单一调度机制，主指标直接对应 tail-latency 约束下的 serving capacity |
| AgenticCache, MLSys 2026 | embodied systems | MLSys proceedings 页面和本地 PDF 的摘要、cache updater、实验段 | 以 embodied agent 的 end-to-end latency 为主问题，明确缓存对象、后台校验路径和成功率/延迟/token 的联合结果 |
| SpecRUA, arXiv 2612.14929 | nearest embodied runtime | 本地 PDF 的摘要、Introduction、Preliminary 和方法开头 | 先解释物理动作不可回滚、慢、改变状态，再说明为什么数字 agent speculation 不能直接迁移，最后把 read-only 与 action speculation 分开验证 |
| RUAcc-3D, arXiv 2612.11103 | nearest co-design | 本地 PDF和项目文献记录中的计时分解 | 将模型、芯片、harness 和计时边界放在同一系统账本中，区分有效工作与等待/搬运成本 |
| FlashRUA, arXiv 2612.13580 | nearest embodied runtime | 本地 PDF 的摘要、Figure 1、Introduction、Contributions 和 RQ 结构 | 明确训练-free deployment path 与 optional learning path，主结果使用审计回合、失败边界和时钟控制，而不是只报 token 或成功率 |

## 顶会论文的共同叙事逻辑

这些工作通常按以下顺序推进。

1. 先用一个可复核的系统观察定义瓶颈，例如 prefill/decode 争用、multi-call 重复计算或物理动作不可回滚。
2. 再给出一个单一中心抽象，说明系统到底在调度什么，状态何时失效，哪个结果可以提交。
3. 方法部分只保留实现该抽象所需的机制，计划中的扩展不进入贡献列表。
4. 主实验围绕研究问题组织，每个研究问题都有固定基线、端到端指标和失败分析。
5. 结果先回答是否有效，再回答为什么有效，最后说明边界条件和不可外推范围。

当前稿件在问题和证据边界上已经有基础，但把 `Rule Shield`、active-history、prefix reuse、取消、KV、CQL 和多层负载同时写进主方法，读者会误以为整套 runtime 已经完成。顶会风格要求把已实现的最小系统和计划中的扩展拆开。

## 本项目的叙事重构

论文主线保持不变，中心问题收敛为：

> 在 Direct-Action RUA 中，后端速度、动作协议可靠性和观测版本有效性同时变化时，runtime 能否按 freshness budget 选择长期可执行的计算路径？

当前论文应采用三层证据结构。

| 层次 | 当前可写内容 | 不能写成 |
| --- | --- | --- |
| 问题观察 | TurboRUA decode 占 85.4%–87.0% 回合时间，Full/Window 没有稳定 P95 改善 | “提前计算已经解决闭环延迟” |
| 后端可行性 | PEAR DFlash2-7 在 LIBERO-40 将动作就绪 P50/P95 从 9.665/93.068 秒降到 3.935/25.590 秒，成功率只从 22/40 到 23/40 | “我们的 scheduler 带来 3.69× 加速” |
| 调度判别 | exact observation 对齐后 43 个多行为状态，bandit/oracle 只能做支持集内单步诊断 | “CQL 已经证明长期收益” |

因此当前贡献应写成：

- 一个带 observation-version validity、freshness slack 和 backend feasibility 的 Direct-Action runtime formulation。
- 一个可审计的 Rule Shield、版本化 trace 和 active-history admission prototype。
- 一个双模型闭环评测揭示的关键 trade-off。固定快速后端明显减少等待，但动作数量、解析失败和后续状态会变化，现有日志还不足以支持 offline RL。

## 主表与分析结构

主结果不再把未来方法并列为已完成 baseline。当前论文主表只放已有完整配置。

| 表 | 研究问题 | 行 | 指标 |
| --- | --- | --- | --- |
| Table 1 | 长推理闭环的瓶颈是否真实存在 | TurboRUA Full、TurboRUA Window | success、action-ready P50/P95/P99、episode time、decode share、stop reasons |
| Table 2 | 快速后端是否只改善单次请求 | PEAR native、PEAR DFlash2-7 | paired success、valid actions、request failure、action-ready latency、GPU memory |
| Table 3 | 历史 admission 是否改变资源成本 | PEAR full、PEAR active-history | prompt tokens/call、peak memory、GPU utilization、tail latency、success |
| Table 4 | 是否有足够证据进入 offline RL | exact-match coverage、bandit、observed oracle | support fraction、state count、单步 latency。禁止拼接 oracle episode |

下一轮分支 rollout 通过后，再增加 Table 5。该表才比较 Native、Static-fast、Slack heuristic、support-matched bandit 和 Rule+CQL，并以同一 observation version 的 episode return 为主指标。

## 实验与分析门槛

顶会系统论文需要让机制收益经过端到端验证。下一轮的最小判别包如下。

1. 对同一个 PEAR observation snapshot 分叉执行 native 与 DFlash2-7，保存 environment state、observation hash、history hash 和 controller state。
2. 保持模型 revision、template、seed、temperature、top-p、context limit、GPU 类型和 prefix-cache 设置一致。
3. 报告每个分支的 parse success、request completion、freshness miss、action-ready latency、GPU time、peak memory、next observation hash 和 terminal success。
4. 按 task 和 initial state 划分 train/valid/test。不同后端的同一分支组只能进入同一分区。
5. 先冻结四个非 RL 策略，再决定是否训练 CQL。若 bandit 已解释主要收益，主线收敛为 risk-aware state-conditioned routing。

## 当前投稿判断

当前材料更接近系统研究的 early-stage evidence package，尚未达到 ICML 方法论文或 MLSys 完整 runtime 论文的证据标准。若下一轮只得到固定 DFlash2 的收益，论文应强调 closed-loop backend feasibility 和 failure-aware evaluation。若同观测分支显示状态条件路由在 held-out episode return 上超过 fixed-fast 和 bandit，才保留 offline scheduler 作为中心方法。prefix KV、取消恢复、GPU 阶段抢占和真实机器人应继续作为后续扩展，不能作为当前已完成贡献。

## Source coverage limits

SGLang、Sarathi-Serve 和 AgenticCache 使用官方或正式 proceedings 来源。SpecRUA、RUAcc-3D 和 FlashRUA 当前依据本地固定版本 PDF 和项目文献记录，属于相邻工作对标，不作为正式会议信息或性能排名证据。Google Scholar 本轮仍未稳定返回，ACM DL/IEEE Xplore 部分全文受限，未把未读取段落写入定位判断。
