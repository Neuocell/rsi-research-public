#!/usr/bin/env python3
"""Stdlib experiment registry; deterministic tables, validated atomic records."""
import argparse
import csv
import fnmatch
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ('repro_tb21_89', 'pilot_feasibility', 'ab_cmp_8task_v20',
          'formal_16task_v21_v22', 'scaled_49evolve_32ood')
SECRET = re.compile(rb'sk-[A-Za-z0-9]{16,}')
ID = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_-]*$')

def dumps(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + '\n'

def read(path):
    if Path(path).name == '.env.local':
        raise ValueError('Refusing to read .env.local')
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def atomic(path, content):
    path = Path(path)
    data = content.encode('utf-8')
    if SECRET.search(data):
        raise ValueError('Secret detected; write refused (value suppressed)')
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() == data:
        return
    if not path.exists():
        with path.open('xb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        return
    fd, tmp = tempfile.mkstemp(prefix='.expctl-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except PermissionError:
                pass  # Preserve original failure; never fall back to unsafe overwrite.

def require(ok, message):
    if not ok:
        raise ValueError(message)

def number(v):
    return type(v) in (int, float) and math.isfinite(v)

def metric(m):
    require(isinstance(m, dict), 'metric must be object')
    for key in ('S', 'C', 'pass_count', 'total_trials'):
        require(key in m, 'metric missing ' + key)
        v = m[key]
        require(v is None or number(v), 'invalid metric ' + key)
    if m['S'] is not None:
        require(0 <= m['S'] <= 1, 'S outside [0,1]')
    for k in ('C', 'pass_count', 'total_trials'):
        require(m[k] is None or m[k] >= 0, 'negative ' + k)
    for k in ('pass_count', 'total_trials'):
        require(m[k] is None or type(m[k]) is int, 'noninteger ' + k)
    if m['pass_count'] is not None and m['total_trials'] is not None:
        require(m['pass_count'] <= m['total_trials'], 'passes exceed trials')
        if m['total_trials'] and m['S'] is not None:
            require(abs(m['S'] - m['pass_count']/m['total_trials']) < 0.0001, 'S denominator mismatch')

PROVENANCE_REASONING_EFFORTS = ('none', 'minimal', 'low', 'medium', 'high', 'xhigh')


def validate_provenance(obj):
    for key in ('reasoning_effort', 'search_reasoning_effort'):
        value = obj.get(key)
        require(value is None or (isinstance(value, str) and value in PROVENANCE_REASONING_EFFORTS),
                'invalid ' + key + ': expected null or ' + ', '.join(PROVENANCE_REASONING_EFFORTS))
    for key in ('model_requested', 'model_returned'):
        require(obj.get(key) is None or isinstance(obj[key], str), 'invalid ' + key + ': expected string or null')
    require(obj.get('sampling_params') is None or isinstance(obj['sampling_params'], dict),
            'invalid sampling_params: expected object or null')


def validate(plan, run, track, exp_id):
    require(track in TRACKS and ID.fullmatch(exp_id), 'invalid identity')
    for obj in (plan, run):
        require(isinstance(obj, dict), 'record must be object')
        validate_provenance(obj)
        require(obj.get('schema_version') == 1, 'unsupported schema')
        require(obj.get('track') == track and obj.get('exp_id') == exp_id, 'track/directory identity mismatch')
    for k in ('title', 'arm', 'model', 'protocol_id'):
        require(isinstance(plan.get(k), str) and plan[k].strip(), 'plan missing ' + k)
    for k in ('origin', 'remote_host', 'remote_path', 'repo_git_commit', 'harness_base_commit',
              'best_commit', 'task_count', 'k', 'model', 'provider', 'rounds', 'status',
              'baseline', 'best', 'rollouts', 'duration_sec', 'ood_eval'):
        require(k in run, 'run missing ' + k)
    require(run['origin'] in ('imported', 'native'), 'invalid origin')
    require(run['remote_host'] == 'remote-runner', 'unexpected remote host')
    require(run['model'] == plan['model'], 'model mismatch')
    require(isinstance(run['status'], str) and run['status'], 'empty status')
    for k in ('remote_path', 'repo_git_commit', 'harness_base_commit', 'best_commit', 'provider'):
        require(run[k] is None or isinstance(run[k], str), 'invalid ' + k)
    for k in ('task_count', 'k', 'rollouts'):
        require(run[k] is None or (type(run[k]) is int and run[k] >= (1 if k == 'k' else 0)), 'invalid ' + k)
    require(run['duration_sec'] is None or (number(run['duration_sec']) and run['duration_sec'] >= 0), 'invalid duration')
    require(isinstance(run['rounds'], list), 'rounds must be list')
    metric(run['baseline']); metric(run['best'])
    seen = set()
    for r in run['rounds']:
        require(isinstance(r, dict) and type(r.get('round')) is int and r['round'] >= 0, 'invalid round')
        require(r['round'] not in seen, 'duplicate round'); seen.add(r['round'])
        metric(r)
        for k in ('accepted', 'components', 'rollouts', 'duration_sec', 'candidates'):
            require(k in r, 'round missing ' + k)
        require(r['accepted'] is None or type(r['accepted']) is bool, 'invalid accepted')
        require(isinstance(r['components'], list) and all(isinstance(c,str) for c in r['components']), 'invalid components')
        require(isinstance(r['candidates'], list), 'invalid candidates')
        require(r['rollouts'] is None or (type(r['rollouts']) is int and r['rollouts'] >= 0), 'invalid round rollouts')
        require(r['duration_sec'] is None or (number(r['duration_sec']) and r['duration_sec'] >= 0), 'invalid round duration')
    require(run['ood_eval'] is None or isinstance(run['ood_eval'], dict), 'invalid OOD')
    if run['ood_eval'] is not None:
        ood = run['ood_eval']
        require(ood.get('status') in ('pending','completed'), 'invalid OOD status')
        if ood['status'] == 'completed':
            metric(ood['baseline']); metric(ood['best'])
            require(ood['best']['total_trials'] == ood['task_count']*ood['k'], 'OOD denominator mismatch')

def records(root):
    out = []
    base = root/'experiments'
    if not base.exists():
        return out
    for td in sorted(base.iterdir()):
        require(td.is_dir() and td.name in TRACKS, 'unknown track directory: ' + td.name)
        for ed in sorted(td.iterdir()):
            require(ed.is_dir(), 'unexpected experiment entry: ' + str(ed))
            p, r = read(ed/'plan.json'), read(ed/'run_record.json')
            validate(p, r, td.name, ed.name)
            require((ed/'notes.md').read_text(encoding='utf-8').strip(), 'empty notes: ' + str(ed))
            out.append((p, r))
    return out

FIELDS = ('track','exp_id','title','arm','protocol_id','status','task_count','k','model',
          'base_S','best_S','delta_S','base_C','best_C','delta_C_pct','rollouts','duration_sec','best_commit',
          'ood_status','ood_task_count','ood_k','ood_base_S','ood_best_S','ood_base_C','ood_best_C')

def rows(items):
    result = []
    for p,r in items:
        d = {k: r.get(k, p.get(k)) for k in FIELDS}
        for prefix,key in [('base','baseline'),('best','best')]:
            for m in ('S','C'): d[prefix+'_'+m] = r[key][m]
        d['delta_S'] = d['best_S']-d['base_S'] if d['base_S'] is not None and d['best_S'] is not None else None
        d['delta_C_pct'] = 100*(d['best_C']/d['base_C']-1) if d['base_C'] and d['best_C'] is not None else None
        ood=r['ood_eval'] or {}
        for k in ('status','task_count','k'): d['ood_'+k]=ood.get(k)
        for prefix,key in [('base','baseline'),('best','best')]:
            for m in ('S','C'): d['ood_'+prefix+'_'+m]=(ood.get(key) or {}).get(m)
        result.append(d)
    return result

def csv_text(data):
    buf = io.StringIO(newline='')
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
    w.writeheader(); w.writerows(data)
    return buf.getvalue()

def display(v):
    if v is None: return '—'
    if isinstance(v,float): return f'{v:.6f}'
    return str(v).replace('|','\\|').replace('\n',' ')

def md_table(data):
    keys = ['exp_id','status','task_count','k','base_S','best_S','delta_S','base_C','best_C','delta_C_pct','rollouts']
    return '| ' + ' | '.join(keys) + ' |\n|' + '|'.join(['---']*len(keys)) + '|\n' + ''.join('| ' + ' | '.join(display(r[k]) for k in keys) + ' |\n' for r in data)

def generated(root):
    data = rows(records(root))
    files = {'experiments_index.csv':csv_text(data), 'experiments_index.json':dumps(data)}
    overview = '# 实验总览（按轨道与协议隔离）\n\n自动生成；禁止手改。best 表示当前已接受 incumbent，不是历史最高 S。C 为正 token 记录均值，非美元或搜索总成本；— 表示未知。\n\n'
    for t in TRACKS:
        group = [r for r in data if r['track']==t]
        text = '# '+t+'\n\n'
        if t == 'formal_16task_v21_v22': text += '名称保留历史约定：实际 20 evolve × k=2；16 disjoint OOD × k=1。\n\n'
        text += '按 protocol_id 单独列示；禁止跨任务集排序。best=当前接受的 incumbent。\n\n'
        for protocol in sorted({r['protocol_id'] for r in group}):
            text += '## '+protocol+'\n\n'+md_table([r for r in group if r['protocol_id']==protocol])+'\n'
        if any(r['ood_status'] for r in group):
            text += '## 独立 OOD（不与 Evolve 混排）\n\n| exp_id | status | tasks | k | base S | best S | base C | best C |\n|---|---|---|---|---|---|---|---|\n'
            for r in group:
                if r['ood_status']:
                    text += '| '+' | '.join(display(r[k]) for k in ('exp_id','ood_status','ood_task_count','ood_k','ood_base_S','ood_best_S','ood_base_C','ood_best_C'))+' |\n'
        files['track_'+t+'.md'] = text
        files['track_'+t+'.csv'] = csv_text(group)
        overview += text.replace('# '+t, '## '+t, 1).replace('\n## ', '\n### ')+'\n'
    files['summary_overview.md'] = overview
    return files

def scan(root, staged=False):
    args = ['git','-C',str(root),'ls-files','-z']
    if not staged: args += ['--cached','--others','--exclude-standard']
    proc = subprocess.run(args, capture_output=True)
    top = subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],capture_output=True)
    own_repo = top.returncode == 0 and Path(top.stdout.decode().strip()).resolve() == root.resolve()
    if proc.returncode or not own_repo:
        require(not staged, 'Git index unavailable; staged scan cannot be claimed')
        # Bootstrap mode for a new/uninitialized repository. Honor the shipped
        # root ignore rules; refuse nested rules rather than silently miss files.
        rules = (root/'.gitignore').read_text(encoding='utf-8').splitlines() if (root/'.gitignore').exists() else []
        def ignored(name):
            state = False
            parts = name.split('/')
            for rule in rules:
                rule = rule.strip()
                if not rule or rule.startswith('#'): continue
                negate = rule.startswith('!'); rule = rule.lstrip('!')
                directory = rule.endswith('/'); rule = rule.rstrip('/')
                candidates = parts[:-1] if directory else parts
                match = fnmatch.fnmatchcase(name,rule) if '/' in rule else any(fnmatch.fnmatchcase(a,rule) for a in candidates)
                if match: state = not negate
            return state
        names=[]
        for current, dirs, files in os.walk(root):
            rel = Path(current).relative_to(root)
            dirs[:] = [d for d in dirs if d != '.git' and not ignored((rel/d/'_').as_posix())]
            for f in files:
                name=(rel/f).as_posix()
                if ignored(name): continue
                require(f != '.gitignore' or rel == Path('.'), 'nested .gitignore requires initialized Git')
                names.append(name)
        print('NOTE: Git unavailable; root-ignore bootstrap workspace scan only; index not verified')
    else:
        names=proc.stdout.decode('utf-8').split('\0')
    count = 0
    for name in sorted(set(names) - {''}):
        p = root/name
        if p.name == '.env.local':
            raise ValueError('.env.local unexpectedly tracked/visible; refused to read')
        if staged:
            content = subprocess.run(['git','-C',str(root),'show',':'+name],capture_output=True,check=True).stdout
        else:
            if not p.exists(): continue
            require(not p.is_symlink(), 'symlink scan refused: ' + name)
            content = p.read_bytes()
        require(not SECRET.search(content), 'secret pattern found in ' + name + ' (value suppressed)')
        count += 1
    return count

def verify(root):
    items = records(root)
    protocol_path=root/'configs/protocols/tb21_tracks.json'
    if protocol_path.exists():
        protocols=read(protocol_path)
        all_tasks=protocols['all_tb21_tasks']; scaled=protocols['tracks'][TRACKS[4]]
        evolve=scaled['evolve_tasks']; ood=scaled['ood_tasks']; quarantine=[q['task_id'] for q in protocols['quarantine']]
        require(len(all_tasks)==len(set(all_tasks))==89, 'invalid 89-task universe')
        require(len(evolve)==49 and len(ood)==32 and len(quarantine)==8,'invalid scaled partition sizes')
        require(len(set(evolve+ood+quarantine))==89 and set(evolve+ood+quarantine)==set(all_tasks),'scaled partition overlap/missing task')
    for name, content in generated(root).items():
        p = root/'results'/name
        require(p.exists() and p.read_bytes() == content.encode('utf-8'), 'stale/edited generated file: '+name)
    expected = set(generated(root))
    for p in (root/'results').rglob('*'):
        if p.is_file() and 'benchmarks' not in p.relative_to(root/'results').parts:
            require(p.relative_to(root/'results').as_posix() in expected, 'unexpected generated file: '+str(p))
    n = scan(root)
    print(f'OK: {len(items)} experiments; 5 isolated tracks; 13 generated files byte-fresh; {n} files scanned; 0 secrets')

def empty_metric():
    return dict(S=None,C=None,pass_count=None,total_trials=None)

def create(root, track, exp_id, title, arm, model, remote_dir=None):
    require(track in TRACKS and ID.fullmatch(exp_id), 'invalid identity')
    dest = root/'experiments'/track/exp_id
    require(not dest.exists(), 'experiment already exists')
    p = dict(schema_version=1,track=track,exp_id=exp_id,title=title,arm=arm,model=model,protocol_id=track,
             reasoning_effort=None,search_reasoning_effort=None,model_requested=model,model_returned=None,
             sampling_params=dict(temperature=None,top_p=None,seed=None))
    r = dict(schema_version=1,track=track,exp_id=exp_id,origin='native',remote_host='remote-runner',
             remote_path=remote_dir,repo_git_commit=None,harness_base_commit=None,best_commit=None,
             task_count=None,k=None,model=model,provider=None,rounds=[],status='planned',
             baseline=empty_metric(),best=empty_metric(),rollouts=None,duration_sec=None,ood_eval=None)
    r.update({key:p[key] for key in ('reasoning_effort','search_reasoning_effort','model_requested','model_returned','sampling_params')})
    validate(p,r,track,exp_id)
    atomic(dest/'plan.json',dumps(p)); atomic(dest/'run_record.json',dumps(r))
    atomic(dest/'notes.md',f'# {title}\n\n状态：已登记，尚未运行。启动前补齐协议、任务集和预算并提交 plan.json。\n' + '\nDeclare reasoning_effort and search_reasoning_effort before launch; report model_requested, model_returned and sampling_params from observed calls. Null effort means omitted/provider default; null model_returned means unobserved.\n')

def register(root, track, exp_id, incoming, force=False):
    dest = root/'experiments'/track/exp_id
    require(track in TRACKS and ID.fullmatch(exp_id), 'invalid identity')
    p, old = read(dest/'plan.json'), read(dest/'run_record.json')
    validate(p,incoming,track,exp_id)
    if old == incoming: return 'unchanged'
    if old['status'] != 'planned' and not force:
        raise ValueError('existing run differs; review diff and use --force for intentional replacement')
    atomic(dest/'run_record.json',dumps(incoming))
    return 'registered'

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=ROOT)
    sub = ap.add_subparsers(dest='cmd',required=True)
    for c in ('list','build-tables','verify'): sub.add_parser(c)
    for c in ('new-exp','register-run'):
        p = sub.add_parser(c)
        p.add_argument('--track',choices=TRACKS,required=True); p.add_argument('--exp-id',required=True)
        if c == 'new-exp':
            for k in ('title','arm','model'): p.add_argument('--'+k,required=True)
            p.add_argument('--remote-dir')
        else:
            p.add_argument('--record',type=Path,required=True,help='complete validated run_record JSON; no partial merges')
            p.add_argument('--force',action='store_true')
    a = ap.parse_args(argv); root = a.root.resolve()
    try:
        if a.cmd == 'new-exp': create(root,a.track,a.exp_id,a.title,a.arm,a.model,a.remote_dir); print('Created '+a.exp_id)
        elif a.cmd == 'register-run': print(register(root,a.track,a.exp_id,read(a.record),a.force))
        elif a.cmd == 'build-tables':
            files = generated(root)
            for n,c in files.items(): atomic(root/'results'/n,c)
            print(f'Built {len(files)} deterministic result files')
        elif a.cmd == 'verify': verify(root)
        else: print(generated(root)['summary_overview.md'])
        return 0
    except (ValueError,OSError,KeyError,TypeError,json.JSONDecodeError) as e:
        print('ERROR: '+str(e),file=sys.stderr); return 1

if __name__ == '__main__':
    sys.exit(main())
