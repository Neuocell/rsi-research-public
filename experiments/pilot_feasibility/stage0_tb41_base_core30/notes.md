# Stage 0C2 audited partial Core-30 anchor

Audit supplied by operator on 2026-12-09; registered locally without SSH or raw-log retrieval. Evaluator/repo 699dd65; harness base 25ef34c; openai/gpt-6-sol; provider_a; k=1. Existing plan remains unchanged.

Status: completed_partial_17of30. Frozen protocol tb41_ood_v1 / eval_core_stratified_30 (plan ID tb41_ood_v1_core30). Strict result: **4/30 = 0.133333, missing=13**. The evaluated cached paired subset is **4/17 = 0.235294**; it must never replace the primary denominator. Positive valid token records: n=17, mean C=431056.1, median=239851, p90=1081750; policy blocks=0.

Jobs under <REMOTE_WORKSPACE>/rrsi/runs_stage0_v3/jobs/: tb41_base_core30, tb41_base_core30_rep1, tb41_base_core30_rep2. Original record's remote_path lacked /jobs/; registration corrects it. Existing TB2.1 two-task repair evidence remains separate and preserved.

| Passing task | Seconds | Tokens |
|---|---:|---:|
| heat-pump-warranty | 589.6 | 1651460 |
| session-window-debug | 106.7 | 50789 |
| shadow-relay | 166.8 | 244097 |
| sound-change-cascade | 453.6 | 1081750 |

The audited missing count is 13: image-cache/proxy timeouts at 127.0.0.1:7892 affected setup. The audit additionally reports layout-config-recreation's manually stopped idle loop: 515 steps, about 3h and 152.5M tokens under a 28800s timeout. It is not added as a fourteenth missing slot. Detailed missing membership was not supplied. Nine remaining TB4.1 images were subsequently pre-pulled on 2026-12-09; cache readiness does not retroactively complete this historical anchor.

The cached17 result is registered as a distinct descriptive subset (tb41_ood_v1_cached17_audit_20261209), not a replacement protocol or a full Core-30 success result. Exact 17 task IDs are not supplied, so task_ids stays null; paired alignment is the operator audit's assertion. Aggregate duration and unsupplied measurements remain null.
