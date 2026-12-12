# formal_16task_v21_v22

名称保留历史约定：实际 20 evolve × k=2；16 disjoint OOD × k=1。

按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。

## formal_evolve20

| exp_id | status | task_count | k | base_S | best_S | delta_S | base_C | best_C | delta_C_pct | rollouts |
|---|---|---|---|---|---|---|---|---|---|---|
| formal_v21 | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.500000 | 0.000000 | 138266.129032 | 138266.129032 | 0.000000 | 160 |
| formal_v22 | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.600000 | 0.100000 | 138266.129032 | 420561.868421 | 204.168397 | 179 |
| formal_vanilla | completed_recorded_rounds | 20 | 2 | 0.500000 | 0.550000 | 0.050000 | 138266.129032 | 286310.891892 | 107.072328 | 212 |

## 独立 OOD（不与 Evolve 混排）

| exp_id | status | tasks | k | base S | best S | base C | best C |
|---|---|---|---|---|---|---|---|
| formal_v21 | completed | 16 | 1 | 0.750000 | 0.750000 | 146388.800000 | 146388.800000 |
| formal_v22 | completed | 16 | 1 | 0.750000 | 0.875000 | 146388.800000 | 221323.500000 |
| formal_vanilla | completed | 16 | 1 | 0.750000 | 0.750000 | 146388.800000 | 155024.400000 |
