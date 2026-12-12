# 2025–2026 RSI 与 Agent Harness 自进化最新技术路线调研

> 整理日期：2026-12-07 · 维护仓：`<LOCAL_REPO>`  
> 定位：结合我们在 `remote-runner` 上已完成与在跑的 `RRSI` / `RRSI-v2.2` 实证发现（见 [FINDINGS_AND_LESSONS.md](FINDINGS_AND_LESSONS.md)），梳理截至 **2026 年 12 月** 的前沿 RSI（Recursive Self-Improvement）文献脉络、已占坑位、尚未解决的 Research Gaps，以及下一阶段可落地的 4 条技术路线。

---

## 一、演进脉络全景（2025 → 2026.12）

```mermaid
flowchart LR
    G1["2025 奠基期<br/>DGM / SICA / GEPA / AlphaEvolve<br/>(经验验证替代形式证明)"]
    G2["2026 H1 工程与元进化<br/>HyperAgents (2603.19461)<br/>Meta-Harness (2603.28052)<br/>Forgetting (2605.09315)<br/>Self-Harness (2606.09498)"]
    G3["2026 Q3 泛化与多分支<br/>RHI (2607.15524)<br/>AutoSaddler (2608.23041)<br/>RRSI (2609.24972)<br/>MoB (2609.37834)"]
    G4["2026 Q4 协同/免评/持续/反思<br/>Self-HPO (2610.22791)<br/>SIM-CRSI (2611.18856)<br/>ELITE (2611.21056)<br/>Waiting for Godel (2612.06167)"]

    G1 --> G2 --> G3 --> G4
```

**整体范式迁移的 4 个核心趋势**：
1. **从“固定权重 + 单轨试错”走向“结构化搜索图 / 多分支路由”**：线性单轨（RRSI、Self-Harness）易陷局部最优与 incumbent 锁定；前沿正转向档案库（Meta-Harness）、演化 DAG（AutoSaddler）与多分支 + 测试时 Router（MoB）。
2. **从“昂贵全量重评”走向“免评测合并 / 轨迹诊断”**：全量评测占 95%+ 耗时与成本；最新工作开始用**独立探索 + 机理冲突分析 + 确定性结构校验合并**（ELITE）来跳过循环内任务评估。
3. **从“一次性单域优化”走向“持续跨模型/跨基准自改进（CRSI）”**：单存最终代码会丢失决策上下文；结构化自改进记忆（SIM）成为跨基准（TB2.1→TB4）与跨模型迁移的关键基础设施，同时“遗忘与回归”（Forgetting）被正式提上台面。
4. **从“只改 Harness”走向“Harness–Policy 协同进化”与“元能力真伪审视”**：一方面 Self-HPO 证明 Harness 与 RL 权重交替进化大于各自独立优化之和；另一方面 *Waiting for Gödel* 开始用严格的 **Editor Advantage** 指标拷问自改进系统是否真的“越改越会改”。

---

## 二、核心前沿工作对照表（12 篇主线文献）

