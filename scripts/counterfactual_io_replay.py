"""Stage 1-A offline replay. Stdlib only; stdin-compatible; never writes files.

Usage: python scripts/counterfactual_io_replay.py --root <REMOTE_WORKSPACE>/rrsi
Output contains counts/hashes only, never terminal content. See experiment notes
for identifiability limits: saved observations are NOT full tmux captures.
"""
import argparse
import ast
import asyncio
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from types import SimpleNamespace

POLICIES = ('base_25ef34c', 'r2A_buggy_a0', 'r2A_final_c92c6d6',
            'v22_r0D_b308684', 'prism_conditional_io')
DIAGNOSTIC = re.compile(
    r'traceback|(?:fatal\s+)?error\b|assert(?:ionerror|ion failed|\s)|'
    r'\bFAILED\b|\bFAIL:|undefined reference|compiler|compilation|'
    r'exit(?:ed)?\s+(?:status|code)|\b\d+\s+(?:failed|passed)|'
    r'test.*(?:failure|summary)|segmentation fault', re.I)
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07]*(?:\x07)')
MARKER = re.compile(r'\[\.\.\. output limited to \d+ bytes; \d+ interior bytes omitted \.\.\.\]')
GROUPS = {
    'evolve_base': 'vanilla/coding/jobs/base',
    'heldout_base': 'ood/coding/jobs/heldout_base',
    'heldout_vanilla_final': 'ood/coding/jobs/heldout_vanilla_final',
    'heldout_v2_2_final': 'ood/coding/jobs/heldout_v2_2_final',
}


def ratio(n, d):
    return n / d if d else None


def conditional(output, max_bytes=10000):
    # Byte threshold matches the source implementation (including UTF-8).
    b = output.encode('utf-8')
    return len(b) > max_bytes and bool(DIAGNOSTIC.search(b[-6500:].decode('utf-8', 'ignore')))


def truncate(output, policy, max_bytes=10000):
    if policy not in POLICIES:
        raise ValueError('unknown policy')
    b = output.encode('utf-8')
    active = policy == 'prism_conditional_io' and conditional(output, max_bytes)
    if len(b) <= max_bytes:
        return output, len(b), active
    if policy == 'r2A_buggy_a0':
        h = t = max_bytes * 3 // 10
    elif policy == 'r2A_final_c92c6d6' or active:
        h, t = max_bytes * 3 // 10, max_bytes * 65 // 100
    else:
        h = t = max_bytes // 2
    first = b[:h].decode('utf-8', 'ignore')
    last = b[-t:].decode('utf-8', 'ignore')
    kept = len(first.encode('utf-8')) + len(last.encode('utf-8'))
    return (f'{first}\n[... output limited to {max_bytes} bytes; '
            f'{len(b) - kept} interior bytes omitted ...]\n{last}', kept, active)


def find_new(previous, current, policy):
    if policy not in POLICIES:
        raise ValueError('unknown policy')
    if policy == 'base_25ef34c':
        pb = '' if previous is None else previous.strip()
        if pb in current:
            idx = current.index(pb)
            if '\n' in pb:
                idx = pb.rfind('\n')
            return current[idx:]
        return None
    if previous is None:
        return None
    anchor = previous.rstrip()
    if policy == 'v22_r0D_b308684' and not anchor:
        return None
    if current.startswith(anchor):
        return current[len(anchor):]
    if policy == 'v22_r0D_b308684':
        idx = current.rfind(anchor)
        if idx >= 0:
            return current[idx + len(anchor):]
    return None


def diagnostic_spans(text, tail_bytes=6500):
    """Complete diagnostic lines with byte offsets; never match a partial line."""
    b = text.encode('utf-8')
    start = max(0, len(b) - tail_bytes)
    if start and b[start-1:start] != b'\n':
        pos = b.find(b'\n', start)
        start = len(b) if pos < 0 else pos + 1
    offset = start
    out = []
    for line in b[start:].splitlines(keepends=True):
        if DIAGNOSTIC.search(line.decode('utf-8', 'ignore')):
            out.append((offset, offset + len(line.rstrip(b'\r\n'))))
        offset += len(line)
    return out


