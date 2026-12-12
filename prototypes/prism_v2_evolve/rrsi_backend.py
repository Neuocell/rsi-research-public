"""Native 699dd65 bindings. Import-safe: native dependencies load only after clone setup."""
from __future__ import annotations
import ast
from contextlib import contextmanager
from dataclasses import asdict
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from .driver import Candidate, Evaluation

PROTECTED = Path('<REMOTE_WORKSPACE>/rrsi')
CLONE = Path('<REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve')
BRANCH = 'evolve/prism_v2'
HARNESS = 'third_party/harbor_terminus2'
PIP_INDEX = 'https://mirrors.ustc.edu.cn/pypi/simple'
APT_MIRROR_CANDIDATES = ('mirrors.ustc.edu.cn', 'mirrors.163.com', 'mirrors.bfsu.edu.cn', 'mirrors.tuna.tsinghua.edu.cn')
PIP_MIRROR_CANDIDATES = (
    'https://mirrors.aliyun.com/pypi/simple',
    'https://mirrors.bfsu.edu.cn/pypi/web/simple',
    'https://pypi.tuna.tsinghua.edu.cn/simple',
    'https://mirrors.ustc.edu.cn/pypi/simple',
)
MODEL = 'openai/gpt-6-sol'
VALID_REASONING_EFFORTS = ('low', 'medium', 'high')


def _probe_url_ok(url, timeout=4.0):
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'prism-health/1'})
    try:
        with opener.open(req, timeout=timeout) as resp:
            return 200 <= getattr(resp, 'status', 0) < 400
    except Exception:
        return False


def _probe_apt_throughput_ok(host, timeout=5.0, sample_bytes=524_288, min_bps=500_000):
    """Measure real Debian Packages.xz download speed (rejects fake-200 slow mirrors like 26 KB/s)."""
    import urllib.request
    url = f'http://{host}/debian/dists/bookworm/main/binary-amd64/Packages.xz'
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, method='GET', headers={'User-Agent': 'prism-health/1'})
    try:
        t0 = time.monotonic()
        with opener.open(req, timeout=timeout) as resp:
            if getattr(resp, 'status', 0) != 200:
                return False
            got = 0
            while got < sample_bytes:
                chunk = resp.read(min(65536, sample_bytes - got))
                if not chunk:
                    break
                got += len(chunk)
                if time.monotonic() - t0 > timeout:
                    break
        dt = max(0.01, time.monotonic() - t0)
        return got >= 131_072 and (got / dt) >= min_bps
    except Exception:
        return False


def select_healthy_mirrors(apt_candidates=APT_MIRROR_CANDIDATES,
                           pip_candidates=PIP_MIRROR_CANDIDATES,
                           timeout=5.0, probe=None, apt_probe=None, pip_probe=None):
    """Pick first genuinely fast domestic APT (>=500 KB/s) & live PyPI mirrors (no proxy)."""
    a_fn = apt_probe or (
        (lambda h, t: probe(f'http://{h}/debian/dists/bookworm/Release', t)) if probe else _probe_apt_throughput_ok
    )
    p_fn = pip_probe or (
        (lambda u, t: probe(u.rstrip('/') + '/pip/', t)) if probe else (lambda u, t: _probe_url_ok(u.rstrip('/') + '/pip/', min(t, 4.0)))
    )
    apt = next((h for h in apt_candidates if a_fn(h, timeout)), apt_candidates[0])
    pip = next((u for u in pip_candidates if p_fn(u, timeout)), pip_candidates[0])
    return apt, pip


