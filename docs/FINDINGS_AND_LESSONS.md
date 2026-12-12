# 研究发现与工程经验

证据截止：2026-12-07 的 105 只读审计。当前来源优先级：job eval/frontier → normalized run → 当前 summary → 历史 archive。来源与 SHA256 见 [审计清单](evidence/audit_manifest.json)，候选与逐轮明细见 [实验总表](../results/summary_overview.md)。此处区分观测、机制解释与待验证假设。

## 先看结论与分母

| 轨道 | 已记录结果 | 解释边界 |
|---|---|---|
| 89题复现 | 修复基线 129/178 → r0A 137/178 → r1A 141/178；r2–r4 无晋级 | 同一选择集上的接受轨迹；不是独立泛化估计 |
| 8题 A/B | Vanilla 13/16 → 15/16；v2.0 停在13/16 | 基线有1个 infra missing；CaT 与组件识别缺陷显著影响结果 |
| formal | **20 evolve**：Vanilla 20/40 → 22/40，v2.1 20/40，v2.2 24/40；**16 OOD**：12/16、12/16、14/16 | 共享 evolve 基线有5/40 missing；当前 OOD 已修复为零 missing |
| scaled | 49 evolve：Vanilla 77/98 → 82/98（4轮裁决）；v2.2 77/98 → 79/98（5轮裁决） | Vanilla r4B 恢复中，两臂32题 OOD均 pending；不是最终榜 |

S = reward sum / expected trials，缺失槽计零。C = 正数 policy input+output tokens 之和 / 正数 token 记录数，包含 cached input。C 不是所有 trial 均值、总搜索 token 或费用。例：89题基线 C=24,724,436/165=149,845.07；r1A C=19,742,499/167=118,218.56。总搜索成本还需要 proposer/critic、失败重试、baseline、OOD、容器时间和 API 调用账本。

## Winner's Curse 与 incumbent 锁定

89题实验的配置阈值 δ=0.017，calibration 的 2σ 约0.037289；r1A 的单次141/178成为后续固定比较锚点。历史报告用6个子代均值估计出 +0.033708（6 passes）的乐观差距。子代也改变了代码，因此这支持“选择噪声可能锁定 incumbent”的诊断，不能当作同一 harness 独立重复得到的无偏偏差估计。

后续应对晋级 incumbent 做独立重复、报告置信区间，并区分选择样本与确认样本。历史报告中“彻底根治 Winner's Curse”的措辞超出了当前证据；当前 import 保留原报告供溯源，不将其升级为已证明结论。

## rollout 瓶颈与组件覆盖

历史报告对 r2/r4 的测量：全量评测约占98.3%单轮时间；10个候选的1,780次 full eval 中，47/89题始终满分，8/89题始终零分。长期稳定不等于永远无用，sentinel 仍用于检测新回归。采样方案必须保留选择概率和全量确认，不能只挑容易改善的题。

原版主要覆盖 prompt/control_flow/output_plumbing，9类组件中6类未探索；formal v2.2 扩至8/9（缺 subagent），生成12候选、179搜索 rollouts；Vanilla 6候选、212（200 eval +12 smoke）。覆盖率衡量搜索空间，不能替代有效改动、OOD收益与总开销。feasibility 的4槽提案只有1/4通过语法检查，说明自由 JSON 草案需要 Workspace 编辑和编译反馈闭环。

## v2.0 → v2.1 → v2.2

| 版本 | 证据定位 | 修复与经验 |
|---|---|---|
| v2.0 `9673542` | 8题 A/B；24 vs72搜索 rollout | 宽提案+漏斗能降低评测量，但 CaT 把代码 diff 注入 prompt，误杀代码补丁；tmux 改动被误标 prompt；Stage-2 missing 重试不对称 |
| v2.1 `4a73e91`、`0dc979e` | formal v2.1 0晋级、160 rollout | CaT 仅使用模板提示增量；代码改动跳过 prompt trap；>=2.5x极端膨胀硬拒，其他成本软排序；补齐tmux组件标识与Stage-1/2重试 |
| v2.2 `64fcd2b` | formal 24/40，OOD14/16，179 rollout | Winsorized Hájek weights、frontier floor、Stage-1排序/提前中止对齐、heldout retry；改善实际筛选链路 |

