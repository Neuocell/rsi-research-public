# 实验总览（按轨道与协议隔离）

自动生成；禁止手改。best 表示当前已接受 incumbent，不是历史最高 S。C 为正 token 记录均值，非美元或搜索总成本；— 表示未知。

## repro_tb21_89

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

### baseline_recovery89

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline_base | finished_harbor_job | 89 | 2 | 0.247191 | 0.247191 | 0.000000 | 177936.476510 | 177936.476510 | 0.000000 | — |
| baseline_base_stable | finished_harbor_job | 89 | 2 | 0.634831 | 0.634831 | 0.000000 | 157497.780488 | 157497.780488 | 0.000000 | — |
| baseline_base_targeted | unfinished_or_assembled_job_check_evaluation_and_processes | 89 | 2 | 0.724719 | 0.724719 | 0.000000 | 149845.066667 | 149845.066667 | 0.000000 | — |

### repro_tb21_89

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| vanilla_reproduction | stopped_after_5_of_20_configured_rounds_STOP_file_present | 89 | 2 | 0.724719 | 0.792135 | 0.067416 | 149845.066667 | 118218.556886 | -21.106140 | 1780 |


## pilot_feasibility

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

### exp1_adaptive_eval

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp1_adaptive_eval | completed_feasibility | 89 | — | — | — | — | — | — | — | — |

### exp1c_turn_replay

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp1c_turn_replay | completed_feasibility | — | — | — | — | — | — | — | — | — |

### exp2_challenger_cat

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp2_challenger_cat | completed_feasibility | 3 | — | — | — | — | — | — | — | — |

### exp3_portfolio_proposals

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp3_portfolio_proposals | completed_feasibility | — | — | — | — | — | — | — | — | — |

### exp4_critic_and_meta

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| exp4_critic_and_meta | completed_feasibility | — | — | — | — | — | — | — | — | — |

### pilot_4task

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| pilot_mixed | completed_recorded_rounds | 4 | 1 | 0.250000 | 0.750000 | 0.500000 | 18553.750000 | 15885.500000 | -14.381190 | — |

### pilot_6task

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| pilot_coding | baseline_only_infrastructure_missing_no_search | 6 | 1 | 0.833333 | 0.833333 | 0.000000 | 24090.200000 | 24090.200000 | 0.000000 | — |

### pilot_same4_repeat

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| heldout_repeat_base | finished_harbor_job | 4 | 1 | 0.250000 | 0.250000 | 0.000000 | 15846.250000 | 15846.250000 | 0.000000 | — |
| heldout_repeat_best | finished_harbor_job | 4 | 1 | 0.750000 | 0.750000 | 0.000000 | 18937.250000 | 18937.250000 | 0.000000 | — |

### routea_prism_v1_envmatched_n4_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| routea_prism_v1_envmatched_n4 | completed_tb21_32_tb41_skipped_by_operator | 32 | 1 | — | 0.843750 | — | — | 282575.600000 | — | 0 |

### stage0_tb21_n8_heavy8_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_n8_canary_provider_a | completed | 8 | 1 | — | 0.625000 | — | — | 549685.000000 | — | 8 |

### stage0_tb41_smoke2_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_tb41_smoke_2task | completed | 2 | 1 | — | 0.000000 | — | — | 367245.000000 | — | 2 |

### stage1a_offline_io_replay_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage1a_counterfactual_io_replay | completed | 81 | 1 | — | — | — | — | — | — | — |

### stage1b_prism_poc_tb21_32_tb41_30_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage1b_prism_conditional_poc | completed_poc_gate_not_met | 32 | 1 | 0.718750 | 0.687500 | -0.031250 | 310240 | 130628.900000 | -57.894243 | 0 |

### tb41_ood_v1_core30

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| stage0_tb41_base_core30 | completed_partial_17of30 | 30 | 1 | — | 0.133333 | — | — | 431056.100000 | — | — |

### tb41_ood_v1_rem13_n4_envmatched

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| routea_tb41_base_core30_rem13 | completed | 13 | 1 | 0.076923 | 0.076923 | 0.000000 | 1622515.900000 | 1622515.900000 | 0.000000 | — |

### 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| routea_prism_v1_envmatched_n4 | completed | 32 | 1 | — | 0.843750 | — | 282575.600000 |

## ab_cmp_8task_v20

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

### ab_cmp_8task_v20

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| ab_v20 | completed_recorded_rounds | 8 | 2 | 0.812500 | 0.812500 | 0.000000 | 294471.692308 | 294471.692308 | 0.000000 | 24 |
| ab_vanilla | completed_recorded_rounds | 8 | 2 | 0.812500 | 0.937500 | 0.125000 | 294471.692308 | 363278.933333 | 23.366335 | 72 |


## formal_16task_v21_v22

名称保留历史约定：实际 20 evolve × k=2；16 disjoint OOD × k=1。

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

### formal_evolve20

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| formal_v21 | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.500000 | 0.000000 | 138266.129032 | 138266.129032 | 0.000000 | 160 |
| formal_v22 | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.600000 | 0.100000 | 138266.129032 | 420561.868421 | 204.168397 | 179 |
| formal_vanilla | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.550000 | 0.050000 | 138266.129032 | 286310.891892 | 107.072328 | 212 |

### 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| formal_v21 | completed | 16 | 1 | 0.750000 | 0.750000 | 146388.800000 | 146388.800000 |
| formal_v22 | completed | 16 | 1 | 0.750000 | 0.875000 | 146388.800000 | 221323.500000 |
| formal_vanilla | completed | 16 | 1 | 0.750000 | 0.750000 | 146388.800000 | 155024.400000 |

## scaled_49evolve_32ood

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

### prism_v2_clean699dd65_envmatched_n4_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| prism_v2_tb21_evolve49_ood32 | planned | — | — | — | — | — | — | — | — | — |

### scaled_49evolve_32ood

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| scaled_v22 | completed_evolve_and_ood | 49 | 2 | 0.785714 | 0.806122 | 0.020408 | 396984.218750 | 241084.284211 | -39.271066 | 564 |
| scaled_vanilla | completed_evolve_and_ood_1_missing | 49 | 2 | 0.785714 | 0.836735 | 0.051020 | 396984.218750 | 291599.724490 | -26.546268 | 1000 |

### 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| scaled_v22 | completed | 32 | 1 | 0.656200 | 0.750000 | 329710.900000 | 308325.600000 |
| scaled_vanilla | completed | 32 | 1 | 0.656200 | 0.750000 | 329710.900000 | 408736.100000 |