def validate_reasoning_effort(value):
    if value is not None and value not in VALID_REASONING_EFFORTS:
        raise ValueError('invalid reasoning_effort: expected low, medium, high or None')
    return value


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def atomic(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.tmp')
    temp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    temp.replace(path)


def git(repo,*args):
    p=subprocess.run(['git','-C',str(repo),*args],capture_output=True,text=True,timeout=60)
    if p.returncode:raise RuntimeError('Git operation failed: '+args[0])
    return p.stdout.strip()


def model_names(model=MODEL):
    if model not in ('gpt-6-sol',MODEL):raise ValueError('frozen model mismatch')
    return dict(search=MODEL,harbor=MODEL,api='gpt-6-sol')


def runtime_env(base,worktree,repo=PROTECTED,config=None):
    env=dict(base)
    config=config or {}
    effort=config.get('search_reasoning_effort',
                      config.get('RRSI_SEARCH_REASONING_EFFORT',env.get('RRSI_SEARCH_REASONING_EFFORT')))
    validate_reasoning_effort(effort)
    if effort is None:env.pop('RRSI_SEARCH_REASONING_EFFORT',None)
    else:env['RRSI_SEARCH_REASONING_EFFORT']=effort
    for name in ('http_proxy','https_proxy','all_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY'):
        env.pop(name,None)
    env.update(RRSI_APT_MIRROR='mirrors.ustc.edu.cn',RRSI_PIP_MIRROR=PIP_INDEX,
        RRSI_PERSIST_MIRRORS='1',LITELLM_LOCAL_MODEL_COST_MAP='True',UV_DEFAULT_INDEX=PIP_INDEX,
        RRSI_GUARD_MIN_FREE_GB='10',RRSI_GUARD_ALLOW_RECLAIM='0',RRSI_SKIP_NET_PRUNE='1',
        MODEL=MODEL,RRSI_SEARCH_MODEL=MODEL,RRSI_POLICY_MODEL=MODEL,RRSI_POLICY_LABEL='gpt-6-sol',
        PYTHONDONTWRITEBYTECODE='1',RRSI_CODING_ROOT=str(Path(worktree)/'domains/coding'),
        RRSI_CODING_VENV=str(repo/'domains/coding/.venv'),
        RRSI_CODING_PYTHON=str(repo/'domains/coding/.venv/bin/python'),
        RRSI_CODING_GUARD=str(Path(worktree)/'domains/coding/scripts/guard_disk.sh'))
    return env


def build_harbor_cmd(worktree,runs,job,ids,k=1,n=4,resume=False,
                     dataset="terminal-bench/terminal-bench-2-1",reasoning_effort=None,pip_index=None):

    validate_reasoning_effort(reasoning_effort)
    if n not in (2,4) or k<1:raise ValueError('slot runner requires k1 and n4/repair2')
    cmd=[str(Path(worktree)/'domains/coding/scripts/run_eval.sh'),job,
         dataset,str(k),str(n),'--jobs-dir',str(Path(runs)/'jobs')]
    for task in ids:cmd+=['-i','terminal-bench/'+task]
    cmd+=['--verifier-env','UV_DEFAULT_INDEX='+(pip_index or PIP_INDEX)]
    if reasoning_effort is not None:cmd+=['--agent-kwarg',f'reasoning_effort={reasoning_effort}']
    if resume:cmd+=['--resume']
    return cmd


launch_command = build_harbor_cmd


def validate_task_scope(ids,evolve,ood,heldout=False):
    if len(evolve)!=49 or len(ood)!=32 or len(set(evolve+ood))!=81:
        raise ValueError('invalid frozen partition')
    if not ids or len(ids)!=len(set(ids)) or not set(ids)<=set(ood if heldout else evolve):
        raise ValueError('task isolation violation')


def verify_native_sources(root):
    manifest=read(Path(__file__).with_name('native_api_manifest.json'))
    for name,entry in manifest.items():
        text=(Path(root)/name).read_text(encoding='utf-8-sig').replace('\r\n','\n')
        if hashlib.sha256(text.encode()).hexdigest()!=entry['sha256_lf']:
            raise ValueError('pinned native source mismatch: '+name)
    return manifest


@contextmanager
def exclusive_run(path):
    """Kernel lock survives crash/restart safely; no stale PID-file deletion."""
    import fcntl
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('Prism run is already active')
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)


def setup_isolated_repo(config):
    from prototypes.prism_v1_harness.apply_overlay import apply_overlay
    source=PROTECTED;dest=Path(config['repo_clone'])
    if dest.resolve()==source.resolve() or dest!=CLONE:raise ValueError('unexpected isolated clone path')
    base=git(source,'rev-parse','699dd65^{commit}')
    if git(source,'rev-parse','HEAD')!=base or git(source,'symbolic-ref','--short','HEAD')!='main':
        raise RuntimeError('protected main is not pinned')
    if not dest.exists():
        dest.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['git','clone','--shared','--no-checkout',str(source),str(dest)],check=True,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120)
        git(dest,'checkout','--detach',base)
    if git(dest,'rev-parse','--git-common-dir')==str(source/'.git'):
        raise RuntimeError('independent clone required, not a shared-ref worktree')
    marker=dest/'.git/prism_h0.json'
    if marker.exists():
        record=read(marker)
        verify_native_sources(dest)
        if record['base']!=base:raise ValueError('H0 base mismatch')
        # Clone checkout remains H0; only evolution branch ref moves.
        if git(dest,'rev-parse','HEAD')!=record['h0'] or git(dest,'status','--porcelain'):
            raise ValueError('isolated H0 checkout changed')
        return dest,record
    if git(dest,'rev-parse','HEAD')!=base or git(dest,'status','--porcelain'):
        raise RuntimeError('incomplete clone initialization requires inspection')
    verify_native_sources(dest)
    git(dest,'checkout','-b',BRANCH,base)
    apply_overlay(dest,env_only=True)
    git(dest,'add','--',HARNESS+'/tmux_session.py')
    git(dest,'-c','user.name=Prism RSI','-c','user.email=prism@localhost','commit','-m','Prism H0: symmetric container mirrors only')
    h0=git(dest,'rev-parse','HEAD')
    changed=git(dest,'diff','--name-only',base,h0).splitlines()
    if changed!=[HARNESS+'/tmux_session.py']:raise RuntimeError('H0 changed agent logic outside setup')
    git(dest,'checkout','--detach',h0)
    record=dict(base=base,h0=h0,branch=BRANCH)
    atomic(marker,record)
    if git(source,'rev-parse','HEAD')!=base:raise RuntimeError('protected main changed concurrently')
    return dest,record


def network_capacity(target,wait_seconds=300):
    """No global prune: wait then adapt down; fail if no capacity at all."""
    deadline=time.monotonic()+wait_seconds
    while True:
        if shutil.disk_usage('/var').free<20*2**30:raise RuntimeError('/var below 20GiB; reclaim prohibited')
        p=subprocess.run(['docker','network','ls','--filter','driver=bridge','-q'],capture_output=True,text=True,timeout=20,check=True)
        available=max(0,28-len(p.stdout.splitlines()))
        if available>=target:return target
        if time.monotonic()>=deadline:
            raise RuntimeError('insufficient Docker bridge headroom for frozen concurrency')
        time.sleep(5)


