# RRSI 复现实验结果整理与下一代自进化架构改进方案

> **远程项目路径（remote-runner）**：`<REMOTE_WORKSPACE>/rrsi`（主复现实验，核心运行目录 `<REMOTE_WORKSPACE>/rrsi/runs/coding`）与 `<REMOTE_WORKSPACE>/rrsi-coding-pilot`（小规模子集试点）

---

## 一、105 主机 RRSI 复现项目与实验结果整理

### 1.1 实验配置与运行环境

| 项目 | 实际配置（`<REMOTE_WORKSPACE>/rrsi/runs/coding`） | 备注 |
| :--- | :--- | :--- |
| **基准与任务集** | Terminal-Bench 2.1（89 tasks，`k=2` trials/task，每次完整评测 **178 trials**） | OOD 验证集 `swe-bench/swe-bench-verified` 尚未运行（仅存在 `swe_eval.sh`） |
| **基础 Harness** | Terminus-2 Fork（`third_party/harbor_terminus2`） | 通过 Harbor Docker 沙箱评测 |
| **Policy 模型** | `openai/gpt-6.2-sol`（`RRSI_POLICY_MODEL` 覆盖默认配置） | 配置文件模板写 `claude-opus-4-8`，实际执行通过 OpenAI-compatible 接口 |
| **核心超参** | `T=20`, `m=2`, `k=2`, `b_min=1`, `b_max=4`, `w=3`, `m_draft=1`, `eval_parallel=1`, `concurrency=4` | `n_fail_traces=30`, `n_success_traces=6` |
| **选择阈值 $\delta$** | **硬编码 `delta = 0.017`**（对应 3/178 pass） | ⚠️ `calibration.json` 实测 `sd_null = 0.018645`，对应 $2\sigma$ 噪声带 `delta = 0.037289`（硬编码值不到实测值的一半） |
| **Token 成本规则** | `beta0=0.1`, `beta1=44.5`, `w_s=0.0`, `w_c=15.0`, `w_n=0.5` | 噪声带内不奖励纯分数波动，只奖励降 token 或新结构组件 |

> **小规模试点项目（`<REMOTE_WORKSPACE>/rrsi-coding-pilot`）**：包含两次快速验证——`runs/coding`（6 题基线 `S=0.8333` [5/6]，`C=24,090`）和 `runs/mixed/coding`（4 题，`r0B` 将 `S` 从 `0.25` 提升至 `0.75` [3/4]，`C` 从 `18,554` 降至 `15,886`），主要用于打通 OpenAI 兼容接口和子集评测链路。

---

### 1.2 主实验演化轨迹（Baseline + Round 0 ~ Round 4）

基线阶段经历了两次基础设施与验证器修复（PyPI 镜像、依赖安装稳定化、dpkg 锁判定、targeted trial repair），基线分数从 `0.2472 → 0.6348 → 0.7247`（`base_targeted`，commit `3be07b9`）稳定后正式进入进化循环。进化共跑完 **5 轮（`r0`–`r4`，10 个候选，共 1,780 次 Terminal-Bench rollout，累计消耗约 241.2M policy tokens）**，在连续 3 轮无晋级后经 `STOP` 文件停止。

| 轮次 | 变体 | 决策结果 | Pass / 178 | 分数 $S$ ($\Delta S$) | 均值 Token $C$ ($\Delta C$) | 总 Token | 组件 (Bundle) | 修改规模 | 目标 Failure Mode / 预测任务 | 预测命中率 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Base** | - | **BASELINE** | 129/178 | **0.7247** | 149,845 | - | - (0) | - | `base_targeted` (`3be07b9`) | - |
| **r0** | **A** | **ACCEPTED** | **137/178** | **0.7697** (+4.49%) | **143,351** (-4.33%) | 23.37M | `output_plumbing`* (1) | +16/-14 | `exact_contract_left_unchecked` (`install-windows-3.11`) | - |
| **r0** | B | LOST | 137/178 | 0.7697 (+4.49%) | 165,134 (+10.20%) | 27.41M | `control_flow` (1) | +22/-0 | `exact_contract` / `cleanup_removed` (`configure-git-webserver`) | - |
| **r1** | **A** | **ACCEPTED** | **141/178** | **0.7921** (+2.25%) | **118,219** (-17.53%) | 19.74M | `prompt` (1) | +2/-0 | `package_manager_lock_blocked_verification` (`pytorch-model-cli`) | **1.00** (1/1) |
| **r1** | B | REJECTED | 132/178 | 0.7416 (-2.81%) | 158,168 (+10.34%) | 26.26M | `control_flow` (1) | +26/-0 | `package_manager_lock` (`pytorch-model-cli`, `train-fasttext`) | 0.50 (1/2) |
| **r2** | A | REJECTED | 136/178 | 0.7640 (-2.81%) | 166,456 (+40.80%) | 27.30M | `control_flow` (1) | +23/-0 | `cleanup_removed_required_state` (`configure-git-webserver`) | **0.00** (0/1) |
| **r2** | B | REJECTED | 135/178 | 0.7584 (-3.37%) | 129,122 (+9.22%) | 21.31M | `prompt` (1) | +2/-0 | `cleanup_removed_required_state` (`configure-git-webserver`) | **0.00** (0/1) |
| **r3** | A | REJECTED | 136/178 | 0.7640 (-2.81%) | 136,428 (+15.40%) | 22.24M | `prompt` (1) | +2/-0 | `reference_agreement_left_unchecked` (`mteb-retrieve`) | **0.00** (0/1) |
| **r3** | B | REJECTED | 130/178 | 0.7303 (-6.18%) | 138,758 (+17.37%) | 22.90M | `prompt`* (1) | +19/-7 | `reference_agreement_left_unchecked` (`mteb-retrieve`) | **0.00** (0/1) |
| **r4** | A | REJECTED | 136/178 | 0.7640 (-2.81%) | 156,503 (+32.38%) | 25.98M | `prompt` (1) | +13/-0 | `reference_agreement_left_unchecked` (`mteb-leaderboard`) | **1.00** (1/1) |
| **r4** | B | REJECTED | 137/178 | 0.7697 (-2.25%) | 152,457 (+28.96%) | 24.70M | `control_flow` (1) | +29/-0 | `required_source_artifact_missing` (`build-pov-ray`) | **1.00** (1/1) |

