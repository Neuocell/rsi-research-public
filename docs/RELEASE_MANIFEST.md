# v1 public release manifest

Export date: 2026-12-12. Source research HEAD: `0a732105bfd85037299f94364a3ad6a419104cb4`.
Content is exported from the working-tree bytes of Git-tracked files plus the
explicit Prism-v2 audit document. The exporter itself and internal governance files
are excluded. This snapshot includes 28 registrations, not 28 completed runs.

## Lineage and companion fork

Upstream RRSI baseline: `be50316e1db05914068a973f322770ef08ed7ba1`.
Historical imported root: `102c1981b1a16eb63ab97096be347d19dc28e085`.

| Historical branch | Historical HEAD | Public fork branch | Public commit |
|---|---|---|---|
| main | 699dd653b51dca84795d3de34851b1f2f012c5a8 | main | abf66609f5d50ace4fd88048fd08a25f513851b1 |
| feat/rrsi-v2 | 64fcd2b5cef222c30b409a5f08c1c7d0f5a9bceb | feat/rrsi-v2 | cd656ecc16c59f558462d1a38374bbbe7736fb3b |

Fork URL: https://github.com/Neuocell/rrsi-fork.
Original historical hashes remain evidence identities; public commits may differ.
The historical source repository imported a snapshot without upstream Git ancestry.
Verified upstream/imported trees are identical: `530e312783dc91ce3604c2e62ca73df74009b11f`. Full reviewed mapping: FORK_COMMIT_MAP.json.

## Redaction contract

Private host becomes `remote-runner`; home workspace prefixes become
`<REMOTE_WORKSPACE>`; personal account names become `researcher`; local repository
and drive prefixes become `<LOCAL_REPO>` and `<LOCAL_DRIVE>`.
Provider aliases A/B/C preserve three distinct routes: the former primary, degraded
secondary and fallback respectively. Private URLs become provider-specific example
endpoints; environment variable names and JSON keys use the same aliases. Machine
suffixes in provider keys become `_remote`. Metrics, task lists, model names,
reasoning effort, unknown values and original commits are preserved.
The single experiment ID containing a provider name is consistently renamed to
`stage0_n8_canary_provider_a`, including references and directory identity.
Anchors and fixtures remain byte-identical. Legitimate package mirrors and test
domains remain unchanged. Secret files, caches, runtime outputs and internal
governance instructions are excluded. Only the public copy of expctl uses the
public host placeholder; no internal validator is changed.
One Docker image name contains a key-like substring; its hyphen is JSON Unicode
escaped without changing the parsed image identity.

## Experiment allowlist (public IDs)

- `ab_cmp_8task_v20/ab_v20`
- `ab_cmp_8task_v20/ab_vanilla`
- `formal_16task_v21_v22/formal_v21`
- `formal_16task_v21_v22/formal_v22`
- `formal_16task_v21_v22/formal_vanilla`
- `pilot_feasibility/exp1_adaptive_eval`
- `pilot_feasibility/exp1c_turn_replay`
- `pilot_feasibility/exp2_challenger_cat`
- `pilot_feasibility/exp3_portfolio_proposals`
- `pilot_feasibility/exp4_critic_and_meta`
- `pilot_feasibility/heldout_repeat_base`
- `pilot_feasibility/heldout_repeat_best`
- `pilot_feasibility/pilot_coding`
- `pilot_feasibility/pilot_mixed`
- `pilot_feasibility/routea_prism_v1_envmatched_n4`
- `pilot_feasibility/routea_tb41_base_core30_rem13`
- `pilot_feasibility/stage0_n8_canary_provider_a`
- `pilot_feasibility/stage0_tb41_base_core30`
- `pilot_feasibility/stage0_tb41_smoke_2task`
- `pilot_feasibility/stage1a_counterfactual_io_replay`
- `pilot_feasibility/stage1b_prism_conditional_poc`
- `repro_tb21_89/baseline_base`
- `repro_tb21_89/baseline_base_stable`
- `repro_tb21_89/baseline_base_targeted`
- `repro_tb21_89/vanilla_reproduction`
- `scaled_49evolve_32ood/prism_v2_tb21_evolve49_ood32`
- `scaled_49evolve_32ood/scaled_v22`
- `scaled_49evolve_32ood/scaled_vanilla`