formal v2.2 的 `8f53eb0` 修复 tmux delta，`96644e7` 加入 contract_path_tool。其 OOD 分数更高，但缺少拆分消融，不能独立归因于某一组件。C 从138,266增到420,562（+204.17%），OOD均值146,389→221,324；逐题相对 token 中位数下降（Evolve −2%、OOD −6.72%）与均值上升可同时成立。旧报告“全维度胜出/净省Token”必须注明采用中位数，不能覆盖均值成本。

## scaled Vanilla r2A：基础输出机制如何形成广泛收益

直接证据：[proposal/critic 修订记录](evidence/mechanism_and_feasibility.json)，以及 [scaled Vanilla run_record](../experiments/scaled_49evolve_32ood/scaled_vanilla/run_record.json)。

1. `r1B b12c172` 已把基线77/98提升为79/98，C降到286,676.96。
2. `r2A c92c6d6` 在该 incumbent 上联合修改 `output_plumbing` 与 `config`。tmux `_find_new_content` 只在旧 capture 去掉尾部空白后确实是当前 capture 的前缀时扣除旧内容；不能可靠对齐时保留 visible-screen fallback。其目的在于避免重复 scrollback 挤占上下文，同时不把任意内部匹配误当作新旧边界。
3. 对超过现有10,000-byte预算的输出，保留30%头部与65%尾部，并为省略标记留空间；长编译日志的最终错误/状态更可能留在可见尾部。它没有增加总体截断预算，也没有保留中间全部信息。
4. 首次 Critic `critic_a0` 明确拒绝：只把共享 portion_size 从50%改成30%会同时缩短头尾，实际并没有偏向尾部。`proposal_r1` 拆开 head_size 与 tail_size 后，`critic_a1` 接受。草案尝试过缩小 history_limit，但最终撤销；不能把未落地尝试描述为获胜机制。
5. 完整49×2评测达到82/98=0.836735，C=291,599.72，相对共享基线−26.55%。相对r1B，S多3/98，而C约增1.72%；“r2A本身降26.55%成本”会混淆累计效果与增量效果。

机制解释：终端观测是所有任务共享的感知接口；改善观测的新鲜度与诊断保留，可能惠及提案未列出的长会话任务。当前证据证明该联合补丁被接受及其评测表现，还没有 prefix-only 与30/65的独立消融，也没有 scaled OOD结果，故不宣称因果贡献已分离。

## v2.2 漏斗为何可能错过通用补丁

scaled v2.2 共20提案、8类组件、564搜索 rollout，仅 `r3B e67496d` 晋级，S=79/98、C=241,084.28（−39.27%）。候选详细 Stage-1 选择、估计、Critic 理由完整保留于 run_record。Stage-1用 k=1 的靶向/边界/sentinel 小样本筛选，再做确认；收益分散在许多任务的基础设施补丁，在少量声明靶向题上可能只有弱信号。早期噪声、hit门槛与成本约束可能在充分确认前剪掉它们。这是由候选记录和机制支持的解释，**尚无把同一个 c92c6d6 反事实投入同一漏斗的直接实验**。

“省44%”的分母要写清：五轮 Vanilla 若维持每轮196 full eval +4 smoke，共约1,000；1−564/1000=43.6%，属于等轮数预算估计。截至快照 Vanilla只完成四轮，已报800；1−564/800=29.5%，但双方轮数不同。不能把43.6%作为已完成的五轮实测结论。

最小后续对照：固定同一候选池，比较原漏斗与为通用 I/O 补丁保留随机全量确认名额；记录误剪率、通过率、总rollout、token与wall time。先完成既定 Step 4 OOD，再登记新实验。不能用 OOD 结果反向调参后仍称其为 heldout。

## 105 基础设施经验

