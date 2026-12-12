# Prism-v2 端到端实验流程：HEAD 0a73210 代码审计

> 审计日期：2026-12-11。代码基准：`0a732105bfd85037299f94364a3ad6a419104cb4`。本文区分实际实现、原生委托与历史操作者报告，不代表本次核验了远端运行或API效果。
>
> 路径纠正：HEAD没有 `prototypes/prism_v2/`，实际入口导入 `prototypes/prism_v2_evolve/`。本次读取该目录全部8个文件、入口、计划、notes、轨道配置及三份治理文档，并追踪 `prototypes/prism_v1_harness/apply_overlay.py`。
>
> **源码可核验边界**：本地没有 `_ref_699dd65/`，也没有原生 `rrsi/selection.py`、`rrsi/loop.py`、`rrsi/analyst.py` 的函数体。manifest是哈希和部分AST签名，不能据此重建选择公式、trace采样或Analyst内部机制。本文明确标注这些缺口，不把未实现或不可见逻辑写成已核验功能。全程不使用网络/SSH，不读取 `.env.local`，不手工读取或修改 `results/`；收尾verify会依其实现只读检查生成表。

## 1. 实验定位、核心问题与关键边界

Prism-v2是 **Training-Free RSI**：不训练Policy模型权重，通过搜索角色修改可执行harness，再在冻结任务集评测和更新incumbent。计划核心问题：运行状态条件化的回归窄化能否保留收益，并相对不区分作用域的搜索降低full-confirmation churn。Causal-SIM记录配对观测，不代表已识别的因果效应。

权威来源：[入口脚本](../scripts/run_prism_v2.py) 的 `frozen_config()`、[plan.json](../experiments/scaled_49evolve_32ood/prism_v2_tb21_evolve49_ood32/plan.json)、[轨道配置](../configs/protocols/tb21_tracks.json) 的 `tracks.scaled_49evolve_32ood`。

| 项目 | 实际值 |
|---|---|
| track | `scaled_49evolve_32ood` |
| exp_id / arm | `prism_v2_tb21_evolve49_ood32` / `prism_v2_patch_to_guard` |
| protocol_id | `prism_v2_clean699dd65_envmatched_n4_v1` |
| Evolve | **49题 × k=2 × 5 rounds**；H₀另做98 trials |
| 最终评测 | **32 Disjoint OOD × k=1**；当前入口没有TB4.1流程 |
| 分层 | Evolve easy26/frontier9/hard7/near_ceiling7；OOD easy20/frontier5/hard2/near_ceiling5 |
| 隔离 | 49+32=81 clean，另隔离8题；入口检查联合81个唯一任务 |
| 角色模型 | Policy、Proposer、Analyst、Critic全部 `openai/gpt-6-sol` |
| provider | `provider_a`；执行允许主机 `provider_a` 或 `provider_a` |
| 三层版本 | 本地审计HEAD `0a73210`；native评测仓 `699dd65`；计划harness base `25ef34c` |

冻结任务、模型配置、k、轮数、预算、选择参数与共享setup；候选进化的是harness diff。每轮候选从同一incumbent分支，不能把评测器、隐藏测试或共享环境setup当成可搜索对象。轨道里的历史subsets路径属于旧scaled实验，不能替代Prism运行路径。

**H₀是env-only commit。** `setup_isolated_repo()` 从699dd65创建 `evolve/prism_v2`，只提交 `third_party/harbor_terminus2/tmux_session.py` 的镜像setup，保留Base原有prefix、截断和agent逻辑；不会预装Prism-v1的 `prism_modules.py`。H₀具体commit运行时生成，写入clone的 `.git/prism_h0.json`，本地不能预填。

**32题OOD曾在Prism-v1开发曝光。** 当前只可称冻结的post-search/disjoint OOD，不能称完全未触碰的独立验证集。现有循环禁止其参与racing、SIM与选择，但无法消除历史曝光。

