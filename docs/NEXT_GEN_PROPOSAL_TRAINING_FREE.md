# 面向闭源模型的无训练（Training-Free）下一代 RSI 改进提案：`Prism-RSI`

> 版本：v1.0 · 日期：2026-12-08 · 仓库：`<LOCAL_REPO>`  
> 约束条件：**闭源策略模型（如 `gpt-6-sol` / `gpt-6.2-sol`）、完全 Training-Free（不做长程 RL 权重训练）、兼容 105 服务器 Harbor / Terminal-Bench 2.1 与后续固定基线评测协议**。  
> 实证底座：基于我们在 `remote-runner` 上刚跑完的 `scaled_49evolve_32ood` 双臂 5 轮进化 + 32 题 Disjoint OOD 盲测逐题归因结果。

---

## 一、从实证结果切入：现有 Training-Free RSI 到底卡在哪里？

在 `scaled_49evolve_32ood`（49 题分层 Evolve `k=2` × 5 轮 + 32 题完全互斥 Disjoint OOD `k=1`）中，我们得到了一个**非常反直觉、却极具论文穿透力的实证格局**：

| 对比臂 | 49 题 Evolve (`k=2`, 98 trials) | 5 轮总 Rollout / 耗时 | **32 题 Disjoint OOD (`k=1`)** | **OOD Token 均值 `C` / 逐题中位数 ΔC** | OOD 相对 Base 翻转结构（Gain / Loss） |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Shared Base (`25ef34c`)** | `77/98` (`78.57%`) | — | **`21/32` (`65.62%`)** (`missing=0`) | `329,711` / `0%` | 基线 |
| **Arm A: Vanilla RRSI (`c92c6d6`)** | **`82/98` (`83.67%`, `+5.10%`)** | `1,000` / `32.64h` | **`24/32` (`75.00%`)** (`missing=1`*) | `408,736` (`+24.0%`) / **`-20.77%`** | **`+6 / -3`**（含 `compile-compcert` 缺测） |
| **Arm B: RRSI-v2.2 (`e67496d`)** | `79/98` (`80.61%`, `+2.04%`) | **`564` (`-43.6%`) / `19.22h` (`-41.1%`)** | **`24/32` (`75.00%`)** (`missing=0`) | **`308,326` (`-6.5%`)** / `+15.61%` | **`+8 / -5`** |
| **Oracle 并集 (`v2.2 ∪ Vanilla`)** | — | — | **`27/32` (`84.38%`, `+18.75%`)** | — | 仅 5 题未解 |
| **Oracle 并集 (`Base ∪ v2.2 ∪ Vanilla`)** | — | — | **`29/32` (`90.62%`, `+25.00%`)** | — | **仅 3/32 题全败！** |

*(\*注：Vanilla 在 `compile-compcert` 上 3 次重型修复均触发 `harbor rc=130 / CancelledError` 导致 `missing=1`，有效题通过率为 `24/31 = 77.4%`，`Base` 在该题通过。)*

这组数据直接暴露了现有单轨全局 Harness RSI（RRSI、Meta-Harness、Self-Harness、ELITE）的 **三大结构性病理**：

### 病理 1：静默回归震荡（Silent Regression Churn）与“静态全局补丁干扰”
- 表面上看，两条臂在 OOD 上都只“净涨了 `+3` 题”（`21 → 24`）；但拆开逐题表后发现，这根本不是单调递增，而是剧烈的**拆东墙补西墙**：
  - **v2.2**：救活 **8 题**（含 `protein-assembly`、`mcmc-sampling-stan` 从超时 1.87M 降到 759k 通过），却打坏了 **5 题**（`mteb-retrieve`、`hf-model-inference` 超时、`extract-moves-from-video`、`torch-tensor-parallelism`、`compile-compcert`）。
  - **Vanilla**：救活 **6 题**，却也打坏了 **3 题**（`torch-tensor-parallelism`、`regex-chess` 暴涨到 1.37M 失败、`compile-compcert`）。
  - **最讽刺的证据**：`torch-tensor-parallelism` 这道题，原始 `Base` 仅用 **`25k` tokens** 干净利落地通过，结果**两个进化后的 Harness 全都把它改挂了**！
