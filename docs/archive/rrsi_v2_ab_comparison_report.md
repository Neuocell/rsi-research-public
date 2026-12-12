# Vanilla RRSI vs RRSI-v2 小规模端到端对照实验报告

> **开发分支**：`feat/rrsi-v2`（worktree：`<REMOTE_WORKSPACE>/rrsi-v2`，最新 commit `4a73e91`，20/20 单元测试通过）  
> **对照设定**：8 道本地已缓存 Terminal-Bench 2.1 任务（5 边界/易回归题 + 3 饱和哨兵题） × `k=2`（16 trials/满评） × **2 轮进化**，策略与搜索模型均为 `openai/gpt-6-sol`，两组从完全一致的共享基线出发（`S = 0.8125` [13/16]，`C = 294,472`）。

---

## 一、核心指标总览（Arm A: Vanilla RRSI vs Arm B: RRSI-v2）

| 指标 | Arm A：Vanilla RRSI（2 轮） | Arm B：RRSI-v2 初版（2 轮） | 差异与解读 |
| :--- | :---: | :---: | :--- |
| **共享基线 ($S_0$ / $C_0$)** | `0.8125` (13/16) / `294,472` | `0.8125` (13/16) / `294,472` | 完全一致 |
| **最终得分 ($S_2$)** | **`0.9375` (15/16, `+12.5%`)** | `0.8125` (13/16, `+0.0%`) | Vanilla 在 Round 0 通过 `r0B` 晋级；RRSI-v2 因初版 Challenger 阈值过严误杀了 `r0A`/`r1A`（详见第三节根因） |
| **最终均值 Token ($C_2$)** | `363,279` (`+23.4%`) | `294,472` (`+0.0%`) | Vanilla 晋级以 +23.4% token 为代价 |
| **生成提案总数** | 4 个（2 轮 × 2） | **8 个（2 轮 × 4，2.0×）** | 宽生成并行起草每轮仅耗时 ~2–3 分钟 |
| **实际改动文件分布** | `terminus-json-plain.txt` + `tmux_session.py` | `terminus-json-plain.txt` (2) + `tmux_session.py` (6) | 发现上游 `adapter.py` 将 `tmux_session.py` 误标为 `prompt` 的 Bug（已修复） |
| **Terminal-Bench Rollout 消耗** | **72 次**（64 eval + 8 smoke） | **24 次**（24 eval + 0 smoke） | **RRSI-v2 节省 66.7% Rollout**（且 Stage 2 100% 复用 Stage 1 trial，零浪费） |
| **2 轮总墙钟时间** | **4h 06m** (`14,793s`) | **3h 15m** (`11,697s`) | **提速 21%**（其中 Round 0 全程仅 **110.6s**，Round 1 分析缓存命中 **0s**） |
| **零 Rollout 拦截真实 Bug** | 0 次 | **1 次（`r0D` 的 `rfind("")` Bug，9s 拦下）** | 校准 Critic 硬安全门控实战生效（`reg=1`） |
| **跨轮自修正（Meta-Evolver）** | 无（Round 1 再次生成 2 个无效 `prompt` 全拒） | **自动诊断 `tmux` 截断导致 +22%–64% token 膨胀并写入护栏** | SIM + Meta-Reflection 外层闭环跑通 |

---

## 二、逐轮演化与逐题明细

### 2.1 Arm A（Vanilla RRSI）
- **Round 0**（2h15m，36 rollouts）：`r0A`（`prompt`, `S=0.8750`, `-17.7%` tok）惜败；`r0B`（`prompt` 构建前依赖预检 + `tmux_session.py` 输出增量修改，**`S=0.9375` [15/16], `C=363,279` [+23.4%]**）晋级。
- **Round 1**（1h51m，36 rollouts）：`r1A`（`S=0.9375`, `+1.3%` tok）与 `r1B`（`S=0.8125`, `-6.9%` tok）全部被拒。

### 2.2 Arm B（RRSI-v2）
- **Round 0**（**110.6s，0 次 Terminal-Bench rollout**）：
  - 并行生成 4 个候选（`r0A..r0D`）；
  - **校准 Critic** 9 秒内零 rollout 精准捕获 `r0D` 的真实代码 Bug（首次捕获为空时 `str.rfind("")` 返回末尾导致吞掉首屏输出，`reg=1` 直接淘汰）；
  - **CaT 负样本探针**（`cat_orders_csv_to_json`）将 `r0A`（`1.85x`）、`r0B`（`2.12x`）、`r0C`（`1.86x`）全部拦下（暴露出一个关键工程 Bug：见下节）；
  - **Meta-Evolver** 自动更新 `meta_guidance.md` 指出“本轮未向评估推进是瓶颈，下轮优先推进多样候选进入实测”。
- **Round 1**（3h12m，**24 次 Terminal-Bench rollout**）：
  - **分析缓存命中**（`cache HIT`，0s 跳过 Digester/Analyst）；
  - CaT 探针拦下 `r1A`（`1.77x`，5 turns），放行 `r1C`（`1.41x`）、`r1B`（`1.01x`）、`r1D`（`2.37x`）；
  - **Stage 1（Task-CoEvolve 4/8 题 × `k=1` = 12 trials）**：
    - `r1C`：**`S_anchored = 1.0000` (`dS = +0.1875`)**，`target_hits = 1/1`，`sent_reg = 0` → 晋级 Stage 2；
    - `r1B`（`dS = -0.0625`）与 `r1D`（`dS = -0.0625, dC = +43.2%`）被精准剪枝，直接省掉 24 次 rollout！
  - **Stage 2（零浪费复用 4 个 Stage-1 trial + 仅补跑 12 个 trial）**：
    - `r1C` 最终 `S = 0.8125`（13/16，含 1 次 infra missing），`C = 482,164`（`+63.7%`），因成本规则未通过而拒绝；
    - **Meta-Evolver** 随即自动诊断出“终端输出裁剪方案导致成本飙升 +22%–64% 且表现不稳定，禁止继续提交同类裁剪补丁”。

