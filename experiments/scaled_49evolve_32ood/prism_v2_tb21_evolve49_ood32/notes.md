# Prism-v2 native adapter implementation and planned launch

Historical preparation status: planned; not launched (superseded by the 2026-12-10 update below). Native 699dd65 binding is implemented and the source-blocked CLI gate is removed. Commit the release and plan before running; no commit or SSH was attempted during preparation. `_ref_699dd65` remains read-only and should be removed by the operator before release commit; runtime validation uses committed native_api_manifest.json, not the reference directory.

Plan freezes 49 Evolve x k2 x5 rounds, then 32 OOD x k1; gpt-6-sol for Policy/Proposer/Analyst/Critic via provider_a. Search model must retain openai/ prefix for native llm routing. Symmetric persistent USTC apt/pip and verifier uv index; actual Harbor n4 positional argument, n2 infra repair, fixed concurrency with bridge headroom checked before launch. No network prune or disk reclaim.

Run repository is an independent shared clone at <REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve. Only env-only tmux patch is committed as H0 on evolve/prism_v2; original agent logic stays Base. Candidate worktrees are under runs_prism_v2/coding/wt. Protected main 699dd65 is never updated. Native Run._draft, analysis, critic, fast smoke, subset selector, evaluate/aggregate and final select_round are reused. Stable trial slots replace the native destructive merged-directory reuse helper.

Selection delta is 0.04 (operator-specified TB2.1-49 calibration band), beta0=0.10 and beta1=40.0; dS <= 0 requires measured non-increasing cost. Maximum 5000 reserved evaluation slots including one repair, no repeated repair for interrupted repair jobs. Causal-SIM/five-dimensional metrics and native history/frontier are durable. Round checkpoints restore accepted incumbent; existing completed evaluations and proposals are reused. Unknown measurements remain unknown. Search usage and all-attempt evaluation usage are separate ledgers. A crashed wall-clock interval is flagged incomplete; no invented timing.

Acceptance remains full 49 k2 native admissibility after subset racing/narrowing. Missing evidence prevents candidate promotion. Final OOD is automatically scheduled after 5 completed round checkpoints; previous OOD exposure remains explicitly documented. No S/C result is yet registered.

Local tests exercise exact pinned signatures and native scoring with fake execution, not live Docker/API calls. Offline I/O checks syntax and fixed 30/30 slice regressions, with optional corpus replay; native smoke checks compilation and construction. For launch use the existing 105 virtualenv Python and operator-supplied OPENAI_BASE_URL/OPENAI_API_KEY; no credential files are read.

Adapter status: `verified_699dd65`. `bootstrap_baseline()` explicitly creates the 49-task k=2 H0 evaluation before the loop. Local source/unit verification does not imply a live Harbor run.


## Baseline provenance update (2026-12-10)

Operator-supplied 105 audit; recorded locally without SSH or a new probe. Live H_0 = 70/98 = 71.43%, missing=0, C=298,242. C is the mean over positive token records including cached input, not dollars or search cost; its exact positive-token denominator was not supplied in this update.

- reasoning_effort: omitted/provider_a server default. The committed plan remains unchanged; this historical run is not retrospectively labeled medium or high.
- model_requested: openai/gpt-6-sol; model_returned: gpt-6.1-sol observed in the 105 probe. The probe establishes observed routing, not per-call confirmation of every historical baseline response.
- The audit attributes 70/98 versus old provider_c 77/98 to provider_a shorter output (-22%; 15.0 versus 19.0 episodes) and the qemu-alpine-ssh USTC mirror archive gap (-2 trials). The output/episode difference is an observed provider confound, not a controlled causal decomposition of all seven lost passes.
- Commits 1a35939/ffca6fa fix scoring for non-infrastructure VerifierTimeoutError: these count as failed scored trials, rather than triggering infrastructure reruns. The audited resume reused completed trials with zero reruns and proceeded cleanly into Round 1.

These supplied observations update the notes only; no new run record or generated result table is inferred from the incomplete audit metadata. Future Stage 2+ multi-arm comparisons must pin medium or high explicitly and report returned models for policy and search calls.