**模型别名和effort必须分别追踪。** 当前plan没有 `reasoning_effort`、`search_reasoning_effort`。Policy只在前者非空时追加 `--agent-kwarg reasoning_effort=...`；搜索侧优先config.search_reasoning_effort，其次config.RRSI_SEARCH_REASONING_EFFORT，再其次继承进程同名变量，允许low/medium/high/None。因此plan省略并不充分证明搜索侧没固定effort。native调用保留openai前缀路由，API模型名为gpt-6-sol。`install_usage_client()`记录搜索响应requested/returned model、effort、reasoning_tokens；本地没有为所有Policy调用安装同等响应hook。

[notes](../experiments/scaled_49evolve_32ood/prism_v2_tb21_evolve49_ood32/notes.md) 的2026-12-10更新是操作者报告：H₀=70/98、missing0、C=298242、effort省略；probe返回gpt-6.1-sol。probe不能证明每条历史响应的返回模型，C的正token分母未提供。旧provider_c 77/98与之存在provider/环境混杂。未来“Stage 2+多臂研究阶段”要求显式固定medium/high，不等于本循环内部Stage-2确认已自动固定；不能倒填历史plan。

## 2. 端到端流程图（Mermaid）与总览表

```mermaid
flowchart TD
    A["默认 dry-run；execute 要求 Linux 和 committed clean plan"] --> B["provider、磁盘、bridge 与 protected main 699dd65 校验"]
    B --> C["运行锁；release 身份；shared clone 与 manifest 校验"]
    C --> D["env-only H0；冻结 setup AST；bootstrap 49 x k2"]
    D --> E["Round 1 至 5：冻结 incumbent 与 round_context"]
    E --> F["原生 Analyst 与 SIM；此前轮次 Causal-SIM"]
    F --> G["串行生成 A/B/C/D 四个 scope 草案"]
    G --> H["draft gates 与 commit；AST freeze、smoke、critic、条件 I/O gate"]
    H --> I["Stage-1：最多 20 frontier 加 4 sentinel；最多 3 候选 k1"]
    I --> J["churn 排序 top2 加符合条件的 trunk fast-track"]
    I --> K["按排名找首个 gains 至少 2 且 losses 为 1 至 6 的父候选"]
    K --> L["最多一个 narrowing child；同一 incumbent 重建；最多 10 题 k1"]
    L --> M{"保留要求的收益且无已测回归或缺失？"}
    M -->|是| N["加入 full confirmation 名单"]
    M -->|否| O["拒绝 child 晋级，保留观测"]
    J --> P["Stage-2：复用本候选 slot0，补齐 full49 x k2"]
    N --> P
    P --> Q["完整配对候选交 native select_round；附加成本门槛"]
    Q --> R["winner fast-forward，否则保留 incumbent"]
    O --> S["Causal-SIM、frontier、metrics 与原子 checkpoint"]
    R --> S
    S --> T{"已完成 5 个连续 round checkpoint？"}
    T -->|否| E
    T -->|是| U["自动最终 OOD：TB2.1-32 x k1"]
    U --> V["summary 与成本账本；人工审核后 expctl 入库"]
```

| 角色/阶段 | 实际职责与参数 |
|---|---|
| Policy | Harbor内执行当前候选harness，openai/gpt-6-sol |
| Analyst | 委托native analyze，使用incumbent traces/per_task；按incumbent/job缓存报告 |
| Proposer | native Run._draft；m_gen=4是数量，driver普通for循环串行调用，**没有4草案并行执行器** |
| Critic | draft原生review，加review_calibrated；parse fallback拒绝 |
| Scope | A trunk；B/C conditional；D exploration；保留trunk racing |
| 并发 | primary n=4；一次infra repair n=2；不足容量不自动降n |
| Stage-1 | v2_m_stage1=3；max_frontier20+sentinel4，最多24题k1 |
| Narrowing | 最多1 child/轮、最多10题k1 |
| Stage-2 | stage2_candidates=2基本名额；trunk及child可各加1，计划上界4个 |
| 选择 | delta=0.04、beta0=0.10、beta1=40.0；dS≤0另要求已测成本不增 |
| racing排序 | churn_penalty=0.03，正成本百分比另乘0.005 |
| 预算 | reserved evaluation slots上限5000；token/dollar预算null |

