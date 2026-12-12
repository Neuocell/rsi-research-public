# Vanilla RRSI / formal_vanilla

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi-v2/runs_formal/vanilla/coding`。状态：`completed_recorded_rounds`。任务数 20，k=2，模型 `openai/gpt-6-sol`。

基线 S=0.5；当前接受 incumbent S=0.55、C=286310.8918918919。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

实际20题Evolve、16题OOD。历史最高S=0.60在r1A，最终接受incumbent是r2A 8510342、S=0.55。当前OOD12/16、missing=0。