- **深层 Insight**：`Base ∪ v2.2 ∪ Vanilla` 在 32 题 OOD 上高达 **`29/32 (90.62%)`**！这证明**闭源模型的底层能力早已远高于 75%**——真正卡住上限的不是模型权重，而是**“把单一静态全局补丁强行广播给所有任务”造成的结构性干扰（Global Patch Interference）**。

### 病理 2：Token 分布双峰化（Mean–Median Bimodality）
- **Vanilla** 在 OOD 上逐题中位数 Token 降了 **`-20.77%`**（大多数正常任务变省），但**均值暴涨 `+24.0%`**（`330k → 409k`）——因为少数失配任务发生长尾失控（`mteb-leaderboard` 飙到 `2.23M`、`extract-moves-from-video` `2.05M`、`regex-chess` `1.37M`）。
- **v2.2** 恰好相反：均值降了 **`-6.5%`**（压住了极端长尾），但逐题中位数却涨了 **`+15.61%`**——因为全局常驻的工具定义与 Prompt 契约给每一道原本简单的题强行加了固定税（Overhead Tax）。

### 病理 3：廉价筛选漏斗对“通用底层补丁”的系统性盲区（Scope-Blind Pruning）
- v2.2 的 Stage-1 `k=1` 靶向漏斗确实实打实省下了 **`43.6%` Rollout 与 `41.1%` 墙钟时间**，却因为按少数“声明靶向题”打分，天然偏好“局部单题强信号”的专精工具（如 `FieldContractTool`），而误剪了“每题弱增益、但全局均值高收益”的底层 I/O 补丁（如 Vanilla `r2A` 的 `tmux` 前缀差分 + 30/65 截断）。

---

## 二、核心方案设计：`Prism-RSI`（可组合、条件激活、反事实门控的因果自进化框架）

> **一句话定位**：把 Agent Harness 从“单体全局补丁的标量爬山”升级为 **“共享零回归主干（Zero-Regression Trunk）+ 运行时条件激活模块库（Conditionally-Activated Skill/Guard Modules）+ 因果翻转归因记忆（Causal-SIM）+ 反事实/合并低成本验证”** 的无训练递归自进化系统。

```mermaid
flowchart TD
    T["历史轨迹库 + 失败签名聚类"] --> P["多角色并行 Proposer<br/>(产生产物: 代码补丁 + 作用域类型 + 触发谓词 π_m)"]
    SIM["Causal-SIM 因果翻转记忆<br/>(正/负翻转归因 + 回归窄化学习)"] <--> P
    P --> S0["Stage 0: 零容器离线反事实验证 (~5s)<br/>1) I/O与截断补丁: 确定性全量日志回放<br/>2) 策略/工具补丁: 单步反事实重放"]
    S0 --> SYN["Stage 1: ELITE 式机制互补合并<br/>(正交打包 / 冲突消解 / Critic 语义审计)"]
    SYN --> GATE["Stage 2: 作用域感知分级确认 + 单调非退化门控<br/>Trunk 走分层全量确认 | Conditional 走触发切片 + Sentinel"]
    GATE -->|"存在 +G/-L 震荡补丁"| NARROW["Patch-to-Guard 谓词窄化闭环<br/>(不直接丢弃, 而是收紧激活条件消除 -L 回归!)"]
    NARROW --> S0
    GATE -->|"通过非退化验收"| ARCH["Prism 运行时架构<br/>Tier-0 共享主干 + Tier-1 运行时按状态条件激活模块 + 失控熔断器"]
```

### 创新支柱 1：从“单体全局补丁”到“运行时状态驱动的条件激活模块（State-Conditional Composable Harness）”
> **超越 `MoB (2609.37834)` 与 `RRSI (2609.24972)` 的核心卖点**

现有 `MoB` 是在任务开始前（$t=0$）用 Router 把题目静态路由到某一条完整分支（分支之间互斥，无法同时享用两条分支的优点）；`RRSI` 则是把所有补丁无条件永久叠加到全局。