def new_stats():
    return {p: collections.Counter() for p in POLICIES}


def observe(stats, text):
    b = text.encode('utf-8'); n = len(b)
    spans = diagnostic_spans(text) if n > 10000 else []
    # First nonblank line and first diagnostic in first 5000 bytes.
    heads = []
    off = 0
    first_error = False
    for line in b[:5000].splitlines(keepends=True):
        end = off + len(line.rstrip(b'\r\n'))
        if line.strip() and (not heads or (not first_error and DIAGNOSTIC.search(line.decode('utf-8', 'ignore')))):
            heads.append((off, end))
        if DIAGNOSTIC.search(line.decode('utf-8', 'ignore')):
            first_error = True
        off += len(line)
    for p, s in stats.items():
        out, kept, active = truncate(text, p)
        s['outputs'] += 1; s['input_bytes'] += n
        s['rendered_bytes'] += len(out.encode('utf-8'))
        s['conditional_activations'] += int(active)
        if n <= 10000:
            s['unchanged_outputs'] += int(out == text)
            continue
        s['truncated_outputs'] += 1; s['kept_bytes'] += kept
        h, t = (3000, 3000) if p == 'r2A_buggy_a0' else ((3000, 6500) if p == 'r2A_final_c92c6d6' or active else (5000, 5000))
        def retained(pair):
            a, z = pair
            return z <= h or a >= n-t
        if spans:
            s['tail_diagnostic_turns'] += 1
            s['tail_all_retained_turns'] += int(all(map(retained, spans)))
            s['tail_last_retained_turns'] += int(retained(spans[-1]))
            s['tail_diagnostic_lines'] += len(spans)
            s['tail_retained_lines'] += sum(map(retained, spans))
        band = [x for x in spans if n-6500 <= x[0] < n-3500]
        s['tail_3500_6500_lines'] += len(band)
        s['tail_3500_6500_retained'] += sum(map(retained, band))
        if heads:
            s['head_context_turns'] += 1
            s['head_context_retained'] += int(all(map(retained, heads)))


def finish_stats(stats):
    result = {}
    for p, s in stats.items():
        d = dict(s)
        for name, a, b in [
            ('effective_budget_utilization', 'kept_bytes', 'truncated_outputs'),
            ('tail_diagnostic_retention_rate', 'tail_all_retained_turns', 'tail_diagnostic_turns'),
            ('tail_last_line_retention_rate', 'tail_last_retained_turns', 'tail_diagnostic_turns'),
            ('tail_3500_6500_line_retention_rate', 'tail_3500_6500_retained', 'tail_3500_6500_lines'),
            ('head_context_retention_rate', 'head_context_retained', 'head_context_turns'),
            ('conditional_activation_rate', 'conditional_activations', 'outputs'),
        ]:
            d[name] = ratio(s[a], s[b] * (10000 if name == 'effective_budget_utilization' else 1))
        result[p] = d
    return result


def stall_signature(text):
    lines = [x.strip().lower() for x in ANSI.sub('', text).splitlines() if DIAGNOSTIC.search(x)]
    if not lines:
        return None
    normalized = re.sub(r'\b(?:0x[0-9a-f]+|\d+)\b', '#', '\n'.join(lines[-3:]))
    return hashlib.sha256(normalized.encode()).hexdigest()


