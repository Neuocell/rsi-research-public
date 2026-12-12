# 下一版实验方案（V3）：基于干净基线 `699dd65` 与 `Prism-RSI` 的无训练闭源模型路线

> 日期：2026-12-08 · 维护仓：`<LOCAL_REPO>`  
> 关联协议：[clean_baseline_v2.json](../configs/protocols/clean_baseline_v2.json) · [tb41_ood_protocol.json](../configs/protocols/tb41_ood_protocol.json) · [tb21_tracks.json](../configs/protocols/tb21_tracks.json)  
> 关联方法论：[NEXT_GEN_PROPOSAL_TRAINING_FREE.md](NEXT_GEN_PROPOSAL_TRAINING_FREE.md) · [LITERATURE_AND_TECH_ROADMAP_2026.md](LITERATURE_AND_TECH_ROADMAP_2026.md)

---

## 一、已完成的前置底座与锁定版本

### 1. 105 宿主机空间与并发就绪
- **安全清理释放 `112 GiB`**：已删除 33 个已退出 Harbor TB2.1 容器及 3 个确认无引用的旧 `/var/tmp` 目录（`lingbot_contest_storage` 62G、`opsd_qwen3_4b_paper_main_seed42_smoke` 19G、`rlvr-1016` 18G），**完整保留**被 `peft-rl-clean-v2` 引用的 `/var/tmp/opsd_qwen3_4b_paper_main_seed42_capacity`（48G）。
- **`/var` 可用空间**：从 `13 GiB (96%)` 恢复至 **`125 GiB (56%)`**，同时满足 `n=8` 高并发容器可写层需求与 TB4.1 预构建镜像存储需求。
- **Provider 与并发策略**：后续新实验默认切换至 **`provider_a`**（105 实测 8 并发 24/24 100% 通过、均值 `3.68s`、长上下文支持 Prompt Caching），保留 `provider_c` 为 Fallback #1；并发提升至 **`n=8`**（先过重型金丝雀压测，并加动态网络上限 `min(8, max(2, 28 - active_bridge_networks))`）。

### 2. 锁定干净评测器基线（`rrsi_clean_eval_v2_20261208`）
- **固定评测代码版本**：`<REMOTE_WORKSPACE>/rrsi` commit **`699dd65`**（`25/25` 单元测试通过），修复了历史上导致 `heldout_base` 虚低与重试目录错位的两个关键缺陷：
  1. `RewardFileNotFoundError` 改判为 `infra_failure` 触发自动重试（仅当 `verifier/test-stdout.txt` 明确记录 Agent 占用 `dpkg` 锁时才判 Agent `0.0`）；
  2. 在 `[:k]` 切片之前先过滤所有 `infra_failure` 目录，彻底防止坏目录挤掉修复成功的新 trial。
- **历史异常排查结论**：核查 `runs_scaled` 与 `runs/coding` 全量异常分布，`AgentTimeoutError` / `VerifierTimeoutError` / `dpkg lock` 归 Agent 责任；`RewardFileNotFoundError` / `CancelledError` / `EnvironmentStartTimeoutError` / Docker `RuntimeError` / `OSError` 均已完整覆盖进 `infra_failure`；TB2.1 的 3 道风控题与 5 道坏题已隔离，新基线可直接冻结使用。