*\*注：`r0A` 声明为 `prompt` 后被系统按 diff 规则重标记为 `output_plumbing`；`r3B` 声明为 `output_plumbing` 后被重标记为 `prompt`。*

**两次被接受的有效改动内容：**
1. **`r0A`（`f4ba020`，`terminus_2.py`）**：在已有的任务完成二次确认提示 `_get_completion_confirmation_message` 中，加入“先基于已有证据核对最终交付状态与显式接口契约，必要时至多补做一次针对性检查”。带来 **+4.49% 持续性提升**（`compile-compcert`, `nginx-request-logging`, `portfolio-optimization`, `gpt2-codegolf`, `polyglot-c-py`, `vulnerable-secret`, `merge-diff-arc-agi-task` 等稳定转正），且 Token 下降 4.3%。
2. **`r1A`（`e67cee8`，`terminus-json-plain.txt`）**：在系统提示中增加 1 段关于后台包管理任务的生命周期规范（非交互模式、记录 PID/日志、不要误删锁文件、交接前最多检查一次状态）。直接命中 `pytorch-model-cli` 并改善 `train-fasttext` / `install-windows-3.11`。

---

### 1.3 深层诊断：数据暴露出的五大结构性瓶颈

对 10 组完整评测（1,780 条轨迹）逐题统计后，发现与您提出的 4 个改进方向高度吻合、且揭示了若干隐蔽但致命的工程与统计问题：

#### 发现 1：98.3% 的时间与算力耗在全量 Rollout，且超 60% Rollout 完全无效
- **耗时分布（以 `r2` / `r4` 日志实测）**：
  - Analyst + 16~24 Digesters：**2.5 ~ 3.7 分钟**
  - Proposer + Critic + Smoke（A + B 两个变体）：**7.5 ~ 9.2 分钟**
  - 全量 Terminal-Bench 评测（`2 × 178 = 356` trials，串行 `eval_parallel=1`）：**10.5 ~ 11.3 小时**（占单轮总耗时 **98.3%**！）
- **任务区分度严重偏斜（跨 10 次评测 `r0A..r4B` 逐题统计）**：
  - **47 / 89 题（52.8%）**：在全部 10 次评测中**次次 2/2 满分通过**（940 次 rollout 零信息量）。
  - **8 / 89 题（9.0%）**：在全部 10 次评测中**次次 0/2 零分失败**，其中多道属于**纯外部/基建不可解题**：
    - `break-filter-js-from-html`：100% 触发 API 网关网络安全风控（`BadGatewayError: This content was flagged for possible cybersecurity risk`）；
    - `torch-pipeline-parallelism`：100% 触发 `VerifierTimeoutError`（单 trial 空等 1800 秒 = 30 分钟，每个候选白烧 1 小时！）；
    - `reshard-c4-data`：持续报 `verifier_fixture_unavailable`。
  - **34 / 89 题（38.2%）**有波动，其中还有 **12 题**通过率高达 95%（20 次里仅偶然挂 1 次）。**真正承载区分信号的边界题仅约 22 ~ 34 题（25% ~ 38%）**。

#### 发现 2：严重的 Winner's Curse（赢家诅咒）+ $\delta$ 失配，直接锁死了 `r2`–`r4`
查看 `r1A`（$S^* = 0.7921$, $C = 118,219$）与其 6 个直接子代（`r2A`–`r4B`，全部继承 `r1A` 的代码）的逐题对照：

