# Stage 1-A: deterministic counterfactual I/O replay

Status: completed offline feasibility measurement; no API calls, containers, remote writes, or process control. No Git commit performed.

## Provenance and reproduction

The plan was already committed at `a029fb517993f6d058a8296f06e3ed4e5cb6fc15` before execution. The implementation is uncommitted and bound by SHA256 in the evidence, not misrepresented as committed source. Source method hashes and 36 equivalence cases (7 incremental + 5 truncation cases per commit) are recorded for `25ef34c`, `c92c6d6`, and `b308684`. Only the two extracted methods are executed for equivalence; no Harbor imports, API clients, or environments are instantiated.

`proposal.json` records the shared portion-size edit and `critic_a0.json` explicitly rejects its 30/30 behavior. The available `diff.patch` is the final 30/65 patch. The first-draft behavior is reconstructed from those artifacts; an exact first-draft patch file is not available in the inspected directory. The buggy variant uses the proposal's prefix-only incremental implementation.

Run locally with `python scripts/counterfactual_io_replay.py --root <fixture-or-repository-root> --fixture` for synthetic fixtures. Omit `--fixture` to require source-commit equivalence checks. On 105, pipe the script bytes to `python3 - --root <REMOTE_WORKSPACE>/rrsi` using SSH options `-o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=5 -o ServerAliveCountMax=2 -o ClearAllForwardings=yes`. The program only prints sanitized JSON; the local caller validates and saves it. No remote file is created.

## Samples and denominators

| Source | Tasks | Trajectories | Saved steps | Agent turns | Terminal observations | Previously truncated observations |
|---|---:|---:|---:|---:|---:|---:|
| Evolve base | 49 | 98 (k=2) | 1,957 | 1,859 | 1,662 | 63 |
| OOD base | 32 | 32 (k=1) | 789 | 757 | 670 | 13 |
| OOD Vanilla final | 32 | 32 | 739 | 707 | 633 | 15 |
| OOD v2.2 final | 32 | 32 | 712 | 680 | 624 | 13 |

Exact task sets match `configs/protocols/tb21_tracks.json`. The plan's k=1 denotes one offline replay pass, not the historical Evolve sampling denominator. All four groups have one pane stream and one asciicast per saved trajectory (194 each). Baseline groups have 96,046 cast events, including 92,465 output events. Cast events are not model turns and are never fabricated into capture snapshots.

## Truncation results

The 2,332 baseline terminal observations contain 76 outputs above 10,000 UTF-8 bytes. **All 76 already contain historical omission markers.** No untruncated long per-turn observation is available in this dataset. Re-truncation therefore tests preservation of saved information, not recovery of omitted historical bytes.

On these 76 observations, source-byte budget utilization is base=100%, buggy=60%, final=95%, r0D=100%; Prism averages 97.895% (32 conditional activations). Omission-marker bytes are excluded from kept_bytes but included in rendered_bytes. UTF-8 decoding ignores incomplete boundary characters, matching the source.

Tail retention requires every complete diagnostic line in the last 6,500 bytes to survive at its original byte position; duplicate text elsewhere cannot count as retained. Additional counters report final diagnostic line and the 3,500?6,500-byte tail band. Head context is the first nonblank line plus first diagnostic line within the initial 5,000 bytes. These are deterministic textual proxies, not semantic annotations of the decisive error.

| Saved-observation result | Evolve | OOD |
|---|---:|---:|
| Buggy all-tail-diagnostic retention | 7/25 | 2/7 |
| Base / final / r0D / Prism all-tail retention | 25/25 | 7/7 |
| Prism activation per terminal observation | 25/1,662 (1.504%) | 7/670 (1.045%) |
| Prism activated tasks | 14/49 (28.571%) | 5/32 (15.625%) |
| Prism head-context retention | 61/63 | 12/13 |
| Final head-context retention | 60/63 | 12/13 |
| Base head-context retention | 63/63 | 13/13 |

