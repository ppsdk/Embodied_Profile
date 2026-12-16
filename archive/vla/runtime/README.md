# VLA KV handoff prototype

这个目录提供一个不依赖模型权重和 GPU 的最小运行时原型。它把一次 batch-1 VLA 请求表示为前缀生产组、KV 布局和多轮 Action Expert 消费组，模拟以下选择

- 全前缀发布或逐组发布
- 原生布局或消费者直写布局
- 串行执行或带 GPU 争用代价的重叠执行

默认命令输出四个布局—发布策略组合，并额外输出最快强串行基线。四格中的执行模式固定为带争用代价的重叠执行，避免把发布策略和执行模式混成一个变量。

运行四格对照

```powershell
python -m runtime.vla_runtime
python -m runtime.vla_runtime --json
```

运行测试

```powershell
python -m unittest discover -s runtime/tests -v
```

真实 π0.5 后端接入时，需要把 trace 中的前缀组、KV 区域、消费者组、布局实测成本、数值误差和显存容量映射到 `WorkloadSpec`。`RuntimeSelector` 先用于候选选择，后端执行器再把选中的发布点转换成 CUDA event、图边界或后端原语。当前实现的 GPU 争用是可控的代价模型，用于验证实验逻辑，不能替代 Nsight 或真实设备计时。
