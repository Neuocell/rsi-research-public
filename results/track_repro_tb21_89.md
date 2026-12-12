# repro_tb21_89

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

## baseline_recovery89

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline_base | finished_harbor_job | 89 | 2 | 0.247191 | 0.247191 | 0.000000 | 177936.476510 | 177936.476510 | 0.000000 | — |
| baseline_base_stable | finished_harbor_job | 89 | 2 | 0.634831 | 0.634831 | 0.000000 | 157497.780488 | 157497.780488 | 0.000000 | — |
| baseline_base_targeted | unfinished_or_assembled_job_check_evaluation_and_processes | 89 | 2 | 0.724719 | 0.724719 | 0.000000 | 149845.066667 | 149845.066667 | 0.000000 | — |

## repro_tb21_89

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| vanilla_reproduction | stopped_after_5_of_20_configured_rounds_STOP_file_present | 89 | 2 | 0.724719 | 0.792135 | 0.067416 | 149845.066667 | 118218.556886 | -21.106140 | 1780 |