def runaway(steps):
    """Frozen rule: >=500k cumulative, >=20k tokens/turn in last 5,
    nondecreasing 5-turn slope, same diagnostic signature >=3 of last 5.
    No reward/final-token label is consulted by this online detector.
    """
    totals, signatures = [], []
    cumulative = 0
    first = None
    missing = 0
    repeated = False
    for step in steps:
        if step.get('source') != 'agent':
            continue
        m = step.get('metrics') or {}
        if not isinstance(m.get('prompt_tokens'), (int, float)) or not isinstance(m.get('completion_tokens'), (int, float)):
            missing += 1
            continue
        cumulative += m['prompt_tokens'] + m['completion_tokens']
        totals.append(cumulative)
        texts = [x.get('content', '') for x in (step.get('observation') or {}).get('results', []) if isinstance(x.get('content'), str)]
        signatures.append(stall_signature('\n'.join(texts)))
        counts = collections.Counter(x for x in signatures[-5:] if x)
        stall = max(counts.values(), default=0) >= 3
        repeated |= stall
        if len(totals) >= 10:
            slope = (totals[-1] - totals[-6]) / 5
            prior = (totals[-6] - (totals[-11] if len(totals) >= 11 else 0)) / 5
            if first is None and cumulative >= 500000 and slope >= 20000 and slope >= prior and stall:
                first = {'agent_turn': len(totals), 'cumulative_tokens': cumulative, 'tokens_per_turn_slope': slope}
    return {'flagged': first is not None, 'first_flag': first, 'measured_agent_turns': len(totals),
            'missing_token_turns': missing, 'summed_step_tokens': cumulative, 'repeated_diagnostic_stall': repeated}


def transition_cases(seed='root@host:/app#', body='line one\nline two'):
    # Oracle new suffix is known by construction; all strings stay in memory.
    old = body + '\n' + seed
    return [
        ('append', old, old+'\nnew result', '\nnew result', len(old.encode())),
        ('trailing_blanks', old+'\n\n', old+'\nnew result', '\nnew result', len(old.encode())),
        ('clear_duplicate_prompt', seed, 'new important error\n'+seed+'\nnew result', None, 0),
        ('repeated_block', old, 'new important error\n'+old+'\n'+old+'\nnew result', None, 0),
        ('scroll', old, 'line two\n'+seed+'\nnew result', None, 0),
        ('blank', '\n\n', 'new result', None, 0),
    ]


def replay_transitions(cases):
    out = {}
    for p in POLICIES:
        d = collections.Counter()
        for kind, previous, current, expected, duplicate in cases:
            got = find_new(previous, current, p)
            d['transitions'] += 1
            if expected is not None:
                d['prefix_transitions'] += 1
                removed = len(current.encode()) - len((got if got is not None else current).encode())
                d['duplicate_scrollback_bytes_suppressed'] += min(duplicate, max(0, removed))
                d['remaining_duplicate_bytes'] += max(0, duplicate-removed)
                d['false_truncations'] += int(got is not None and len(got) < len(expected))
            else:
                d['nonprefix_transitions'] += 1
                d['spurious_anchor_drops'] += int(got is not None and current != got)
        out[p] = dict(d, spurious_anchor_drop_rate=ratio(d['spurious_anchor_drops'], d['nonprefix_transitions']),
                      false_truncation_rate=ratio(d['false_truncations'], d['prefix_transitions']))
    return out


def source_audit(root):
    evidence = {}
    for commit, policy in [('25ef34c', POLICIES[0]), ('c92c6d6', POLICIES[2]), ('b308684', POLICIES[3])]:
        entry = {}
        for file, method in [('tmux_session.py', '_find_new_content'), ('terminus_2.py', '_limit_output_length')]:
            source = subprocess.check_output(['git', '-C', str(root), 'show', commit+':third_party/harbor_terminus2/'+file], text=True)
            node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == method)
            exact = ast.get_source_segment(source, node)
            entry[method+'_sha256'] = hashlib.sha256(exact.encode()).hexdigest()
            namespace = {}; exec(compile(ast.Module(body=[node], type_ignores=[]), '<verified-git-method>', 'exec'), namespace)
            if method == '_find_new_content':
                samples = transition_cases() + [('none', None, 'abc', None, 0)]
                for _, previous, current, _, _ in samples:
                    actual = asyncio.run(namespace[method](SimpleNamespace(_previous_buffer=previous), current))
                    assert actual == find_new(previous, current, policy), (commit, method)
            else:
                samples = ['', 'a'*10000, 'a'*10001, '界'*5000, 'head\n'+'x'*12000+'\nerror: failed']
                for text in samples:
                    assert namespace[method](None, text) == truncate(text, policy)[0], (commit, method)
            entry[method+'_equivalence_cases'] = len(samples)
        evidence[commit] = entry
    directory = root/'runs_scaled/vanilla/coding/r2/A'
    for name in ('proposal.json', 'critic_a0.json', 'diff.patch'):
        raw = (directory/name).read_bytes()
        evidence[name] = {'sha256': hashlib.sha256(raw).hexdigest()}
    critic = json.loads((directory/'critic_a0.json').read_text())
    assert critic['verdict'] == 'reject' and '30%' in ' '.join(critic['reasons'])
    evidence['buggy_draft_status'] = '30/30 reconstructed from proposal edit and critic_a0; saved diff.patch is final, not first draft'
    return evidence


