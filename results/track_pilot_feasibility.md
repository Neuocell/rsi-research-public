# pilot_feasibility

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

## exp1_adaptive_eval

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp1_adaptive_eval | completed_feasibility | 89 | — | — | — | — | — | — | — | — |

## exp1c_turn_replay

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp1c_turn_replay | completed_feasibility | — | — | — | — | — | — | — | — | — |

## exp2_challenger_cat

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp2_challenger_cat | completed_feasibility | 3 | — | — | — | — | — | — | — | — |

## exp3_portfolio_proposals

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp3_portfolio_proposals | completed_feasibility | — | — | — | — | — | — | — | — | — |

## exp4_critic_and_meta

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp4_critic_and_meta | completed_feasibility | — | — | — | — | — | — | — | — | — |

## pilot_4task

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| pilot_mixed | completed_recorded_rounds | 4 | 1 | 0.250000 | 0.750000 | 0.500000 | 18553.750000 | 15885.500000 | -14.381190 | — |

## pilot_6task

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| pilot_coding | baseline_only_infrastructure_missing_no_search | 6 | 1 | 0.833333 | 0.833333 | 0.000000 | 24090.200000 | 24090.200000 | 0.000000 | — |

## pilot_same4_repeat

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| heldout_repeat_base | finished_harbor_job | 4 | 1 | 0.250000 | 0.250000 | 0.000000 | 15846.250000 | 15846.250000 | 0.000000 | — |
| heldout_repeat_best | finished_harbor_job | 4 | 1 | 0.750000 | 0.750000 | 0.000000 | 18937.250000 | 18937.250000 | 0.000000 | — |

## routea_prism_v1_envmatched_n4_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| routea_prism_v1_envmatched_n4 | completed_tb21_32_tb41_skipped_by_operator | 32 | 1 | — | 0.843750 | — | — | 282575.600000 | — | 0 |

## stage0_tb21_n8_heavy8_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_n8_canary_provider_a | completed | 8 | 1 | — | 0.625000 | — | — | 549685.000000 | — | 8 |

## stage0_tb41_smoke2_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_tb41_smoke_2task | completed | 2 | 1 | — | 0.000000 | — | — | 367245.000000 | — | 2 |

## stage1a_offline_io_replay_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage1a_counterfactual_io_replay | completed | 81 | 1 | — | — | — | — | — | — | — |

## stage1b_prism_poc_tb21_32_tb41_30_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage1b_prism_conditional_poc | completed_poc_gate_not_met | 32 | 1 | 0.718750 | 0.687500 | -0.031250 | 310240 | 130628.900000 | -57.894243 | 0 |

## tb41_ood_v1_core30

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_tb41_base_core30 | completed_partial_17of30 | 30 | 1 | — | 0.133333 | — | — | 431056.100000 | — | — |

## tb41_ood_v1_rem13_n4_envmatched

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| routea_tb41_base_core30_rem13 | completed | 13 | 1 | 0.076923 | 0.076923 | 0.000000 | 1622515.900000 | 1622515.900000 | 0.000000 | — |

## 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| routea_prism_v1_envmatched_n4 | completed | 32 | 1 | — | 0.843750 | — | 282575.600000 |
