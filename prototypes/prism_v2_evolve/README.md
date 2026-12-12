# Prism-v2 native evolution engine (699dd65)

Stdlib orchestration and deterministic algorithms live in this package; live use
requires the existing 105 Python virtualenv (Harbor, OpenAI SDK/httpx and native RRSI
runtime). No remote execution is performed by local tests.

## Verified native binding

`native_api_manifest.json` records normalized source hashes and exact AST signatures
from the operator's read-only `_ref_699dd65`. `rrsi_backend.py` verifies those hashes
in the isolated clone before importing native code. Tests verify the reference when
present; removing the reference does not remove runtime verification.

`PrismCodingDomain` is created as a subclass of the actual pinned `CodingDomain`
with `PrismDomainMixin`. `NativeRRSIBackend` composes native `Run` and `RRSIConfig`:

- `Run._draft` drives the native Proposer, anti-leakage `review`, bounded repairs,
  commit and `_fast_smoke`. Native Analyst/digesters receive incumbent-only traces.
- Native `review_calibrated` runs once per saved proposal. Parse fallback is rejected.
- Native `select_stage1_subset` supplies the shared frontier/sentinel subset.
- Native `evaluate`, `TaskResult`, `aggregate` and `select_round` keep scoring and
  admissibility semantics. Selection delta is frozen to the operator-specified 0.04 TB2.1-49 noise band,
  with beta0=0.10, beta1=40.0 and non-increasing cost required when dS <= 0. Missing rewards stay missing in the Prism paired evidence;
  aggregate scoring still includes their zero contribution and full denominator.
- Native SIM/history/frontier plus Causal-SIM are persisted. Five rounds complete
  before `Run.heldout('ood_tb21_32', ..., k=1)`; the domain enforces the OOD boundary.

Native `_stage2_confirm_reuse` is inspected but deliberately NOT called: it deletes
and recreates a merged job directory and reports planned trial counts. Our stable
slot ledger instead reuses identical candidate slot0 observations, adds only missing
task identities and slot1, and invokes native aggregate. This supports a narrowed
child's different cheap subset without copying parent measurements into the child.

## Clone and execution

The CLI defaults to a JSON dry-run with no subprocesses or writes. Execute only from
a committed, clean release checkout, with operator-supplied provider_a credentials:

```sh
python scripts/run_prism_v2.py --execute --plan experiments/scaled_49evolve_32ood/prism_v2_tb21_evolve49_ood32/plan.json
```

Use the existing virtualenv Python for this command. No credential file is read.
Both Harbor and native search receive `openai/gpt-6-sol`; native llm strips `openai/`
only at the OpenAI-compatible HTTP request. Host must be provider_a or
provider_a. Search usage is logged through a client response hook without
prompts, completions or credentials. Roles share a search ledger; provider failures
without returned usage remain unknown.

Execution creates `<REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve` with `git clone --shared
--no-checkout <REMOTE_WORKSPACE>/rrsi ...`, checks out 699dd65, and commits ONLY the env-only
tmux patch to `evolve/prism_v2` as H0. The clone checkout then stays detached at H0;
native candidate worktrees/branch refs live entirely in the clone and run directory.
The source repository shares objects through alternates, never branches/index.
Do not prune the source object store while this clone depends on it. The protected
main branch/HEAD is checked before initialization and at exit. No commit is made
in the local release repository by the runner.

H0 retains Base's original prefix/truncation/agent behavior. Frozen mirror helper
AST and recording-tools setup are checked on each candidate to prevent changing
shared infrastructure. All candidates inherit persistent apt/pip mirror setup,
proxy stripping, no reclaim/prune, and the existing virtualenv. `run_eval.sh`'s actual
fourth positional concurrency argument is 4 (repair 2); verifier index is explicitly
passed as `--verifier-env UV_DEFAULT_INDEX=...`. These do not rely on ignored env
concurrency variables. Disk must stay >=20GiB. Network capacity waits up to 300s then
fails closed if four bridges are unavailable and records effective_n; no network is pruned.

## Recovery and costs

A kernel lock prevents two runner instances. A completed-round checkpoint is the
authority for frontier and round metrics recovery. Proposals, critic results,
analysis, Stage1 subsets and per-stage evaluations are reused. A candidate branch
must match its saved commit and descend from the same incumbent. Configuration and
release identity cannot change within a resumed run.

Each evaluation uses stable k1 slots. Per-batch identity binds candidate commit,
task IDs, k, model, provider and environment. After process interruption the runner
refuses to duplicate a still-running Harbor child. Finished result files are
preserved; missing primary files receive the one bounded repair, not an unchecked
Harbor resume that could repeat valid failures. Repair interruption does not grant
a second repair. Incomplete H0 initialization or malformed evidence stops for
inspection instead of destroying files. Valid failures and reward-null non-infra
agent timeouts are never rerun as infrastructure failures.

At most 5000 reserved trial slots including one infra repair (2500 pre-repair upper
bound). Reservation is durable before launch, so a crash never resets the budget.
`attempt_budget.json` is reservation accounting, not a measured-token claim.
Per-candidate metrics count actual trial directories and all available result or
trajectory tokens, including failed attempts; missing usage stays null. Wall time
lost to a process crash is marked incomplete, not invented. Baseline and OOD costs
are saved separately in summary. Search-role costs are in `search_usage.jsonl` and
not included in evaluation-only token totals.

## Algorithms and validation limits

Causal-SIM means paired observed flips, not identified causality. Task IDs are
attribution evidence, never executable gates. Trunk/Conditional/Exploration slots,
churn ranking, one narrowed child per round, and strict zero-new-regression cheap
acceptance are followed by native full 49 k2 confirmation. Unknown evidence cannot
promote a candidate. Trunk fast-track may add confirmation outside top2. Stage1
ranking dS is fractional and dC is percent; native final selection uses native
relative-cost units. Offline I/O gate checks AST syntax and fixed 30/30 slicing; an optional `tmux_log_corpus` JSON list (output, max_bytes, required substrings) exercises truncation in the candidate venv. Native
smoke checks compile/constructor; it does not prove arbitrary patch behavior.

Local tests cover exact native signatures, command/env construction, actual pinned
scoring helpers, slot reuse/repair, driver completion/resume and CLI dispatch.
They do not run Docker, provider calls or live remote evolution. Operational
readiness is conditional on credentials, cached task resources and the existing
Harbor installation; no unattended live-success claim is inferred from unit tests.
The 32 OOD tasks are development-exposed from previous Prism work.

Adapter status: `verified_699dd65`. `bootstrap_baseline()` explicitly creates the 49-task k=2 H0 evaluation before the loop. Local source/unit verification does not imply a live Harbor run.
