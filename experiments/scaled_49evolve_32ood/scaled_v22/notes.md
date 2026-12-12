# RRSI-v2.2 / scaled_v22

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi/runs_scaled/v2_2/coding`。状态：`completed_recorded_rounds`。任务数 49，k=2，模型 `openai/gpt-6-sol`。

基线 S=0.7857142857142857；当前接受 incumbent S=0.8061224489795918、C=241084.28421052633。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

5轮完成，20个候选中1个接受：r3B e67496d，79/98，C=241084.28421，564搜索rollout。32题OOD pending；−39.27%为均值token相对共享基线变化。

## Step 4 OOD sync (2026-12-08)

The read-only 105 import completed the 32-task disjoint OOD evaluation. The incumbent Evolve-OOD scores are v2.2 `24/32` (`missing=0`) and Vanilla `24/32` (`missing=1`); the missing Vanilla slot is `compile-compcert`, whose three heavy-repair attempts ended in `CancelledError`. The record therefore keeps `n_trials=32`, `passes=24`, and `missing=1`.

The v2.2 arm used 564 total rollouts and 69,199.5 seconds. Vanilla used 1,000 rollouts and 117,493.7 seconds. Relative to the matched five-round Vanilla budget this is a 43.6% rollout saving and 41.1% wall-time saving. OOD regression churn is `+8/-5` for v2.2 and `+6/-3` for Vanilla. The two evolved arms pass on an orthogonal union of `27/32 (84.4%)`; including shared Base passes, the union is `29/32 (90.6%)`.

Per-task rewards, exceptions, flip sets, and token mean/median statistics are recorded in `docs/evidence/scaled_ood_32task_analysis_20261208.json`. The OOD token distributions are strongly bimodal: mean totals are substantially above medians, so median and mean describe different cost regimes.