class PrismDomainMixin:
    """Mixed with pinned CodingDomain by make_coding_domain; no native globals edited."""
    def __init__(self,config,repo):
        super().__init__()
        self.config=config;self.repo=Path(repo);self.root=self.repo/'domains/coding';self.heldout_mode=False
        self._tasks=list(config['evolve_tasks']);self._ood=list(config['ood_tasks'])
        validate_task_scope(self._tasks,self._tasks,self._ood)
        self.last_evidence={}

    def evolve_ids(self):return list(self._tasks)
    def heldout_ids(self):return list(self._ood)
    def smoke_ids(self,incumbent_per_task=None):return self._tasks[:2]

    def _harbor(self,root,runs_dir,job,ids,k,dataset,log_prefix,*,concurrency=4,resume=False):
        root,runs_dir=Path(root),Path(runs_dir)
        log=runs_dir/'logs'/((log_prefix or job)+'.log')
        log.parent.mkdir(parents=True,exist_ok=True)
        reasoning_effort=self.config.get('reasoning_effort')
        apt_mirror,pip_mirror=select_healthy_mirrors()
        env=runtime_env(os.environ,root,config=self.config)
        env.update(RRSI_APT_MIRROR=apt_mirror,RRSI_PIP_MIRROR=pip_mirror,UV_DEFAULT_INDEX=pip_mirror)
        print(f"[prism-v2:mirrors] {job}: apt={apt_mirror} pip={pip_mirror}",flush=True)
        with log.open('a') as stream:
            result=subprocess.run(build_harbor_cmd(root,runs_dir,job,ids,k,concurrency,resume,dataset,reasoning_effort,pip_index=pip_mirror),
                cwd=root/'domains/coding',env=env,
                stdout=stream,stderr=subprocess.STDOUT)
        return result.returncode

    def _batch(self,root,runs,job,ids,n):
        from domains.coding.adapter import _load_result,infra_failure
        root,runs=Path(root),Path(runs)
        meta=runs/'prism_jobs'/(job+'.json')
        identity=dict(commit=git(root,'rev-parse','HEAD'),ids=list(ids),k=1,model=MODEL,
                      provider='provider_a',environment=self.config['symmetric_env'])
        if meta.exists():
            state=read(meta)
            if state['identity']!=identity:raise ValueError('job provenance mismatch')
            if state.get('done'):return state
        else:
            state=dict(identity=identity,done=False,n=n,wall_sec=0)
            # Reserve launch budget before subprocess. Never reset on resume.
            ledger=runs/'attempt_budget.json'
            used=read(ledger) if ledger.exists() else {'reserved':{},'total':0}
            if job not in used['reserved']:
                if used['total']+len(ids)>self.config['max_attempts']:
                    raise RuntimeError('frozen evaluation attempt budget exhausted')
                used['reserved'][job]=len(ids);used['total']+=len(ids);atomic(ledger,used)
            atomic(meta,state)
        jdir=runs/'jobs'/job
        resume=(jdir/'config.json').exists()
        if state.get('launched'):
            # Do not ask Harbor to rerun completed/failed trials on recovery.
            # A missing primary result is handled only by the bounded repair batch.
            active=subprocess.run(['ps','-eo','args='],capture_output=True,text=True,timeout=10,check=True).stdout
            if any('harbor' in line and (job in line or str(jdir) in line) for line in active.splitlines()):
                raise RuntimeError('Harbor child still active; refuse duplicate launch')
            state.update(done=True,interrupted=True,returncode=None,wall_sec=None)
            atomic(meta,state)
            return state
        if jdir.exists() and not resume:
            # A directory without config has no safely resumable Harbor identity.
            if any(jdir.iterdir()):raise RuntimeError('partial Harbor job without config; inspect before resuming')
        if resume:
            saved=read(jdir/'config.json')
            datasets=saved.get('datasets') or [];agents=saved.get('agents') or []
            if (saved.get('n_attempts')!=1 or len(datasets)!=1 or len(agents)!=1
                or agents[0].get('model_name')!=MODEL
                or set(datasets[0].get('task_names') or [])!={'terminal-bench/'+x for x in ids}):
                raise ValueError('Harbor saved config differs from job ledger')
        effective=state.get('effective_n') if resume else network_capacity(n)
        if effective is None:effective=n
        state['effective_n']=effective;state['launched']=True;atomic(meta,state)
        (runs/'logs').mkdir(parents=True,exist_ok=True)
        started=time.monotonic()
        returncode=self._harbor(root,runs,job,ids,1,'terminal-bench/terminal-bench-2-1',job,
                                concurrency=effective,resume=resume)
        state['wall_sec']+=time.monotonic()-started
        state.update(done=True,returncode=returncode)
        atomic(meta,state)
        return state

    def _slot(self,root,runs,job,ids):
        from domains.coding.adapter import _load_result,infra_failure,_reward
        first=self._batch(root,runs,job,ids,4)
        def collect(name):
            rows={t:[] for t in ids}
            for p in sorted((Path(runs)/'jobs'/name).glob('*/result.json')):
                r=_load_result(p.parent) or {};task=str(r.get('task_name') or p.parent.name.split('__')[0]).split('/')[-1]
                if task not in rows:raise ValueError('unexpected task in Harbor results')
                rows[task].append((p.parent,r))
            if any(len(v)>1 for v in rows.values()):raise ValueError('multiple trials for k1 slot')
            return rows
        rows=collect(job)
        # Missing files (interrupted setup) are eligible once; reward=None agent timeouts are not.
        repair=[t for t,v in rows.items() if not v or infra_failure(v[0][1],v[0][0])]
        states=[first]
        if repair:
            states.append(self._batch(root,runs,job+'_repair',repair,2))
            extra=collect(job+'_repair')
            for t in repair:rows[t]+=extra[t]
        selected={}
        for task,values in rows.items():
            selected[task]=next((p for p,r in values if not infra_failure(r,p)),None)
        return selected,states

    def run(self,root,runs_dir,job,ids,k,log_prefix=''):
        validate_task_scope(ids,self._tasks,self._ood,self.heldout_mode)
        if k not in (1,2):raise ValueError('unexpected k')
        runs_dir=Path(runs_dir)
        # Each slot is stable; increasing subset k1 to full k2 reuses existing slot0 IDs.
        selected={t:[] for t in ids};states=[]
        for slot in range(k):
            name=f'{job}_slot{slot}'
            done=runs_dir/'slots'/(name+'.json')
            prior=read(done) if done.exists() else {}
            commit=git(root,'rev-parse','HEAD')
            if prior and prior['commit']!=commit:raise ValueError('slot commit mismatch')
            mapping=prior.get('selected',{})
            fresh=[t for t in ids if t not in mapping]
            if fresh:
                suffix=hashlib.sha256('\n'.join(fresh).encode()).hexdigest()[:12]
                paths,batches=self._slot(root,runs_dir,name+'_'+suffix,fresh)
                mapping.update({t:str(p) if p else None for t,p in paths.items()})
                atomic(done,dict(commit=commit,selected=mapping))
            for t in ids:selected[t].append(mapping[t])
        merged=runs_dir/'jobs'/job;merged.mkdir(parents=True,exist_ok=True)
        for task,paths in selected.items():
            for slot,path in enumerate(paths):
                if path:
                    dst=merged/(task+'__slot'+str(slot))
                    if dst.is_symlink() and dst.resolve()!=Path(path).resolve():raise ValueError('merged trial collision')
                    if not dst.exists():dst.symlink_to(Path(path).resolve(),target_is_directory=True)
        self.last_evidence[job]=selected

    def score(self,runs_dir,job,ids,k):
        from domains.coding.adapter import _load_result,_reward,_tokens,infra_failure
        from rrsi.evaluate import TaskResult
        per={}
        for task in ids:
            rewards=[];tokens=[];dirs=[];missing=0
            for slot in range(k):
                td=Path(runs_dir)/'jobs'/job/(task+'__slot'+str(slot));r=_load_result(td)
                if r is None or infra_failure(r,td):
                    rewards.append(0.0);tokens.append(None);missing+=1
                else:
                    rw=_reward(r)
                    rewards.append(rw if rw is not None else 0.0);tokens.append(_tokens(r));dirs.append(str(td))
            per[task]=TaskResult(rewards=rewards,tokens=tokens,missing=missing,extra={'trial_dirs':dirs})
        return per,dict(total_passes=sum(sum(x==1 for x in t.rewards) for t in per.values()),
                        n_trials=len(ids)*k)