来源：[driver.py](../prototypes/prism_v2_evolve/driver.py) `_round_v2()`、[scope_portfolio.py](../prototypes/prism_v2_evolve/scope_portfolio.py)、[backend](../prototypes/prism_v2_evolve/rrsi_backend.py) `NativeRRSIBackend.__init__()`。

## 3. 启动前校验与对称环境隔离

### 3.1 发布与原生源校验

入口无execute只打印config；dry-run与execute互斥。execute要求Linux和plan。`verify_plan()`逐项比较frozen_config，要求question/hypothesis/budget/stop_conditions/metrics_5d非空，发布仓clean，plan等于当前HEAD已提交内容；随后把发布仓HEAD写入release_commit。

`execute_native()`检查操作员提供的API环境、provider允许主机、/var至少20GiB、bridge余量和protected main，再加 `.prism.lock`；release.json已有时必须与config完全相同。不会读取凭据文件。

| 用途 | 路径/身份 |
|---|---|
| protected native仓 | `<REMOTE_WORKSPACE>/rrsi`，main必须指向699dd65 |
| 独立clone | `<REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve` |
| clone方式 | `git clone --shared --no-checkout`，共享objects，不共享refs/index |
| branch | `evolve/prism_v2`；clone主checkout随后detached在H₀ |
| 输出根/native runs | `<REMOTE_WORKSPACE>/rrsi/runs_prism_v2` / 其 `coding/` |
| candidate worktree | `runs_prism_v2/coding/wt/r{t}{variant}` |
| candidate branch | `{Run._branch_prefix}/r{t}{variant}`；本地缺prefix构造函数体，不写死 |
| Python | `<REMOTE_WORKSPACE>/rrsi/domains/coding/.venv/bin/python` |

`verify_native_sources()`遍历 [manifest](../prototypes/prism_v2_evolve/native_api_manifest.json) 的13条路径，UTF-8-sig读取、CRLF转LF后SHA-256比对sha256_lf。覆盖loop/config/llm/propose/critic/evaluate/selection/adaptive_eval/sim/meta_evolve/gitops、coding adapter、run_eval.sh；**不包括Analyst源文件**。校验后才导入clone原生模块，并拒绝clone外已缓存的native imports；退出再次确认protected main未变。

### 3.2 env-only setup与候选AST冻结

[apply_overlay.py](../prototypes/prism_v1_harness/apply_overlay.py) 的 `apply_overlay(...,env_only=True)`核验Base文件hash，只改tmux setup，拒绝已有prism_modules.py并编译检查package。不会安装非env-only分支的Prism-v1截断/hint/soft-stall。

APT替换匹配的Debian/Ubuntu官方源；持久模式将原源保存在 `/tmp/rrsi-routea-apt-backup`，成功后不恢复，安装失败时恢复原源再试原命令。PyPI写 `/etc/pip.conf`，index-url/trusted-host、timeout120、retries5。持久setup在检查工具是否已安装之前执行。

候选 `fast_smoke()` 对tmux_session.py里的 `_wrap_apt_mirror_command`、`_persistent_pip_command`、`_persistent_mirror_command`、`_install_recording_tools` 四个函数AST dump与H₀比较。不匹配拒绝，再调用native smoke。冻结覆盖这4个函数，不是对所有间接调用或模块级副作用的形式化证明。

### 3.3 proxy、实际512KiB吞吐探测与failover

`runtime_env()`剥离http/https/all proxy的6个大小写变量；设置persistent mirrors、LITELLM_LOCAL_MODEL_COST_MAP=True、PYTHONDONTWRITEBYTECODE=1、禁止reclaim/net prune及coding/venv/guard路径。基础config仍标USTC；`_harbor()`每个物理batch重新选镜像，覆盖实际APT/PIP/UV变量并打印到batch日志。

0a73210的 `_probe_apt_throughput_ok()` 精确定义：