**`Prism-RSI` 的设计**：把每一次进化改动封装为**带激活谓词与回退保护的一等模块化单元**：
$$m = \big(\Delta_{\text{code}},\ \tau \in \{\text{Trunk}, \text{Conditional}\},\ \pi_m(x, s_t),\ g_{\text{fallback}}\big)$$
1. **Tier-0 共享主干（Universal Trunk）**：仅收录经严格检验的**底层无副作用不变量修复**（如 `tmux_session.py` 前缀安全增量提取），对所有任务默认生效。
2. **Tier-1 运行时条件模块（Zero-Tax Conditional Modules）**：工具扩展、Prompt 策略、截断策略、领域脚手架**默认休眠（0 额外 Prompt Token、0 工具 Schema 税）**，仅当任务特征 $x$ 或**实时轨迹状态 $s_t$** 满足显式轻量谓词 $\pi_m(x, s_t) = 1$ 时才**中途热激活**：
   - 例如：`output_bytes > 10KB` 且检测到编译/栈回溯模式 $\Rightarrow$ 热激活 **30/65 尾偏截断**；
   - 例如：检测到多次输出校验/字段契约报错或 Stan/科研脚本报错 $\Rightarrow$ 热激活 **Contract/Schema 核验模块**；
   - 例如：对于像 `torch-tensor-parallelism`（25k tokens 一次过）这类简单顺畅的任务，**全程零模块激活**，彻底守住 `Base` 的干净通过率与低成本！
3. **内置 Token 尾爆熔断器（Trajectory Escalation & Circuit-Breaker）**：监控连续无进展轮次与 Token 增长斜率，出现长尾失控（如 `mteb-leaderboard` 2.23M 场景）时自动触发上下文重整/策略降级或状态回滚，直接同时治好 **Vanilla 的均值暴涨** 与 **v2.2 的中位数加税**。

> **为什么这个设计既“Fancy”又极其扎实？**  
> 它把静态的 Prompt/Code 进化升维为 **“可执行策略图（Executable Policy-Conditioned Harness）”**，在理论上直接解释并逼近我们在 32 题 OOD 上观测到的 **`29/32 (90.6%)` 条件组合上界**，且不需要训练任何 Router 权重（谓词本身是可解释、可静态检查的轻量规则/状态机或零样本分类器）。

---

### 创新支柱 2：Patch-to-Guard 回归窄化闭环（把 `+6/-3` 噪声补丁“提纯”为 `+6/0` 单调模块）
> **完全原创的高 Insight 机制，直击 Silent Regression Churn！**

在现有所有 RSI 方法（RRSI、Meta-Harness、AutoSaddler、ELITE）中，一个候选补丁如果表现为 `+8/-5` 或 `+6/-3`，算法只有两个粗暴选项：**要么整体接受（吞下 3–5 题回归），要么整体拒绝（白白扔掉 6–8 题有效修复）**。

**`Prism-RSI` 的第三条路 — 谓词反事实窄化（Predicate Narrowing / Refinement）**：
1. 在候选评测后，将结果拆分为**正翻转集 $\mathcal{T}^+$**（Fail→Pass）、**负翻转集 $\mathcal{T}^-$**（Pass→Fail）与**Token 暴涨集 $\mathcal{T}^{\text{blowup}}$**；
2. 当一个补丁 $|\mathcal{T}^+| \ge 2$ 但存在非空回归 $|\mathcal{T}^-| \ge 1$ 时，**不丢弃该代码补丁**，而是触发 **Guard Synthesizer** 对比 $\mathcal{T}^+$ 与 $\mathcal{T}^-$ 的任务特征与触发步轨迹，自动合成/收紧激活谓词 $\pi_m'$，使其满足：
   $$\forall \tau \in \mathcal{T}^+:\ \pi_m'(\tau) = 1 \quad \land \quad \forall \tau \in \mathcal{T}^- \cup \mathcal{T}^{\text{blowup}}:\ \pi_m'(\tau) = 0$$
3. **零重跑或极低成本复验**：只需在 $\mathcal{T}^-$ 与少量 $\mathcal{T}^+$ 上复核谓词触发行为，即可把高震荡全局补丁转化为**近似单调非退化（Monotonic Non-Regressing）**的条件模块！

---

### 创新支柱 3：Scope-Aware 反事实回放 + ELITE 互补合并（兼得“省 50%+ 算力”与“零漏杀通用补丁”）
> **精准融合 `ELITE (2611.21056)` + 我们已验证的 `exp1c_turn_replay` + 作用域感知确认**