| 疑似噪声拉高任务 | `base` | `r0A` | **`r1A`** | 6 个子代 (`r2A`–`r4B`) 均值 | 6 个子代具体得分 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `extract-elf` | 0.0 | 0.0 | **0.5** | **0.00** | `[0, 0, 0, 0, 0, 0]` |
| `feal-differential-cryptanalysis` | 0.0 | 0.0 | **0.5** | **0.00** | `[0, 0, 0, 0, 0, 0]` |
| `feal-linear-cryptanalysis` | 0.5 | 0.0 | **0.5** | **0.08** | `[0, 0, 0, 0, 0, 0.5]` |
| `model-extraction-relu-logits` | 0.0 | 0.0 | **0.5** | **0.00** | `[0, 0, 0, 0, 0, 0]` |
| `schemelike-metacircular-eval` | 1.0 | 1.0 | **1.0** | **0.33** | `[0.5, 1, 0, 0, 0.5, 0]` |

- 上述 4 道加密/逆向题与 `r1A`（后台包安装提示）毫无因果关联，却偶然各多过 1 次 trial，给 `r1A` 凭空叠加了 **+4 passes (+2.25%)** 的正向噪声，同时把 `r1A` 的均值 Token 压低到了异常低的 `118k`。
- 更致命的是：`rrsi.json` 硬编码了论文值 `delta = 0.017`，而非本机 `calibration.json` 实测值 `delta = 0.0373`。结果噪声地板 `S* - delta = 0.7751` **高于 `r1A` 自身真实期望得分（~0.765）**！导致 `r2`–`r4` 全部 6 个候选（得分 `0.758–0.770`）一票否决，白白消耗 ~33 小时与 ~144M tokens！

#### 发现 3：提案空间严重坍缩，探索机制失灵
- **Bundle 预算闲置**：`r0`–`r4` 的 `b_t = 4`，但 **10/10 候选全部只提交 `bundle = 1` 个单点修改**，且 **9/10 候选只预测影响 1 道题**（单题改善在 178 trials 中仅占 0.56%~1.12%，数学上根本跨不过 `delta = 0.017`！）。
- **组件探索停滞**：9 类组件中 6 类（`config`, `context_mgmt`, `client_tool`, `skill`, `memory`, `subagent`）**全程 0 次尝试**。因 `w=3` 且 `r1` 刚涨过，`sigma_t` 直到 `r4` 仍为 `0`，强制探索槽 `m_draft` 从未触发。
- **Critic 形同虚设**：10/10 候选在 `critic_a0` 一次通过（0 拦截），只做了防泄漏合规检查，完全无法预判 `r2A`（+40.8% token 暴涨）或 `r3B`（-6.18% 崩塌）这类明显低 ROI 提案。

#### 发现 4：轨迹信息与历史经验严重浪费
- **重复分析同一 Incumbent**：`r2`、`r3`、`r4` 的 incumbent 全是 `r1A`，代码零变化，系统却每轮重新跑 Analyst + 16~24 个 Digesters！
- **海量对比轨迹被丢弃**：10 个候选跑了 1,780 条轨迹，但被拒绝候选的轨迹从未用于对比分析（同一题在 `r0A` 过而在 `r2A` 挂的因果对比）。
- **进化引擎完全静态**：`propose.py` / `analyst.py` / `critic.py` / `SKILL.md` / `PATTERNS.md` 在整个运行期固定不变；`history.jsonl` 仅喂给 Proposer 扁平的单行记录，无根因-改动-结果的结构化沉淀。

---

## 二、2025–2026 最新 RSI 研究全景与关键借鉴

近期（2025 下半年至 2026 年底）围绕 **Recursive Self-Improvement (RSI)** 与 **Agent Harness Evolution** 出现了高度契合我们痛点的突破性工作：

