"""Prepared Stage 1-B runner; default is a local, side-effect-free plan display.

Execute only AFTER Core-30 repair ends and the experiment plan is committed.
No SSH, credential-file loading, Docker pruning/pulling, or remote Codex invocation.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

SOURCE = Path(__file__).resolve().parents[1]
REPO = Path('<REMOTE_WORKSPACE>/rrsi')
WORKTREE = Path('<REMOTE_WORKSPACE>/rrsi-worktrees/prism_poc_v1')
OUT = REPO / 'runs_stage1b_poc'
BASE = '699dd65'
MODEL = 'openai/gpt-6-sol'


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def task_sets():
    tb21 = read_json(SOURCE / 'configs/protocols/tb21_tracks.json')['tracks']['scaled_49evolve_32ood']['ood_tasks']
    tb41 = read_json(SOURCE / 'configs/protocols/tb41_ood_protocol.json')['eval_core_stratified_30']
    if len(tb21) != 32 or len(set(tb21)) != 32 or len(tb41) != 30 or len(set(tb41)) != 30:
        raise ValueError('unexpected frozen task-set denominator')
    return [('tb21_32', 'terminal-bench/terminal-bench-2-1', tb21),
            ('tb41_core30', 'terminal-bench/terminal-bench@4.1.0', tb41)]


def capture(cmd):
    p = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise RuntimeError('preflight command failed: ' + str(cmd[0]))
    return p.stdout.strip()


def git(root, *args):
    return capture(['git', '-C', root, *args])


def adaptive_concurrency(target=8):
    free = shutil.disk_usage('/var').free / 2**30
    if free < 20:
        raise RuntimeError('insufficient /var headroom; no reclaim permitted')
    networks = capture(['docker', 'network', 'ls', '--filter', 'driver=bridge', '-q']).splitlines()
    slots = 28 - len(networks)
    if slots < 1:
        raise RuntimeError('no safe network capacity; no prune permitted')
    return min(target, slots, 8 if free >= 40 else 4)


def cached_images(tasks):
    import tomllib  # stdlib Python >=3.11, required only on future execution host
    cache = Path.home() / '.cache/harbor/tasks/packages/terminal-bench'
    images = {}
    for task in tasks:
        candidates = list((cache / task).glob('*/task.toml'))
        names = {tomllib.loads(p.read_text())['environment'].get('docker_image') for p in candidates}
        names.discard(None)
        # Do not silently choose a lexicographically newest cached task revision.
        if len(names) != 1:
            raise RuntimeError('missing or ambiguous cached image for ' + task)
        image = names.pop()
        if subprocess.run(['docker', 'image', 'inspect', image], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, timeout=30).returncode:
            raise RuntimeError('uncached image for ' + task)
        images[task] = image
    return images


def evaluator_helpers(worktree):
    """Load exactly the pinned evaluator helpers without importing runtime dependencies."""
    source = (worktree / 'domains/coding/adapter.py').read_text()
    tree = ast.parse(source)
    names = {'_INFRA_EXC', '_AGENT_DPKG_LOCK'}
    functions = {'infra_failure', '_verifier_hit_agent_dpkg_lock', '_tokens', '_reward'}
    nodes = [n for n in tree.body if
             (isinstance(n, ast.FunctionDef) and n.name in functions) or
             (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets))]
    import re
    ns = {'Path': Path, 're': re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<pinned-evaluator>', 'exec'), ns)
    return ns


def grade(job_dirs, tasks, helpers):
    per = {t: {'reward': None, 'tokens': None, 'missing': True, 'trial': None} for t in tasks}
    infra = set()
    for job_dir in job_dirs:
        seen = set()
        for p in sorted(job_dir.glob('*/result.json')):
            result = read_json(p)
            task = str(result.get('task_name') or p.parent.name.split('__')[0]).split('/')[-1]
            if task not in per:
                raise ValueError('unexpected task in job')
            if task in seen:
                raise ValueError('multiple trials for k=1 task')
            seen.add(task)
            if helpers['infra_failure'](result, p.parent):
                infra.add(task)
                continue
            if not per[task]['missing']:
                raise ValueError('repair must not replace a valid trial')
            reward = helpers['_reward'](result)
            per[task] = dict(reward=reward, tokens=helpers['_tokens'](result),
                             missing=reward is None, trial=str(p.parent))
    tokens = [r['tokens'] for r in per.values() if r['tokens'] is not None and r['tokens'] > 0]
    passes = sum(r['reward'] == 1 for r in per.values())
    return dict(pass_count=passes, total_trials=len(tasks), missing=sum(r['missing'] for r in per.values()),
                S=passes / len(tasks), C=sum(tokens) / len(tokens) if tokens else None,
                token_n=len(tokens), per_task=per,
                repair_tasks=sorted(t for t in infra if per[t]['missing']))


def build_launch_cmd(job, dataset, tasks, n, worktree, out):
    cmd = [str(worktree / 'domains/coding/scripts/run_eval.sh'), job, dataset, '1', str(n),
           '--jobs-dir', str(out / 'jobs')]
    for task in tasks:
        cmd.extend(['-i', 'terminal-bench/' + task])
    if dataset == 'terminal-bench/terminal-bench@4.1.0':
        cmd.extend(['--agent-timeout-multiplier', '0.0625'])
    return cmd


def build_runtime_env(base_env, worktree, repo):
    env = dict(base_env)
    for name in ('http_proxy', 'https_proxy', 'all_proxy', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY'):
        env.pop(name, None)
    env.update(MODEL=MODEL, RRSI_GUARD_ALLOW_RECLAIM='0', RRSI_SKIP_NET_PRUNE='1',
               RRSI_GUARD_MIN_FREE_GB='10', PYTHONDONTWRITEBYTECODE='1',
               RRSI_APT_MIRROR=base_env.get('RRSI_APT_MIRROR', 'mirrors.ustc.edu.cn'),
               RRSI_CODING_ROOT=str(worktree / 'domains/coding'),
               RRSI_CODING_VENV=str(repo / 'domains/coding/.venv'),
               RRSI_CODING_GUARD=str(worktree / 'domains/coding/scripts/guard_disk.sh'))
    return env


def launch(job, dataset, tasks, n, env):
    cmd = build_launch_cmd(job, dataset, tasks, n, WORKTREE, OUT)
    # Runtime logs stay on 105; never emit environment or credentials.
    with (OUT / (job + '.log')).open('x') as log:
        return subprocess.run(cmd, cwd=WORKTREE / 'domains/coding', env=env,
                              stdout=log, stderr=subprocess.STDOUT).returncode


def verify_release(plan_path, groups):
    plan_path = plan_path.resolve()
    relative = plan_path.relative_to(SOURCE)
    head = git(SOURCE, 'rev-parse', 'HEAD')
    if git(SOURCE, 'status', '--porcelain', '--untracked-files=normal'):
        raise RuntimeError('release repository must be committed and clean')
    committed = git(SOURCE, 'show', head + ':' + relative.as_posix())
    plan = read_json(plan_path)
    if json.loads(committed) != plan:
        raise RuntimeError('plan differs from committed content')
    if (plan.get('model') != MODEL or plan.get('provider') != 'provider_a'
            or plan.get('remote_dir') != str(OUT) or plan.get('k') != 1
            or plan.get('protocol_id') != 'stage1b_prism_poc_v1'
            or plan.get('task_sets') != {name: tasks for name, _, tasks in groups}):
        raise RuntimeError('plan must bind exact Stage 1-B model/provider/k/tasks/output')
    for key in ('question', 'hypothesis', 'budget', 'stop_conditions'):
        if not plan.get(key):
            raise RuntimeError('incomplete plan: ' + key)
    return head


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--plan', type=Path, help='committed expctl plan with Stage 1-B bindings')
    args = parser.parse_args(argv)
    groups = task_sets()
    if not args.execute:
        print(json.dumps(dict(base=BASE, worktree=str(WORKTREE), output=str(OUT), model=MODEL,
                              provider='provider_a', k=1, adaptive_n=8, repair_n=2,
                              tasks={n: len(t) for n, _, t in groups}), indent=2))
        return 0
    if sys.platform != 'linux' or args.plan is None:
        parser.error('--execute requires Linux and a committed --plan')
    # Before ANY writes, Docker calls or experiment launch.
    if Path('/proc/2815832').exists() or 'finish_core30.py' in capture(['ps', '-eo', 'args=']):
        raise RuntimeError('Core-30 repair process still present')
    release_commit = verify_release(args.plan, groups)
    if urlsplit(os.environ.get('OPENAI_BASE_URL', '')).hostname not in ('provider_a', 'provider_a') or not os.environ.get('OPENAI_API_KEY'):
        raise RuntimeError('provider_a provider environment must be supplied by operator')
    base_commit = git(REPO, 'rev-parse', BASE + '^{commit}')
    if git(REPO, 'rev-parse', 'HEAD') != base_commit or git(REPO, 'symbolic-ref', '--short', 'HEAD') != 'main':
        raise RuntimeError('protected main is not at expected base')
    if WORKTREE.exists() or OUT.exists():
        raise RuntimeError('worktree/output already exists; refusing overwrite or implicit resume')
    images = cached_images(groups[1][2])
    n = adaptive_concurrency()
    WORKTREE.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['git', '-C', str(REPO), 'worktree', 'add', '--detach', str(WORKTREE), base_commit], check=True)
    sys.path.insert(0, str(SOURCE))
    from prototypes.prism_v1_harness.apply_overlay import apply_overlay
    apply_overlay(WORKTREE, check=True)
    apply_overlay(WORKTREE)
    apply_overlay(WORKTREE, check=True)
    if git(REPO, 'rev-parse', 'HEAD') != base_commit:
        raise RuntimeError('protected HEAD changed concurrently')
    OUT.mkdir()
    env = build_runtime_env(os.environ, WORKTREE, REPO)
    helpers = evaluator_helpers(WORKTREE)
    status = dict(protocol_id='stage1b_prism_poc_v1', repo_commit=release_commit,
                  launch_commit=base_commit, harness_base_commit='25ef34c',
                  harness_dirty=True, model=MODEL, provider='provider_a', images=images,
                  overlay_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                                  (SOURCE / 'prototypes/prism_v1_harness').glob('*.py')}, stages={})
    def save():
        (OUT / 'status.json').write_text(json.dumps(status, indent=2) + '\n')
    save()
    for name, dataset, tasks in groups:
        n = adaptive_concurrency()
        rc = launch(name, dataset, tasks, n, env)
        dirs = [OUT / 'jobs' / name]
        result = grade(dirs, tasks, helpers)
        repair = result['repair_tasks']
        if repair:
            repair_rc = launch(name + '_repair1', dataset, repair, adaptive_concurrency(2), env)
            dirs.append(OUT / 'jobs' / (name + '_repair1'))
            result = grade(dirs, tasks, helpers)
            result['repair_rc'] = repair_rc
        status['stages'][name] = dict(result, rc=rc, effective_n=n, dataset=dataset, k=1)
        save()
    return int(any(g['missing'] for g in status['stages'].values()))


if __name__ == '__main__':
    raise SystemExit(main())