| 工作 / 缩写 | arXiv / 时间 | 核心机构 | 进化对象 | 核心机制 | 代表结果 / 关键发现 | 与我方现有工作的关系 |
|---|---|---|---|---|---|---|
| **DGM** (Darwin Gödel Machine) | 2025 / ICLR | Sakana AI / UBC | 自修改代码库 | 达尔文开放式进化 + 经验基准验证 + 版本档案池 | 在 SWE-bench / Polyglot 显著优于静态基线 | 经典前驱，计算开销大、易过拟合 |
| **SICA** (Self-Improving Coding Agent) | 2025 | Bristol / iGent AI | 自身代理程序 | 取消 meta/target 分离，Agent 直接编辑自身工具与循环 | SWE-bench Verified 子集显著跃升 | 经典前驱，单轨演化稳定性弱 |
| **GEPA** (Genetic-Pareto) | 2025–2026 / ICLR Oral | Stanford / UCB / MIT | Prompt / Tool Schema / 规则 | 轨迹反思（Actionable Side Info）+ Pareto 前沿选择 | 仅需 20–100 样本实现高性价比提升 | 轻量文本优化强基线，不改底层执行代码 |
| **HyperAgents** | `2603.19461` (2026.03) | UBC / Vector / NYU | Task + Meta 统一程序 | **元认知自修改**：修改“生成改进的机制本身” | 实现跨领域开放式自改进 | 元进化上限方向，适合对照 Meta-Evolver |
| **Meta-Harness** | `2603.28052` (2026.03) | Stanford / MIT / KRAFTON | 端到端代码 Harness | Agentic Proposer 直接挂载文件系统读全量源码、分数与原始轨迹 | 成为 2026 Harness 优化标准强基线 | **必加对照基线**（105 上同组已在跑） |
| **Do Self-Evolving Agents Forget?** | `2605.09315` (2026.05) | UIUC 等 | 终身适应工作流/记忆 | 系统量化自进化过程中的旧能力退化（灾难性遗忘） | 无保留约束时新任务提升伴随旧任务显著退化 | 呼应我们 sentinel 回归防线与 CRSI 设计 |
| **Self-Harness** | `2606.09498` (2026.06) | Hangfan Zhang 等 | Prompt / Tool Wiring / 规则 | 弱点挖掘 → 极简定向补丁 → 严格回归测试三段循环 | 无需更强外部模型即可自主迭代 | 与 RRSI 思路相近但正则机制更轻 |
| **RHI** (Recursive Harness Self-Improvement) | `2607.15524` (2026.07) | Sakana AI / UCB | Prompt 级多步循环规范 | 基于修订历史的成对反馈（pairwise feedback）迭代提纯 | 低推理预算下同时提分降 Token | 轻量低成本路线参考 |
| **AutoSaddler** | `2608.23041` (2026.08 / NeurIPS 2026) | Microsoft / KAIST / POSTECH | Prompt / 工具 / 中间件代码 | 深度轨迹诊断 + 显式补丁分类学 + **`EvoDAG` 演化图**持久验证 | 显著缓解长程 Agent 改动的脆弱性与回归 | **强相关架构基线**（DAG 替代线性链） |
| **RRSI** (Regularized RSI) | `2609.24972` (2026.09) | Google Cloud AI / Stanford / UNC | Terminus-2 等代码 Harness | 时间退火编辑预算 + Critic + Pruner + 噪声带 $\delta$ | 主打防止 Harness 过拟合、提升 OOD 泛化 | **我方当前核心基线**（已完成 89 题复现与 49+32 对照） |
| **MoB** (Mixture of Self-Improving Branches) | `2609.37834` (2026.09) | Meta / Duke / UC Davis | 多分支 Harness 集合 + Router | 多并行分支 + 动态更新开发子集 + 测试时无标签轻量 Router | 较 Meta-Harness：Olympiad Math `+34.8%` rel（`46%→62%`）、TB2.0 `+11.6%` rel、SWE-bench Lite `+3.8%` rel | **⭐ 极高契合度**：破单轨局部最优与通/专冲突 |
| **Self-HPO** (Harness-Policy Optimization) | `2610.22791` (2026.10) | Microsoft Research | **Harness + Policy 权重协同** | 交替 **H-step**（自诊轨迹改 Harness）与 **P-step**（新 Harness 下 RL 训权重） | Qwen3.5-35B-A3B：均值 `57.8%→64.8%`；SWE-Verified `61.0%→69.5%`；Multilingual OOD `54.2%→59.7%`；Pro OOD `58.3%→65.2%`；协同收益大于单改之和 | **⭐ 最高壁垒路线**：与 105 上 `GradTop` RLVR/PEFT 形成独家协同 |
| **SIM / CRSI** (Self-Improvement Memory) | `2611.18856` (2026.11) | Google Cloud AI / DeepMind / Penn State | 跨基准/跨模型持续 Harness | **SIM 结构化账本**（按问题归档动机、预期、实测与上下文），指导保留/修订/删除旧补丁 | Coding 10 组配对延续均涨 `+2.36` pts（$p=0.003$, 9/10 胜）；Opus→Gemini 跨模型全 4 域领先 `+3.60` 至 `+11.33` pts | **⭐ RRSI 官方直系续作**，与我方 `rrsi/sim.py` 高度同源，需立即做差异化定位 |
| **ELITE** (Evaluation-Free RSI) | `2611.21056` (2026.11) | Schmidhuber 团队等 | Coding Agent 代码库 | **Explore-then-Integrate**：同父节点并行独立探索 → 分析机制互补/冗余/冲突 → 仅凭确定性结构与运行校验合并，**循环内 0 任务评测** | SWE-bench Pro：`60.0% → 85.6%`，匹配 DGM/HGM 且大幅压缩墙钟时间 | **⭐ 颠覆性省算力范式**：直击 98.3% 全量 Rollout 瓶颈 |
| **Waiting for Gödel** | `2612.06167` (2026.12) | Inherent Labs / EPFL | RSI 评测方法论 | 严格拆分 **Editor** 与 **Target**，固定 Target 测同预算下的 **Editor Advantage** | 终端分数上升但进化后 Editor 未稳定超越初始 Editor（仅单次编辑更省 Token） | **⭐ 论文评测防审稿人必用标尺** |