| 论文 / 框架 | 时间 & 机构 | 核心机制 | 对我们 4 个改进方向的直接启发 |
| :--- | :--- | :--- | :--- |
| **RRSI** (*Regularized RSI of Agent Harnesses*) | 2026.09 (Google Research) | 退火编辑预算 $b_t$ + 探索推力 + 防泄漏 Critic + Pruner | 当前复现基线；强在防过拟合，弱在评估吞吐、噪声锁死与静态 Proposer |
| **SIM** (*Self-Improvement Memory Enables Continual RSI*, `arXiv:2611.18856`) | 2026.11 (**RRSI 同团队**, Google) | 为 **Optimizer/Proposer** 构建问题中心型结构化记忆：记录每次改动的根因、理由、预期 vs 实测结果、证据稳定性 | **直接对应方向 4**：将扁平 `history.jsonl` 升级为结构化 SIM，沉淀正/反经验并支持跨模型延续 |
| **Task-CoEvolve** (`arXiv:2608.20169`) | 2026.08 (东京大学) | **自适应验证题选择**：按候选分歧度/方差动态采样边界任务 + Hájek / Anchored-Difference 无偏估计器，**节省 67%–80% 评测开销** | **直接对应方向 2 & 3**：告别全量 89 题 rollout，用边界题 + 无偏估计替代暴力重跑 |
| **Hyperagents (DGM-H)** | 2026 (Meta FAIR) | 将 Task Agent 与 Meta Agent 合一为可编辑程序，支持**元认知自修改**（改写“如何提议、如何管理记忆、如何追踪表现”） | **直接对应方向 4**：让 Proposer / Analyst / Critic 自身进入外层递归进化 |
| **Meta-Harness** | 2026.03 (Stanford / UC Berkeley) | 给代码型 Proposer 完整文件系统访问权，直接对比历史所有候选的代码、原始日志与得分，避免摘要过度压缩 | **对应方向 1 & 4**：保留并开放对比轨迹检索工具，而不是只给压缩后的 1 行历史 |
| **ShinkaEvolve** | 2025.09 (Sakana AI) | 探索/利用平衡的父代采样 + **代码新颖性拒绝采样** + Bandit LLM 集成，极大提升样本效率 | **对应方向 1**：多候选去重、多父代 Archive 避免单链锁死 |
| **ELITE** (*Evaluation-Free RSI*) | 2026.09 | 绕过昂贵的下游全量打分，独立生成多样结构补丁，通过确定性结构/行为检查筛选并**组合兼容机制** | **对应方向 1 & 3**：廉价无 rollout 预筛 + 正交补丁自动合成 |
| **Harness²** (*Recursive Agent Harnessing for an Open World*) | 2026.10 (Google Research) | 双层递归：任务层 **Propose–Probe–Compose** 对比探测 + 脚手架层元经验提取 | **对应方向 2 & 4**：用探针任务做对比验证，并沉淀为元级 Harnessing 经验 |
| **HarnessFlow** | 2026.11 | 基于归档代码与执行反馈的 **MCTS 树搜索**优化 Agent Harness | **对应方向 1**：用树搜索/UCB 替代贪心单点 hill-climbing |
| **Self-Challenging Agents (CaT)** / **Agent0** / **Absolute Zero (AZR)** | 2025.05–2025.11 (Tsinghua / UNC / Salesforce / Stanford) | **Challenger + Executor 共进化**：用 **Code-as-Task (CaT)**（指令 + 可执行 Verifier + Oracle 解 + 失败用例）自动生成处于能力边界的可验证课程任务 | **直接对应方向 2**：构建可控的出题 Agent，生成轻量机制单测与反过拟合 OOD 压力测试 |
| **Terminal-RSI** & **Self-HPO** | 2026.10 (Tencent / 等) | 终端 Agent 的策略与 Harness 协同自进化（RSR/RPR 交替、TB-GAE、Success-Prioritized Reward） | 长期演进方向：当 Harness 饱和后，用优质轨迹反哺模型权重或做 Harness-Policy 协同优化 |

---

## 三、四维系统性改进方案设计

### 总体升级架构：RRSI-v2（宽提案 × 靶向/合成评估 × 漏斗剪枝 × 元进化记忆）

```mermaid
flowchart TD
    SIM["SIM 结构化进化记忆库<br/>(正/反模式、根因-组件映射、跨轮对比证据)"]
    META["外层 Meta-Evolver (每 N 轮)<br/>进化 Proposer/Analyst/Critic 指令、工具与 PATTERNS.md"]
    
    INC["Incumbent Archive (多父代/贝叶斯去噪 S_hat)"] --> ANA["增量对比 Analyst<br/>(复用缓存 + 对比被拒轨迹)"]
    SIM --> PRO
    ANA --> PRO["宽生成 Portfolio Proposer (M_gen=6~8)<br/>强制角色分工 + 新颖性去重 + 预算利用率约束"]
    
    PRO --> S0["Stage 0: 零/微成本预筛 (<2 min)<br/>防泄漏 Critic + ROI 预判 + 离线单步回放 + 合成微测"]
    CHAL["Challenger 出题 Agent (CaT)<br/>生成机制单测 / 反过拟合探针 / 边界课程题"] --> S0
    CHAL --> S1
    
    S0 -->|"Top-3~4"| S1["Stage 1: 靶向+边界快速赛马 (k=1, ~20题, ~25 min)<br/>D_target + D_frontier + D_sentinel + 早停剪枝"]
    S1 -->|"Top-1~2 (或正交合成)"| S2["Stage 2: 确认评测 + 无偏估计 (Anchored-Diff)<br/>自适应 k_i + 新晋 Incumbent 独立复核 (抗 Winner's Curse)"]
    
    S2 --> ARCH["更新 Archive & SIM 记忆库"]
    ARCH --> INC
    ARCH --> SIM
    ARCH -->|"每 N 轮统计 Meta-Metrics"| META
    META -.->|"更新脚手架/规则/工具"| PRO
```

---

### 改进方向 1：提升每轮有效提案产出与进化效率

**针对问题**：默认 `m=2` 且仅做单点 `bundle=1` 修改，单轮 11 小时却只测 2 个高度雷同的小补丁，还被单链贪心锁死。

1. **解耦“生成宽度 $M_{\text{gen}}$”与“完整评测宽度 $m_{\text{eval}}$”（Generate Wide, Screen Cheap）**
   - 现状中生成 1 个提案仅需 ~4 分钟，而全量评测需 ~5.5 小时（成本差 **80 倍**）。
   - 将每轮生成扩大到 **$M_{\text{gen}} = 6\text{–}8$ 个候选**（可并行调用 LLM，耗时仍 <5 分钟），经 Stage 0 预筛后保留 3–4 个进 Stage 1，最终仅 1–2 个进 Stage 2 完整确认。