### 3. 锁定双代际评测任务集
- **Evolve 源集**：`TB2.1-49`（49 题分层干净集，`k=2`）——与既有 `RRSI / Meta-Harness / AutoSaddler / MoB` 对齐。
- **OOD Layer 1（同代互斥盲测）**：`TB2.1-32`（32 题互斥集，`k=1`）。
- **OOD Layer 2（跨代高难盲测 — Terminal-Bench 4.1）**：基于 `terminal-bench/terminal-bench@4.1.0`（66 题，与 TB2.1 **0 重合**），固化 [tb41_ood_protocol.json](../configs/protocols/tb41_ood_protocol.json)：
  - **隔离 9 题**（详见协议文件）：
    - 3 道 H100 GPU 题（105 Docker 无 GPU runtime）：`fp8-rmsnorm-gemm`、`jax-speedrun-gpu`、`math-eval-grader`；
    - 4 道极端磁盘/超长 Verifier 题：`takens-embedding-lean`（51.2GB）、`data-anonymization`（7200s）、`distributed-dedup`（3900s）、`formal-crypto`（5400s + 密码分析风控）；
    - 2 道高风控安全题：`interleaved-vigenere`、`uefi-bootkit`。
  - **可用干净集（`eval_full_cpu_clean_57`，57 题，覆盖全 7 领域）**：Software 16、Science 13、Operations 9、ML 8、Hardware 5、Media 4、Security 2（`html-js-filter`、`shadow-relay` 标注 `watch_policy`，首次冒烟确认无风控误杀）。
  - **快速分层核心集（`eval_core_stratified_30`，30 题，覆盖全 7 领域）**：Software 8、Science 7、Operations 5、ML 4、Hardware 3、Media 2、Security 1，优先选 `storage <= 15GB` 且 `verifier_timeout <= 1200s`，`n=8` 下约 35–45 分钟跑完一轮！
  - *(微调约定：若实际冒烟发现个别题存在镜像拉取失败或风控拦截，按 `AGENTS.md` 升级为 `tb41_ood_v2`，严禁静默改动原协议 ID。)*

---

## 二、下一版实验总览（围绕 `Prism-RSI` 的 4 阶段递进方案）

核心研究假设（源自我们 `scaled_49evolve_32ood` 实测的 **`+8/-5` & `+6/-3` 静默回归震荡** 与 **`Base ∪ v2.2 ∪ Vanilla = 29/32 (90.6%)` 条件组合上界**）：
> 在闭源模型无训练（Training-Free）设定下，突破单轨 Harness RSI 天花板与成本瓶颈的关键，在于将单体全局补丁升级为 **「Tier-0 零回归共享主干 + Tier-1 状态条件激活模块 + Patch-to-Guard 回归窄化 + 零容器离线反事实筛选」**。

