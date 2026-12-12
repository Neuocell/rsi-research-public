# 实验时间线：2026-11-25—2026-12-07

日期按审计原始时间戳/报告所载日期归档；原始时间含UTC与无时区字符串，不能据此假定所有日期均为北京时间。逐候选时间保留在 run_record 的 history_rows，job起止时间在 [job_inventory](evidence/job_inventory.json)。

| 时间 | 里程碑 | 轨道 / 证据 | 结果或状态 |
|---|---|---|---|
| 11-25 | OpenAI-compatible接入、独立子集pilot | pilot；`9e2a02d`、`5306e1a`、`becc263` | 6题5/6（1 missing）；4题1/4→3/4，接受99f2cf4；同4题独立重复另登记 |
| 11-25—11-27 | 全89题基线恢复与组装 | repro；base/base_stable/base_targeted | 44/178→113/178→129/178；前两者是基础设施恢复阶段 |
| 11-27 | targeted trial repair与dpkg锁归因 | `7dfe8a7`、`abf39de`、`3be07b9` | 基线和失败语义稳定后进入搜索 |
| 11-27—11-28 | r0两候选评测及重裁决 | repro；r0A f4ba020 | 137/178，接受output_plumbing契约确认改动 |
| 11-28—12-01 | r1到r4；连续三轮无晋级 | repro；r1A e67cee8 | incumbent141/178，C118,219；5/20配置轮结束，STOP文件停止 |
| 12-02 | 旧运行诊断、四方向可行性验证 | feasibility Exp1/1c/2/3/4 | 自适应重采样、turn replay、3个CaT任务、4槽portfolio、10案例critic与meta反思；不合并TB得分 |
| 12-02 | v2.0实现与8题两轮A/B | `9673542`、`141c0f1`；ab_cmp | Vanilla15/16；v2.0仍13/16；72 vs24搜索rollout |
| 12-02—12-03 | v2.1修复 | `4a73e91`、`0dc979e` | prompt-only CaT、tmux标注、Stage-2与Stage-1 missing retry |
| 12-03—12-04 | formal20题三轮Vanilla/v2.1 | formal | Vanilla20/40→24/40→22/40；v2.1保持20/40 |
| 12-04 | v2.2筛选器修复并正式运行 | `64fcd2b` | v2.2 24/40；8f53eb0与96644e7接受；179搜索rollout |
| 12-04—12-05 | formal16题OOD恢复完成 | formal OOD | base12/16、Vanilla12/16、v2.1复用base、v2.2 14/16；零missing |
| 12-05 | 合并v2.2与scaled运行准备 | `9e5ec9d`、`cec2115`、`25ef34c` | 网络回收、分层任务；共享基线harness25ef34c |
| 12-05 | 追加3个策略隔离任务 | `605357d` | 旧50/34变为49 evolve、32 OOD、8隔离；基线77/98 |
| 12-05—12-06 | Arm B v2.2五轮完成 | scaled_v22 | r3B e67496d：79/98，C−39.27%，564搜索rollout |
| 12-06 | Arm A r1B、r2A成功 | scaled_vanilla；b12c172、c92c6d6 | 79/98→82/98；Critic修复30/65输出裁剪 |
| 12-07快照 | Arm A r0–r3已裁决，r4恢复中 | scaled_vanilla | r4A已有eval，r4B恢复；800已裁决搜索rollout；不能宣布五轮完成 |
| 12-07快照 | Step 4 OOD尚未启动/完成 | scaled 两臂 | 32题OOD pending；不要中断run_scaled_comparison.py |
| 12-07 12:20 UTC起 | 105 API provider比较及provider_a压力测试 | provider benchmark | provider_a/provider_c成功；provider_b两模型503；决定下轮优先provider_a |
| 12-07 | 集中治理仓库导入 | 本仓库 | 20条实验登记、160 job元数据、五轨道表格、协议、SOP与验证工具 |

时间范围条目表示阶段窗口，精确到轮/任务的时间请查对应 JSON；这避免从报告修改时间猜造每次实验启动时间。完整历史解释保留在 [archive](archive/)，当前修正统一见 [研究发现](FINDINGS_AND_LESSONS.md)。

| 12-08 | Step 4 OOD sync | scaled_49evolve_32ood | Read-only 105 import: v2.2 `24/32`, Vanilla `24/32` with `missing=1` on `compile-compcert`; 564 vs 1000 rollouts and 69,199.5 vs 117,493.7 s; evolved union `27/32`, Base-inclusive union `29/32` | 
