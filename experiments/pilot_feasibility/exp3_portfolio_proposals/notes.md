# 组件可行性 exp3_portfolio_proposals

来源：105 只读审计，时间 2026-12-07T12:26:02.860553+00:00。

远端：`<REMOTE_WORKSPACE>/rrsi_v2_feasibility/exp3_portfolio_proposals.json`。状态：`completed_feasibility`。任务数 None，k=None，模型 `openai/gpt-6-sol`。

基线 S=None；当前接受 incumbent S=None、C=None。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。

导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。

## 本实验速记

Exp3：4槽portfolio产生4个提案，仅1个语法通过。组件覆盖扩大，但需要多步编辑与编译反馈闭环。