2. **结构化 Portfolio 分工（替代同质化多采样）**
   - 改造 `rrsi/loop.py` 中的 `variant_brief`，不再让所有变体看同一提示自由发挥，而是显式分配探索槽位：
     - **Slot 1–2（高杠杆主攻）**：必须瞄准覆盖 $\ge 3$ 个任务的 Top failure mode 或联合解决 2–3 个正交高频模式（强制发挥 `b_t` 预算，要求预期收益 $\sum \Delta S_{\text{pred}} > \delta$，杜绝只修 1 道题的微弱补丁）；
     - **Slot 3–4（强制结构探索）**：无论 `sigma_t` 是否触发，每轮保底 1–2 槽专门探索 `context_mgmt` / `client_tool` / `output_plumbing` / `memory` / `skill` 等未充分验证组件（当前 `r0`–`r4` 中 6/9 组件从未尝试）；
     - **Slot 5（降本增效 / 精简）**：专门优化上下文裁剪、tmux delta、冗余重试（直击 `r2A` Token +40% 的痛点，且在噪声带内降 Token 即可凭 `w_c=15.0` 合法晋级）；
     - **Slot 6（正交组合 / Archive 跨枝合成，借鉴 ELITE）**：若近 2 轮有多个命中不同任务的独立候选（即使某一方因噪声略低于地板），由 Composer Agent 将非冲突 diff 合并成复合候选一起验证。
3. **代码新颖性过滤与多父代 Archive（借鉴 ShinkaEvolve + HarnessFlow）**
   - **新颖性去重**：在进评测前，计算候选 diff 与同轮及近 3 轮已拒 diff 的语义/AST 相似度，过滤“换汤不换药”的重复 prompt 措辞（如 `r2A/r2B` 和 `r3A/r4A` 的高度重合）。
   - **Top-K Stepping-Stone Archive**：不再只从单一 `incumbent` 线性演进，维护一个小的帕累托 Archive（如高分枝、低 Token 枝、多结构枝），按 UCB / 分数+新颖性采样父代，彻底避免某一个噪声拉高的节点卡死整条进化线。

---

### 改进方向 2：提案评估的针对性题目挑选 + 出题 Agent

**针对问题**：每次盲目重跑 89 题，无法精准验证提案假设，也受限于 89 题中仅 ~25 题有效的天花板与过拟合风险。

#### A. 面向提案的三层动态组卷（Targeted + Frontier + Sentinel）
借鉴 **Task-CoEvolve (arXiv:2608.20169)**，对每个候选 $H'$ 动态构造约 **20–25 题**的精准评估集：
1. **靶向验证集 $D_{\text{target}}(H')$（~5–8 题）**：
   - 自动纳入提案声明的 `predicted_affected` + 同 `targets_mode` 聚类下的所有失败/半通过题 + 历史上被该组件影响过的任务。
   - **作用**：直接检验“因果假设是否成立”。若在 $D_{\text{target}}$ 上连 1 题都未改善（如 `r2A/r2B/r3A/r3B` 的 `hit_rate=0`），说明机制未生效，无需浪费算力跑其余 80 题。
2. **高信息量边界集 $D_{\text{frontier}}$（~10–12 题）**：
   - 维护每道题的历史通过率统计 $\hat{p}_i$ 与跨候选分歧度 $v_i = \hat{p}_i(1-\hat{p}_i)$，优先采样处于能力边界的题目（在 105 数据中对应那 ~22–34 个 discriminative tasks）。
   - **自动隔离不可解噪声题**：引入 **Quarantine List**，自动剔除连续 $R$ 轮因外部异常失败的任务（`break-filter-js-from-html` 的安全网关拦截、`torch-pipeline-parallelism` 的 1800s verifier 超时、`reshard-c4-data` 缺失离线 fixture），避免扭曲分数和浪费 30 min/trial。
3. **回归哨兵集 $D_{\text{sentinel}}$（~6–8 题）**：
   - 从 47 道稳定满分题中按任务类型（构建/调试/加密/数据/系统运维）分层轮换抽样 + 固定纳入历史易回归题（如 `schemelike-metacircular-eval`, `build-cython-ext`, `dna-insert`, `gcode-to-text`），防止“修 A 坏 B”与 Token 隐性膨胀。
4. **无偏分数估计（Anchored-Difference / Hájek Estimator）**：
   - 不直接把子集均值与全量 `S*` 比较，而是计算**配对差值锚定估计**：
     $$\hat{S}_{\text{anchored}}(H') = \hat{S}(H_t) + \sum_{i \in D_{\text{eval}}} w_i \cdot \bigl(s_i(H') - s_i(H_t)\bigr)$$
     其中 $w_i$ 按抽样逆概率归一化（Hájek 权重），确保不同轮次子集评估在统计上可比、无偏。

