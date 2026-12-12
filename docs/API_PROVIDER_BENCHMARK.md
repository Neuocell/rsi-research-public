# API 中转服务基准与切换 SOP

测量来源为105主机2026-12-07快照，不代表之后的实时可用性。完整原始统计已合并至 [provider_benchmark_20261207.json](../results/benchmarks/provider_benchmark_20261207.json)，脱敏后扫描必须为0秘密。原有 `scripts/test_api_provider.py` 保持原样。

| provider | 地址 | 定位 | /models |
|---|---|---|---|
| provider_a | https://api.provider-a.example/v1 | 下一轮 primary | 200；8个模型，0.622s |
| provider_c | https://api.provider-c.example/v1 | fallback_1；当前scaled仍使用 | 200；11个模型，1.680s |
| provider_b | https://api.provider-b.example/v1 | fallback_2_degraded，禁自动回退 | 200；25个模型，1.363s，但completion两模型503 |

## 完整已测模型对比

单位秒；顺序请求n=5，stream n=2，burst为4并发各1请求。TTFT为两次流式首文本时间的均值；支持仅指该次completion实测成功。

| provider / model | 顺序成功 | p50 | mean | max | stream成功 / TTFT | 4并发成功 | burst wall / mean / max |
|---|---|---|---|---|---|---|---|
| provider_a / gpt-6-sol | 5/5 | 2.279 | 2.352 | 2.678 | 2/2 / 2.013 | 4/4 | 2.117 / 2.014 / 2.113 |
| provider_a / gpt-6.2-sol | 5/5 | 2.261 | 2.387 | 3.488 | 2/2 / 2.108 | 4/4 | 2.539 / 1.992 / 2.536 |
| provider_a / gpt-6.1-sol | 5/5 | 2.679 | 2.556 | 2.829 | 2/2 / 1.960 | 4/4 | 2.676 / 2.341 / 2.675 |
| provider_c / gpt-6-sol | 5/5 | 2.943 | 2.867 | 3.215 | 2/2 / 2.917 | 4/4 | 3.969 / 3.289 / 3.966 |
| provider_c / gpt-6.2-sol | 5/5 | 2.762 | 3.219 | 5.420 | 2/2 / 2.667 | 4/4 | 2.557 / 2.419 / 2.556 |
| provider_b / gpt-6-sol | 首次503 | — | — | — | 未运行 | 未运行 | 首次失败6.761s |
| provider_b / gpt-6.2-sol | 首次503 | — | — | — | 未运行 | 未运行 | 首次失败0.457s |

provider_a 的 gpt-5.4、gpt-5.2、gpt-5、gpt-4o-mini 均返回404（首次分别0.566、0.534、0.556、0.561s），不能配置为可用回退模型。provider_a列出的8个模型是codex-auto-review、gpt-5.6-sol、gpt-5.6-terra、gpt-6-astra、gpt-6-sol、gpt-6.1-sol、gpt-6.2-astra、gpt-6.2-sol；列表存在不等于completion经过实测。其余两站完整列表保留在JSON中，provider_b就是“列得出模型但调用失败”的反例。

## 压力、缓存和解释

provider_a额外12-call测试使用 **4 worker、12个请求**，不是12并发：12/12成功，wall=7.497s，mean=2.185s，p50=2.114s，max=2.996s。长上下文Terminus-like请求3/3成功，延迟3.367/2.966/3.526s，每次prompt=3165 tokens，第二、三次返回cached_tokens=3162（3162/3165≈99.91%），completion分别74/68/79。首轮未返回缓存细分，不能把未返回字段解释为精确0。

在当前短请求样本中，provider_a 的 gpt-6-sol 顺序均值较provider_c低约18%，流式TTFT低约31%；gpt-6.2-sol的burst wall基本相同。不同provider可能计入额外prompt token，短JSON探针与真实长轨迹也不同，因此这不等于整场RRSI加速18%，也不能证明同名模型质量相同。provider_c/provider_b没有这组12-call与长上下文压力数据，不能填成0或推定相同性能。缓存报告只证明接口返还计数，不证明计费优惠。

## 切换和回退

**不得中断正在运行的 `run_scaled_comparison.py`。先让 Step 4 OOD 完成并登记，再为后续新实验切换。** 当前runner在自身Python源码中读取凭据并重设provider_c URL，单纯改外层shell不会覆盖该逻辑；不能为了切换就地修改在跑代码。新实验需要独立runner版本移除内部硬编码provider覆盖，提交该变更后再启动。

105上由用户在仓库外编辑 `~/.config/rrsi/providers.env`，设置 PROVIDER_A_API_KEY、PROVIDER_C_API_KEY，按 `.env.example` 给出URL；不在命令历史、聊天或Git中粘贴密钥：