- 顺序：`mirrors.ustc.edu.cn → mirrors.163.com → mirrors.bfsu.edu.cn → mirrors.tuna.tsinghua.edu.cn`，取首个通过者。
- 无代理GET `http://{host}/debian/dists/bookworm/main/binary-amd64/Packages.xz`，status必须200；默认timeout5秒，最多524288 bytes（512KiB），chunk最多65536。
- `dt=max(0.01, monotonic_now-t0)`；条件为 **got≥131072 且 got/dt≥500000 bytes/s**，即十进制500KB/s。不是必须完整读完512KiB才通过。
- PyPI独立顺序：`https://mirrors.aliyun.com/pypi/simple` → `https://mirrors.bfsu.edu.cn/pypi/web/simple` → `https://pypi.tuna.tsinghua.edu.cn/simple` → `https://mirrors.ustc.edu.cn/pypi/simple`。对追加 `/pip/` 地址做HEAD，最多4秒，接受200–399。
- **全失败仍回退列表首项**，即APT USTC、PIP Aliyun，没有全部失败就中止的规则。宿主机单地址测速也不保证容器内archive/Ubuntu/HF等资源可达。

`build_harbor_cmd()`把n作为run_eval.sh第4个位置参数，显式追加 `--verifier-env UV_DEFAULT_INDEX=<本批索引>`。并发不是只靠环境变量。

`network_capacity()`每5秒检查/var≥20GiB及 `max(0,28-bridge_network_count)`。普通batch等最多300秒，不足目标报错，不prune、不降n；入口先做wait_seconds=0的n4检查。runtime_env的 `RRSI_GUARD_MIN_FREE_GB=10`与适配器20GiB门槛不同。

## 4. 单轮进化详细机制（Round 1–5 逐步拆解）

### 4.1 Baseline H₀ Bootstrap：49×2=98 trials

execute先 `bootstrap_baseline()` 再进入5轮。无frontier时委托Run.baseline；已有baseline则复用；有连续round checkpoint时恢复最后frontier与branch。incumbent missing非零立即停止。随后从轨迹重建task_stats，baseline副本写输出根 `baseline/eval.json`。

`PrismDomainMixin.run()`将k2拆成slot0与slot1两个逻辑k1，各覆盖49题。primary n4，每批最多一次infra repair n2。baseline成本最终单列，不计入5个进化轮的新增evaluation成本。

### 4.2 Analysis与Causal-SIM

每轮begin_round固定incumbent、selection_counts与round_context。`propose()`调用 `Run.build_traces(incumbent.job,incumbent.per_task)`，把traces/per_task交原生 `rrsi.analyst.analyze()`；报告缓存在输出根 `analysis/<SHA256(base_commit+换行+job)>.json`。同一incumbent/job复用报告。

**本地缺build_traces/analyze函数体，不能核验失败/成功trace采样数、摘要策略或contrastive evidence生成细节。** 只能确认可见传参来自incumbent，不是OOD。原生SIM通过run.sim.render_for_proposer供上下文，rebuild参数为history.records、scoreboard、空列表；适配器未写死 `sim_store.json` 路径，不能把常见名称当确定落盘路径。

新增确定路径为输出根 `causal_sim.jsonl`。 [causal_sim.py](../prototypes/prism_v2_evolve/causal_sim.py) 以(round,variant)去重：同记录幂等、不同内容报冲突；保存scope/trigger/mechanism、T_plus/T_minus、unknown、token_delta、parent、outcome和evidence_stage。上下文只使用round<t的记录，按单调收益、回归陷阱、成功窄化3类各最多8行展示；成功窄化要求无loss、parent非空且outcome为accepted/narrowing_verified。full确认后被拒会覆盖cheap outcome语义，不继续标cheap成功。

组件信息委托history.render/tried/incumbent_component_counts。可见实现没有自动component-yield优化器；driver从cfg.get('untried',[])建D槽，当前config没有untried，D实际默认tail_cost，不是自动补齐未试组件。

### 4.3 Proposal Generation与Pre-eval Gates

A槽trunk指定output_plumbing/context_mgmt；B conditional recovery；C conditional contract_verification；D exploration默认tail_cost。trunk的zero-regression、conditional的未激活零prompt/schema tokens首先是生成约束，不是全状态验证结论。

四草案 **按A/B/C/D串行生成**，同轮同incumbent。backend检查branch ref与base相符，调用native `_draft()`，传 `edit_budget(t-1,5,1,4)`、`exploration(t-1,False,history.tried(),1)`、reserved=False、prune=[]、fast_smoke_only=True。repair_rounds=2属于草案修复，与一次infra repair不同。调度函数输出、draft内部review/commit完整顺序依赖缺失原生函数体，不能补造。

