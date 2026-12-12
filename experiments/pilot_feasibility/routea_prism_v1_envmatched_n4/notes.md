# Route A Prism symmetric environment re-evaluation

Status: completed_tb21_32_tb41_skipped_by_operator. Operator-supplied audited results registered locally; no remote re-audit.

Release fb8c75f, worktree/evaluator699dd65, harness base25ef34c, harness_dirty=true (Prism-v1 conditional harness plus persistent USTC apt/pip/uv mirrors). Model openai/gpt-6-sol, provider_a, k=1, n=4, repair_n=2, zero proxy environment variables. Remote job tb21_32 under <REMOTE_WORKSPACE>/rrsi/runs_routea_v3/prism_v1.

**TB2.1-32: 27/32 = 0.843750; missing0; errs={}; zero infrastructure errors and timeouts; about58min.** C=282,575.6 with token_n=32; median145,183.0, p90 706,441. Paired median dC% versus CleanBase is -1.64% (n=28). The reported mean reduction is42.8% against historical CleanBase ~494k all32 trajectory mean. C includes cached input and is not monetary or complete search cost. Main best and OOD best describe the same single evaluation, not independent runs; unmatched baseline fields stay null.

Five clean rw=0 failures: make-doom-for-mips, mteb-leaderboard, mteb-retrieve, qemu-startup, train-fasttext. Historical CleanBase23/32 comparison: +G6 (build-cython-ext, chess-best-move, largest-eigenval, mcmc-sampling-stan, polyglot-rust-c, protein-assembly), -L_valid2 (mteb-retrieve, qemu-startup), -L_miss0; churn2/6=0.33 versus Vanilla3/4=0.75 and v2.2 5/6=0.83. Prism matches the v2.2 union Vanilla oracle's score27/32 with zero evolution rollouts; this does not assert identical pass sets or zero evaluation/development cost. CleanBase union Prism=29/32 (90.6%).

Telemetry:958 events, trunc3065=13 (1.36%), contract86, soft_stall false positives0. Step latency over495 steps: CMD_WAIT mean9.3s/p90 30.1s versus13.7s/60.0s; NET_LLM_OVERHEAD mean9.0s/p50 6.5s/p90 12.9s versus historical mean21.2s/p90 46.7s.

Comparability: Route A uses provider_a plus persistent USTC mirrors and n=4; historical CleanBase/Vanilla/v2.2 used provider_c and n=4 without persistent domestic mirrors. These are descriptive cross-run comparisons, not isolated causal gains from Prism. TB2.1-32 was inspected during development: it is disjoint from Evolve but development-exposed, not an untouched holdout. Zero observed soft-stall false positives does not establish detector sensitivity.

TB4.1 Core30 was intentionally skipped by operator Option1 after tb21_32 completed and status.json was saved, through an exclusive-create sentinel <REMOTE_WORKSPACE>/rrsi/runs_routea_v3/prism_v1/tb41_core30.log. The aim was to conserve approximately2.5h/40M+ tokens and pivot to TB2.1 Prism-v2 evolution; these are estimated avoided costs, not measured savings. No TB4.1 score and no combined62-task score exist.
