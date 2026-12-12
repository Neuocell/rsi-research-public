# Vanilla RRSI / scaled_vanilla

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi/runs_scaled/vanilla/coding`。状态：`running_r4B_recovery_four_rounds_adjudicated`。任务数 49，k=2，模型 `openai/gpt-6-sol`。

基线 S=0.7857142857142857；当前接受 incumbent S=0.8367346938775511、C=291599.7244897959。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

快照只有r0–r3裁决完成，r4候选存在但不能算第五轮完成。r1B b12c172后接受r2A c92c6d6；82/98，C=291599.72449，已报800搜索rollout。32题OOD pending。

## Step 4 OOD sync (2026-12-08)

The read-only 105 import completed the 32-task disjoint OOD evaluation. Vanilla reaches `24/32` with one honest missing slot (`compile-compcert`, three `CancelledError` attempts); this record retains `n_trials=32`, `passes=24`, and `missing=1`. v2.2 also reaches `24/32` with `missing=0`.

Vanilla used exactly 1,000 total rollouts and 117,493.7 seconds; v2.2 used 564 rollouts and 69,199.5 seconds. The matched five-round comparison gives 43.6% fewer rollouts and 41.1% less wall time for v2.2. Silent regression churn is `+8/-5` for v2.2 versus `+6/-3` for Vanilla. The evolved-arm union is `27/32 (84.4%)`, and the union including Base is `29/32 (90.6%)`.

The sanitized 32-task breakdown, exceptions, flip sets, and mean-versus-median token statistics are in `docs/evidence/scaled_ood_32task_analysis_20261208.json`. Mean token counts exceed medians because the OOD distribution is bimodal.
