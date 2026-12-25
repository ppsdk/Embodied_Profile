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

先测 LIBERO-Goal 的同一初态。两个命令写出各自的 JSON 报告和 JSONL 轨迹。模型请求时长涵盖网络、排队和模型执行。下面按上文启用 prefix cache 的服务填写配置。

```bash
bash scripts/run-libero.sh --context full --max-calls 25 --max-tokens 4096 \
  --prefix-cache enabled --model-revision 3bb3181240c1289d6ff1eb8726b625e2a1b71ec8 \
  --trace runs/goal-0-28-full.jsonl \
  --output runs/goal-0-28-full.json
bash scripts/run-libero.sh --context window --max-calls 25 --max-tokens 4096 \
  --prefix-cache enabled --model-revision 3bb3181240c1289d6ff1eb8726b625e2a1b71ec8 \
  --trace runs/goal-0-28-window.jsonl \
  --output runs/goal-0-28-window.json
```

`window` 在已有 20 个完整轮次后触发。若任务更早结束，两种设置在历史保留上等价。正式测量选择能覆盖触发点的长任务并对两种配置采用同一预算。分别以 `--enable-prefix-caching` 和 `--no-enable-prefix-caching` 启动服务可构成缓存对照。每个比较使用同样的缓存预热条件，避免前一个回合把缓存留给后一个回合。上面的启动命令是单回合部署配置，官方 benchmark 的采样、预算、重复推理终止和统计协议见上游评估说明。[官方评估](https://github.com/Littleor/TurboRUA/blob/ad52e0e4eb92aebdc8c2e28c71e3942529e300df/examples/eval/README.md)

## 在 Slurm 作业中采集首批轨迹

单卡作业可在 `sbatch` 脚本中用 `srun bash scripts/run-turborua-pilot.sh` 启动服务和采集。脚本读取 Slurm 分配的 GPU，使用 `$WORK_DIR/envs/engine`、`$WORK_DIR/envs/libero`、`$WORK_DIR/envs/mesa` 和 `$WORK_DIR/models/<revision>` 下的本地权重及其 `SHA256SUMS`。项目路径默认为 `$WORK_DIR/project`，可通过 `RUA_PROJECT` 指向作业使用的源码快照。将 `SHARED` 设为共享输出根目录。

脚本依次运行 Goal full、LIBERO-10 window、Goal window、LIBERO-10 full。两个任务分别使用 task 0 的 trial 28 和 trial 43。四个回合共用一个开启前缀缓存的 vLLM 服务，上下文上限为 260,096 token，默认每轮预留 64,000 token。追加 `--fit-context` 可为四个回合启用动态预算。追加 `--recover-goal` 可单独用动态预算补跑 Goal full。

每个回合结束后，脚本将轨迹、报告、回放结果和回合前后的 vLLM 指标同步到 `$SHARED/pilot/$SLURM_JOB_ID/`。服务随作业退出。用前后两份指标中 `vllm:request_prefill_time_seconds_sum` 和 `vllm:request_decode_time_seconds_sum` 的差值统计各阶段耗时，并用相应的 `_count` 差值核对回复数。

## 在 Slurm 上提交配对基线

在 `h200-ali-01` 的 `/DATA/disk0/$USER/rua-turborua` 下准备前述环境和模型。在登录节点的仓库根目录执行 `bash scripts/submit-turborua.sh libero400`。该入口将运行代码和配置打包到共享盘的独立批次目录，打印目录和作业号。每个分片在计算节点展开快照，启动一个单卡 vLLM 服务，用同一服务顺序执行分配到的初态。M0 和 M1 各有 3 个分片，按清单序号交错分配。所有 M0 分片成功退出后，Slurm 才启动 M1。

参数 `rta40` 运行精度开发面板，依次使用原始权重及 `$WORK_DIR/models/precision-rta/{mlp4,all4}` 下已准备的模型。参数 `both` 通过 `afterok` 将 RTA40 接在 M1 后。提交脚本用文件锁串行检查同名批次，按提交时该用户在节点上已占的 GPU 数从 2 张中扣减可用并发数。RTA40 最多使用 1 张。独立提交的其他作业仍需计入项目总额。

在脚本输出的批次目录中，`bench/libero400_3gpu/<method>/shard-<index>/` 保存逐回合报告、JSONL 轨迹、回放结果和 prefill／decode 指标。`bench/rta40/` 保存精度对照。已有结果和汇总命令见[实验结果](experimental-results.md)。

## 采集与回放固定轨迹

在项目根目录使用评估环境运行以下命令。回放只依赖已录制的轨迹和 TurboRUA 的协议与窗口代码。

```bash
"$WORK_DIR/envs/libero/bin/python" -m rua_runtime.replay runs/goal-0-28-full.jsonl
"$WORK_DIR/envs/libero/bin/python" -m rua_runtime.replay runs/goal-0-28-window.jsonl
```

每次采集为 `--output` 和 `--trace` 选择两个新文件。详细记录在回合内缓存，回合结束后写入。每个观测的 `user` 保存本体状态文本和两张 PNG 的数据 URL。相同历史图像只随原始轮次写入一次。请求通过 `request_id` 连接观测、回复、动作和控制调用，`server_request_id` 来自服务端返回的 `id`。每轮的 `kept_turns` 使用从 1 开始的完整历史轮号，其余已完成轮次使用压缩文本。

| 配置或字段 | 含义 |
| --- | --- |
| `--prefix-cache`、`--model-revision`、`--chat-template-revision` | 记录实际部署配置。缓存开关由 vLLM 启动参数控制。运行时另存系统提示模板的 SHA-256。 |
| `--return-token-ids` | 服务支持时请求 token ID。相邻请求的 `previous_prompt_lcp_tokens` 只统计共同的输入 token 前缀。缓存命中量使用服务返回的 `cached_tokens`，缺失时记为 `null`。 |
| `--fit-context` | 每轮先请求本机 vLLM 的 `/tokenize`，记录多模态输入长度 `prompt_count` 和上下文上限 `context_limit`。生成预算 `effective_max_tokens` 取 `--max-tokens` 与剩余空间的较小值。空间耗尽时跳过生成，记录 `stage=context_check` 并停止回合。 |
| `--gpu-uuid` | 评估环境安装 `nvidia-ml-py` 后，可指定作业获配 GPU 的 UUID。采样线程每隔约 100 ms 读取整卡显存和利用率，写在 `episode_end.gpu_samples`。 |
| `at_s` | 相对回合开始的单调时钟秒数。`controller_dispatch` 到 `controller_return` 包含仿真步进和渲染。LIBERO 缺少的传感器曝光、控制器内部接收和完成时间记为 `null`。 |

回放按记录的窗口配置重建每次请求，校验请求体摘要、原始回复解析出的动作、派发顺序和执行步数。请求失败、输出截断、预算耗尽及仿真异常会保留停止原因。回放校验通过时退出码为 0，任务成败读取 `success`。

默认按固定输出预算请求生成。长历史回合可能因输入加预留输出超过服务端上下文上限而收到 HTTP 400。启用 `--fit-context` 后，每轮额外的分词请求耗时记为 `tokenize_s`，已计入 `model_request_s` 和观测到动作就绪的延迟。比较两种历史策略时应保持这个开关一致。

回放输出单回合内从观测就绪到动作就绪、到派发的 P50、P95、P99，采用最近秩法。`ideal_client_history_overlap_*` 逐轮扣除上一轮派发至当前观测就绪的时间与本轮客户端历史构造时间的较小值，再计算分位数和回合耗时。该估计假设提前准备零额外开销。服务端 prefill、KV 恢复和首步 logits 等价性需要引擎侧测量。