- 隔离8题而非继续混入算法零分：break-filter-js-from-html、model-extraction-relu-logits、crack-7z-hash 为网关过滤；torch-pipeline-parallelism 为1800s verifier timeout；reshard-c4-data 缺离线fixture；vulnerable-secret、两道 feal cryptanalysis 为策略限制。精确原因见协议配置。隔离后49+32+8=89，evolve/OOD互斥。
- 历史 scaled 基线曾按50×2写0.77，当前应为77/98=0.785714；旧脚本注释50/34不作为分母依据。
- 此机器出现约31个 Docker network 的地址池/网络分配上限，必须把它作为本机配置经验，不能说 Docker 通用硬上限。只清理经确认无容器占用的网络；不得影响运行中实验。
- `guard_disk.sh` 的镜像驱逐可能让后续任务重新拉取镜像，造成网络、延迟与missing；记录被驱逐镜像和失败类型。监测用 `df -h / /home`，不盲目复制 `/home` 运行目录。
- 同一 trial 的恢复、base_targeted组装、Stage-1复用与OOD重试可能重复出现在多个 job 目录。160 job是审计覆盖数，不是160次独立实验，更不能直接把trial目录数相加当成本。

## 导入差异清单

formal名称中的16指OOD，evolve实际20；旧 formal summary 的OOD为11/16与7/16等missing版本，当前v2.2 summary/job eval已为12/16、12/16、14/16。pilot `heldout_repeat_*` 是相同4题的独立重复，不是未见题OOD。配置默认Claude与实际job模型不同，以运行配置为准。小比较Vanilla `wall_s=0`是未填测量，登记为null而非零耗时。feasibility JSON未记录模型，gpt-6-sol/provider_c来自历史报告并单独注明证据级别。

完整12条异常见 audit_manifest。没有记录的 commit、阶段耗时和 rollout 分摊保留null；repo_git_commit是审计时HEAD，harness_base_commit来自运行trajectory，两者不可混用。

## Step 4 scaled OOD (2026-12-08)

The completed held-out OOD evaluation gives Evolve-OOD parity at `24/32` for v2.2 and Vanilla. Vanilla has one missing slot, `compile-compcert`, after three `CancelledError` attempts; its denominator remains `n_trials=32`, with `passes=24` and `missing=1`. Base is `21/32` with no missing slots. The v2.2 and Vanilla evolved arms cover `27/32 (84.4%)` in union, rising to `29/32 (90.6%)` when Base is included.

The matched five-round compute record is 564 versus 1,000 total rollouts (`-43.6%`) and 69,199.5 versus 117,493.7 seconds (`-41.1%`). These are completed five-round measurements. Silent regression churn is `+8/-5` for v2.2 and `+6/-3` for Vanilla.

Per-task OOD evidence is sanitized in `docs/evidence/scaled_ood_32task_analysis_20261208.json`. Mean token totals are much higher than medians for the arms, showing a bimodal OOD token distribution; both statistics are retained. Exceptions remain explicit and are never converted into passes.


## Stage 1-A: counterfactual I/O replay (2026-12-08)

Completed local-orchestrated, read-only offline replay with zero API calls/containers/remote writes. Exact task sets were checked: 49 Evolve tasks ? k=2 (98 trajectories) and 32 OOD base tasks ? k=1, plus 32+32 final-arm OOD trajectories for detector evaluation. The base groups contain 2,332 saved terminal observations; all 76 observations above 10,000 bytes were already truncated historically. Budget utilization clearly distinguishes the buggy 30/30 draft (60%) from r2A final 30/65 (95%), but missing bytes cannot be reconstructed.

Prism activates on 25/1,662 Evolve observations (14/49 tasks) and 7/670 OOD observations (5/32 tasks). On separate whole-pane stream stress tests, all-tail-diagnostic retention improves from base 37/63 to 63/63 in Evolve and 12/20 to 20/20 in OOD, with some head-context loss. These are stream-retention measurements, not evidence of higher task success. No aligned full tmux capture pairs exist in the inspected files: real-capture error rates are null. On 780 deliberately constructed transitions seeded from 130 real pane streams, prefix-only avoids the 260/520 nonprefix drops seen in base and r0D; this adversarial rate is not a real-task prevalence estimate.

The frozen runaway detector is not ready to stop tasks: across 96 OOD trajectories it yields TP=2/FN=5/FP=2/TN=79 with 8 unknown labels. It flags Vanilla mteb-leaderboard at 1,107,115 of 2,230,006 tokens, misses regex-chess (1,367,126), and incorrectly flags two passing Vanilla trajectories. Preserve the failed result rather than tuning thresholds on held-out data. Cached input is counted once; unknown rewards remain unknown.