candidate返回后driver准入顺序：

1. base_commit必须为本轮base，commit非空；空diff或同轮SHA-256重复diff拒绝。
2. backend.fast_smoke拒绝已有gate_failure，校验4函数AST冻结，再调用native Run._fast_smoke。
3. calibrated critic缓存 `r{t}/{variant}/calibrated.json`；要求safety_pass且key_risk不是 `calibrated critic parse fallback`。
4. diff字符串含tmux_session.py、_limit_output_length或truncat时才加offline I/O gate。

I/O gate解析全部harness Python AST；对于变更文件，若同函数存在常量[:30]及[-30:]切片则拒绝。只有config给 `tmux_log_corpus` 时，才在候选venv执行output/max_bytes/required回放，timeout60秒；当前plan未给corpus，所以默认只做语法和固定切片模式检查。native smoke被README描述为compile/constructor，不证明任意patch行为。不能将此门说成完整离线历史反事实回放。

candidate已由native draft建立commit/worktree；恢复saved prep时检查branch commit及从本轮incumbent的祖先关系。未产生有效proposal时移除该worktree，返回空diff不入race。

### 4.4 Stage-1 Subset Racing

`stage1_subset()`委托native select_stage1_subset，max_frontier20、n_sentinel4、seed=t*17，保存 `r{t}/stage1_spec.json`；去重、限Evolve、截前24。**20+4是上限，不保证每轮恰24。** driver检查非空、唯一、≤24且无OOD。

通过gate者先trunk，其余按(t-1)%len(rest)旋转，再取前3。四个都通过时：

| Round | Race |
|---|---|
| 1 | A、B、C |
| 2 | A、C、D |
| 3 | A、D、B |
| 4 | A、B、C |
| 5 | A、C、D |

gate失败会改变rest长度及轮转。候选在共享子集k1对照incumbent k2任务均值，不保证同seed配对。

设Q为子集、P为已知配对任务、μ为任务reward均值：

```text
dS_anchored = sum(μ_candidate(t)-μ_incumbent(t), t in P) / len(Q)
dC_paired = 100 * (sum(candidate_positive_task_mean_tokens) /
                   sum(incumbent_positive_task_mean_tokens) - 1)
score = dS_anchored - 0.03*len(T_minus) - 0.005*max(0, dC_paired or 0)
```

成本仅使用两侧均严格正的task token均值；无配对时为None，排序中没有成本罚项，不代表成本为零。unknown不贡献dS但保留子集分母；排序本身无unknown硬排除。同分按variant升序。此driver没有额外Stage-1收益阈值、HT/Hájek加权或early stop。

top2晋级；`trunk_fast_track()`可额外补入trunk，要求无T_minus、paired_complete且 **dS>0或已测dC<0**。成本分支未再显式要求dS≥0，不能自行强化条件。

### 4.5 Patch-to-Guard定向窄化：最多1个/轮

[patch_to_guard.py](../prototypes/prism_v2_evolve/patch_to_guard.py) 的should_narrow按排名找首个满足 **≥2 gains，1–6 losses** 的父候选。比较父已测子集与完整incumbent，未测任务列unknown；触发函数不要求unknown为空，也不要求父已进top2。找到后不论child gate/cheap eval成功与否都break，本轮没有第二次机会。

child名父variant加g，scope=conditional，trigger提示narrowed runtime predicate；从 **同一incumbent** 开新分支，不从父commit继续。brief要求保留原机制、收紧可观测状态谓词pi_m(x,s_t)，不匹配时零prompt/schema tokens，禁止把task/verifier/reward/test身份当谓词输入。这是生成/审查约束，cheap评测仅验证有限任务结果。

Targeted子集按全部原loss→原gain前4→本轮Stage-1列表补齐，去重后 **最多10题**。不保证覆盖全部gain。is_narrowing_accepted要求：

- 所有原loss均有已知配对证据；child所有已测任务无unknown。
- 无任何已知T_minus：修复原loss且不新增已测回归。
- 保留原gain数≥ `max(1,len(set(orig_T_plus))//2)`。

