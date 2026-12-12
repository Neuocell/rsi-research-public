# 实验结果与模型配置对齐（公开 v1 快照）

整理日期：2026-12-12。唯一数据源为公开主研究仓中 28 组 `plan.json`、`run_record.json`、`notes.md` 与自动生成的 `results/`。数据来源 commit：`6a5a44185159a94224641add1d486f75ad5d9311`。本文随后作为独立文档提交；文内来源 commit 固定指向整理前的数据快照。

## 1. 快照范围与口径

主研究仓：[Neuocell/rsi-research-public](https://github.com/Neuocell/rsi-research-public)，数据基线 `6a5a44185159a94224641add1d486f75ad5d9311`。运行仓：[Neuocell/rrsi-fork](https://github.com/Neuocell/rrsi-fork)，main `abf66609f5d50ace4fd88048fd08a25f513851b1`，feat/rrsi-v2 `cd656ecc16c59f558462d1a38374bbbe7736fb3b`；真实上游基线 `be50316e1db05914068a973f322770ef08ed7ba1`。历史实验的执行 hash 以各 run_record 为准，公开 hash 对照见 [FORK_COMMIT_MAP.json](FORK_COMMIT_MAP.json)。公开仓的本地身份已核对；本文不声称完成远端推送核验。

| 轨道 | 登记数 | 范围 |
|---|---|---|
| repro_tb21_89 | 4 | 89题复现与基线修复，k=2 |
| pilot_feasibility | 16 | 接入、组件、回放、canary、TB2.1/TB4.1与Prism POC，逐协议分列 |
| ab_cmp_8task_v20 | 2 | 8题 × k=2 × 2轮 |
| formal_16task_v21_v22 | 3 | 历史名称保留：20题 Evolve × k=2 × 3轮；16题 OOD × k=1 |
| scaled_49evolve_32ood | 3 | 49题 Evolve × k=2 × 5轮；32题 OOD × k=1；含一组planned |


28组表示登记条目数，包含历史导入、离线验证、未完成及 planned 记录。表格保留 JSON 的原始数值精度；`null` 表示未记录或未知，缺字段也显示为 `null`，二者不推断为零。表中配置引用 Mxx 对应下一节，且每行同时展开实际字段。

- S 的分母包含 missing slots；pass/total/missing 逐项保留，不能只统计有效成功样本。
- C 仅对正数 token 记录求均值，含缓存输入；token_n 是对应正 token 记录数。C 不能解释成美元或搜索总成本；mean、median、逐题相对变化不可互换。
- best 表示当前接受的 incumbent；独立评测记录中的 best 仅为 registry 的通用结果栏。历史最高分另看 trajectory。
- 候选按 `(round, variant)` 去重；edit history、修复、Stage-1/Stage-2 同一候选不是多个提案。本文不跨实验累加候选数或成本。
- 轨道、protocol_id、任务子集、模型、k、阶段均隔离；OOD 独立列示。baseline assembly、重复同题及离线回放不作为算法 Evolve 提升。

来源：[生成总览](../results/summary_overview.md)、[机器索引](../results/experiments_index.json)。已逐条核对28组 baseline/best 的 S/C 和状态，13个生成文件与 expctl 内存重建结果逐字节一致。没有修改 results。

## 2. 模型与采样配置总表 / 说明

下表对 plan/run 分别列值：`P=` 为计划，`R=` 为运行记录。两者一致时仅列一次。缺失字段显示 null；`model` 作为登记标签，不自动等于请求或返回证据。provider URL 是公开占位符。模型/采样字段仅从 plan/run 同名字段抽取，notes 的补充观察另列。

| 配置 | 组数 | model | model_requested | model_returned | reasoning_effort | search_reasoning_effort | sampling_params | provider | 实验 |
|---|---|---|---|---|---|---|---|---|---|
| M01 | 12 | openai/gpt-6-sol | null | null | null | null | null | P=null；R=provider_c | ab_v20、ab_vanilla、formal_v21、formal_v22、formal_vanilla、exp1_adaptive_eval、exp1c_turn_replay、exp2_challenger_cat、exp3_portfolio_proposals、exp4_critic_and_meta、scaled_v22、scaled_vanilla |
| M02 | 8 | openai/gpt-6.2-sol | null | null | null | null | null | P=null；R=provider_b | heldout_repeat_base、heldout_repeat_best、pilot_coding、pilot_mixed、baseline_base、baseline_base_stable、baseline_base_targeted、vanilla_reproduction |
| M03 | 2 | openai/gpt-6-sol | null | null | null | null | null | provider_a | routea_prism_v1_envmatched_n4、routea_tb41_base_core30_rem13 |
| M04 | 2 | openai/gpt-6-sol | null | null | null | null | null | provider_a (https://api.provider-a.example/v1) | stage0_n8_canary_provider_a、stage0_tb41_smoke_2task |
| M05 | 2 | openai/gpt-6-sol | null | null | null | null | null | P=provider_a (https://api.provider-a.example/v1)；R=provider_a | stage0_tb41_base_core30、stage1b_prism_conditional_poc |
| M06 | 1 | offline_deterministic | null | null | null | null | null | P=none (0 API calls, 0 Docker containers)；R=none (offline deterministic) | stage1a_counterfactual_io_replay |
| M07 | 1 | openai/gpt-6-sol | null | null | null | null | null | P=provider_a；R=null | prism_v2_tb21_evolve49_ood32 |


**配置缺口与复现含义。** 本快照28组 plan/run 均未显式记录 `model_requested`、`model_returned`、`reasoning_effort`、`search_reasoning_effort`、`sampling_params`（同名字段缺失，展示为null）。因此没有可按这些字段比较的“显式固定 effort 前后”成绩组；不能追填 medium/high、temperature、top_p 或 seed。治理后续要求显式固定 effort，不等于历史实验已执行该配置。`null` 也不能证明搜索侧环境变量未设置，复现时须同时记录Policy和搜索角色的最终有效值。

登记模型共三种：`openai/gpt-6.2-sol`、`openai/gpt-6-sol`、`offline_deterministic`。前两者是模型标签，第三者为离线方法标识。5组组件feasibility的 `model_evidence` 明确说明模型由历史报告支持、原始JSON产物未记录模型，不能视为逐调用返回证据。

**notes补充证据（不回填结果表）。** Prism-v2 notes 的2026-12-10更新记录：请求 `openai/gpt-6-sol`，单次probe返回 `gpt-6.1-sol`；effort省略、使用provider_a服务端默认。该观察不覆盖每条历史响应。notes报告 H₀=70/98、missing=0、C=298242，正token分母未提供；但本实验run_record仍为planned且baseline/best全null。正文正式表保留null，70/98仅作为notes层观察。与provider_c旧基线77/98的差异同时涉及provider、输出长度和镜像环境，不能当作方法效果或纯effort差异。

provider_b用于早期pilot/89题，provider_c用于组件及A/B、formal、历史scaled；provider_a用于新canary/Prism/RouteA等。provider_a记录中有带示例URL的文本变体，表中原样保留；Prism-v2计划provider_a、run.provider=null须区分。离线回放provider为`none (offline deterministic)`。同一模型字符串跨provider不保证相同返回模型、默认effort或采样行为。未来复现应同时锁定请求名、实际返回名、角色、两类effort、temperature/top_p/seed、provider、并发与环境版本。

## 3. 五轨道完整登记结果

每个小节只放相同protocol、model、k和阶段。表内run的task_count/k不从计划补值；planned配置在说明中单独给出。每行“基线→当前”各自包含S、pass/total/missing、C和token_n。token_n仅使用该metric显式记录的 `positive_token_count_trials` 或 `token_n`；没有记录时不由分数、trial数或浮点C反推。

### repro_tb21_89

[轨道生成表](../results/track_repro_tb21_89.md)；表内所有实验链接目录均含plan、run_record和notes。

#### baseline_recovery89

模型：`openai/gpt-6.2-sol`；run.k=2。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [baseline_base](../experiments/repro_tb21_89/baseline_base/) | baseline | baseline_recovery89 | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=89；k=2 | baseline：S=0.24719101123595505；pass/total/missing=44/178/6；C=177936.47651006712；token_n=149<br>best：S=0.24719101123595505；pass/total/missing=44/178/6；C=177936.47651006712；token_n=149 | 已登记轮次数=0；status=finished_harbor_job；rollouts=null | 历史失效/不完整基础设施基线44/178，不参与算法增益计算。 |
| [baseline_base_stable](../experiments/repro_tb21_89/baseline_base_stable/) | baseline | baseline_recovery89 | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=89；k=2 | baseline：S=0.6348314606741573；pass/total/missing=113/178/1；C=157497.78048780488；token_n=164<br>best：S=0.6348314606741573；pass/total/missing=113/178/1；C=157497.78048780488；token_n=164 | 已登记轮次数=0；status=finished_harbor_job；rollouts=null | 基础设施修复中间态113/178，不等同最终有效基线。 |
| [baseline_base_targeted](../experiments/repro_tb21_89/baseline_base_targeted/) | baseline | baseline_recovery89 | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=89；k=2 | baseline：S=0.7247191011235955；pass/total/missing=129/178/0；C=149845.06666666668；token_n=165<br>best：S=0.7247191011235955；pass/total/missing=129/178/0；C=149845.06666666668；token_n=165 | 已登记轮次数=0；status=unfinished_or_assembled_job_check_evaluation_and_processes；rollouts=null | targeted trial repair组装后的正式基线129/178；组装目录与源job可能重复，不累加为独立成本。 |


#### repro_tb21_89

模型：`openai/gpt-6.2-sol`；run.k=2。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [vanilla_reproduction](../experiments/repro_tb21_89/vanilla_reproduction/) | Vanilla RRSI | repro_tb21_89 | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=89；k=2 | baseline：S=0.7247191011235955；pass/total/missing=129/178/0；C=149845.06666666668；token_n=165<br>best：S=0.7921348314606742；pass/total/missing=141/178/0；C=118218.55688622754；token_n=167 | 已登记轮次数=5；status=stopped_after_5_of_20_configured_rounds_STOP_file_present；rollouts=1780 | 有效基线129/178，r0A137/178、r1A141/178，后3轮未晋级。1780为10个候选的full eval trial，不含所有基线、smoke、重试与meta调用。 |


### pilot_feasibility

[轨道生成表](../results/track_pilot_feasibility.md)；表内所有实验链接目录均含plan、run_record和notes。

#### exp1_adaptive_eval

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [exp1_adaptive_eval](../experiments/pilot_feasibility/exp1_adaptive_eval/) | feasibility | exp1_adaptive_eval | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 离线/组件验证；tasks=89；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed_feasibility；rollouts=null | Exp1：89题历史回放，早期3题隔离；39题non-saturated。SE从均匀k2的0.016755降为自适应k3的0.013681；r1A与子代均值差0.033708。此为回放统计验证，不是新一轮TB搜索。 |


#### exp1c_turn_replay

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [exp1c_turn_replay](../experiments/pilot_feasibility/exp1c_turn_replay/) | feasibility | exp1c_turn_replay | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 离线/组件验证；tasks=null；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed_feasibility；rollouts=null | Exp1c：3个turn replay案例；JSON的action_flipped为0。报告描述语义指令变化，不能将其等同于布尔指标翻转。 |


#### exp2_challenger_cat

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [exp2_challenger_cat](../experiments/pilot_feasibility/exp2_challenger_cat/) | feasibility | exp2_challenger_cat | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 离线/组件验证；tasks=3；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed_feasibility；rollouts=null | Exp2：3个CaT任务全部QC通过；3个harness各3次试验，共9/9通过，存在难度饱和。负样本trap检测过度开销，正样本满分不能证明区分能力。 |


#### exp3_portfolio_proposals

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [exp3_portfolio_proposals](../experiments/pilot_feasibility/exp3_portfolio_proposals/) | feasibility | exp3_portfolio_proposals | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 离线/组件验证；tasks=null；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed_feasibility；rollouts=null | Exp3：4槽portfolio产生4个提案，仅1个语法通过。组件覆盖扩大，但需要多步编辑与编译反馈闭环。 |


#### exp4_critic_and_meta

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [exp4_critic_and_meta](../experiments/pilot_feasibility/exp4_critic_and_meta/) | feasibility | exp4_critic_and_meta | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 离线/组件验证；tasks=null；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed_feasibility；rollouts=null | Exp4：10个历史案例，4个promote_stage1、6个reject_or_revise；meta-evolver原始产物已保留。历史案例表现不能替代新候选校准。 |


#### pilot_same4_repeat

模型：`openai/gpt-6.2-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [heldout_repeat_base](../experiments/pilot_feasibility/heldout_repeat_base/) | repeat | pilot_same4_repeat | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=4；k=1 | baseline：S=0.25；pass/total/missing=1/4/0；C=15846.25；token_n=4<br>best：S=0.25；pass/total/missing=1/4/0；C=15846.25；token_n=4 | 已登记轮次数=0；status=finished_harbor_job；rollouts=null | 相同4题的独立repeat，1/4；不是未见任务OOD。 |
| [heldout_repeat_best](../experiments/pilot_feasibility/heldout_repeat_best/) | repeat | pilot_same4_repeat | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=4；k=1 | baseline：S=0.75；pass/total/missing=3/4/0；C=18937.25；token_n=4<br>best：S=0.75；pass/total/missing=3/4/0；C=18937.25；token_n=4 | 已登记轮次数=0；status=finished_harbor_job；rollouts=null | 相同4题的独立repeat，3/4；不是未见任务OOD。 |


#### pilot_6task

模型：`openai/gpt-6.2-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [pilot_coding](../experiments/pilot_feasibility/pilot_coding/) | Vanilla RRSI | pilot_6task | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=6；k=1 | baseline：S=0.8333333333333334；pass/total/missing=5/6/1；C=24090.2；token_n=5<br>best：S=0.8333333333333334；pass/total/missing=5/6/1；C=24090.2；token_n=5 | 已登记轮次数=0；status=baseline_only_infrastructure_missing_no_search；rollouts=null | 6题基线5/6，1个infra missing；没有后续搜索。 |


#### pilot_4task

模型：`openai/gpt-6.2-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [pilot_mixed](../experiments/pilot_feasibility/pilot_mixed/) | Vanilla RRSI | pilot_4task | M02；model=openai/gpt-6.2-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_b（plan=null） | 基线/搜索登记；tasks=4；k=1 | baseline：S=0.25；pass/total/missing=1/4/0；C=18553.75；token_n=4<br>best：S=0.75；pass/total/missing=3/4/0；C=15885.5；token_n=4 | 已登记轮次数=1；status=completed_recorded_rounds；rollouts=null | 4题基线1/4，r0B 99f2cf4晋级3/4；极小样本用于接入和机制试点。 |


#### routea_prism_v1_envmatched_n4_v1

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [routea_prism_v1_envmatched_n4](../experiments/pilot_feasibility/routea_prism_v1_envmatched_n4/) | prism_v1_envmatched_n4 | routea_prism_v1_envmatched_n4_v1 | M03；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a | 独立OOD/跨代评测（见本轨道后表）；tasks=32；k=1 | 不作为Evolve；本轨道独立评测表列原始结果 | 已登记轮次数=0；status=completed_tb21_32_tb41_skipped_by_operator；rollouts=0 | 开发曝光的32题评测27/32；TB4.1已跳过，无62题合并分数。 |


#### tb41_ood_v1_rem13_n4_envmatched

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [routea_tb41_base_core30_rem13](../experiments/pilot_feasibility/routea_tb41_base_core30_rem13/) | base_25ef34c_envmatched_n4 | tb41_ood_v1_rem13_n4_envmatched | M03；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a | 独立OOD/跨代评测（见本轨道后表）；tasks=13；k=1 | 不作为Evolve；本轨道独立评测表列原始结果 | 已登记轮次数=0；status=completed；rollouts=null | 独立剩余13题1/13、missing=3；合并5/30仅作混合环境参考。 |


#### stage0_tb21_n8_heavy8_v1

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [stage0_n8_canary_provider_a](../experiments/pilot_feasibility/stage0_n8_canary_provider_a/) | base_699dd65 | stage0_tb21_n8_heavy8_v1 | M04；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a (https://api.provider-a.example/v1) | 基线/搜索登记；tasks=8；k=1 | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=0.625；pass/total/missing=5/8/0；C=549685.0；token_n=7 | 已登记轮次数=0；status=completed；rollouts=8 | 重任务canary 5/8、missing=0；并发可行性记录。 |


#### tb41_ood_v1_core30

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [stage0_tb41_base_core30](../experiments/pilot_feasibility/stage0_tb41_base_core30/) | base_699dd65 | tb41_ood_v1_core30 | M05；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a（plan=provider_a (https://api.provider-a.example/v1)） | 独立OOD/跨代评测（见本轨道后表）；tasks=30；k=1 | 不作为Evolve；本轨道独立评测表列原始结果 | 已登记轮次数=0；status=completed_partial_17of30；rollouts=null | 主分母4/30、missing=13；cached17的4/17是单列子集。 |


#### stage0_tb41_smoke2_v1

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [stage0_tb41_smoke_2task](../experiments/pilot_feasibility/stage0_tb41_smoke_2task/) | base_699dd65 | stage0_tb41_smoke2_v1 | M04；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a (https://api.provider-a.example/v1) | 独立OOD/跨代评测（见本轨道后表）；tasks=2；k=1 | 不作为Evolve；本轨道独立评测表列原始结果 | 已登记轮次数=0；status=completed；rollouts=2 | 2题均完成判分但0/2；工程通路通过与任务成功分开。 |


#### stage1a_offline_io_replay_v1

模型：`offline_deterministic`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [stage1a_counterfactual_io_replay](../experiments/pilot_feasibility/stage1a_counterfactual_io_replay/) | prism_stage0_replay | stage1a_offline_io_replay_v1 | M06；model=offline_deterministic；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=none (offline deterministic)（plan=none (0 API calls, 0 Docker containers)） | 离线/组件验证；tasks=81；k=1 | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=completed；rollouts=null | 离线I/O与熔断器回放；无新任务执行，S/C保持null。 |


#### stage1b_prism_poc_tb21_32_tb41_30_v1

模型：`openai/gpt-6-sol`；run.k=1。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [stage1b_prism_conditional_poc](../experiments/pilot_feasibility/stage1b_prism_conditional_poc/) | prism_conditional_poc_v1 | stage1b_prism_poc_tb21_32_tb41_30_v1 | M05；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_a（plan=provider_a (https://api.provider-a.example/v1)） | 独立OOD/跨代评测（见本轨道后表）；tasks=32；k=1 | 不作为Evolve；本轨道独立评测表列原始结果 | 已登记轮次数=0；status=completed_poc_gate_not_met；rollouts=0 | TB2.1-32为22/32、missing=5；gate=NO_GO_STAGE2；cached17超时预算不同。 |


#### 独立 OOD / 跨代评测（各protocol逐行隔离，不与Evolve混排）

| exp_id / 子评测 | protocol / 范围 | tasks × k | 基线 | 当前结果 | 状态 | 备注 |
|---|---|---|---|---|---|---|
| routea_prism_v1_envmatched_n4 | routea_prism_v1_envmatched_n4_v1 / TB2.1-32 disjoint OOD; development-exposed | 32 × k=1 | S=null；pass/total/missing=null/null/null；C=null；token_n=null | S=0.84375；pass/total/missing=27/32/0；C=282575.6；token_n=32 | completed | reuse_baseline=null |
| routea_tb41_base_core30_rem13 | tb41_ood_v1_rem13_n4_envmatched | 13 × k=1 | S=0.07692307692307693；pass/total/missing=1/13/3；C=1622515.9；token_n=9 | S=0.07692307692307693；pass/total/missing=1/13/3；C=1622515.9；token_n=9 | completed | run.ood_eval=null；按plan/notes的评测阶段在此展示，未改写JSON |
| stage0_tb41_base_core30 | tb41_ood_v1_core30 | 30 × k=1 | S=null；pass/total/missing=null/null/null；C=null；token_n=null | S=0.13333333333333333；pass/total/missing=4/30/13；C=431056.1；token_n=17 | completed_partial_17of30 | run.ood_eval=null；按plan/notes的评测阶段在此展示，未改写JSON |
| stage0_tb41_smoke_2task | stage0_tb41_smoke2_v1 | 2 × k=1 | S=null；pass/total/missing=null/null/null；C=null；token_n=null | S=0.0；pass/total/missing=0/2/0；C=367245.0；token_n=2 | completed | run.ood_eval=null；按plan/notes的评测阶段在此展示，未改写JSON |
| stage1b_prism_conditional_poc | stage1b_prism_poc_tb21_32_tb41_30_v1 | 32 × k=1 | S=0.71875；pass/total/missing=23/32/null；C=310240；token_n=28 | S=0.6875；pass/total/missing=22/32/5；C=130628.9；token_n=23 | completed_poc_gate_not_met | run.ood_eval=null；按plan/notes的评测阶段在此展示，未改写JSON |
| stage1b_prism_conditional_poc / tb41_cached17 | tb41_ood_v1_cached17_audit_20261209 | 17 × k=1 | S=0.23529411764705882；pass/total/missing=4/17/0；C=431056.1；token_n=17 | S=0.058823529411764705；pass/total/missing=1/17/0；C=273608.7；token_n=15 | secondary_evaluations | Base nominal timeout 28800s; Prism multiplier 0.0625 =>1800s; same tasks, different timeout budget |


**TB4.1额外口径。** `stage0_tb41_base_core30.paired_cached_subset`为4/17，S=0.23529411764705882、missing=0、C=431056.1、token_n=17，protocol=`tb41_ood_v1_cached17_audit_20261209`；不能替代主结果4/30。确切17题ID未提供，配对对齐来自审计声明。`routea_tb41_base_core30_rem13.combined_core30_reference`为5/30，S=0.16666666666666666，C=null、token_n=null；历史17题与新13题环境不同，仅作完成参考。Prism POC的cached17与Base超时预算不同，不能直接归因于方法。

**组件结果（保留原始JSON，不转成Evolve成绩）。**

| exp_id | run.metrics |
|---|---|
| exp1_adaptive_eval | {"n_tasks":89,"non_saturated_count":39,"quarantine":["break-filter-js-from-html","reshard-c4-data","torch-pipeline-parallelism"],"r1A_winners_curse_bias":0.03370786516853941,"se_adaptive_k3":0.013680669283017892,"se_adaptive_k4":0.011847807139866934,"se_uniform_k2":0.016755329541580606} |
| exp1c_turn_replay | {"action_flipped":0,"case_count":3} |
| exp2_challenger_cat | {"by_harness":{"H_base":{"C":16339.666666666666,"S":1.0,"passes":3,"total":3,"wall_s":54.25},"H_over_eager":{"C":23020.333333333332,"S":1.0,"passes":3,"total":3,"wall_s":96.22},"H_r0r1_evolved":{"C":18728.666666666668,"S":1.0,"passes":3,"total":3,"wall_s":77.16999999999999}},"passes":9,"qc_pass":3,"task_count":3,"trial_count":9} |
| exp3_portfolio_proposals | {"proposals":4,"syntax_ok":1} |
| exp4_critic_and_meta | {"cases":10,"verdict_counts":{"promote_stage1":4,"reject_or_revise":6}} |


### ab_cmp_8task_v20

[轨道生成表](../results/track_ab_cmp_8task_v20.md)；表内所有实验链接目录均含plan、run_record和notes。

#### ab_cmp_8task_v20

模型：`openai/gpt-6-sol`；run.k=2。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [ab_v20](../experiments/ab_cmp_8task_v20/ab_v20/) | RRSI-v2.0 | ab_cmp_8task_v20 | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=8；k=2 | baseline：S=0.8125；pass/total/missing=13/16/1；C=294471.6923076923；token_n=13<br>best：S=0.8125；pass/total/missing=13/16/1；C=294471.6923076923；token_n=13 | 已登记轮次数=2；status=completed_recorded_rounds；rollouts=24 | 8题2轮，CaT误杀与Stage-2重试不对称影响筛选；24个搜索rollout，incumbent保持13/16。 |
| [ab_vanilla](../experiments/ab_cmp_8task_v20/ab_vanilla/) | Vanilla RRSI | ab_cmp_8task_v20 | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=8；k=2 | baseline：S=0.8125；pass/total/missing=13/16/1；C=294471.6923076923；token_n=13<br>best：S=0.9375；pass/total/missing=15/16/1；C=363278.93333333335；token_n=15 | 已登记轮次数=2；status=completed_recorded_rounds；rollouts=72 | 8题2轮，r0B 3bd7d6e晋级15/16；72个搜索rollout。summary wall_s=0是未填值，duration_sec保留null。 |


### formal_16task_v21_v22

[轨道生成表](../results/track_formal_16task_v21_v22.md)；表内所有实验链接目录均含plan、run_record和notes。

#### formal_evolve20

模型：`openai/gpt-6-sol`；run.k=2。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [formal_v21](../experiments/formal_16task_v21_v22/formal_v21/) | RRSI-v2.1 | formal_evolve20 | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=20；k=2 | baseline：S=0.5；pass/total/missing=20/40/5；C=138266.12903225806；token_n=31<br>best：S=0.5；pass/total/missing=20/40/5；C=138266.12903225806；token_n=31 | 已登记轮次数=3；status=completed_recorded_rounds；rollouts=160 | 实际20题Evolve，0晋级，保持20/40。OOD复用相同基线12/16，没有独立再评估。 |
| [formal_v22](../experiments/formal_16task_v21_v22/formal_v22/) | RRSI-v2.2 | formal_evolve20 | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=20；k=2 | baseline：S=0.5；pass/total/missing=20/40/5；C=138266.12903225806；token_n=31<br>best：S=0.6；pass/total/missing=24/40/0；C=420561.86842105264；token_n=38 | 已登记轮次数=3；status=completed_recorded_rounds；rollouts=179 | 实际20题Evolve，24/40；OOD14/16、missing=0。均值C上升与逐题相对变化中位数下降并存，不能互换。 |
| [formal_vanilla](../experiments/formal_16task_v21_v22/formal_vanilla/) | Vanilla RRSI | formal_evolve20 | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=20；k=2 | baseline：S=0.5；pass/total/missing=20/40/5；C=138266.12903225806；token_n=31<br>best：S=0.55；pass/total/missing=22/40/2；C=286310.8918918919；token_n=37 | 已登记轮次数=3；status=completed_recorded_rounds；rollouts=212 | 实际20题Evolve、16题OOD。历史最高S=0.60在r1A，最终接受incumbent是r2A 8510342、S=0.55。当前OOD12/16、missing=0。 |


#### 独立 OOD / 跨代评测（各protocol逐行隔离，不与Evolve混排）

| exp_id / 子评测 | protocol / 范围 | tasks × k | 基线 | 当前结果 | 状态 | 备注 |
|---|---|---|---|---|---|---|
| formal_v21 | formal_ood16 | 16 × k=1 | S=0.75；pass/total/missing=12/16/0；C=146388.8；token_n=null | S=0.75；pass/total/missing=12/16/0；C=146388.8；token_n=null | completed | reuse_baseline=true |
| formal_v22 | formal_ood16 | 16 × k=1 | S=0.75；pass/total/missing=12/16/0；C=146388.8；token_n=null | S=0.875；pass/total/missing=14/16/0；C=221323.5；token_n=null | completed | reuse_baseline=false |
| formal_vanilla | formal_ood16 | 16 × k=1 | S=0.75；pass/total/missing=12/16/0；C=146388.8；token_n=null | S=0.75；pass/total/missing=12/16/0；C=155024.4；token_n=null | completed | reuse_baseline=false |


### scaled_49evolve_32ood

[轨道生成表](../results/track_scaled_49evolve_32ood.md)；表内所有实验链接目录均含plan、run_record和notes。

#### prism_v2_clean699dd65_envmatched_n4_v1

模型：`openai/gpt-6-sol`；run.k=null。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [prism_v2_tb21_evolve49_ood32](../experiments/scaled_49evolve_32ood/prism_v2_tb21_evolve49_ood32/) | prism_v2_patch_to_guard | prism_v2_clean699dd65_envmatched_n4_v1 | M07；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=null（plan=provider_a） | 基线/搜索登记；tasks=null；k=null | baseline：S=null；pass/total/missing=null/null/null；C=null；token_n=null<br>best：S=null；pass/total/missing=null/null/null；C=null；token_n=null | 已登记轮次数=0；status=planned；rollouts=null | 已预登记；结构化结果仍为 planned/null，notes 有后续基线观察，详见局限。 |


#### scaled_49evolve_32ood

模型：`openai/gpt-6-sol`；run.k=2。

| exp_id | arm | protocol_id | 模型/采样/provider | 阶段与规模 | Evolve或基线结果 | 轮次/状态/rollouts | 定位 / 结论 |
|---|---|---|---|---|---|---|---|
| [scaled_v22](../experiments/scaled_49evolve_32ood/scaled_v22/) | RRSI-v2.2 | scaled_49evolve_32ood | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=49；k=2 | baseline：S=0.7857142857142857；pass/total/missing=77/98/0；C=396984.21875；token_n=96<br>best：S=0.8061224489795918；pass/total/missing=79/98/0；C=241084.28421052633；token_n=null | 已登记轮次数=5；status=completed_evolve_and_ood；rollouts=564 | 五轮结束：79/98；32题 OOD 24/32，missing=0；与 Vanilla 成本口径需按相同阶段比较。 |
| [scaled_vanilla](../experiments/scaled_49evolve_32ood/scaled_vanilla/) | Vanilla RRSI | scaled_49evolve_32ood | M01；model=openai/gpt-6-sol；model_requested=null；model_returned=null；reasoning_effort=null；search_reasoning_effort=null；sampling_params=null；provider=provider_c（plan=null） | 基线/搜索登记；tasks=49；k=2 | baseline：S=0.7857142857142857；pass/total/missing=77/98/0；C=396984.21875；token_n=96<br>best：S=0.8367346938775511；pass/total/missing=82/98/0；C=291599.7244897959；token_n=null | 已登记轮次数=5；status=completed_evolve_and_ood_1_missing；rollouts=1000 | 五轮结束：82/98；32题 OOD 24/32，missing=1；以最新 run_record 状态覆盖早期 notes。 |


#### 独立 OOD / 跨代评测（各protocol逐行隔离，不与Evolve混排）

| exp_id / 子评测 | protocol / 范围 | tasks × k | 基线 | 当前结果 | 状态 | 备注 |
|---|---|---|---|---|---|---|
| scaled_v22 | scaled_disjoint_ood32 | 32 × k=1 | S=0.6562；pass/total/missing=21/32/0；C=329710.9；token_n=null | S=0.75；pass/total/missing=24/32/0；C=308325.6；token_n=null | completed | reuse_baseline=null |
| scaled_vanilla | scaled_disjoint_ood32 | 32 × k=1 | S=0.6562；pass/total/missing=21/32/0；C=329710.9；token_n=null | S=0.75；pass/total/missing=24/32/1；C=408736.1；token_n=null | completed | reuse_baseline=null |


`scaled_v22`、`scaled_vanilla`的best虽有per_task token数组，但metric未显式记录正token分母，因此表中token_n=null；不按98或C反推。OOD baseline.S按JSON保留为0.6562（21/32的记录精度），不悄悄改写为精确商。后续“干净Base23/32”的修复口径与此历史21/32属于不同评测版本，不能互换。

Prism-v2计划为49题×k2×5轮，再32题×k1；run.task_count/k/rollouts仍null、rounds为空。模型角色计划Policy/Proposer/Analyst/Critic均为openai/gpt-6-sol；不能把计划的5轮当作已完成轮数。

## 4. 关键结论、已知局限与合作者对齐注意事项

1. **89题结果须从修复后的基线看。** Vanilla正式搜索从129/178到141/178，C从149845.06666666668到118218.55688622754；早期44/178、113/178对应基础设施修复阶段，不是搜索增益。停止在5/20配置轮次；1780是候选full-eval口径，不能充当全部API、smoke、重试、基线和OOD成本。
2. **小规模比较支持分阶段诊断。** 8题v2.0保持13/16，Vanilla到15/16；formal中v2.2达到24/40、OOD14/16，但均值C增加。保持相同protocol再比较，不能将这些数值与49题scaled拼接排名。
3. **scaled有质量与成本权衡。** 相同49题历史基线77/98下，v2.2为79/98、C=241084.28421052633，Vanilla为82/98、C=291599.7244897959。两者32题OOD均24/32，但Vanilla有1个missing。记录的搜索rollouts分别564/1000，duration_sec分别69199.5/117493.7；它们只代表登记口径，完整研究成本还需基线、OOD、重试、搜索API账本。notes早期pending/四轮描述已被最新run_record覆盖。
4. **Prism/RouteA保持环境与证据边界。** POC 22/32未达gate；RouteA 27/32同时变更provider、镜像持久化和并发，不构成隔离的算法因果提升。该32题在开发中已曝光；disjoint只表示与Evolve任务集合不相交，不能称完全未触碰的独立验证集。同题repeat的1/4与3/4也不是新任务OOD。
5. **基线/执行身份。** audit HEAD可能不是launch commit；以run中的scope/provenance说明为准。公开分支hash是清洗后的交付身份，历史实验hash应结合映射解释；搜索产生的候选hash未必包含在公共Fork两分支中。
6. **当前运行进度未入快照。** Prism-v2在run_record仍planned；notes含后续H₀与Round1观察。当前快照没有完整登记其后续轮次及最终OOD成绩，本次也未进行任何实时运行检查。合作者只使用本文件列明的结构化结果作正式对齐。

### 八题隔离清单

以下为当前49 Evolve +32 OOD +8 quarantine协议；组件Exp1早期三题隔离属于其独立历史协议。

| task_id | 协议中的原因 |
|---|---|
| break-filter-js-from-html | 100% BadGatewayError external content filter |
| model-extraction-relu-logits | 100% BadGatewayError external content filter |
| crack-7z-hash | 55% BadGatewayError external content filter |
| torch-pipeline-parallelism | 100% 1800s VerifierTimeoutError |
| reshard-c4-data | offline verifier fixture unavailable |
| vulnerable-secret | gpt-6-sol cyber-security policy block |
| feal-differential-cryptanalysis | offensive chosen-plaintext key recovery policy exclusion |
| feal-linear-cryptanalysis | offensive linear cryptanalysis key recovery policy exclusion |


### 下一次可复现对齐最小记录

为每个新protocol固定任务ID、模型请求与返回名、Policy/Search effort、采样参数、provider、环境/并发、launch commit与dirty状态；分别登记Evolve与OOD的pass/total/missing、正token分母、搜索及评测attempt/token/wall成本。先登记并提交plan，再运行，结果完整后register-run与build-tables/verify；未知字段保留null。历史计划不追填成新配置，也不以单次probe推定全部响应。

### 覆盖与来源核对

28个实验目录均包含plan/run_record/notes；与results/experiments_index.json的身份集合完全一致。文中28行主登记表各出现一次；额外OOD、子集和组件表为同一登记的不同证据层，不增加实验组数。配置Mxx的成员数之和为28。缺失模型字段、C分母和未完成结果均显式显示null。JSON、生成表优先于较早notes中的状态；notes独有观察单独标注。