#### B. 引入可控的出题 Agent（Challenger / Task-Generator Agent）
借鉴 **Self-Challenging Agents (Code-as-Task, CaT)**、**Agent0** 与 **Harness²**：
- **定位**：不替代 Terminal-Bench/SWE-bench 作为最终裁判，而是作为 **快速机制单元测试器 + 反过拟合压力探针 + 边界题库扩充器**。
- **CaT 任务四元组格式**：每个生成任务必须包含且通过自动校验：
  1. 轻量容器环境（基于统一基础镜像，启动 <5 秒，而非重型镜像）；
  2. 自然语言任务描述（严禁提及 Terminal-Bench 实体）；
  3. 确定性可执行 Verifier（`pytest` / bash 断言，运行 <10 秒）；
  4. **Oracle 解 + 已知失败基线脚本**（自动自检：Oracle 必须 100% PASS，空操作/naive 解必须 FAIL，否则丢弃该合成题，杜绝低质量坏题！）。
- **三种高价值出题模式**：
  1. **机制定向单测（Targeted Micro-Benchmarks）**：根据 `analysis_report.json` 的 Top failure mode（如“后台 apt 持锁”、“清理测试数据误删服务配置”、“压缩包解压目录大小写错位”），生成 3–5 个 30 秒可跑完的微型终端任务。候选补丁在进 Terminal-Bench 前必须先过这组微测！
  2. **对抗反过拟合探针（False-Positive & OOD Probes）**：
     - *正样本换壳*：保留相同失败机制但完全替换领域/工具（例如把 `dpkg` 锁换成 `pip/cargo/flock` 后台进程竞争），测补丁是否真泛化；
     - *负样本陷阱*：构造“表面相似但不需要触发额外检查”的任务，测补丁是否滥触发导致 Token 暴涨（如果当时有这个探针，`r2A` 的 +40.8% token 暴涨在 2 分钟内就会被拦下！）。
  3. **难度自校准课程（Frontier Curriculum，借鉴 Agent0）**：对生成题用当前 Incumbent 跑 `k=2`，仅保留通过率在 `0.25 ~ 0.75`（或刚能暴露当前弱点）的题目进入辅助验证池，随着 Harness 变强自动提高出题难度。

---

### 改进方向 3：大幅减少无效 Rollout 与解决 Incumbent 噪声锁死

**针对问题**：每轮重跑 2 遍全量 Terminal-Bench（356 trials，11 小时），实际只看 16–30 条轨迹；且单次 $k=2$ 的随机波动制造了 `r1A` 赢家诅咒。

1. **四级渐进漏斗评测（Progressive Funnel / Successive Halving）**

| 阶段 | 评测内容 | 耗时 / 候选 | 淘汰机制 | 预期淘汰率 |
| :--- | :--- | :---: | :--- | :---: |
| **Stage 0a：离线单步反事实回放** | 抽取 `predicted_affected` 失败轨迹的**关键出错 Turn**，用候选 Harness 的新 Prompt/输出管道重新渲染上下文，仅跑 **1 次 Policy LLM 推理**（0 Docker 容器！） | ~15 秒 | 若在关键决策步无法改变错误动作，打低优先级或退回重写 | ~30–40% |
| **Stage 0b：Critic + 合成微测（CaT）** | 防泄漏 Critic + ROI/回归预判 + 3~5 个轻量合成机制单测 + 现有 `smoke` | ~2–3 分钟 | 机制未生效、触发异常、或负样本 Token 膨胀 >25% 直接淘汰 | ~30% |
| **Stage 1：靶向+边界赛马（$k=1$）** | 在 `D_target + D_frontier + D_sentinel`（~20–24 题）上跑 $k=1$，**按顺序逐题流式早停（SPRT/UCB）** | ~20–30 分钟 | `D_target` 全未命中且 `D_sentinel` 回归 $\ge 2$ 题立即中止剩余 rollout | 淘汰至 Top-1~2 |
| **Stage 2：自适应确认评测** | 仅对 Stage 1 胜出者，在边界题补跑至 **$k=3\text{–}4$**（降低高方差题噪声），稳定题仅低频抽检或每 3 轮做一次全量 Milestone 校验 | ~1.5–2 小时 | 用 Anchored-Diff 无偏估计 + 正确校准 $\delta$ 决选 | 产出新 Incumbent |

> **算力收益估算**：从当前 **每轮测 2 个候选、耗 356 trials（~11 小时）**，变为 **每轮探索 6–8 个候选、总 rollout 仅 ~80–110 trials（~2.5–3 小时）**——**有效提案吞吐提升 3–4×，单轮耗时降低 ~70%–75%**！

2. **彻底根治 Winner's Curse（105 实验的核心教训）**
   - **修复 $\delta$ 配置**：将 `domains/coding/rrsi.json` 中硬编码的 `"delta": 0.017` 改为 `null`（使用 `calibration.json` 实测值，或随边界集自适应重估 $\text{sd}_{\text{null}}$）。
   - **晋级复核（Confirmation Re-eval）与贝叶斯收缩**：当候选成为新 Incumbent 时，对其刚赢下的边界题追加独立确认 trial（`k_confirm = 2`），用**全部历史评测均值（含确认轮）**而非“单次夺冠时的最大值”来更新 `S_star` 和 `incumbent.S`（与 `C`）。彻底杜绝靠 4 次运气 pass 把 `S*` 虚高锁死后面所有轮次！
   - **并行化工程优化**：在宿主机资源允许范围内，合理调配 `eval_parallel` 与 `concurrency`（并注意 Docker 磁盘与网络隔离），避免 2 个候选完全串行等待。