Separately, whole-pane streams provide 77 Evolve and 25 OOD long-stream stress cases. They are not per-turn outputs. All-tail retention is base 37/63 and 12/20; buggy 22/63 and 5/20; final/Prism 63/63 and 20/20. Prism head retention is 71/77 and 24/25 versus final 70/77 and 24/25, and base 77/77 and 25/25. This exposes the tail/head tradeoff without claiming task-success improvement. Prism keeps short outputs unchanged; predicate evaluation still costs CPU time, so ?zero overhead? applies only to no additional output tokens on the dormant branch.

## Incremental replay

The saved `.pane` is a continuous ANSI terminal stream, `.cast` contains terminal I/O events, and trajectory observations are policy-processed deltas/screens. None supplies timestamp-aligned full capture pairs. Real-capture error rates remain null; full historical I/O counterfactual reconstruction is not identifiable.

130 actual pane streams seed 780 explicitly synthetic transitions: append, trailing blank changes, clear with repeated prompt, repeated block, scroll, and empty buffer. Expected suffixes are known by construction. On 260 prefix transitions, base suppresses 34,928 duplicate bytes and leaves 19,068; prefix-only and r0D suppress all 53,996. On 520 nonprefix transitions, base and r0D each spuriously drop content in 260/520 cases; prefix-only has 0/520. These rates describe the adversarial corpus, not prevalence on real tasks. No policy falsely truncates a known appended suffix in this corpus. Caller fallback to visible screen is not simulated as recoverable history.

## Circuit breaker: detection only, not deployment ready

Frozen before observing replay results: cumulative prompt+completion >=500k; last-five-turn slope >=20k tokens/turn and nondecreasing against the previous window; the same normalized diagnostic signature in >=3 of the last 5 measured turns. Cached input is already included in prompt tokens and is not added again. Repeated-stall flags and token reconciliation are retained per trajectory; unmeasured or missing verifier values stay unknown.

Independent positive label: observed reward=0 and final total tokens >1M. Repeated-diagnostic stalls are detector features, not reused as truth labels. Unknown rewards are excluded from precision/recall, not turned into failures.

| OOD arm | TP | FN | FP | TN | Unknown | Precision | Recall | Passing false positives |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Base | 0 | 1 | 0 | 27 | 4 | null | 0/1 | 0/21 |
| Vanilla final | 2 | 2 | 2 | 24 | 2 | 2/4 | 2/4 | 2/24 |
| v2.2 final | 0 | 2 | 0 | 28 | 2 | null | 0/2 | 0/24 |

Vanilla `mteb-leaderboard` (2,230,006 total tokens) flags at turn 46 / 1,107,115 cumulative tokens. `regex-chess` (1,367,126) is missed because it lacks the repeated diagnostic signature. `train-fasttext` flags only at its final measured turn. `gpt2-codegolf` and `schemelike-metacircular-eval` are false positives on passing trajectories. Overall descriptive counts across distinct arms are TP=2, FN=5, FP=2, TN=79, unknown=8; these are 96 trajectories on repeated OOD tasks, not 96 independent tasks. The current rule must not be promoted to automatic stopping.

## Runtime and outcome

First execution: 9.961568 s for the 81-task baseline section; 10.963936 s for the entire replay including source audit, optional final-arm processing, and constructed transitions; SSH end-to-end 16.366044 s. A second execution added explicit task-set verification and zero confusion-count fields without changing detector thresholds or logic. Its timings are filled below. The faster repeat may reflect cache/system state; no cache-control claim is made. The initial full run fails <10 s, so the speed hypothesis is not consistently met.

The prototype detects the 30/30 defect and demonstrates a controlled prefix-only advantage on adversarial transitions. Missing historical captures prevent an empirical real-capture error rate. The circuit breaker has substantial misses and passing false positives. S/C and rollout counts remain null: no new task execution or success-rate evaluation occurred.

Final execution: core 81-task section **3.722223 s**; entire offline replay **4.451231 s**; SSH end-to-end **4.788324 s**. Evidence: `docs/evidence/stage1a_counterfactual_io_replay_20261208.json`.
