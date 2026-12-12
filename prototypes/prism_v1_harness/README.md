# Prism-RSI Stage 1-B prototype

Local implementation only. Nothing in this change launches a remote experiment.
Python modules and tests use stdlib only; future runner execution requires Python
3.11+ for tomllib and the existing Harbor environment on 105.

## Verified source and overlay

Read-only `git show` / `git diff` inspection on 105 established:

- `699dd65`: `harbor_terminus2.__init__.AgentHarness(Terminus2)` inherits the
  implementation in `terminus_2.py`; that module imports `.tmux_session.TmuxSession`.
  The public entry point and templates remain unchanged.
- `c92c6d6` versus `699dd65`: exactly `tmux_session.py`, `terminus_2.py`, and
  `templates/terminus-json-plain.txt` changed. Prefix-only subtraction and 30/65
  retention are the I/O changes. The template addition is the `b12c172` r1B
  coordinate-system/units advice; this prototype does not add that unconditional text.
- `e67496d` versus `699dd65`: exactly `contract_fields_tool.py` (35 lines) and
  `terminus_2.py` (17 lines) changed. Its explicit request-field extractor and
  recognizable-partial-match check are retained in `FieldContract`; its unconditional
  initialization is replaced by conditional host-side activation.

`anchors/` contains exact source bytes exported from `699dd65`, its license, and
SHA-256 manifest. `tests/fixtures/prism_699dd65/` is an independent exact fixture.
The patcher checks whole-source hashes before matching unique method/snippet anchors:

1. `TmuxSession._find_new_content` delegates to prefix-only subtraction.
2. `Terminus2._limit_output_length` delegates to the runtime limiter/telemetry hook.
3. `run`: immediately after `_reset_per_run_state()`, initialize fresh Prism state;
   immediately before `_prompt_template.format`, append a hint only if activated.
4. `_run_agent_loop`: after final observation truncation and before trajectory
   recording, append conditional notices. The parser-error branch also receives
   soft reflection, so repeated malformed responses cannot bypass the guard.

All package Python sources compile in memory before writes. Unknown drift or an
incompatible existing module fails closed; repeated application is byte-idempotent.
`--check` performs the same validation and compilation without writes or pyc files.
The protected main package path and symlinked target files are refused. Applying
is intended for an idle isolated checkout; multi-file writes are not transactional.

```powershell
python prototypes/prism_v1_harness/apply_overlay.py <isolated-checkout> --check
python prototypes/prism_v1_harness/apply_overlay.py <isolated-checkout>
python -m unittest discover -s tests -v
python scripts/expctl.py verify
```

## Modules and observable behavior

- **Always-on prefix core:** `previous.rstrip()` is removed only if it is a prefix.
  `None` or non-prefix captures return `None`, preserving the original tmux caller's
  full-screen fallback. Duplicate occurrences elsewhere never anchor subtraction.
  Stage 1-A's 0/520 result refers to constructed transitions seeded from real panes,
  not ground-truth historical full-capture pairs.
- **Conditional tail diagnostics:** the exact Stage 1-A `DIAGNOSTIC` expression
  examines the final 6500 UTF-8 bytes only when output exceeds the budget. Active
  outputs retain 3000 head / 6500 tail bytes at the default 10000 budget. Ordinary
  long outputs split retained content symmetrically. Unlike the replay's old
  payload-only budget, marker bytes count toward the hard rendered cap; marker
  reservation slightly reduces ordinary 5000/5000 content. Boundary fragments are
  decoded with `ignore`; complete UTF-8 characters are never split in returned text.
- **Conditional contracts:** declarative expressions cover protobuf, explicit
  structured schemas, serialization, interface/data/API contracts and Stan sampling.
  Instruction and raw pre-truncation terminal output can activate it. A one-time
  concise hint and bounded explicit-field inspection run on the host; no native LLM
  tool registration or schema tokens are added. Dormant tasks receive exactly empty
  hints/notices. `inspect_json` is an optional host utility, not an advertised tool.
  Live activation does not infer field requirements from arbitrary terminal text;
  explicit expected fields come from the original instruction.