---

## 三、从我方 105 实证发现出发：真正尚未被占满的 4 个 Research Gaps

结合 [FINDINGS_AND_LESSONS.md](FINDINGS_AND_LESSONS.md) 中的真实实验数据，把“别人已经发了什么”和“我们发现但尚未被解决的问题”精准对齐：

### Gap 1：评估预算压缩 vs 通用基础设施补丁召回的“不对称剪枝矛盾”
- **我方实证**：在 `scaled_49evolve_32ood` 中，RRSI-v2.2 通过 Stage-1 `k=1` 靶向漏斗把 5 轮预算压到 564 rollouts（相对 5 轮 Vanilla 估算 ~1,000 约省 44%），但漏掉了通用底层补丁；而 Vanilla 在 `r2A`（`c92c6d6`）通过 `output_plumbing`（`tmux_session.py` 前缀增量提取）+ `config`（30/65 尾偏截断）+ Critic 拦截修复，将 49 题得分推到 `82/98 (83.67%)`。
- **现有文献盲区**：
  - `RRSI (2609.24972)` 靠全量硬评，极贵；
  - `ELITE (2611.21056)` 走极端“零评测合并”，但在 Terminal-Bench 这类强环境交互/细微 I/O 边界场景下，仅靠静态结构校验能否兜住类似“初版 30/30 截断写反”或隐式上下文回归仍是问号；
  - `v2.2` 靶向小样本漏斗对“高局部增益的专精补丁”灵敏，却对“单题增益弱但全局均值增益高的通用 I/O 补丁”存在系统性漏杀。
- **可切入创新**：**按补丁作用面（Scope-Aware）分流验证 + ELITE 式互补合并**——对高覆盖底层接口补丁（I/O、context、control_flow）与专精补丁采用不同验证通道，并在进入昂贵全量评测前先做**反事实单步回放 + 机制互补合并（Explore-then-Integrate-then-Confirm）**，把多条有效改动合成 1 个高密度候选再花一次全量评测。

### Gap 2：选择噪声锁定（Winner's Curse）与“真·元进化”度量缺口
- **我方实证**：89 题复现中 `r1A` 凭单次高波动（`141/178`）成为永久锚点，锁死 `r2–r4`；`Waiting for Gödel (2612.06167)` 刚指出许多 RSI 系统的提升并非来自 Editor 变强。
- **可切入创新**：
  1. 在选择循环中引入**选择集 / 确认集分离（Split-Confirmation / Lock-Before-Reveal）**与 Incumbent 动态复核，从统计学上打破单次高估锁死；
  2. 为 Meta-Evolver / SIM 建立 **Fixed-Target Editor Advantage** 基准，正面回答审稿人“你的元进化 / 记忆到底有没有让 Proposer 真正变强”。

### Gap 3：单轨“通/专二选一”冲突 → 轻量多分支组合与跨模型记忆迁移
- **我方实证**：v2.2 接受的 `FieldContractTool`（针对特定结构化契约任务）与 Vanilla 接受的 `tmux` 增量/30-65 截断（针对所有长会话任务）属于**正交维度**，但在单轨搜索中被迫互相竞争唯一 incumbent 席位。
- **现有文献盲区**：`MoB (2609.37834)` 展示了多分支 + 测试时 Router 的巨大潜力（TB2.0 `+11.6%` rel），但尚未结合 `SIM (2611.18856)` 的结构化记忆账本与 `AutoSaddler (2608.23041)` 的 `EvoDAG` 冲突治理，也未解决“何时合并进共享主干（Shared Trunk）、何时保留为路由专精分支（Routed Branch）”的自动化决策。
- **可切入创新**：**Trunk-and-Branches（共享主干 + 路由专精分支）架构**——通用底层补丁经确认并入共享主干（降低全任务基线成本与出错率），任务簇专精补丁保留在轻量分支并由 Router 按任务特征动态调用。

### Gap 4：开源小/中模型上的「PEFT-RLVR × Harness」低成本协同进化
- **背景**：`Self-HPO (2610.22791)` 刚证明在 35B MoE 模型上交替优化 Harness 与 Policy RL 能突破单边天花板（`61.0% → 69.5%`），但全参数/重型 RL 成本极高；而我方在 `remote-runner` 上已有成熟的 `peft-rl-clean-v2`（LoRA / PEFT-RLVR 治理体系）与 `RRSI`（Terminal-Bench Harness 体系）。
- **可切入创新**：研究 **PEFT-RLVR + Harness Co-Evolution**——当只更新低秩适配器（LoRA/DoRA/GradTop）与轻量化 Harness 时，二者如何在有限 GPU（4 卡）下形成正反馈：Harness 改变 rollout 的有效探索分布与奖励密度，解决 RL 冷启动/零奖励坍缩；LoRA RL 再吸收 Harness 暴露出的高频推理短板，并反过来简化 Harness 消除 Prompt 膨胀。

