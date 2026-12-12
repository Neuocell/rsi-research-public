# 89题基线组装 base_targeted

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi/runs/coding/jobs/base_targeted`。状态：`unfinished_or_assembled_job_check_evaluation_and_processes`。任务数 89，k=2，模型 `openai/gpt-6.2-sol`。

基线 S=0.7247191011235955；当前接受 incumbent S=0.7247191011235955、C=149845.06666666668。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

targeted trial repair组装后的正式基线129/178；组装目录与源job可能重复，不累加为独立成本。
