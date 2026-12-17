# Linux 单机运行本地 RUA

一台 Linux 云服务器承载整个仿真闭环。评估进程运行 hiAgent、RUA 适配器和 CPU 软件渲染的 LIBERO，通过 `127.0.0.1` 调用同一主机上的 vLLM GPU 服务。当前入口首先接入 TurboRUA，后续通过独立适配器接入 PEAR 和其他 RUA。OpenAI 兼容格式是两个本机进程的通信协议。安装与下载权重可联网，实验时所有模型推理都在本机完成。

## 安装评估环境

以下命令从本项目仓库根目录执行。把 `WORK_DIR` 指向云服务器上用于依赖和模型缓存的数据盘目录。

```bash
export WORK_DIR=/data/turborua-work
mkdir -p "$WORK_DIR/src"
git clone https://github.com/Littleor/TurboRUA.git "$WORK_DIR/src/TurboRUA"
git -C "$WORK_DIR/src/TurboRUA" checkout ad52e0e4eb92aebdc8c2e28c71e3942529e300df
bash "$WORK_DIR/src/TurboRUA/scripts/install.sh" libero
"$WORK_DIR/bin/uv" pip install --python "$WORK_DIR/envs/libero/bin/python" -r requirements-rua.txt
```

`libero` 目标使用上游固定的 LIBERO、MuJoCo、robosuite 与 Mesa。推理侧在独立 Python 环境中使用上游锁定的 **vLLM 0.28.0**。根据云服务器 CUDA 驱动安装对应构建，或使用同版本的 vLLM 镜像。若使用 TurboRUA 的官方 CUDA 13 运行环境，其安装要求见上游说明。[TurboRUA 安装文档](https://github.com/Littleor/TurboRUA/blob/ad52e0e4eb92aebdc8c2e28c71e3942529e300df/docs/getting_started/installation.md)

## 启动模型服务

在 vLLM 环境中启动冻结的 TurboRUA RL 权重。首轮连通性检查用 32,768 token 上下文、单序列和 4,096 个输出 token。长回合正式测量前按实际 prompt、生成预算及 GPU 显存调整上下文上限，并对照记录设置。替换为其他 RUA 时，只替换模型服务和对应 RUA 适配器，调度策略与 trace 字段保持一致。

```bash
vllm serve 336labs/Qwen3.5-4B-TurboRUA-RL \
  --revision 3bb3181240c1289d6ff1eb8726b625e2a1b71ec8 \
  --tokenizer-revision 3bb3181240c1289d6ff1eb8726b625e2a1b71ec8 \
  --host 127.0.0.1 --port 8000 \
  --max-model-len 32768 --max-num-seqs 1 \
  --reasoning-parser qwen3 --mamba-cache-mode align \
  --generation-config vllm --enable-prefix-caching \
  --enable-prompt-tokens-details \
  --limit-mm-per-prompt '{"image":100,"video":0}'
```

评估端默认连接 `http://127.0.0.1:8000/v1`。如果同机服务改用其他端口，按实际端口设置 `--endpoint`，并用 `--model` 指定服务端公布的模型名。只有本机服务启用认证时才需要设置 `TURBORUA_API_KEY`。若已配置 HTTP 代理，将 `127.0.0.1,localhost` 加入 `NO_PROXY`。启动脚本在评估进程中清空 `CUDA_VISIBLE_DEVICES`，请从单独的终端启动 GPU 服务。

## 跑一组对照

先测 LIBERO-Goal 的同一初态。两个命令写出各自的 JSON 报告，运行时记录模型请求、动作解析、仿真步骤和回合结果。模型请求时长涵盖网络、排队和模型执行。

```bash
bash scripts/run-libero.sh --context full --max-calls 25 --max-tokens 4096 \
  --output runs/goal-0-28-full.json
bash scripts/run-libero.sh --context window --max-calls 25 --max-tokens 4096 \
  --output runs/goal-0-28-window.json
```

`window` 在已有 20 个完整轮次后触发。若任务更早结束，两种设置在历史保留上等价。正式测量选择能覆盖触发点的长任务并对两种配置采用同一预算。分别以 `--enable-prefix-caching` 和 `--no-enable-prefix-caching` 启动服务可构成缓存对照。每个比较使用同样的缓存预热条件，避免前一个回合把缓存留给后一个回合。上面的启动命令是单回合部署配置，官方 benchmark 的采样、预算、重复推理终止和统计协议见上游评估说明。[官方评估](https://github.com/Littleor/TurboRUA/blob/ad52e0e4eb92aebdc8c2e28c71e3942529e300df/examples/eval/README.md)