3. **轨迹资产 100% 复用，拒绝重复分析**
   - **Incumbent 未变时缓存 Analysis**：在 `rrsi/loop.py` 中以 `(incumbent.harness_tree, incumbent.job)` 为键缓存 `analysis_report.json` 与 `digests`，不再像 `r2/r3/r4` 那样重复分析同一份 `r1A` 轨迹。
   - **对比轨迹挖掘（Contrastive Trace Mining，借鉴 Meta-Harness & Harness²）**：即使候选被拒绝，只要它在某题上比 Incumbent 得分高（或意外回归），立即把 `(Incumbent 轨迹, Candidate 轨迹)` 配对交给 Digester 做**差异归因（Diff-of-Traces）**——为什么 `r4B` 解决了 `build-pov-ray` 却弄坏了 `hf-model-inference`？这比盲目读 30 条孤立失败轨迹信息密度高得多！

---

### 改进方向 4：进化经验复用 + 提案 Agent 自身元进化

**针对问题**：历史经验利用率低（仅 1 行扁平日志），且 Proposer / Analyst / Critic 自身从不进化，导致反复踩同类坑。

#### A. 升级为结构化进化记忆库（SIM: Self-Improvement Memory）
直接吸收 RRSI 原班团队 2026 年 11 月最新论文 **SIM (`arXiv:2611.18856`)** 的核心设计，在 `runs/<domain>/sim/` 中维护三类结构化记忆：

1. **Failure-Mode 知识卡片（Problem-Centric Memory）**
   - 按 `mode` 聚类存储：
     - `root_cause`（经多轮验证的本质原因）
     - `attempted_interventions`（已试过的 `component` + 机制摘要 + diff 指针 + `dS`/`dC` + 实际对比轨迹结论）
     - `confirmed_patterns`（已验证有效的机制及确认次数 `confirm_count`）
     - `refuted_antipatterns`（已证伪或引发高 token/回归的禁区，例如：“在 completion confirmation 外再叠加独立 cleanup review 会导致 +40% token 且破坏多步重构任务”）
2. **Component × Mode 杠杆收益矩阵（Lever Yield Table）**
   - 实时统计每个 `(component, failure_mode_family)` 的历史命中率、平均 $\Delta S$、平均 $\Delta C$ 与回归率，直接指导 Proposer 选择最合适杠杆，并为 Portfolio 分配提供先验。
3. **跨运行 / 跨模型迁移接口（Continual RSI）**
   - 当未来切换 Policy 模型（如从 `gpt-6.2-sol` 切换到 Claude / Gemini / Qwen）或迁移到 SWE-bench 时，高 `confirm_count` 的结构记忆与反模式可直接导入新 run 作为冷启动知识，并对存疑记忆标记 `needs_revalidation`。

#### B. 提案 Agent 自身的双层元进化（Meta-Proposer Evolution）
借鉴 **Hyperagents (DGM-H)**、**RuleEvolve** 与 **Meta-Harness**，把演化循环从“单层改 Harness”升级为“内层改 Harness + 外层改 Proposer/Analyst/Critic”：

1. **定义可量化的 Proposer 元指标（Meta-Metrics）**
   每轮自动计算并记录到 `meta_metrics.jsonl`：
   - **Hypothesis Hit Rate**：`predicted_affected` 实际转正比例（105 中 `r2/r3` 连续为 0.0）
   - **Stage-1 Survival Rate**：生成的候选通过 Stage 0 + Stage 1 的有效率
   - **Budget Utilization**：实际利用 `b_t` 与跨组件覆盖度（防止坍缩到单行 prompt 修改）
   - **Cost-Accuracy Calibration**：Proposer 对 `regression_risk` 与 token 成本的预估准确度
   - **Critic Precision / Recall**：Critic 的风险提示与真实回归/崩盘的相关性
