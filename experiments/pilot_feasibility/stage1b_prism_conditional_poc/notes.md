# Stage 1-B live PoC acceptance ? audited 2026-12-09

Source: operator-supplied final audit from 105. This registration is local only; no SSH/raw-log re-audit. Release overlay commit **a906779** ran on detached **699dd65**, harness base **25ef34c**, harness_dirty=true, model openai/gpt-6-sol, provider provider_a. Worktree: <REMOTE_WORKSPACE>/rrsi-worktrees/prism_poc_v1. Output: <REMOTE_WORKSPACE>/rrsi/runs_stage1b_poc.

Jobs: prism_tb21_32, prism_tb21_32_rep1, prism_tb41_cached, prism_tb41_cached_rep1. Exclude archived aborted attempt prism_tb21_32_aborted_apt_20261209T080757Z from selected results; its incurred cost is not known and is not claimed to be zero. Evolution rollouts=0 does not mean zero evaluation rollouts.

## Gate verdict and protocol scope

**NO-GO for Stage 2 full four-arm evolution.** Formal evidence registration is complete; efficacy acceptance is not. Preregistered TB2.1 >=26/32 condition fails at 22/32; secondary TB4.1 cached17 declines to 1/17 from 4/17, and full Core-30 was not completed. Preserve the original 62-task plan and its protocol ID as historical intent. Primary registered task_count is 32, not 62; secondary cached17 has its own descriptive protocol ID tb41_ood_v1_cached17_audit_20261209 in secondary_evaluations. Neither TB4.1 nor this already-heldout primary suite is relabeled as Evolve. No fabricated rounds/accepted candidates; best records the audited evaluated PoC arm, not approval for promotion.

## TB2.1-32 primary result and four-way churn

k=1; n=8 plus n=2 repair. Strict S=22/32=0.687500, missing=5. Clean Base comparator is 23/32=0.718750 under evaluator 699dd65. Thus delta=-1/32. All churn counts below are relative to Clean Base, not older unrepaired 21/32 snapshots.

| Arm | Commit | Pass/32 | S | Gains | Valid losses | Missing losses | Union with CB | Evolution rollouts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Clean Base | 699dd65 | 23/32 | 0.718750 | 0 | 0 | 0 | 23/32 | not supplied |
| Vanilla | c92c6d6 | 24/32 | 0.750000 | 4 | 2 | 1 | 27/32 | 1000 |
| v2.2 | e67496d | 24/32 | 0.750000 | 6 | 4 | 1 | 29/32 | 564 |
| Prism-v1 | a906779 | 22/32 | 0.687500 | 5 | 3 | 3 | 28/32 | 0 |

**vanilla**: gains: build-cython-ext, chess-best-move, largest-eigenval, polyglot-rust-c; valid losses: regex-chess, torch-tensor-parallelism; missing losses: compile-compcert.

**v2_2**: gains: build-cython-ext, chess-best-move, largest-eigenval, mcmc-sampling-stan, polyglot-rust-c, protein-assembly; valid losses: compile-compcert, hf-model-inference, mteb-retrieve, torch-tensor-parallelism; missing losses: extract-moves-from-video.

**prism_v1**: gains: chess-best-move, largest-eigenval, mcmc-sampling-stan, polyglot-rust-c, protein-assembly; valid losses: compile-compcert, count-dataset-tokens, rstan-to-pystan; missing losses: bn-fit-modify, mteb-retrieve, extract-moves-from-video.

All three Prism valid losses are AgentTimeoutError: compile-compcert, count-dataset-tokens, rstan-to-pystan. **Zero observed non-timeout logic regressions relative to Base's passing tasks**, not zero logic failures overall: mteb-leaderboard fails logically (34767 tokens). Prism passes torch-tensor-parallelism in 7796 tokens / 3 steps, plus hf-model-inference and regex-chess. Total Base-pass churn for Prism remains six tasks when the three missing losses are counted; it is not less than Vanilla's three or v2.2's five.

The ten nonpasses are five FAIL (mteb-leaderboard plus AgentTimeoutError on build-cython-ext, compile-compcert, count-dataset-tokens, rstan-to-pystan) and five MISSING: extract-moves-from-video / make-doom-for-mips have AgentTimeoutError with reward=None; bn-fit-modify's container main exits before verification; mteb-retrieve has uv dependency download timeouts for torch/polars/pyarrow/scipy and RewardFileNotFoundError; train-fasttext has dpkg lock remained occupied before verification. Preserve the supplied audit classification. The pinned infra_failure helper explicitly excludes the exact dpkg-lock RuntimeError, so the audit's infra shorthand must not silently change evaluator semantics or retry eligibility.