required以全部原gain算，预算未覆盖时不会调低要求。cheap通过仅加入Stage-2，不直接成为incumbent；child不继承父trial，自身cheap slot0才可复用。details由函数返回，但driver未单独持久化完整details，审计需从eval重算。

### 4.6 Stage-2 Full Confirmation

promoted经dict.fromkeys去重；top2、额外trunk与child合计最多4。backend核对prior commit/k1/model/provider/environment/task_ids/job，要求k2及子集合法，再走本适配器_evaluate。

普通候选Stage-1恰24题时：

```text
slot0：复用24 + 新跑25
slot1：新跑49
完整证据：24+25+49=98
Stage-2新增正常trial：74，不含repair
```

cheap为q题时新增98-q；child q≤10，不能按24套算。slots mapping里已记null也视为已处理，Stage-2不会再给额外修复机会。

**不调用native Run._stage2_confirm_reuse**：该helper存在破坏性merged目录重建及计划数计账问题。实际稳定slot复用+符号链接合并后，委托native evaluate/aggregate；parent测量不复制到child。Stage-2成本减去measured_k1快照防重计。

### 4.7 Round Acceptance、S/C与缺失处理

PrismDomainMixin.score逐预期slot处理：

| 状态 | reward与missing |
|---|---|
| 无result或infra | reward0.0、tokenNone、missing+1；一次repair后仍缺则保持未知 |
| 非infra且reward已知 | 使用reward及native _tokens；missing不增；有效失败不重跑 |
| 非infra且rewardNone | reward0.0，missing不增，不因null重跑 |
| 非infra VerifierTimeoutError | 归上行，为已评分失败0.0，不是infra missing |

S按所有预期slot保留分母：full49k2为98；二元reward为pass_count/98，一般reward为slot reward和/98。missing在native评分中零贡献但不删分母。native aggregate的C约定为正token记录均值，含cached input，非正/未知不入C分母，须报告正token样本数；不是美元、搜索总成本或all-attempt均值。**aggregate与_tokens函数体本地缺失**，本次核验到score传参、README约定和测试断言，未独立执行原生token解析。

Causal-SIM另用mean_reward：task missing>0或序列含None返回None，paired_flips列unknown。driver只将full49配对无unknown者加入confirmed；因此missing虽进入native S保守分母，仍阻止晋级。

最终本地可逐字核验的调用为：

```python
select_round(cands, self.native_incumbent, self.fr['S_star'],
             self.run.delta(), self.run.cfg, self.selection_counts,
             guard_fn=guards)
# 保留domain.guards，然后追加：
if new.S <= old.S and (old.C is None or new.C is None or new.C > old.C):
    reject_reason = 'dS <= 0 requires measured non-increasing token cost'
```

配置delta0.04、beta0=0.10、beta1=40.0，selection_counts是轮初incumbent组件计数。**dS≤0必须两侧成本已测且C_new≤C_old**；dS>0也不是自动接受，仍经过原生admissibility及竞争。

**不能补造原生选择公式。** manifest仅保存cost_rule(delta_S,delta_C,nov,delta,cfg)、judge、select_round签名与selection源码hash `5142043947117e3a28167fdbdddf824293e7a79bdb5f7e90a4ebc908bed7d663`。本地没有其函数体，beta如何组合、nov项、S_star回退带及同分规则均不能声称已核验。须后续提供匹配本地源码后补齐；本次不使用网络/SSH获取。

winner必须属于confirmed，否则报错；有winner则fast-forward evolve/prism_v2、更新incumbent的commit/tree/job/S/C，S_star=max(旧值,新S)。无winner保留incumbent。current best不是历史最高S。decisions写本轮decisions.json，Causal-SIM记录候选最后证据阶段；只有cheap证据不能晋级。

## 5. 容错、断点续跑、预算与记账机制

### 5.1 持久化文件

以下是远端设计路径，本次没有创建运行文件。

