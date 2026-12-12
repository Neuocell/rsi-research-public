# scaled_49evolve_32ood

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

## prism_v2_clean699dd65_envmatched_n4_v1

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| prism_v2_tb21_evolve49_ood32 | planned | — | — | — | — | — | — | — | — | — |

## scaled_49evolve_32ood

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| scaled_v22 | completed_evolve_and_ood | 49 | 2 | 0.785714 | 0.806122 | 0.020408 | 396984.218750 | 241084.284211 | -39.271066 | 564 |
| scaled_vanilla | completed_evolve_and_ood_1_missing | 49 | 2 | 0.785714 | 0.836735 | 0.051020 | 396984.218750 | 291599.724490 | -26.546268 | 1000 |

## 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| scaled_v22 | completed | 32 | 1 | 0.656200 | 0.750000 | 329710.900000 | 308325.600000 |
| scaled_vanilla | completed | 32 | 1 | 0.656200 | 0.750000 | 329710.900000 | 408736.100000 |