| 阶段 | 名称 | 目的与验收门槛（Go / No-Go） | 预计耗时与成本 |
| :--- | :--- | :--- | :--- |
| **Stage 0** | **基建冒烟与干净基线重锚** | 1) 部署 105 `~/.config/rrsi/providers.env` 切换 `provider_a`；<br/>2) 跑 8 题重型金丝雀压测确认 `n=8` 零报错；<br/>3) 跑 2 题 TB4.1（`react-lead-form`、`vf2-speedup-networkx`）确认镜像拉取与 `harbor` 端到端跑通；<br/>4) 在 `699dd65` 下补齐并锁定干净 `Base` 分数（重跑 `heldout_base` 的 2 道原 `RewardFileNotFoundError` 题 + 跑通 `tb41_core_stratified_30` Base 基线） | **~1.5 小时**，极低成本（~40 trials） |
| **Stage 1** | **核心假设快速 PoC（先证故事成立！）** | **P1-A（零 Docker 成本）**：构建离线 tmux 日志确定性反事实回放器，在历史 49 题日志上验证 `<5s` 检出有效 I/O 修复并拦截 `r2A` 初版 30/30 截断 Bug；<br/>**P1-B（关键破局实验）**：不重跑 5 轮进化，直接将现有 `Base + r2A(guard) + v2.2(conditional) + Token 尾爆熔断` 组成 **`Prism` 条件原型**，在干净 `TB2.1-32` 与 `TB4.1-30` 上盲测。<br/>**Go 门槛**：`TB2.1-32` 突破单一臂 `24/32` 达 **`≥26–27/32`** 且均值/中位数 Token 同步改善，或 `TB4.1-30` 显著超越 Base 与单臂！ | **~1–2 小时**（~62 trials） |
| **Stage 2** | **固定干净基线上的正式 4 臂主实验** | 在 `<LOCAL_REPO>` 新建独立轨道 `prism_v1_clean_tb21_tb41`，使用 `699dd65` + `provider_a` + `n=8` + **`gpt-6-sol`（Policy = Proposer，真自改进）**，在 `TB2.1-49 (k=2, 5轮)` 上跑完整 4 臂对照，并在 **`TB2.1-32` + `TB4.1-30`（及最终冲表跑 `TB4.1-57`）** 双层 OOD 评测：<br/>1) `Vanilla RRSI`（正则单轨全量基线）<br/>2) `RRSI-v2.2`（或 `Meta-Harness` 档案基线）<br/>3) `Prism-RSI w/o Patch-to-Guard`（核心消融：验证谓词窄化降低 Churn Ratio 的净贡献）<br/>4) **`Prism-RSI`（完整版）** | 约 **1.5–2 天**（`n=8` 较旧 `n=4` 提速近 2x；复用共享 Base） |
| **Stage 3** | **顶会拉满竞争力加分项（高空间档 + 跨模型迁移 + Editor Advantage）** | 1) **高提分空间档验证**：在 `gpt-5.6-sol` 上跑精简对照（预期 Base 更低、净提分幅度更大、统计显著性极强）；<br/>2) **零重搜跨模型迁移（对标 `SIM 2611.18856`）**：把 Stage 2 的 `Prism` 模块库 + `Causal-SIM` 迁移至 **`gpt-6.2-sol`**，在 `TB4.1-30/57` 上对比「纯代码迁移」vs「模块库 + 谓词重标定」；<br/>3) **Fixed-Target Editor Advantage（正面回应 `Waiting for Gödel 2612.06167`）**：固定 $H_0$，同预算对比裸 Proposer 与 `Prism-RSI` Proposer 的有效非退化补丁率与 Churn Ratio。 | 约 **1–1.5 天** |

---

## 三、每阶段强制汇报的五维核心指标（直接对齐论文主表）

从 Stage 1 起，所有新轨道实验在 `<LOCAL_REPO>` 登记时统一追踪以下 5 维指标：
1. **泛化能力**：`TB2.1-49 Evolve S`、`TB2.1-32 Disjoint OOD S`、`TB4.1-30/57 Cross-Gen OOD S`（全部附 `pass/total` 与 `missing=0` 审计）；
2. **非退化质量（核心卖点）**：相对 Base 的 **Gain / Loss 翻转数** 与 **Churn Ratio（$|\mathcal{T}^-| / |\mathcal{T}^+|$）**；
3. **推理效率双口径**：OOD **均值 Token `C`** 与 **逐题中位数 ΔC%**（同时检验是否消除尾爆与简单题加税）；
4. **搜索效率**：总 Search Rollouts、总墙钟耗时、单次净 OOD 增益消耗的 Rollouts；
5. **元进化有效性（Stage 3）**：固定 Target $H_0$ 下的 **Editor Advantage**（有效非退化补丁命中率 & 单次有效修改 Token 消耗）。

---

## 四、执行纪律与下一步动作

1. **严格轨道隔离**：所有在 `699dd65` 干净评测器与 `provider_a` 上启动的新实验，必须通过 `python scripts/expctl.py new-exp` 登记到新轨道/新 `protocol_id`，**严禁**将新旧基线结果混排。
2. **优先顺序**：建议先执行 **Stage 0（基建切换 + `n=8` 金丝雀 + TB4.1 2 题冒烟 + 干净 Base 基准）**，全部跑绿后立刻执行 **Stage 1（离线反事实回放 + `Prism` 条件组合 PoC）**——用不到 3 小时算力先把最核心的科学假设实证钉死，再投入 Stage 2 完整 4 臂大榜。