- **Soft stall:** cumulative main-chat input+output tokens >800000, growth >=20000
  per turn, and three consecutive repeated-diagnostic/no-progress observations.
  The first repeated error establishes the signature, so three repeats fire on
  turn four. Five-turn cooldown; at most two nudges per trial log directory. Reused
  Harbor multi-step agents preserve the fire cap and offset token/turn counters
  across runs in the same trial; contract state resets per instruction. No process,
  termination, timeout, or forced compaction action is implemented. This is a
  reflection experiment, not a claim of validated stall classification; Stage 1-A's
  2/69 passing-trajectory false positives motivate keeping it non-destructive.
- **Telemetry:** `logs_dir/prism_telemetry.jsonl`, compact metadata only. Every limiter
  invocation records pre/post UTF-8 sizes, module state and episode index. A turn
  may have multiple limiter rows (including initial screen at index zero and an
  already-limited observation); do not sum these as unique raw captures. Soft-nudge
  event rows have null byte sizes. No terminal text, instructions or credentials
  are logged. Telemetry adds zero prompt tokens. I/O failures increment the runtime
  `write_errors` counter without failing the agent.

No OOD task names occur in production predicates or hints: they express content
properties and can be inspected without benchmark identity. Task IDs belong only
in evaluation configuration. Tests compare all 62 evaluation IDs against the module.

## Prepared deployment runner (not executed on 105)

`python scripts/run_stage1b_poc.py` only prints the plan; it runs no subprocesses.
Future execution requires `--execute --plan <committed-expctl-plan.json>`, after
operator review, registration and commit. No commit or remote deployment is part of
this prototype delivery. Transfer the committed release repository (including
configs, prototypes and scripts) to a separate release directory first.

The committed plan must bind `protocol_id: stage1b_prism_poc_v1`, `model:
openai/gpt-6-sol`, `provider: provider_a`, `k: 1`, `remote_dir:
<REMOTE_WORKSPACE>/rrsi/runs_stage1b_poc`, `question`, `hypothesis`, `budget`,
`stop_conditions`, and `task_sets` mapping `tb21_32` / `tb41_core30` to the exact
lists from the existing frozen protocol files. These extra bindings supplement
expctl's standard plan fields. Actual result registration/build-tables/verify
remains a reviewed post-run action; the runner never edits generated tables.

Before any write or Docker call, execution checks Linux, committed clean release,
provider environment, and absence of PID 2815832 / `finish_core30.py`. Credentials
must already be in the operator's environment; the script never reads provider
files or `.env.local`. It verifies main/HEAD at `699dd65`, requires fresh output and
worktree paths, checks all Core-30 cached image references, and fails on missing or
ambiguous cache metadata. It never pulls images or prunes networks.

A detached `git worktree add` creates `<REMOTE_WORKSPACE>/rrsi-worktrees/prism_poc_v1`,
then applies/checks the overlay. Git necessarily updates shared `.git/worktrees`
metadata; main's branch, tracked source and working files are never patched.
The explicitly requested results directory is under main's root but contains only
new run artifacts. The existing virtualenv is reused with bytecode writes disabled;
PYTHONPATH and coding root resolve to the isolated worktree.

Both datasets run k=1, adaptive n<=8 (disk/network headroom), with one repair batch
at n<=2 for evaluator-classified infrastructure failures only. Missing results with
no infra evidence stay missing. Valid failures are never rerun. The exact pinned
699dd65 evaluator helper functions are loaded without importing its full domain.
Repair directories remain separate; summary selection preserves task denominator,
missing/null values, positive-token denominator and provenance. Reclaim and network
prune flags are disabled. Existing output/worktree paths are refused, not resumed.
Runtime status binds release commit, base commit, overlay hashes and dirty state.

Local validation proves module behavior, source-anchor compatibility, syntax and
selected real async lifecycle paths with dependency doubles. Full Harbor import,
container execution and provider connectivity are intentionally deferred to the
future authorized deployment; no claim of live end-to-end benchmark validation.
