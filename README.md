# Embodied Profile

本项目研究**本地 Robot-Use Agent（RUA）的推理运行时加速**。在同一台 Linux 主机上，hiAgent 管理回合和请求，vLLM 在本机 GPU 上运行冻结的 TurboRUA 4B RL，LIBERO 在 CPU 上模拟机器人。主指标从观测就绪计到动作可交给控制器，同时跟踪整回合耗时、成功率和失败原因。

| 入口 | 内容 |
| --- | --- |
| [本地框架选型与研究计划](docs/research-plan.md) | Direct Action 主线、反馈感知状态驻留、真机安全边界和分阶段实施方案 |
| [Linux 单机运行说明](docs/cloud-run.md) | 在一台云服务器上自托管模型、运行仿真与首组对照 |
| [文献与 Benchmark 协议](docs/benchmark-protocol.md) | 已核对文献、纯运行时比较方法、LIBERO 分层、真机指标和停止条件 |
| [研究文献](literature-local/README.md) | TurboRUA 原文、框架源码与相邻工作 |
| [历史归档](archive/vla/README.md) | 原 VLA 主稿、双语阅读页、原型和 45 篇文献 |

首个可执行入口是 `python -m rua_runtime.libero`。它运行一个 LIBERO 回合并输出逐轮 trace，支持完整历史与按 TurboRUA 规则压缩历史。真实 GPU 和闭环指标由云服务器实验产生。
