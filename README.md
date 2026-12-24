# Embodied Profile

当前研究**机器人直接动作模型的长推理解码加速**。以 TurboRUA 4B 和 PEAR 27B 为双模型验证对象，在相同 LIBERO 观测上比较原生与投机解码，检查推理 token 占比、验证成本、实际吞吐、动作一致性和显存。闭环目标是在保持任务成功率的条件下降低观测到动作就绪的 P95 延迟。

| 入口 | 内容 |
| --- | --- |
| [TurboRUA 闭环实验结果](docs/experimental-results.md) | LIBERO400 同初态配对，Serial-Full 成功 277/400，Serial-Window 成功 273/400。包含动作就绪延迟、停止原因和 40 初态精度对照 |
| [长推理解码研究计划](docs/research-plan.md) | 双模型可行性、固定观测对照和闭环验证 |
| [双模型解码协议](docs/benchmark-protocol.md) | 实验配置、运行命令和判定标准 |
| [Linux 单机运行说明](docs/cloud-run.md) | 在一台云服务器上自托管模型、运行仿真与首组对照 |
| [研究文献](literature-local/README.md) | 多 RUA Direct Action、框架源码与相邻工作 |
| [历史归档](archive/vla/README.md) | 原 VLA 主稿、双语阅读页、原型和 45 篇文献 |

`python -m rua_runtime.libero` 运行一个 TurboRUA LIBERO 回合并输出 JSON 摘要。加上 `--trace runs/episode.jsonl` 可保存逐事件时间线、相机输入、原始回复和动作。随后运行 `python -m rua_runtime.replay runs/episode.jsonl`，离线重建请求并核对动作与控制顺序。[采集与回放说明](docs/cloud-run.md#采集与回放固定轨迹)