---

## 四、下一阶段 4 条可选技术路线对比

| 路线 | 核心定位 | 对标基线 | 算力 / API 成本 | 出结果速度 | 论文新意与上限 | 复用 105 现有资产 |
|---|---|---|---|---|---|---|
| **路线 1：RRSI-v3（Scope-Aware ELITE + 无偏确认）** | 解决“省 50%+ Rollout 且不漏通用底层补丁 + 破 Winner's Curse” | RRSI + Meta-Harness + ELITE | 低–中（借 `provider_a` + `n=8`） | **最快（1–2 周出完整消融）** | 中高（聚焦效率-泛化 Pareto 前沿） | **95%**（直接基于 `rrsi` + `49/32` 协议） |
| **路线 2：Trunk-and-Branches + SIM-DAG** | 通用主干合并 + 专精分支路由 + 因果可验 SIM 跨模型迁移 | RRSI + Meta-Harness + MoB + SIM | 中（需多分支与跨模型评测） | 中（2–4 周） | **高**（架构级突破，直接对标 TB2.1 + 跨模型 CRSI） | **85%**（复用 `sim.py` + `provider_a` 多模型 `gpt-6-sol` / `6.2-sol` / `astra`） |
| **路线 3：PEFT-Self-HPO（Harness × RLVR 协同）** | 开源模型上低秩 RL 与 Harness 交替协同进化，量化二者互惠机理 | Self-HPO + 纯 RLVR + 纯 Harness | 中–高（需 105 GPU 训 RL + Docker Rollout） | 中–慢（3–5 周） | **极高**（高壁垒大 Story，纯 API 组难复现） | **双仓联动**（`RSI-research` + `peft-rl-clean-v2`） |
| **路线 4：Evaluation-Free / Hybrid-Verify RSI 深度探索** | 系统检验 ELITE 免评测范式在长程终端环境（TB2.1）的失效边界，提出“零评合并 + 极简反事实门控” | ELITE + RRSI + Waiting for Gödel | **极低** | **快（1–2 周）** | 高（强实证 + 强方法论，附带 Editor Advantage 评测） | **90%**（可直接用现有 105 轨迹库做离线回放） |

---

## 五、推荐推进节奏（不浪费当前实验，平滑衔接）

1. **阶段 0（今晚 / 明日）— 现有双臂实验闭环与基础设施升级**：
   - 待 105 上 Step 4（32 题 Disjoint OOD）完成后，拉取并登记 `scaled_vanilla` + `scaled_v22` 最终 OOD 结果；
   - 根据 OOD 胜负格局正式做一次决策复盘：
     - 若 Vanilla `r2A` 在 OOD 显著领先 → 铁证支持 **Gap 1（通用补丁召回 + ELITE 合并）** 与 **路线 1 / 路线 2**；
     - 若 v2.2 在 OOD 持平或反超 → 铁证支持 **成本-泛化 Pareto** 与 **SIM / CRSI 跨模型延续**。
   - 清理 105 退出容器（释放 `~17.55 GiB` `/var`），在 `provider_a` 上完成 `n=8` 重型金丝雀压测（预期后续实验提速近 2x）。
2. **阶段 1（选定主线后的首周）— 文献精读与基线对齐**：
   - **P0 必精读（4 篇）**：`SIM / CRSI (2611.18856)`、`ELITE (2611.21056)`、`MoB (2609.37834)`、`Waiting for Gödel (2612.06167)`；
   - **P1 重点对照（3 篇）**：`Self-HPO (2610.22791)`、`AutoSaddler (2608.23041)`、`Meta-Harness (2603.28052)`；
   - **P2 补充参考（3 篇）**：`HyperAgents (2603.19461)`、`RHI (2607.15524)`、`Do Self-Evolving Agents Forget? (2605.09315)`。
3. **阶段 2 — 先在 `<LOCAL_REPO>` 走 `expctl.py new-exp` 登记新轨道，再启动 105 实测**：
   - 任何新范式实验均开启独立 `track` / `protocol_id`，严格不与历史 `scaled_49evolve_32ood` 混榜；
   - 每次关键迭代均记录 **Evolve / Disjoint OOD / Token 均值与中位数 / 总搜索 Rollouts / Editor Advantage** 五维指标，为后续论文写作直接沉淀干净素材。
