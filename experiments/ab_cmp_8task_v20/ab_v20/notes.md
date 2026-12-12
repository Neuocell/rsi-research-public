# RRSI-v2.0 / ab_v20

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi-v2/runs_cmp/v2/coding`。状态：`completed_recorded_rounds`。任务数 8，k=2，模型 `openai/gpt-6-sol`。

基线 S=0.8125；当前接受 incumbent S=0.8125、C=294471.6923076923。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

8题2轮，CaT误杀与Stage-2重试不对称影响筛选；24个搜索rollout，incumbent保持13/16。