```bash
chmod 600 ~/.config/rrsi/providers.env
source scripts/use_provider.sh provider_a
python scripts/test_api_provider.py --name provider_a_preflight --base-url "$OPENAI_BASE_URL" --models gpt-6-sol,gpt-6.2-sol --seq-runs 5 --concurrency 4 --out /tmp/provider_a_preflight.json
```

检查exit code之外，还须检查每个 `model_probes` 的supported、sequential/streaming/concurrent成功数；现有探针即使completion失败也可能退出0。短请求失败、持续429/5xx或超时后，停止新实验启动，明确切换：

```bash
source scripts/use_provider.sh provider_c
python scripts/test_api_provider.py --name provider_c_preflight --base-url "$OPENAI_BASE_URL" --models gpt-6-sol,gpt-6.2-sol --seq-runs 5 --concurrency 4 --out /tmp/provider_c_preflight.json
```

`source ... provider_a --fallback` 仅在主站凭据为空且备站凭据存在时回退，不自动判断网络健康；输出实际选择的站点名，不输出密钥。若两者均不可用则退出并保持既有exports，不能把旧密钥配到新URL。provider_b只有重新探活成功、明确人工选择后才可使用；helper有意不支持自动切入degraded provider。运行中不得悄悄切provider污染同一对照，任何必要切换要登记新的实验或明确分段记录。

## 8 并发与 12 并发评估（2026-12-07 105 实测）

### 1. API 侧（`provider_a / gpt-6-sol` 从 `remote-runner` 实测）

| 压测项 | 并发度 | 请求数 | 成功率 | Wall | p50 | mean | p95 / max | 说明 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 短 JSON 持续突刺 | 8 | 24 | **24/24 (100%)** | 14.339s | 3.436s | 3.682s | 6.389s / 7.307s | 0 个 429/5xx |
| 长上下文 Terminus-like (~3.2k tok) | 8 | 8 | **8/8 (100%)** | 8.360s | 4.960s | 5.235s | 8.353s / 8.353s | 5/8 命中 prompt cache |
| 更高并发裕量探针 | 12 | 16 | **16/16 (100%)** | 26.606s | **23.744s** | **18.030s** | 24.676s / 25.963s | 零报错但上游明显排队（延迟激增 4.5–6x） |

结论：**API 侧 `c=8` 是最佳甜点**，无限流报错且延迟健康；超过 8 到 12 会触发上游排队导致单步延迟大涨。

### 2. 105 宿主机侧（Harbor `n=8` 资源瓶颈审计）

截至 2026-12-07 21:20（运行中 `n=4` OOD 期间读快照）：
- **CPU / 内存充裕**：128 核（负载 `16.2`），503 GiB 内存（可用 `229 GiB`，单容器常驻 50–350 MiB），**不会**成为 `n=8` 瓶颈。
- **真正会导致 `n=8` 大范围报错的两大瓶颈**：
  1. **`/var`（`/var/lib/docker` 所在分区）仅剩 `12 GiB`（269G / 296G，96% 满）**：单个重型任务容器可写层可达 `0.5–1.2 GiB`（如 `caffe-cifar-10` 1.16 GB、`adaptive-rejection-sampler` 1.03 GB），8 并发峰值可写层极易打满剩余 12 GiB，诱发 `ENOSPC` / `RuntimeError` 或触发 `guard_disk.sh` 中途清理镜像。
     - 原因定位：90 个历史已退出 TB2.1 容器占 **`17.55 GiB`** 可回收；另有 `/var/tmp` 占 `147 GiB`（均为 `researcher` 旧项目目录，清理前须人工核对）。
  2. **Docker 默认 bridge 网络 31 子网硬上限（全机共享）**：每个 Harbor 容器占 1 个 bridge 网络。当前仅 `7/31`，但历史日志中其他用户/遗留网络曾占到 `21/31`（仅剩 10 个子网），若他人在跑重任务时强开 `n=8` 极易触发 `could not find an available, non-overlapping IPv4 address pool`。

### 3. 开启 `n=8` 的安全前提与灰度验证方案

1. **禁止在当前 Step 4 OOD 运行期间叠加启动 `n=8` 测试**（会形成 4+8=12 容器，直接打爆 `/var` 12 GiB）。
2. Step 4 完成后，先执行**前置清理**（仅清理已退出容器，不动他人运行容器与 TB2.1 镜像）：`docker container prune -f`（立释 ~17.55 GiB，使 `/var` 可用空间升至 ~30 GiB）+ `docker network prune -f`（确认已用网络 `< 16/31`）。
3. 启动前先跑 **8 题重型金丝雀压测（`k=1`, `n=8`, 含 `caffe-cifar-10` / `adaptive-rejection-sampler` / `build-pmars` / `build-cython-ext` 等重容器）**，确认 `/var` 剩余 > 15 GiB、0 个 `ENOSPC` / 网络池错误 / API 429 后，再在新一轮正式实验中使用 `n=8`（或保守动态上限 `min(8, max(2, 28 - active_networks))`）。