def make_coding_domain(config,repo):
    from domains.coding.adapter import CodingDomain
    class PrismCodingDomain(PrismDomainMixin,CodingDomain):
        pass
    return PrismCodingDomain(config,repo)


def job_costs(runs,job):
    """Count real trial directories, all-attempt tokens when observed, plus ledger wall time."""
    attempts=0;tokens=[];wall=0.0;wall_known=True
    for meta in (Path(runs)/'prism_jobs').glob(job+'_slot*.json'):
        state=read(meta)
        if state.get('wall_sec') is None:wall_known=False
        else:wall+=state.get('wall_sec',0)
        directory=Path(runs)/'jobs'/meta.stem
        for td in directory.iterdir() if directory.exists() else []:
            if not td.is_dir():continue
            attempts+=1
            result=read(td/'result.json') if (td/'result.json').exists() else {}
            ar=result.get('agent_result') or {}
            values=[ar.get('n_input_tokens'),ar.get('n_output_tokens')]
            total=sum(values) if all(type(x) in (int,float) for x in values) else None
            trajectory=td/'agent/trajectory.json'
            if total is None and trajectory.exists():
                metrics=read(trajectory).get('final_metrics') or {}
                values=[metrics.get('total_prompt_tokens'),metrics.get('total_completion_tokens')]
                if all(type(x) in (int,float) for x in values):total=sum(values)
            tokens.append(total)
    return dict(attempts=attempts,total_tokens=sum(tokens) if all(x is not None for x in tokens) else None,wall_sec=wall,wall_complete=wall_known)