def run(root, audit=True):
    started = time.perf_counter()
    result = {'schema_version': 1, 'protocol_id': 'stage1a_offline_io_replay_v1',
              'api_calls': 0, 'containers_started': 0, 'remote_writes': 0,
              'source_audit': source_audit(root) if audit else None, 'groups': {}}
    core_start = time.perf_counter()
    all_cases = []
    for group, relative in GROUPS.items():
        start = time.perf_counter()
        directory = root/'runs_scaled'/relative
        if not directory.is_dir():
            raise FileNotFoundError('required job group missing: '+relative)
        paths = sorted(directory.glob('*/agent/trajectory.json'))
        inventories = collections.Counter(); tasks = set(); activated_tasks = set()
        obs_stats = new_stats(); clean_stats = new_stats(); pane_stats = new_stats()
        runs = []; digest = hashlib.sha256()
        for path in paths:
            trial = path.parent.parent; task = trial.name.split('__')[0]; tasks.add(task)
            raw = path.read_bytes(); digest.update(hashlib.sha256(raw).digest())
            data = json.loads(raw); inventories['trajectories'] += 1
            inventories['saved_steps'] += len(data.get('steps', []))
            inventories['agent_turns'] += sum(s.get('source') == 'agent' for s in data.get('steps', []))
            active = False
            for step in data.get('steps', []):
                for item in (step.get('observation') or {}).get('results', []):
                    text = item.get('content')
                    if not isinstance(text, str):
                        inventories['nontext_observations'] += 1; continue
                    inventories['text_observations'] += 1
                    if not text.startswith(('New Terminal Output:', 'Current Terminal Screen:')):
                        inventories['nonterminal_observations'] += 1; continue
                    inventories['terminal_observations'] += 1
                    marked = bool(MARKER.search(text))
                    inventories['already_truncated_observations'] += int(marked)
                    if group in ('evolve_base', 'heldout_base'):
                        observe(obs_stats, text)
                        if not marked:
                            observe(clean_stats, text)
                        active |= conditional(text)
            if active:
                activated_tasks.add(task)
            for filename in ('terminus_2.pane', 'recording.cast'):
                file = path.with_name(filename)
                if not file.exists():
                    inventories['missing_'+filename] += 1; continue
                raw = file.read_bytes(); digest.update(hashlib.sha256(raw).digest())
                inventories[filename+'_files'] += 1; inventories[filename+'_bytes'] += len(raw)
                text = raw.decode('utf-8', 'replace')
                if filename.endswith('.pane') and group in ('evolve_base', 'heldout_base'):
                    observe(pane_stats, text)
                    lines = ANSI.sub('', text).splitlines()
                    prompt = next((l[-120:] for l in lines if re.search(r'root@.*[#$]', l)), 'root@host:/app#')
                    body = '\n'.join(lines[:3])[:400] or 'line one\nline two'
                    all_cases.extend(transition_cases(prompt, body))
                if filename.endswith('.cast'):
                    events = text.splitlines()
                    for line in events[1:]:
                        event = json.loads(line)
                        inventories['cast_events'] += 1
                        if event[1] == 'o': inventories['cast_output_events'] += 1
            final = data.get('final_metrics') or {}
            tokens = (final['total_prompt_tokens'] + final['total_completion_tokens']) if all(isinstance(final.get(k), (int,float)) for k in ('total_prompt_tokens','total_completion_tokens')) else None
            rr = json.loads((trial/'result.json').read_text())
            digest.update(hashlib.sha256((trial/'result.json').read_bytes()).digest())
            reward = ((rr.get('verifier_result') or {}).get('rewards') or {}).get('reward')
            # Unknown verifier results are distinct from observed failures.
            detected = runaway(data.get('steps', []))
            runs.append(dict(task=task, trial=trial.name, total_tokens=tokens, reward=reward, **detected))
        g = {'tasks': len(tasks), 'task_ids': sorted(tasks), 'inventory': dict(inventories), 'content_digest_sha256': digest.hexdigest(),
             'duration_sec': time.perf_counter()-start}
        if group in ('evolve_base', 'heldout_base'):
            g.update(saved_observation_retruncation=finish_stats(obs_stats),
                     observations_without_omission_marker=finish_stats(clean_stats),
                     whole_pane_stream_truncation=finish_stats(pane_stats),
                     conditional_activated_tasks=len(activated_tasks), conditional_task_rate=ratio(len(activated_tasks), len(tasks)))
        if group != 'evolve_base':
            cm = collections.Counter()
            for r in runs:
                if r['reward'] is None or r['total_tokens'] is None:
                    cm['unknown_label'] += 1; continue
                positive = r['reward'] == 0 and r['total_tokens'] > 1000000
                cm['tp' if positive and r['flagged'] else 'fn' if positive else 'fp' if r['flagged'] else 'tn'] += 1
                if r['reward'] > 0:
                    cm['passing'] += 1; cm['passing_flagged'] += int(r['flagged'])
            g['runaway'] = {'confusion': {k: cm[k] for k in ('tp', 'fn', 'fp', 'tn', 'unknown_label', 'passing', 'passing_flagged')}, 'precision': ratio(cm['tp'], cm['tp']+cm['fp']),
                            'recall': ratio(cm['tp'], cm['tp']+cm['fn']),
                            'passing_false_positive_rate': ratio(cm['passing_flagged'], cm['passing']),
                            'runs': runs}
        result['groups'][group] = g
        if group == 'heldout_base':
            result['core_81_task_duration_sec'] = time.perf_counter()-core_start
    result['tmux'] = {'real_full_capture_pairs': 0, 'real_false_truncation_rate': None,
                      'synthetic_seeded_from_real_panes': replay_transitions(all_cases),
                      'oracle': 'Known constructed append/clear/scroll transitions; not historical capture ground truth'}
    result['detector_rule'] = {'min_cumulative_tokens': 500000, 'window_agent_turns': 5,
        'min_tokens_per_turn': 20000, 'slope_nondecreasing': True, 'signature_repetitions': 3,
        'signature': 'last 3 diagnostic lines, lowercase, numbers normalized; SHA256',
        'label': 'observed reward=0 and final prompt+completion tokens>1000000'}
    result['raw_untruncated_long_turn_count'] = None
    result['limitations'] = [
        'Saved terminal observations have already passed the historical I/O policy; omitted bytes cannot be recovered.',
        'Pane and asciicast files are terminal byte streams, not timestamp-aligned full tmux captures. No fabricated real capture pairs.',
        'Whole-pane truncation is a stream stress test, not a per-turn counterfactual observation.',
        'Runaway labels: observed reward=0 AND final prompt+completion tokens>1M; missing rewards excluded, not imputed.',
        'Cached tokens are included in prompt tokens and not added twice. Detector uses only step tokens and diagnostic signatures.',
        'No claim of causal success-rate/token savings; circuit breaker is detection only and never terminates processes.',
        'Conditional short-output branch is unchanged, but predicate checking has nonzero CPU cost; zero token expansion is not zero runtime overhead.',
    ]
    result['duration_sec'] = time.perf_counter()-started
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--fixture', action='store_true', help='skip Git source audit for synthetic fixtures')
    args = parser.parse_args()
    print(json.dumps(run(args.root, not args.fixture), ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