Runtime is state-sensitive: first full replay 10.964 s (81-task core 9.962 s); final repeat 4.451 s (core 3.722 s, SSH-inclusive 4.788 s). The <10 s condition was not consistently satisfied. S/C remain null. Source hashes, denominators, per-arm confusion counts, token reconciliation and limitations are in `docs/evidence/stage1a_counterfactual_io_replay_20261208.json`; method details and reproduction instructions are in the experiment notes.


## Stage 1-B live PoC acceptance (2026-12-09)

Operator-supplied audited results, registered locally without SSH. Prism release a906779 on detached evaluator 699dd65, base 25ef34c, provider_a/openai/gpt-6-sol. Stage 0C2 remains completed_partial_17of30: strict 4/30, missing13; paired cached17 is 4/17. Subsequent image pre-pulls do not change that historical denominator.

Prism TB2.1-32 gives 22/32, missing5, versus repaired Clean Base23/32. It gains five and loses three valid Base passes (all timeouts) plus three missing Base passes. Zero observed non-timeout logic regressions among Base passes is promising, but does not mean zero logic failures or zero churn. All32 trajectory mean259098.4 versus494034/458969/429841 is lower by47.6%/43.5%/39.7%; result-valid C=130628.9 has n=23, not32. This excludes unknown aggregate retry/aborted costs and is not a causal efficiency estimate.

TB4.1 cached17 falls to1/17 from4/17; positive-token C273608.7(n15) versus431056.1(n17). Prism1800s versus Base28800s timeout is a confound. sound-change-cascade's 85/85 FieldContract-active events and timeout identify a sticky-state/latency defect hypothesis; activity does not establish repeated prompt injection (generic hint is one-shot). Test expiry with actual prompt counts. heat-pump-warranty reaches18/20 but binary reward0; session-window-debug fails one of nine tests with conditional modules dormant, consistent with k=1 variation rather than proof of sampling-only causation.

Seven tmux RuntimeErrors at n8 versus zero at n2 repair motivate lower-concurrency diagnostics; selected retries are not controlled causal evidence. Zero observed soft-stall false positives does not establish sensitivity. USTC temporary apt mirror restoration plus proxy stripping addresses setup connectivity; keep infrastructure fixes distinct from algorithm gains.

Stage 1-B gate: NO-GO for Stage 2 full evolution (22<26, no positive full Core30 result). Evidence registration is accepted, efficacy is not. Preserve exact denominators and preregister timeout-matched, transient-contract and concurrency ablations. Previously evaluated OOD is development-exposed. Full churn, failure labels, provenance and comparability limits are in experiments/pilot_feasibility/stage1b_prism_conditional_poc/notes.md and run_record.json; this repaired Clean Base comparison does not silently rewrite earlier21/32 snapshots.

### 10.6 Stage 1-B Step-Latency & Timeout Forensics (2026-12-09)
- Offline decomposition of all `trajectory.json` step deltas (`CMD_WAIT` vs `NET_LLM_OVERHEAD`) cleared Prism-v1 and `FieldContract` of per-step slowdown: on `TB4.1 Prism-v1`, `NET_LLM_OVERHEAD` was `12.1s` (`n=8`) / `11.8s` (`n=2`), faster than `TB4.1 Base 0C2` (`14.4s`), and on `sound-change-cascade` (`1800s` timeout), LLM turns took only `6–8s` while ~25 minutes were spent polling `sleep 55` on a slow brute-force search script.
- The 6 `AgentTimeoutError` losses on `TB2.1-32` came from two environmental confounds acting together:
  1. **In-container package starvation (`CMD_WAIT` `7.9s -> 13.7s`, p90 `60.0s`)**: Restoring `deb.debian.org` (`31 KB/s`) after `tmux` install left agent-initiated `apt-get`/`pip`/`HuggingFace` downloads starved (`rstan-to-pystan` 18×60s, `compile-compcert` 21×60s, `extract-moves-from-video`, `make-doom-for-mips`, `count-dataset-tokens`).
  2. **Transient `provider_a` `n=8` tail-latency burst (`NET_LLM_OVERHEAD` `12.2s -> 21.2s`, p90 `46.7s`, `>=30s` 23.9%)**: Dropping to `n=2` in `rep1` immediately restored `NET_LLM_OVERHEAD` to `11.8s` (p50 `7.0s`, p90 `25.2s`).