针对“v2.2 漏杀通用底层补丁”与“Vanilla 烧 1,000 Rollouts”的两难，构建三层渐进漏斗：
1. **Stage 0 — 零容器离线反事实验证（< 10 秒，0 Docker，近 0 成本）**：
   - **I/O / 截断 / 上下文管理类补丁（`output_plumbing`, `config`, `context_mgmt`）**：直接把候选函数跑在已落盘的全部 49 题原始 tmux 面板日志上，**100% 确定性地**计算：信息保留率（关键错误行/退出码是否仍可见）、去重节省字节数、是否误截断（如直接秒杀 Vanilla `r2A` 初版 30/30 截断 Bug！）。
   - **Prompt / 工具 / 控制流类补丁**：在失败轨迹的关键分叉步（Critical Divergence Turn）执行单步 LLM 反事实重放（`replay_turn`），验证动作分布是否朝正确修复方向偏移。
2. **Stage 1 — ELITE 式机制互补合并（Explore-then-Integrate）**：
   - 并行生成 4–6 个不同组件/失败模式的轻量提案，先用静态 AST/单测 + Stage 0 轨迹特征做**正交性/冲突矩阵分析**；
   - 将**互不冲突且覆盖互补失败簇**的 2–3 个改动先合成为 **1–2 个高密度候选包**，再送入真实 Docker 评测——把每轮“评 4 个单薄候选”变成“评 1–2 个高胜率组合包”。
3. **Stage 2 — 作用域分流确认 + 防 Winner's Curse 统计门控**：
   - **Conditional 模块**：仅在满足 $\pi_m = 1$ 的触发任务子集 + 固定回归哨兵集（Sentinel）上做真实 Harbor 评测（算力仅全量的 20–35%）；
   - **Trunk 补丁**：强制保留**独立分层全量确认名额**（绝不被靶向漏斗误杀），且采用 **配对非退化检验（Paired Flip Gate）+ 延迟确认（Split-Confirmation / Incumbent Re-verification）**，彻底消除单次噪声高估导致的 `r2–r4` 锁死。

---

### 创新支柱 4：Causal-SIM 因果翻转记忆 + `Waiting for Gödel` 严格元能力评测
> **直接对标 `SIM / CRSI (2611.18856)` 与 `Waiting for Gödel (2612.06167)`，拉满论文审稿防御力**

1. **从文本账本升级到因果翻转图（Causal-SIM）**：
   - 不只存 Google SIM 的文本动机与总分，而是存结构化四元组 `(patch_mechanism, trigger_predicate, per_task_flip_vector, token_tail_impact)`；
   - 跨模型迁移（例如用 `provider_a` 从 `gpt-6-sol` 迁移到 `gpt-6.2-sol` / `gpt-6-astra`）时，无需从头搜索代码，只需做**极低成本的激活谓词重标定（Predicate Recalibration）**，把跨模型适配压缩到 1–2 轮内！
2. **引入 `Fixed-Target Editor Advantage` 作为核心消融指标**：
   - 主动回应 2026 年 12 月最新批判论文 *Waiting for Gödel*：固定初始 Harness $H_0$，在相同 Token/Rollout 预算下对比「裸 Proposer」与「携带 Causal-SIM + Patch-to-Guard 的 Proposer」的**有效非退化补丁产出率、单位 OOD 增益消耗 Rollouts、以及 Churn Ratio ($|\mathcal{T}^-|/|\mathcal{T}^+|$)**，用硬数据证明系统真正实现了 **Improving at Improving**。

---

## 三、如何与现有基线、105 现状及最新文献拉开差距？

| 维度 | Vanilla RRSI (`2609.24972`) | Meta-Harness (`2603.28052`) | MoB (`2609.37834`) | SIM (`2611.18856`) | ELITE (`2611.21056`) | **`Prism-RSI`（本提案）** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 是否 Training-Free（适配闭源模型） | ✅ | ✅ | ✅ | ✅ | ✅ | **✅** |
| 解决单补丁静默回归震荡（Churn） | ❌ | ❌ | 部分（静态分枝） | 部分（靠记忆重改） | ❌ | **✅（条件激活 + Patch-to-Guard 窄化）** |
| 同一任务可叠加多个正交改进 | ✅（但有全局干扰） | ✅（但有全局干扰） | ❌（单分支互斥） | ✅ | ✅ | **✅（Trunk + 多条件模块按需组合）** |
| 零成本筛选 + 防误剪通用 I/O 补丁 | ❌（全量极贵） | ❌ | ❌ | ❌ | 激进（零评风险） | **✅（离线全量日志反事实 + 作用域分流）** |
| 治本 Token 均值/中位数双峰失衡 | ❌ | ❌ | ❌ | ❌ | ❌ | **✅（休眠零税 + 尾爆熔断器）** |
| 正面回应 `Waiting for Gödel` | ❌ | ❌ | ❌ | ❌ | ❌ | **✅（内置 Editor Advantage 协议）** |