## Token accounting

| Population | Mean | Median | p90 | Positive-token n |
|---|---:|---:|---:|---:|
| Prism result.json valid | 130628.9 | 50230 | 359809 | 23 |
| Clean Base result.json valid | 310240 | not supplied | not supplied | 28 |
| Prism all32 trajectory.json | 259098.4 | 101273.5 | not supplied | 32 |
| Clean Base all32 trajectory | 494034 | not supplied | not supplied | 32 |
| Vanilla all32 trajectory | 458969 | not supplied | not supplied | 32 |
| v2.2 all32 trajectory | 429841 | not supplied | not supplied | 32 |

All32 trajectory means include timeout/infra trajectories: Prism reductions are 47.6%, 43.5%, 39.7% against Clean Base, Vanilla, v2.2 respectively. Rounded shorthand is about 40?48%. Valid-result populations differ (23 versus 28); do not equate their reduction with paired per-task savings. Token C includes cached input, not dollars. Selected trajectory totals omit unknown aggregate retry/aborted/evolution costs; timeout caps and unfinished runs also affect cost. These are observed associations, not isolated module efficiency effects.

## Secondary TB4.1 cached17 paired comparison

| Arm | Pass/17 | S | Missing | C | token_n | Median | p90 | Nominal timeout |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Clean Base | 4/17 | 0.235294 | 0 | 431056.1 | 17 | 239851 | 1081750 | 28800s |
| Prism-v1 | 1/17 | 0.058824 | 0 | 273608.7 | 15 | 198085 | 715069 | 1800s |

Audit asserts the same 17 tasks; complete IDs were not supplied and remain null in structured metadata. The observed cached subset is not full Core-30 and is not a new preregistered 17-task benchmark. Prism uses multiplier 0.0625 (28800*0.0625=1800s); differing timeout budgets confound method attribution.

- sound-change-cascade: Base 453.6s / 1081750 tokens, PASS. Prism 1800.0s, 43 steps, about 863400 tokens, actively resolving residual rules at step42, AgentTimeoutError; FieldContract active 85/85 events. This motivates a sticky-activation/latency investigation. Active-state counts alone do not prove repeated hint injection: the prototype's generic hint is consumed once. Repeated-injection causality requires prompt-content audit and an expiry/one-shot ablation.
- heat-pump-warranty: 18/20 cases, partial_score=0.90, 370.2s / 900447 tokens; trunc3065 fires four times; binary reward=0.0. Preserve near-success separately from binary S.
- session-window-debug: 109.1s / 59323 tokens, all conditional modules dormant (0/0/0), 8/9 tests; test_idle_source_does_not_block_watermark fails. Consistent with k=1 variation, not proof of pure sampling causality: always-on core remains a possible confound.
- gsea-proteomics: 6.6s, zero tokens, one event, missing /results/leading_edge_intersection.txt. Zero-token record is excluded from positive-token C, not imputed.
- n=8 primary has seven RuntimeErrors (Failed to start tmux session / failed to send non-blocking keys); n=2 rep1 has zero. Evidence supports investigating heavy-container tmux/Docker contention, but retries are a selected subset and not a randomized concurrency test.

## Telemetry and engineering

32/32 telemetry files; 1014 primary events. Reported trunc3065 activation about 1.08%, near Stage1-A's 1.05% forecast. Events can contain multiple limiter observations per turn; supplied rate is not independently reconstructed as unique turns. Soft-stall observed false positives=0; total fires/false negatives were not supplied, so no sensitivity claim. FieldContract active mcmc-sampling-stan 53/53 (PASS), rstan-to-pystan 63/63 (AgentTimeoutError).

Execution included temporary USTC apt mirror rewriting/restoration and host proxy stripping; this addresses setup connectivity without intentionally retaining altered apt sources in benchmark tasks. Audited engineering fix is separate from scientific efficacy and from independent filesystem-restoration verification.

## Step-latency & timeout forensics (offline trajectory decomposition)

Decomposing consecutive `trajectory.json` step intervals into agent-requested command wait (`CMD_WAIT = sum(tool_calls.duration)`) vs residual LLM/harness wall time (`NET_LLM_OVERHEAD = max(0, dt - CMD_WAIT)`) across all jobs clears Prism/`FieldContract` of per-step slowdown and isolates two concrete root causes:

| Job | Steps | `CMD_WAIT` mean / p90 (`>=30s`) | `NET_LLM_OVERHEAD` mean / p50 / p90 (`>=30s`) |
|---|---:|---|---|
| TB2.1 Base (`provider_c n=4`) | 757 | `7.9s` / `30.0s` (`90`, 11.9%) | `12.2s` / `8.3s` / `23.0s` (`52`, 6.9%) |
| TB2.1 Vanilla (`provider_c n=4`) | 707 | `8.3s` / `30.0s` (`71`, 10.0%) | `12.1s` / `6.9s` / `22.3s` (`50`, 7.1%) |
| TB2.1 v2.2 (`provider_c n=4`) | 680 | `8.8s` / `30.0s` (`78`, 11.5%) | `15.0s` / `8.7s` / `26.9s` (`53`, 7.8%) |
| **TB2.1 Prism-v1 (`provider_a n=8`)** | 591 | **`13.7s` / `60.0s` (`116`, 19.6%)** | **`21.2s` / `10.4s` / `46.7s` (`141`, 23.9%)** |
| TB2.1 Prism-v1 rep1 (`provider_a n=2`) | 113 | `11.4s` / `56.0s` (`18`, 15.9%) | **`11.8s` / `7.0s` / `25.2s` (`10`, 8.8%)** |
| TB4.1 Base 0C2 (`provider_a n=8`, 12/08) | 488 | `3.5s` / `10.0s` (`16`, 3.3%) | `14.4s` / `8.9s` / `25.0s` (`33`, 6.8%) |
| TB4.1 Prism-v1 (`provider_a n=8`, 12/09) | 274 | `6.5s` / `20.0s` (`20`, 7.3%) | **`12.1s` / `7.4s` / `24.0s` (`17`, 6.2%)** |
| TB4.1 Prism-v1 rep1 (`provider_a n=2`) | 131 | `11.5s` / `55.0s` (`20`, 15.3%) | **`11.8s` / `7.2s` / `21.5s` (`7`, 5.3%)** |

Key forensic findings:
1. **Prism & `FieldContract` did NOT slow LLM turns**: On `TB4.1 Prism-v1` (`n=8` and `n=2`), `NET_LLM_OVERHEAD` was `12.1s` / `11.8s` (faster than Base `14.4s`). On `sound-change-cascade` (`FieldContract` active `85/85` events, `1800s` timeout), LLM turns still took only `6–8s` (`dt=127.8s` with `cmd_d=120.0s`); ~25 minutes were spent in the agent's own `sleep 55; tail insert.log` polling loop on a slower brute-force rule search script (pure `k=1` algorithmic path choice vs Base `453.6s`).
2. **Root Cause 1 — In-container overseas `apt-get`/`pip`/HF starvation after restoring `deb.debian.org` (`31 KB/s`)**: Because the USTC mirror was restored back to `deb.debian.org` right after `tmux` setup, agent-initiated package installs stalled for 10–25 minutes (`CMD_WAIT` jumped from `7.9s` to `13.7s`, p90 hit `60.0s` cap): `rstan-to-pystan` spent 18×60s waiting on `apt-get` + `pip install pystan` (even probing `env | grep proxy` and trying mirrors), `compile-compcert` spent 21×60s on `apt-get`/`opam`, `extract-moves-from-video` hung on `apt|dpkg`, `make-doom-for-mips` wrote a custom `doom-fetch-debs.py` workaround, and `count-dataset-tokens` stalled on `pip`/`HuggingFace`.
3. **Root Cause 2 — `provider_a` `n=8` tail-latency burst during `prism_tb21_32`**: During the `16:07–17:15` window at `n=8`, `NET_LLM_OVERHEAD` spiked to `mean=21.2s, p90=46.7s, >=30s=23.9%` (vs `11.8s / p90=25.2s` immediately afterward on `rep1` at `n=2`, and `12.1s` on `TB4.1`). The combination of `n=8` provider tail latency and `31 KB/s` in-container package downloads pushed 4 normally passing Base tasks over their wall-clock timeouts (`900s–2400s`).

Next gate: keep concurrency conservative (`n=4` for TB2.1/TB4.1 or `n=2` for heavy repairs), standardize symmetric domestic `apt`/`pip` mirrors across ALL arms (Base and Prism alike, so network starvation no longer confounds benchmark scores), and preregister matched-environment comparisons before moving to Stage 2. These OOD results have informed development: freeze a new evaluation boundary before claiming fresh held-out generalization. No new runs are authorized by this registration.
