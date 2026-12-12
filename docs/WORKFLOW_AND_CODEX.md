# Antigravity、Codex 与105实验工作流

Antigravity负责问题、实验路线、预算与验收；本机Codex负责实现、登记、读取105结果与生成文档。沿用同一任务的上下文/thread，避免重复搬运轨迹。遵守 [GEMINI.md](../GEMINI.md) 与 [AGENTS.md](../AGENTS.md)；当前实现以AGENTS为准，plan使用JSON，没有sync-remote子命令。

## 平时如何开始与收尾

```powershell
python scripts/expctl.py list
python scripts/expctl.py new-exp --track scaled_49evolve_32ood --exp-id next_io_control --title "通用输出补丁漏斗对照" --arm "controlled" --model openai/gpt-6-sol --remote-dir <REMOTE_WORKSPACE>/rrsi/runs_next_io_control
```

补齐plan的假设、固定任务列表引用、k、轮数、预算、停止条件与代码版本；新协议必须登记protocol_id。提交plan后才允许105运行。新运行目录隔离，不复制大型rollout。用本机Codex发起授权范围内SSH；不得在105启动远端Codex CLI。若沙箱阻断网络或Git写入，应报告限制，不改用其他身份或路径绕过。

收尾使用完整run_record输入：`register-run --record <文件>`。第一次从planned登记允许更新，相同内容幂等；已有记录变化需先审查diff，再显式`--force`。build-tables只根据登记记录生成结果，verify检查JSON、notes、轨道、分母、字节新鲜度与秘密模式。每次补充notes和FINDINGS，再提交。

## Step 4 OOD完成后的准确命令清单

以下是下一次实际同步操作，**本次仓库建设没有连接105、没有启动或重启runner**。先只读检查进程与磁盘；不要把旧shell wrapper命中误当Python进程仍运行：

```powershell
ssh -o BatchMode=yes -o ConnectTimeout=10 -o ClearAllForwardings=yes remote-runner "df -h / /home; ps -eo pid,comm,args | grep '[r]un_scaled_comparison.py'"
python scripts/prepare_scaled_update.py --fetch --output incoming.local
```

fetch仅读取scaled summary、history与candidate eval，不读取任何凭据，不import远端实验模块。它在两臂均5轮且base/v2_2_final/vanilla_final均32 trials、missing=0之前拒绝产出完成记录；校验任务列表与本仓库完全相同。即使summary完整，仍需确认runner退出/Step4结束后才切provider。

```powershell
git diff --no-index experiments/scaled_49evolve_32ood/scaled_vanilla/run_record.json incoming.local/scaled_vanilla.json
git diff --no-index experiments/scaled_49evolve_32ood/scaled_v22/run_record.json incoming.local/scaled_v22.json
python scripts/expctl.py register-run --track scaled_49evolve_32ood --exp-id scaled_vanilla --record incoming.local/scaled_vanilla.json --force
python scripts/expctl.py register-run --track scaled_49evolve_32ood --exp-id scaled_v22 --record incoming.local/scaled_v22.json --force
python scripts/expctl.py build-tables
python scripts/expctl.py verify
python -m unittest discover -s tests -v
```

`git diff --no-index` 返回1表示有差异，需审查，不是同步失败。保留新bundle的摘要与来源；更新两条notes、FINDINGS、TIMELINE中pending状态，区分final incumbent与历史峰值。确认实际裁决、commit、pass分母、missing、总rollout与耗时；不把约1,000预算当实测。

```powershell
git add experiments/scaled_49evolve_32ood results docs
python -c "import sys,pathlib; sys.path.insert(0,'scripts'); import expctl; print('Staged files scanned:',expctl.scan(pathlib.Path.cwd(),staged=True))"
git diff --cached --stat
git commit -m "data: register completed scaled comparison and disjoint OOD results"
```

然后按 [provider SOP](API_PROVIDER_BENCHMARK.md) 为**下一实验**采用provider_a，并保留provider_c回退。当前runner内部重设provider，所以外层source并不能替代新runner版本登记。

## Git约定与失败处理

plan先提交；工具/协议用chore或feat；结果登记用data；研究结论与报告用docs。按track/exp_id建目录，提交消息说明实验身份，不能把不同任务集汇成单一排行榜。禁止`git add .env.local`、打印环境变量或将密钥放入远端命令行。

本仓库`verify`在Git不可用的初始化阶段可按根`.gitignore`进行bootstrap工作区扫描，并明确输出index未验证；正式提交必须使用Git index扫描。它不会把bootstrap扫描伪装成已完成staged检查。原子更新失败时保留原记录并报错，不降级为可能截断旧记录的覆盖写入。