---

## 四、等待 105 基线固定后的分阶段验证路线（低成本、快见效）

考虑到 105 那边目前正在修复并固定最终的进化与评估基线，建议按 **“先离线/零风险验证核心假设 → 再小成本端到端打通 → 最后在固定新基线上跑正式多基线大榜”** 的 3 步推进（全程使用 `provider_a` + 清理 `/var` 后的 `n=8` 并发，预计单轮耗时比此前降 **~50%–60%**）：

### Phase 1（1–2 天，极低成本）：核心假设可行性验证（Offline + 32 题 OOD 组合实证）
1. **实验 P1-A（零 Docker 成本）**：把已有 `r2A`（`c92c6d6`）与 `r2A_init`（错误 30/30 初版）以及历史 10 个候选，投入 **Stage 0 离线全量日志确定性回放器**，验证能否在 `<5 秒` 内 100% 识别有效 I/O 修复并秒杀错误截断补丁。
2. **实验 P1-B（低成本关键 Proof-of-Concept）**：不重新跑 5 轮进化，直接将现有 `Base`、`r2A (tmux+30/65)` 与 `v2.2 (FieldContractTool)` 封装为 **Prism 条件激活原型**（加简单状态触发谓词 + 尾爆熔断），在固定后的 OOD 基准上做 1 次盲测——验证**条件组合本身能否把 OOD 从 `24/32 (75%)` 推向 `27–28/32 (84–88%)` 且同时降低均值与中位数 Token**！
   - *一旦 P1-B 成立，整篇论文的核心故事线就立住了！*

### Phase 2（3–5 天，中成本）：在固定新基线上实现 `Prism-RSI v1` 并做 4 臂消融
待 105 固定新基线协议后，在 `<LOCAL_REPO>` 登记全新独立轨道（绝不与旧轨道混榜），运行标准化 4 臂对照（统一 `provider_a` + `n=8` + 同一固定基线）：
1. **Baseline 1**：`Vanilla RRSI`（正则化单轨全量基线）
2. **Baseline 2**：`Meta-Harness` 或 `RRSI-v2.2`（档案/漏斗基线）
3. **Ablation**：`Prism-RSI w/o Patch-to-Guard`（检验谓词窄化对降低 Churn Ratio 的净贡献）
4. **Ours**：**`Prism-RSI` 完整版**（观察五维指标：**Evolve S、Disjoint OOD S、Churn Ratio $|\mathcal{T}^-|/|\mathcal{T}^+|$、OOD 均值 & 中位数 Token、总 Search Rollouts & 墙钟时间**）

### Phase 3（扩展亮点，冲顶会加分项）：跨模型迁移 + Editor Advantage
1. **Cross-Model Zero-ReSearch Transfer**：直接用 `provider_a` 把在 `gpt-6-sol` 上进化出的 `Prism-RSI` 模块库 + `Causal-SIM` 迁移到 **`gpt-6.2-sol`**（或 `gpt-6-astra`），对比“仅迁移代码” vs “迁移模块库 + 谓词重标定”，对标 `SIM (2611.18856)`。
2. **Editor Advantage 评测**：固定初始 $H_0$，同预算对比裸 Proposer 与 `Prism-RSI` Proposer，正面回应 `Waiting for Gödel (2612.06167)`。

---

## 五、给当前阶段的落地提醒

- **关于 105 正在进行的基线修复**：在基线代码与任务协议彻底锁定前，暂不启动新一轮 5 轮长跑；但 **Phase 1-A（离线日志反事实回放器原型）** 完全不依赖新基线重跑，现在就可以用已落盘轨迹开发和单测。
- **工程防线**：新固定基线一旦定稿，务必先在 `<LOCAL_REPO>` 通过 `expctl.py new-exp` 登记新 `track` / `protocol_id` 并锁定 `harness_base_commit`，随后清理 105 退出容器（释放 `/var` `17.55 GiB`）、启用 `provider_a` + `n=8` 金丝雀压测，再启动 Phase 2 正式对照。