2. **每 $N=3$ 轮触发一次 Meta-Reflection 周期，进化 4 类元资产**：
   - **元资产 1：`PATTERNS.md` & `SKILL.md` 自动进化（借鉴 RuleEvolve）**
     - 由 Meta-Agent 读取过去 $N$ 轮的 SIM + `meta_metrics.jsonl` + 高/低分提案的完整 `proposal.json` 与 `diff.patch`，自动提炼出新的**成功设计模式**写入 `PATTERNS.md`，并将高频误判教训写入 `SKILL.md`（通过版本化 git commit 追踪，允许回滚！）。
   - **元资产 2：给 Proposer 升级专属诊断工具（借鉴 Meta-Harness）**
     - 当前 `propose.py` 只有 `list_files / read_file / list_traces / read_trace / edit_file / write_file`。
     - 新增三个高杠杆工具：
       - `query_sim(mode_or_component)`：精准检索该问题历史上踩过的所有坑与有效经验；
       - `diff_traces(task_id, job_a, job_b)`：直接对比同一任务在两个不同版本 Harness 下的行为分叉点；
       - `replay_turn(task_id, step)`：在提交前对目标失败轨迹的关键步做一次“沙箱干跑”，亲自验证自己的补丁是否真让 Policy 改口！
   - **元资产 3：Critic 从“合规审核员”进化为“数据驱动的回归预警器”**
     - 将历史真实发生的“Critic 放行但实测崩盘”案例（如 `r2A` token +40.8%、`r3B` 得分 -6.18%）动态注入 Critic 的 few-shot 校准集，要求 Critic 不仅审泄漏，还必须对 **触发频率过高风险、Token 膨胀风险、单题过窄收益风险** 给出量化评分并打回修复。
   - **元资产 4：Proposer 提示词与策略路由自优化**
     - 若 Meta-Metrics 显示连续 2 轮 `prompt` 组件零收益或高回归，Meta-Controller 自动调整下轮 Portfolio 权重、强制提高 `context_mgmt` / `client_tool` / `output_plumbing` 配额，并改写 `propose.py` 中表现不佳的指令段落（类似 Hyperagents 的受控元修改，且受 Meta-Validation 护栏保护：若新版 Proposer 连续 2 轮有效提案率下降则自动回滚）。

---

## 四、针对 `<REMOTE_WORKSPACE>/rrsi` 的分阶段落地路线图

为保证可验证、低风险且快速见效，建议按 **P0 → P1 → P2** 三个阶段推进，每阶段都配套严格的消融实验（包括补跑 **SWE-bench Verified OOD 评测**）：

### P0 阶段：立刻止血与释放现有算力（1–2 天，预计立省 60%+ Rollout）
1. **修复噪声锁死（`rrsi/selection.py`, `rrsi/loop.py`, `domains/coding/rrsi.json`）**：
   - 启用校准噪声带（或对新晋 `incumbent` 增加独立确认轮再更新 `S*`），先对 `r1A` 补跑一轮确认评估验证真实分数，并补跑 `base_targeted` vs `r0A` vs `r1A` 的 **SWE-bench Verified OOD 对比**（确认当前 +6.7% 的 TB 增益是否真正泛化）。
2. **Quarantine 不可解题 + 缓存未变 Incumbent 分析（`domains/coding/adapter.py`, `rrsi/loop.py`）**：
   - 自动隔离 `break-filter-js-from-html`、`torch-pipeline-parallelism`、`reshard-c4-data` 等确定性基建/风控坏题；
   - `harness_tree` 未变时复用 `analysis_report.json`，不再重复烧 Digester。
3. **两阶段快速筛选（`rrsi/evaluate.py`, `rrsi/loop.py`）**：
   - 先用现有 10 轮历史数据把 89 题划分为 `Frontier (30题)` + `Sentinel (10题)` + `Saturated (46题)` + `Quarantine (3题)`；
   - 实现 `Stage 1 (D_target + Frontier子集, k=1, 早停)` → `Stage 2 (Top-1 确认, k=2~3)` + Anchored-Diff 估计。

### P1 阶段：宽提案 Portfolio + SIM 进化记忆 + 对比轨迹工具（3–5 天）
1. **Portfolio Proposer & 新颖性去重（`rrsi/propose.py`, `rrsi/loop.py`）**：
   - 将生成扩展至 `M_gen=6`（按分工槽位并行生成），加入 Diff 相似度去重、单步离线回放 tool (`replay_turn`) 与 `diff_traces` 对比工具。
2. **构建 SIM 记忆层（新增 `rrsi/sim.py`）**：
   - 替换扁平 `history.render()`，实现按 Failure Mode 聚合的正/反经验检索，自动吸收被拒候选的对比轨迹结论。
3. **升级 Critic（`rrsi/critic.py`）**：
   - 加入历史失败案例校准与“预期覆盖度 / Token 膨胀风险 / 结构新颖性”打分，真正承担 Stage 0 过滤职责。

### P2 阶段：Challenger 出题 Agent + Meta-Proposer 双层递归（1–2 周，形成核心研究创新点）
1. **Challenger / TaskGen Agent（新增 `rrsi/challenger.py`）**：
   - 实现 CaT 四元组生成与 Oracle/Baseline 自动质检，为每个 Top failure mode 和候选补丁实时生成 3–5 个轻量微测与对抗探针（含正样本换壳 + 负样本防滥触发）。
2. **Meta-Proposer 双层自进化（新增 `rrsi/meta_evolve.py`）**：
   - 追踪 `meta_metrics.jsonl`，每 3 轮触发一次元反思，版本化进化 `PATTERNS.md`、`SKILL.md`、Portfolio 分配权重与 Critic 校准集，并支持基于有效提案率的自动回滚。
3. **系统化消融与论文级对比实验**：
   - 在 Terminal-Bench 2.1（evolve）+ SWE-bench Verified（OOD）上对比：`Vanilla RRSI` vs `+Task-CoEvolve/Funnel` vs `+Portfolio/SIM` vs `+Challenger/Meta-Proposer`，核心观测 **单位 Rollout 预算下的 OOD 增益曲线（Sample Efficiency）** 与 **跨模型迁移增益**。