- **Engineering takeaway**: Symmetric domestic `apt`/`pip` mirrors applied identically to ALL arms (Base and evolved) plus `n=4` concurrency are required to eliminate network/concurrency timeout confounding on 105.


### 10.7 Route A Results

Operator-supplied audited results registered locally. Release fb8c75f; evaluator/worktree699dd65; base25ef34c; dirty overlays explicitly recorded. Base rem13: 1/13, missing3, C=1,622,515.9 (positive-token n=9), 3600s cap. The historical17 plus rem13 completion anchor is5/30 (16.67%), separate from the main13 denominator and mixed-environment. All five passes finish in1.8-9.8min; the audit describes5-6 >=30min tasks, 0/6 passes and70%+ tokens (>1.06M reported mean across30). Exact pooled token denominator and long-task cohort remain unprovided. Use TB2.1 for iteration; reserve TB4.1 for final cross-generation OOD with a future1200s cap.

Prism-v1 TB2.1-32:27/32 (84.375%), missing0, no infra errors/timeouts, about58min; C=282,575.6 (n=32), median145,183, p90 706,441. Relative to historical CleanBase23/32: gains6, valid losses2, missing losses0; churn2/6=0.33. Paired median token change -1.64% (n=28); reported mean change -42.8% versus ~494k historical all32 trajectory mean. Score matches the v2.2/Vanilla oracle union27/32 with0 evolution rollouts; CleanBase union Prism29/32. Evaluation/development costs still apply. Telemetry958 events: trunc3065=13, contract86, soft-stall false positives0. Over495 steps, CMD_WAIT mean/p90=9.3/30.1s and NET_LLM_OVERHEAD mean/p50/p90=9.0/6.5/12.9s.

Route A uses provider_a and persistent USTC mirrors at n=4; historical arms used provider_c at n=4 without persistent mirrors. The32-task set was already development-inspected. Thus comparisons do not isolate Prism causally or constitute untouched holdout evidence. TB4.1 Prism was operator-skipped via exclusive-create sentinel after TB2.1 completion/status.json; estimated avoided cost ~2.5h/40M+ tokens motivated the Prism-v2 pivot. No combined62-task score is reported. Full task outcomes, provenance and limitations are in the two Route A experiment notes/run records.


### 10.8 Provider Reasoning Effort & Model-Routing Audit (2026-12-10)

Operator-supplied provider_a probe on 105, recorded locally without repeating the probe. Requested model: openai/gpt-6-sol; returned model: gpt-6.1-sol in all four reported observations.

| Requested reasoning_effort | reasoning_tokens | model_returned |
|---|---:|---|
| default (omitted) | 22 | gpt-6.1-sol |
| low | 9 | gpt-6.1-sol |
| medium | 10 | gpt-6.1-sol |
| high | 36 | gpt-6.1-sol |

These single probe observations do not identify the omitted server default as any named effort level. Provider routing can return a different model identity from the requested alias. Preserve both fields and leave unobserved values null.

All Stage 2+ multi-arm comparisons must preregister explicit reasoning_effort pinning (medium or high), declare search_reasoning_effort independently, and report model_requested/model_returned plus observed reasoning_tokens. Match effort across compared arms and retain sampling_params, including null values for omitted temperature/top_p/seed. Audit returned models before interpreting an arm difference; a requested alias alone does not establish model equivalence. Historical committed plans with omitted effort retain provider-default semantics and must not be rewritten.

The live Prism-v2 baseline audit reports H_0=70/98 (71.43%), missing=0, C=298,242 versus historical provider_c 77/98. Shorter provider_a output (-22%; 15.0 versus 19.0 episodes) and qemu-alpine-ssh's USTC mirror archive gap (-2 trials) are reported explanatory factors; this is not a matched provider ablation. C retains the positive-token denominator convention, and the exact token denominator was not supplied here. The 1a35939/ffca6fa non-infra VerifierTimeoutError scoring fix enabled a clean zero-rerun resume into Round 1.