class NativeRRSIBackend:
    def __init__(self,config,repo,output):
        os.environ["RRSI_SEARCH_MODEL"]=MODEL
        os.environ["RRSI_POLICY_MODEL"]=MODEL
        from rrsi.loop import Run
        from rrsi.config import RRSIConfig
        self.config,self.repo,self.output=config,Path(repo),Path(output)
        self.domain=make_coding_domain(config,repo)
        cfg=RRSIConfig(T=5,k=2,m=4,delta=config.get('selection_delta',0.04),repair_rounds=2,beta0=0.10,beta1=40.0,
            proposer_model=MODEL,analyst_model=MODEL,critic_model=MODEL,v2_enabled=True,
            v2_m_gen=4,v2_m_stage1=3,v2_m_stage2=2,v2_stage1_max_frontier=20,v2_stage1_sentinel=4)
        self.run=Run(self.domain,cfg,self.repo,self.output,branch=BRANCH)
        self.native_candidates={};self.native_evals={};self.heldout_started=False
        self.completed_rounds=[]
        self.checkpoints=self.output/'checkpoints'
        for p in sorted(self.checkpoints.glob('round_*.json')):
            row=read(p)
            if row['round']!=len(self.completed_rounds)+1:raise ValueError('noncontiguous checkpoint history')
            self.completed_rounds.append(row)
        self._bootstrapped=False

    def bootstrap_baseline(self):
        if self._bootstrapped:return self.incumbent
        if self.completed_rounds:
            fr=self.completed_rounds[-1]['frontier'];self.run.save_frontier(fr)
            git(self.repo,'update-ref','refs/heads/'+BRANCH,fr['incumbent']['commit'])
        elif self.run.frontier_path.exists():
            # Only baseline may exist without a round completion checkpoint.
            fr=read(self.run.frontier_path)
            if fr['incumbent']['t']!=0:raise ValueError('frontier lacks committed round checkpoint')
        else:self.run.baseline()
        self._load_incumbent()
        if self.native_incumbent.missing:
            raise RuntimeError('incumbent incomplete after bounded repair; stop without promoting missing evidence')
        self.run.sim.rebuild(self.run.history.records(),self.run.scoreboard(),[])
        # Reconstruct derived statistics from durable checkpoints, not restart count.
        from rrsi.evaluate import EvalResult
        self.run.task_stats.save({'tasks':{},'quarantine':[]})
        for entry in self.fr['trajectory']:
            self.run.task_stats.update(EvalResult.load(self.run.eval_path(entry['job'])))
        base=EvalResult.load(self.run.eval_path('base'))
        atomic(self.output/'baseline/eval.json',base.to_json())
        self._bootstrapped=True
        costs=job_costs(self.run.runs,self.native_incumbent.job)
        self.incumbent.attempts=costs['attempts']
        self.incumbent.total_tokens=costs['total_tokens']
        self.incumbent.wall_sec=costs['wall_sec']
        self.incumbent.provenance['wall_complete']=costs['wall_complete']
        return self.incumbent

    def _load_incumbent(self):
        self.fr=self.run.frontier();self.incumbent_commit=self.fr['incumbent']['commit']
        self.native_incumbent=self.run.incumbent_eval(self.fr)
        self.incumbent=self.convert(self.native_incumbent,self.incumbent_commit)

    def convert(self,ev,commit):
        return Evaluation({t:dict(rewards=r.rewards,missing=r.missing) for t,r in ev.per_task.items()},
            {t:(sum(x for x in r.tokens if x is not None and x>0)/len([x for x in r.tokens if x is not None and x>0])
                if any(x is not None and x>0 for x in r.tokens) else None) for t,r in ev.per_task.items()},
            0,None,0,dict(commit=commit,k=ev.k,model=MODEL,provider='provider_a',
                         environment=self.config['symmetric_env'],task_ids=list(ev.per_task),job=ev.job))

    def begin_round(self,t):
        self.t=t;self.rdir=self.run.runs/f'r{t}';self.rdir.mkdir(parents=True,exist_ok=True)
        self.native_candidates={};self.native_evals={}
        counts_path=self.rdir/'selection_counts.json'
        if not counts_path.exists():atomic(counts_path,self.run.history.incumbent_component_counts())
        self.selection_counts=read(counts_path)
        context_path=self.rdir/'round_context.json'
        expected=dict(commit=self.incumbent_commit,config=self.config)
        if context_path.exists() and read(context_path)!=expected:raise ValueError('round context changed on resume')
        atomic(context_path,expected)

    def sim_context(self):return self.run.sim.render_for_proposer()

    def propose(self,slot,*,base_commit,sim_context,brief):
        from rrsi.analyst import analyze,load_digests
        from rrsi.schedule import edit_budget
        from rrsi.history import exploration
        if base_commit!=self.incumbent_commit or git(self.repo,'rev-parse','--short',BRANCH)!=base_commit:
            raise ValueError('proposal base differs from frozen incumbent')
        traces=self.run.build_traces(self.native_incumbent.job,self.native_incumbent.per_task)
        report_path=self.output/'analysis'/(hashlib.sha256((base_commit+'\n'+self.native_incumbent.job).encode()).hexdigest()+'.json')
        if report_path.exists():report=read(report_path)
        else:
            report=analyze(self.domain,traces,self.native_incumbent.per_task,self.rdir,model=MODEL)
            atomic(report_path,report)
        skill,patterns=self.domain.constitution(self.repo)
        prep_path=self.rdir/slot['variant']/'prep.json'
        if prep_path.exists():
            saved=read(prep_path)
            if saved.get('commit'):
                candidate_branch=f'{self.run._branch_prefix}/r{self.t}{slot["variant"]}'
                if git(self.repo,'rev-parse','--short',candidate_branch)!=saved['commit']:
                    raise ValueError('candidate branch differs from saved proposal')
                result=subprocess.run(['git','-C',str(self.repo),'merge-base','--is-ancestor',base_commit,saved['commit']],capture_output=True)
                if result.returncode:raise ValueError('candidate no longer descends from round incumbent')
        c=self.run._draft(self.t,slot['variant'],self.rdir,report,load_digests(self.rdir),traces,
            self.native_incumbent,edit_budget(self.t-1,5,1,4),
            exploration(self.t-1,False,self.run.history.tried(),1),False,[],
            self.run.history.render(),skill,patterns,slot_brief=brief or slot.get('brief') or json.dumps(slot),
            sim_context=sim_context,fast_smoke_only=True)
        self.native_candidates[c.variant]=c
        diff=Path(c.diff_path).read_text() if c.diff_path and Path(c.diff_path).exists() else ''
        if c.gate_failure=='no_proposal' or not diff.strip():
            from rrsi import gitops as G
            G.worktree_remove(self.repo,self.run.wt_root/f'r{self.t}{c.variant}')
            return Candidate(c.variant,slot['scope'],slot.get('trigger_condition',''),'',
                             '',c.edits,base_commit,base_commit)
        prep=self.rdir/c.variant/'prep.json'
        mechanism=(read(prep).get('mechanism') or '') if prep.exists() else ''
        return Candidate(c.variant,slot['scope'],slot.get('trigger_condition','runtime state'),mechanism,
                         diff,c.edits,base_commit,c.commit or base_commit)

    def fast_smoke(self,c):
        if self.native_candidates[c.variant].gate_failure:return False
        # Environment patch is frozen infrastructure inherited by all candidates.
        path=self.run.wt_root/f'r{self.t}{c.variant}'/HARNESS/'tmux_session.py'
        baseline=(self.repo/HARNESS/'tmux_session.py').read_text()
        names={'_wrap_apt_mirror_command','_persistent_pip_command','_persistent_mirror_command','_install_recording_tools'}
        def selected(text):
            return {n.name:ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(text))
                    if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in names}
        return (selected(path.read_text())==selected(baseline)
                and self.run._fast_smoke(path.parent.parent.parent)[0])

    def review_calibrated(self,c):
        from rrsi.critic import review_calibrated
        path=self.rdir/c.variant/'calibrated.json'
        if path.exists():result=read(path)
        else:
            result=review_calibrated(self.domain,c.diff_text,c.mechanism,edits=c.edits,
                sim_antipatterns=self.run.sim.load().get('antipatterns') or [],model=MODEL)
            atomic(path,result)
        return bool(result['safety_pass']) and result.get('key_risk')!='calibrated critic parse fallback'

    def offline_io_check(self,c):
        wt=self.run.wt_root/f'r{self.t}{c.variant}'
        try:
            trees={p:ast.parse(p.read_text(encoding='utf-8'))
                   for p in self.domain.harness_dir(wt).rglob('*.py')}
        except (SyntaxError,UnicodeError,OSError):return False
        # Detect the known fixed first-30/last-30 collapse in changed I/O code.
        changed={line[6:] for line in c.diff_text.splitlines() if line.startswith('+++ b/')}
        for path,tree in trees.items():
            if path.relative_to(wt).as_posix() not in changed:continue
            for node in ast.walk(tree):
                if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
                slices=[n.slice for n in ast.walk(node) if isinstance(n,ast.Subscript)
                        and isinstance(n.slice,ast.Slice)]
                head=any(isinstance(n.upper,ast.Constant) and n.upper.value==30 for n in slices)
                tail=any(isinstance(n.lower,ast.UnaryOp) and isinstance(n.lower.op,ast.USub)
                         and isinstance(n.lower.operand,ast.Constant) and n.lower.operand.value==30
                         for n in slices)
                if head and tail:return False
        # Optional corpus: JSON cases with output/max_bytes/required substrings.
        # Execute in the candidate venv, never import candidate code into the runner.
        corpus=self.config.get('tmux_log_corpus')
        if not corpus:return True
        program = """import json, sys
from pathlib import Path
from harbor_terminus2 import AgentHarness
agent=AgentHarness(logs_dir=Path('/tmp/prism_io_check'),model_name='openai/gpt-6-sol')
for case in json.loads(Path(sys.argv[1]).read_text()):
    text=case['output']; limit=case.get('max_bytes',10000)
    result=agent._limit_output_length(text,limit)
    assert isinstance(result,str)
    if len(text.encode())<=limit: assert result==text
    for needle in case.get('required',[]): assert needle in result
"""
        env=runtime_env(os.environ,wt);env['PYTHONPATH']=str(wt/'third_party')
        result=subprocess.run([env['RRSI_CODING_PYTHON'],'-c',program,str(Path(corpus).resolve())],
                              cwd=wt,env=env,capture_output=True,timeout=60)
        return result.returncode==0

    def stage1_subset(self,*,frontier,sentinel):
        from rrsi.adaptive_eval import select_stage1_subset
        path=self.rdir/'stage1_spec.json'
        if path.exists():spec=read(path)
        else:
            spec=select_stage1_subset(self.config['evolve_tasks'],self.native_incumbent,self.run.task_stats,
                max_frontier=frontier,n_sentinel=sentinel,seed=self.t*17)
            atomic(path,spec)
        return list(dict.fromkeys(t for t in spec['ids'] if t in self.config['evolve_tasks']))[:24]

    def _evaluate(self,c,tasks,k):
        from rrsi.evaluate import evaluate
        job=f'r{self.t}{c.variant}';wt=self.run.wt_root/job
        ep=self.rdir/c.variant/f'eval_k{k}.json'
        if ep.exists():
            if git(wt,'rev-parse','--short','HEAD')!=c.commit:
                raise ValueError('cached eval candidate checkout mismatch')
            from rrsi.evaluate import EvalResult
            ev=EvalResult.load(ep)
            if list(ev.per_task)!=tasks:raise ValueError('saved evaluation task mismatch')
        else:
            ev=evaluate(self.domain,wt,self.run.runs,job,tasks,k,log_prefix=job)
            atomic(ep,ev.to_json());atomic(self.run.eval_path(job),ev.to_json())
        self.native_evals[c.variant]=ev
        self.native_candidates[c.variant].ev=ev
        converted=self.convert(ev,c.commit)
        measured=self.rdir/c.variant/'measured_k1.json'
        costs=(read(measured) if k==1 and measured.exists() else job_costs(self.run.runs,job))
        if k==2:
            measured=self.rdir/c.variant/'measured_k1.json'
            old=read(measured) if measured.exists() else dict(attempts=0,total_tokens=0,wall_sec=0)
            costs['attempts']-=old['attempts'];costs['wall_sec']-=old['wall_sec']
            costs['wall_complete']=costs['wall_complete'] and old.get('wall_complete',True)
            costs['total_tokens']=(costs['total_tokens']-old['total_tokens']
                if costs['total_tokens'] is not None and old['total_tokens'] is not None else None)
        elif not measured.exists():atomic(measured,costs)
        converted.provenance['wall_complete']=costs['wall_complete']
        converted.provenance['native_missing']=ev.missing
        converted.provenance['native_S']=ev.S
        converted.provenance['native_C']=ev.C
        converted.attempts=costs['attempts'];converted.total_tokens=costs['total_tokens'];converted.wall_sec=costs['wall_sec']
        return converted

    def evaluate(self,candidate,tasks,*,k):return self._evaluate(candidate,tasks,k)

    def stage2_confirm_reuse(self,candidate,tasks,*,k,prior):
        expected=dict(commit=candidate.commit,k=1,model=MODEL,provider='provider_a',
                      environment=self.config['symmetric_env'],task_ids=list(prior.per_task),
                      job=f'r{self.t}{candidate.variant}')
        if any(prior.provenance.get(key)!=value for key,value in expected.items()):
            raise ValueError('trial reuse provenance mismatch')
        if k!=2 or not set(prior.per_task)<=set(tasks):raise ValueError('trial reuse scope mismatch')
        # Same logical slot ledger: existing slot0 subset reused; add remaining slot0 + full slot1.
        # Avoid native helper's destructive merged-directory rebuild and guessed rollout counts.
        return self._evaluate(candidate,tasks,k)

    def select_round(self,incumbent,candidates):
        from rrsi.selection import select_round
        cands=[self.native_candidates[v] for v in candidates]
        def guards(old,new):
            reasons=list(self.domain.guards(old,new))
            if new.S<=old.S and (old.C is None or new.C is None or new.C>old.C):
                reasons.append('dS <= 0 requires measured non-increasing token cost')
            return reasons
        winner,decisions=select_round(cands,self.native_incumbent,self.fr['S_star'],
            self.run.delta(),self.run.cfg,self.selection_counts,guard_fn=guards)
        atomic(self.rdir/'decisions.json',[d.to_json() for d in decisions])
        self.decisions=decisions
        return winner.variant if winner else None

    def accept(self,candidate,evaluation):
        from rrsi import gitops as G
        G.fast_forward(self.repo,BRANCH,candidate.commit)
        self.incumbent_commit=candidate.commit;self.incumbent=evaluation
        self.native_incumbent=self.native_evals[candidate.variant]
        self.fr['incumbent']=dict(t=self.t,commit=candidate.commit,
            harness_tree=self.run.harness_tree(candidate.commit),job=self.native_incumbent.job,
            S=self.native_incumbent.S,C=self.native_incumbent.C,extra=self.native_incumbent.extra)
        self.fr['S_star']=max(self.fr['S_star'],self.native_incumbent.S)

    def update_frontier(self,evaluation):
        if evaluation is not self.incumbent:raise ValueError('frontier requires current incumbent')
        self.run.save_frontier(self.fr)

    def finish_round(self,row):
        from rrsi import gitops as G
        self.fr['trajectory']=[x for x in self.fr['trajectory'] if x['t']<self.t]+[
            dict(t=self.t,S=self.native_incumbent.S,C=self.native_incumbent.C,
                 commit=self.incumbent_commit,job=self.native_incumbent.job)]
        for dec in getattr(self,'decisions',[]):
            c=self.native_candidates[dec.variant]
            if not self.run.history.has(self.t,c.variant):
                self.run.history.append_candidate(self.t,c.variant,c.edits,
                    'ACCEPTED' if c.commit==self.incumbent_commit else 'REJECTED',
                    dec.delta_S,dec.delta_C,c.commit==self.incumbent_commit,dec.S,dec.C,c.diff_path,dec.reason)
        checkpoint=dict(round=self.t,frontier=self.fr,metrics=row)
        atomic(self.checkpoints/f'round_{self.t:03d}.json',checkpoint)
        G.fast_forward(self.repo,BRANCH,self.incumbent_commit)
        self.run.save_frontier(self.fr)
        self.run.task_stats.update(self.native_incumbent)
        self.run.sim.rebuild(self.run.history.records(),self.run.scoreboard(),[])
        self.completed_rounds.append(checkpoint)
        for variant in self.native_candidates:
            G.worktree_remove(self.repo,self.run.wt_root/f'r{self.t}{variant}')

    def heldout(self,name,tasks,*,k):
        if len(self.completed_rounds)!=self.config['T']:raise RuntimeError('OOD before completed evolution')
        self.domain.heldout_mode=True
        try:ev=self.run.heldout(name,tasks,ref=self.incumbent_commit,k=k)
        finally:self.domain.heldout_mode=False
        result=self.convert(ev,self.incumbent_commit)
        costs=job_costs(self.run.runs,ev.job)
        result.provenance['wall_complete']=costs['wall_complete']
        result.attempts=costs['attempts'];result.total_tokens=costs['total_tokens'];result.wall_sec=costs['wall_sec']
        return result