### 2.3 逐题得分与 Token 对比（`Base` vs `Vanilla r0B` vs `RRSI-v2 r1C`）

| 任务 | Base | Vanilla `r0B` | RRSI-v2 `r1C` | Base Tok | Vanilla Tok | RRSI-v2 `r1C` Tok |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `compile-compcert` | `[0, 1]` | **`[1, 1]`** | **`[1, 1]`** | 2,563k | 1,940k | 2,212k |
| `configure-git-webserver` | `[1, 0]` | **`[1, 1]`** | **`[1, 1]`** | 247k | 196k | **167k** |
| `pytorch-model-cli` | `[0, 1]` | **`[1, 1]`** | `[1, 0]` | 166k | 174k | **866k** ⚠️ |
| `nginx-request-logging` | `[1, 1]` | `[1, 0]` | `[1, 0]` | 36k | 36k | 35k |
| `schemelike-metacircular-eval` | `[1, 1]` | `[1, 1]` | `[0, 1]` (1 missing) | 256k | 225k | 220k |
| `fix-git` | `[1, 1]` | `[1, 1]` | `[1, 1]` | 76k | 107k | 121k |
| `regex-log` | `[1, 1]` | `[1, 1]` | `[1, 1]` | 15k | 12k | 29k |
| `sparql-university` | `[1, 1]` | `[1, 1]` | `[1, 1]` | 43k | 52k | 45k |

> 可以清晰看到：`r1C` 同样修好了 `compile-compcert` 与 `configure-git-webserver`（且后者省了 32% token），失败完全是因为它在 `tmux_session.py` 中对无新输出返回 `"No new terminal output."` 引发 `pytorch-model-cli` 轮询空转（Token 飙升至 866k）+ 1 次 infra missing 未重试。

---

## 三、实战对比暴露并已立即修复的 3 个关键问题（已提交 `4a73e91`）

本次真机 A/B 对比的最大价值在于暴露了离线模拟根本测不出的 **3 个工程缺陷**，均已在 `feat/rrsi-v2`（commit `4a73e91`）完成修复并通过 **20/20 单元测试**：

1. **修复 CaT 负样本探针把 Python 代码 diff 注入系统提示词 + 阈值过严误杀 `r0A/r1A`**：
   - *原问题*：初版将 `diff.patch` 中所有 `+` 行直接喂进 `probe_patch_on_trap` 的 prompt，导致改 Python 代码（`tmux_session.py`）的候选把原始代码塞进了提示词，且 `1.65x` 硬阈值在仅 3 轮的微任务上过于敏感，直接误杀了与 Vanilla 冠军 `r0B` 同思路的构建预检提示 `r0A`/`r1A`。
   - *v2.1 修复（`rrsi/loop.py`）*：仅提取 `templates/*.txt` 中的纯提示词增量进入 prompt 探针（纯代码改动自动跳过 prompt 探针）；并将探针改为 **软排序惩罚 + 仅在失败或极端膨胀（`>=2.5x`）时硬淘汰**，杜绝“整轮 0 候选进入 Stage 1”。
2. **修复上游 `domains/coding/adapter.py` 组件标注漏掉 `tmux_session.py`**：
   - *原问题*：`r0B..r1D` 中有 6 个候选真实修改了 `tmux_session.py`，但 `output_plumbing` 正则未覆盖该文件导致全部被回退标成 `prompt`，直接污染了 SIM 统计与 `novelty` 判定。
   - *v2.1 修复（`domains/coding/adapter.py` + 新增回归单测）*：在 `output_plumbing` 中补齐 `tmux_session`、`capture_pane`、`_find_new_content`、`get_incremental_output`。
3. **修复 Stage 2 确认评测缺少 infra-missing 重试保护**：
   - *原问题*：`r1C` 在 Stage 2 遇到 1 次 infra missing 未重试（而 Vanilla `_evaluate` 有 1 次重试机会），直接白丢 1/16（6.25%）。
   - *v2.1 修复（`rrsi/loop.py`）*：在 `_stage2_confirm_reuse` 中为 `s2_rem` 与 `s2_ext` 补齐缺失 trial 自动重试一次的逻辑。

---

## 四、`feat/rrsi-v2` 分支变更清单

```text
4a73e91 v2.1 fixes from A/B comparison: prompt-only CaT trap, tmux output_plumbing signal, Stage-2 retry
141c0f1 Use raw_decode fallback in challenger.py for multi-JSON LLM replies
9673542 Implement RRSI-v2: SIM, Task-CoEvolve funnel, Portfolio, Calibrated Critic, Challenger, Meta-Evolver
3be07b9 Score agent-held dpkg locks as terminal coding failures  (main)
```

- **路径**：`remote-runner:<REMOTE_WORKSPACE>/rrsi-v2`（原 `<REMOTE_WORKSPACE>/rrsi` 及其 `main`、`evolve/coding`、`runs/coding` 保持 100% 完整未动）
- **单测状态**：`PYTHONPATH=. pytest -v` → **20 passed in 0.27s**
- **原始对照数据**：`<REMOTE_WORKSPACE>/rrsi-v2/runs_cmp/comparison_summary.json` 及 `vanilla/`、`v2/` 完整日志与 diff