| 路径 | 作用 |
|---|---|
| 输出根 `.prism.lock` | fcntl.flock非阻塞内核锁 |
| 输出根 `release.json` | 完整执行config/release身份；恢复必须相同 |
| clone `.git/prism_h0.json` | base、H₀、branch；不完整初始化停止检查 |
| 输出根 `checkpoints/round_001.json` 至 `round_005.json` | 连续轮次权威frontier与metrics |
| `coding/r{t}/round_context.json` | 固定本轮commit/config |
| 同轮selection_counts.json、stage1_spec.json | 冻结组件计数及共享子集 |
| 同轮候选prep.json、calibrated.json、eval_k1.json、eval_k2.json、measured_k1.json | 复用提案、review、评测与成本 |
| `coding/slots/{job}_slot{0或1}.json` | commit和task→trial路径/null映射 |
| `coding/prism_jobs/{physical_job}.json` | 批次身份、launched/done、effective_n、wall |
| `coding/attempt_budget.json` | launch前预留预算 |
| 输出根causal_sim.jsonl、prism_v2_metrics.jsonl、prism_v2_summary.json | 归因、每轮指标及最终汇总 |
| 输出根search_usage.jsonl | 搜索角色usage-only日志 |

原生SIM/frontier/history具体文件名不在可见适配器写死。atomic写同目录.tmp再replace，没有显式fsync，不是跨文件事务。恢复以连续round checkpoints为准，重建task_stats并继续下一轮；配置变更、非连续checkpoint、无checkpoint的非baseline frontier拒绝。完成轮后清理candidate worktrees，保留评测与引用证据。

### 5.2 一次n2 infra repair与中断恢复

fresh任务列表SHA-256前12位形成稳定物理job后缀。_batch在launch前持久预留len(ids)，identity绑定full commit、ids顺序、k1、model/provider和配置环境。done批次复用。

缺文件或native infra_failure才进入一次job_repair n2；没有递归repair，有效失败及非infra reward-null不重跑。选首个非infra结果，全失效保持null。infra分类本体依赖native adapter，不在本地重复发明。

meta已launched未done时先检查进程：还有匹配Harbor child就拒绝重复launch；没有则标interrupted、wall_sec=None，不自动重做primary。missing仅享一次repair，repair中断不给第二次。残留目录无安全config时停下检查，不销毁重建。已有Harbor config还检查n_attempts1、单dataset/agent、模型和任务集合。

### 5.3 预算与实测成本

```text
98 baseline + 5*(72 Stage1 + 10 narrowing + 4*98 Stage2) + 32 OOD
= 2500 pre-repair上界，未扣Stage-1复用
5000 = 含一次infra repair的reserved evaluation slots硬上界
```

预算不是实测rollout或token。attempt_budget.total是预留量，崩溃不重置。job_costs按物理trial目录计实际attempts，含失败与repair；token先用agent_result input+output，不足时从trajectory final_metrics prompt+completion补取，任一unknown则总token null。丢失wall间隔标wall_complete=False，不伪造耗时。baseline/OOD成本单列，各轮compute只加新增阶段成本；完整研究账须同时纳入。

搜索client timeout180、client max_retries0、trust_env=False；仅记录返回usage，不保存prompt/response/key。Analyst/Proposer/Critic共享role=native_search_roles，未按三角色精确拆账；失败无usage仍未知，不能填零。native llm可能另有重试，本地无实现不能断言无重试。search_usage与evaluation usage分离，汇总总开销时显式相加。

**环境provenance局限**：slot identity/Evaluation的environment仍为plan固定USTC字典，实际batch failover没有回写该字典或prism_jobs选源字段，只在batch日志可见。provenance相等不能证明实际镜像完全对称。恢复/快照窗口的阶段成本还须对物理账本核对。

## 6. 最终 OOD 评测与 5 维验收指标

run_prism_v2_loop在5轮完成后自动heldout('ood_tb21_32',ood_tasks,k=1)。backend强制completed_rounds长度等于T，临时heldout_mode限制为OOD列表，finally复位。评估最终接受incumbent，不在OOD上选择历史最佳。

summary由driver先写，再补native_h0、evaluation_ledger、reserved_trial_budget、baseline_costs和search_usage_ledger。**OOD missing不阻止summary status=completed**；流程完成不等于证据完整或研究验收。