PrismV2Backend = NativeRRSIBackend
ensure_clone = setup_isolated_repo


def install_usage_client(output):
    """Supply native llm's existing client cache with usage-logging OpenAI client."""
    import httpx
    from openai import OpenAI
    from rrsi import llm
    import threading
    lock=threading.Lock()
    path=Path(output)/'search_usage.jsonl'
    path.parent.mkdir(parents=True,exist_ok=True)
    client=OpenAI(api_key=os.environ['OPENAI_API_KEY'],base_url=os.environ['OPENAI_BASE_URL'],
        timeout=180,max_retries=0,http_client=httpx.Client(trust_env=False,timeout=180))
    original_create=client.chat.completions.create
    def create(*args,**kwargs):
        effort=validate_reasoning_effort(os.environ.get('RRSI_SEARCH_REASONING_EFFORT'))
        if effort is not None and 'reasoning_effort' not in kwargs:
            kwargs['reasoning_effort']=effort
        resp=original_create(*args,**kwargs)
        usage=getattr(resp,'usage',None)
        details=getattr(usage,'completion_tokens_details',None)
        row=dict(timestamp=time.time(),model=kwargs.get('model'),
                 model_requested=kwargs.get('model'),model_returned=getattr(resp,'model',None),
                 reasoning_effort=kwargs.get('reasoning_effort'),search_reasoning_effort=effort,
                 reasoning_tokens=getattr(details,'reasoning_tokens',None),
                 usage=usage.model_dump() if hasattr(usage,'model_dump') else None,
                 role='native_search_roles',note='usage only; no prompts, responses or credentials')
        with lock:
            with path.open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
        return resp
    client.chat.completions.create=create
    llm._clients['openai']=client
    return client


