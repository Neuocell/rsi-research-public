# RRSI Research: Reproducible Harness Evolution

This repository studies training-free recursive improvement of executable agent
harnesses: component feasibility, controlled comparisons, and frozen-task evaluation.
It publishes a v1 snapshot of **28 registered experiments across five isolated tracks**.
Registration includes planned or incomplete experiments; it does not imply 28 completed runs.

## Two-repository layout (mode B)

* **This research repository** owns protocols, experiment plans, lightweight records,
  deterministic result tables, Prism overlays/adapters, tests and analysis.
* **`rrsi-fork`** owns the RRSI runtime and reviewed research modifications to the
  Apache-2.0 Google Research upstream. Its final public URL and commits will be
  recorded in [the release manifest](docs/RELEASE_MANIFEST.md). Public fork: https://github.com/Neuocell/rrsi-fork.

```bash
git clone https://github.com/Neuocell/rsi-research-public.git
git clone https://github.com/Neuocell/rrsi-fork.git
cd rsi-research-public
python -m pip install pytest
python -B scripts/expctl.py verify
python -B -m pytest -q
```

Python 3.11+ is recommended for the full Prism tests; the registry uses the standard
library. For live evaluation, install `rrsi-fork` following its pinned installation
instructions, including Harbor and Docker requirements. Select the exact release
commit from the manifest, configure your own environment variables, and replace
workspace/provider placeholders in a separately registered execution configuration.
The companion fork is published at https://github.com/Neuocell/rrsi-fork; see the manifest for verified branch commits. Live execution requires your own environment.
Historical commit identities are preserved; they are not automatically commits in
the cleaned fork. The manifest will link their public equivalents.

## Experiment navigation

| Track | Records | Scope |
|---|---:|---|
| [repro_tb21_89](experiments/repro_tb21_89/) | 4 | TB2.1 89 tasks; baseline assembly and search are separate protocols |
| [pilot_feasibility](experiments/pilot_feasibility/) | 16 | Pilot, repeated tasks, component feasibility and Prism prototypes |
| [ab_cmp_8task_v20](experiments/ab_cmp_8task_v20/) | 2 | 8 tasks × k=2 × 2 rounds; Vanilla vs v2.0 |
| [formal_16task_v21_v22](experiments/formal_16task_v21_v22/) | 3 | Historical name; 20 Evolve tasks × k=2 × 3 rounds, 16 OOD × k=1 |
| [scaled_49evolve_32ood](experiments/scaled_49evolve_32ood/) | 3 | 49 Evolve × k=2 × 5 rounds, 32 disjoint OOD × k=1; 8 quarantined |

[中文实验结果与模型配置对齐](docs/EXPERIMENT_RESULTS_SUMMARY.md) ·
[Generated overview](results/summary_overview.md) ·
[Machine-readable index](results/experiments_index.json) ·
[Task protocols](configs/protocols/tb21_tracks.json) ·
[Findings](docs/FINDINGS_AND_LESSONS.md) ·
[Prism-v2 implementation audit](docs/PRISM_V2_END_TO_END_WORKFLOW.md)

## Metrics and provenance

Compare only matched task sets, models, k, stages and protocol IDs. OOD is reported
separately from Evolve. S includes missing expected slots in its denominator;
retain pass_count, total_trials and missing. C averages strictly positive token
records, including cached input; report its sample denominator. It is neither
dollars nor total search cost. Unknown values remain null. Best denotes the accepted
incumbent, while trajectory records historical candidates. Original code commits,
requested/returned models and reasoning effort are retained when observed.

Rebuild tables with `python -B scripts/expctl.py build-tables`, then run `verify`.
Generated tables must not be edited manually. Raw trajectories, chats, logs,
credentials, environments and caches are excluded.

## Limitations and release status

These records combine historical imports, registered plans and audited snapshots.
They do not establish a new live replication. Archived prose may predate corrected
records; consult structured records and findings. Provider aliases preserve distinct
providers without publishing private routing. Public endpoints and workspaces are
placeholders and cannot run unchanged. The 32-task OOD set had historical development
exposure. Missing evidence and environment/provider differences limit causal claims.
Two native-source tests skip when the optional `_ref_699dd65/` reference is absent;
platform-dependent shell tests may also skip. Passing local tests does not establish
live Harbor or API performance.

See [LICENSE](LICENSE), [third-party notices](THIRD_PARTY_NOTICES.md) and
[CITATION.cff](CITATION.cff). Citation attribution uses the Neuocell repository owner.

## Verified companion fork commits

- `main`: `abf66609f5d50ace4fd88048fd08a25f513851b1`
- `feat/rrsi-v2`: `cd656ecc16c59f558462d1a38374bbbe7736fb3b`

See [historical commit mapping](docs/FORK_COMMIT_MAP.json) for original execution identities.