| 维度 | 当前实现及验收口径 |
|---|---|
| success | 每轮task_mean_sum、total_tasks49、unknown_tasks；native full49 S附pass/98/missing，OOD单列pass/32/missing。完整时task_mean_sum除49才是S |
| cost | paired_token_delta_pct为正task token均值的总和比；native C附正token分母，非逐题ΔC中位数、非美元 |
| churn | T_plus/T_minus、paired/unknown；ratio=len(T_minus)/max(1,len(T_plus))，按task均值变化，不是独立trial翻转数 |
| narrowing | children/outcomes及Causal-SIM；从parent/child eval重算保留gain、修掉loss、full确认结局，不能只报cheap成功 |
| compute | 新evaluation attempts、all-attempt tokens、wall及完整性；baseline/OOD另计，search usage另计，预留量不当实测 |

task_mean_sum实现对None用0汇总，但另列unknown；不能删去missing说明。更宏观V3路线图里的Editor Advantage、迁移、多臂和TB4.1没有在本循环实现。

治理闭环依据 [WORKFLOW_AND_CODEX.md](WORKFLOW_AND_CODEX.md)、[NEXT_EXPERIMENT_PLAN_V3.md](NEXT_EXPERIMENT_PLAN_V3.md)、[FINDINGS_AND_LESSONS.md](FINDINGS_AND_LESSONS.md) 及AGENTS：

1. 新实验先new-exp、完善plan并提交后才启动；本计划已存在，本次不启动或重复登记。
2. 绑定发布repo commit、native base/H₀、候选commit、dirty、provider、requested/returned model、effort及任务/k/阶段；audit HEAD不冒充launch commit。
3. 收集轻量脱敏完整run_record，保留pass/total/missing和token分母；未知null，原始rollout/log及密钥不入Git。
4. 人工审查后 `python scripts/expctl.py register-run --track scaled_49evolve_32ood --exp-id prism_v2_tb21_evolve49_ood32 --record <完整记录.json>`；同内容幂等，变更先diff再决定force。
5. 入库时build-tables→verify，更新notes/FINDINGS，再verify；生成表禁止手改。
6. 提交前验证凭据忽略和实际内容扫描。本次只交本审计文档，运行verify，不build-tables、不登记新成绩、不git commit，等待用户审阅。

V3旧路线图的n8、TB4.1、四臂与Editor Advantage是规划背景；当前plan为n4/repair2及TB2.1-49→32。历史操作者报告不升级成本次live核验。

## 7. 核查清单（Audit Checklist）

- [ ] **模型/effort**：plan省略不等于search环境未固定；未来Stage 2+多臂显式medium/high并独立声明search effort；搜索hook不覆盖每条Policy returned model。
- [ ] **原生函数体缺口**：本地无_ref_699dd65；selection完整公式、trace采样、component yield、subset内部抽样、aggregate/token解析需匹配源码才能完整展开，不能按beta名称猜。
- [ ] **OOD与provider混杂**：32题曾开发曝光；provider_a/provider_c、镜像和并发不同不能归因为方法收益；无自动TB4.1或多臂。
- [ ] **实际执行与预期**：草案串行；untried不自动回填；默认无corpus回放；dormant零token/zero-regression是约束，不是全状态证明。
- [ ] **Stage-1选择偏差**：最多24题k1对照k2任务均值；trunk保留和轮转改变覆盖；unknown不硬排除；top2可扩到4，不能按固定2计预算。
- [ ] **窄化触发/验收**：≥2 gain且1–6 loss；首个触发即用掉机会；最多10题未必覆盖全部gain；保留一半原gain、零已测回归后仍需full49k2。无消融不能独立归因窄化收益。
- [ ] **missing与成本**：非infra VerifierTimeout计0不计missing；infra missing入S分母但阻止晋级。C、paired cost、all-attempt、search usage、reserved各自分母不同；OOD completed不保证missing0。
- [ ] **环境与恢复**：512KiB探测允许≥128KiB即通过且全失败仍回首项；实际选源未回写environment。核对batch日志、AST边界、5000预留、一次repair及wall_complete；shared clone依赖源objects，不能prune保护仓对象。

文档是本地HEAD与已提交plan的审计说明。远端具体H₀、候选diff、per-call模型及最终S/C仍须运行证据确认。
