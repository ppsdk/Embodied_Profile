# Embodied Profile

本项目研究**多个 Direct Action Robot-Use Agent（RUA）的统一本地推理运行时**。在同一台 Linux 主机上，hiAgent 管理回合和请求，RUA 适配器连接各自的模型、KV 状态和动作协议，vLLM 在本机 GPU 上运行推理，LIBERO 在 CPU 上模拟机器人。TurboRUA 是首个实现锚点，PEAR 和其他 RUA 作为后续适配对象。主指标从观测就绪计到动作可交给控制器，同时跟踪整回合耗时、成功率和失败原因。

| 入口 | 内容 |
| --- | --- |
| [TurboRUA 闭环实验结果](docs/experimental-results.md) | LIBERO400 同初态配对，Serial-Full 成功 277/400，Serial-Window 成功 273/400。包含动作就绪延迟、停止原因和 40 初态精度对照 |
| [本地框架选型与研究计划](docs/research-plan.md) | Direct Action 主线、反馈感知状态驻留、真机安全边界和分阶段实施方案 |
| [Linux 单机运行说明](docs/cloud-run.md) | 在一台云服务器上自托管模型、运行仿真与首组对照 |
| [文献与 Benchmark 协议](docs/benchmark-protocol.md) | 已核对文献、纯运行时比较方法、LIBERO 分层、真机指标和停止条件 |
| [研究文献](literature-local/README.md) | 多 RUA Direct Action、框架源码与相邻工作 |
| [历史归档](archive/vla/README.md) | 原 VLA 主稿、双语阅读页、原型和 45 篇文献 |

`python -m rua_runtime.libero` 运行一个 TurboRUA LIBERO 回合并输出 JSON 摘要。加上 `--trace runs/episode.jsonl` 可保存逐事件时间线、相机输入、原始回复和动作。随后运行 `python -m rua_runtime.replay runs/episode.jsonl`，离线重建请求并核对动作与控制顺序。[采集与回放说明](docs/cloud-run.md#采集与回放固定轨迹)