def execute_native(config):
    from urllib.parse import urlsplit
    from .driver import run_prism_v2_loop
    if sys.platform!='linux':raise RuntimeError('Linux required')
    if urlsplit(os.environ.get('OPENAI_BASE_URL','')).hostname not in ('provider_a','provider_a') or not os.environ.get('OPENAI_API_KEY'):
        raise RuntimeError('operator-supplied provider_a environment required')
    if shutil.disk_usage('/var').free<20*2**30:raise RuntimeError('/var below20GiB')
    network_capacity(4,wait_seconds=0)
    if git(PROTECTED,'symbolic-ref','--short','HEAD')!='main' or git(PROTECTED,'rev-parse','HEAD')!=git(PROTECTED,'rev-parse','699dd65^{commit}'):
        raise RuntimeError('protected main is not pinned')
    output=Path(config['remote_dir'])
    if output!=Path('<REMOTE_WORKSPACE>/rrsi/runs_prism_v2'):raise ValueError('unexpected output')
    with exclusive_run(output/'.prism.lock'):
        manifest=output/'release.json'
        if manifest.exists() and read(manifest)!=config:raise ValueError('run config changed; refusing resume')
        atomic(manifest,config)
        repo,h0=setup_isolated_repo(config)
        env=runtime_env(os.environ,repo,config=config)
        env['RRSI_CODING_TASK_IDS']=','.join(config['evolve_tasks'])
        os.environ.clear();os.environ.update(env)
        sys.path.insert(0,str(repo))
        # Require clean imports from the clone, never a protected-main module cache.
        for name,module in list(sys.modules.items()):
            if name=='rrsi' or name.startswith('rrsi.') or name.startswith('domains.coding'):
                location=getattr(module,'__file__',None)
                if location and not Path(location).resolve().is_relative_to(repo):
                    raise RuntimeError('native module imported outside isolated clone')
        client=install_usage_client(output)
        try:
            backend=NativeRRSIBackend(config,repo,output)
            backend.bootstrap_baseline()
            result=run_prism_v2_loop(backend,config,output)
            result['native_h0']=h0
            result['evaluation_ledger']=str(backend.run.runs/'attempt_budget.json')
            result['reserved_trial_budget']=read(backend.run.runs/'attempt_budget.json')
            result['baseline_costs']=job_costs(backend.run.runs,'base')
            result['search_usage_ledger']=str(output/'search_usage.jsonl')
            atomic(output/'prism_v2_summary.json',result)
        finally:
            client.close()
            if git(PROTECTED,'rev-parse','HEAD')!=h0['base'] or git(PROTECTED,'symbolic-ref','--short','HEAD')!='main':
                raise RuntimeError('protected main changed concurrently')
        return result
