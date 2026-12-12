# Route A Base remaining Core30 tasks

Status: completed. Operator-supplied audited results registered locally; no remote re-audit.

Release `fb8c75f`; worktree/evaluator `699dd65`; harness base `25ef34c`; harness_dirty=true. env_only=True changes only symmetric persistent USTC apt/pip mirrors in tmux_session.py; terminus_2.py is untouched Base. Model openai/gpt-6-sol, provider provider_a, k=1, n=4, repair_n=2. Agent timeout multiplier 0.125 imposes 3600s; verifier UV_DEFAULT_INDEX=https://mirrors.ustc.edu.cn/pypi/simple. Jobs tb41_rem13 and tb41_rem13_rep1 under <REMOTE_WORKSPACE>/rrsi/runs_routea_v3/base_tb41_rem13.

Main denominator stays 13: **1/13 = 0.076923**, 9 failed, 3 missing. **C=1,622,515.9, token_n=9** positive valid result.json records, including cached input. C is neither monetary cost nor total search/retry cost. Baseline and best repeat the same Base reference; no evolution occurred.

payments-pipeline-fix passed (1,123,575 tokens, 7.6m). Failed: atrx-vep-crispr (371,935), bun-sourcemap-leak (81,014; repaired cleanly on rep1 after initial EnvironmentStartTimeoutError), cad-model (381,422), ctr-optimization (AgentTimeoutError, 60.0m, rw=0.0; token value unknown), embedding-drift-monitor (235,224), music-harmony (166,656), photonic-waveguide-routing (3,840,419; 46.6m), production-planning (666,423), risk-scorer-replay (7,735,975; 29.2m). Missing layout-config-recreation, mp-checkpoint-consolidation, pretrain-shard-corruption all hit 3600s with rw=None. Repairs count once. Zero tmux/Docker RuntimeErrors at n=4 versus seven at Stage 1-B n=8 is observational, not a controlled concurrency effect.

Combined reference, separate from the 13-task main metric: historical stage0_tb41_base_core30 17 valid plus these13 gives **5/30 (16.67%)**. Passes: heat-pump-warranty, payments-pipeline-fix, session-window-debug, shadow-relay, sound-change-cascade; all finish in 1.8-9.8m. The audit reports 5-6 >=30m tasks, 0/6 success and 70%+ tokens, with >1.06M reported mean tokens across30. The exact long-task cohort and pooled positive-token denominator were not supplied; preserve this narrative without manufacturing an exact pooled C. Historical17 lacked persistent mirrors, so this is a mixed-environment completion anchor.

Decision: TB4.1 is too sparse/heavy for high-frequency iteration. Keep TB2.1 as the main evolution benchmark and TB4.1 for final cross-generation OOD with a future1200s cap; the completed run used3600s.
