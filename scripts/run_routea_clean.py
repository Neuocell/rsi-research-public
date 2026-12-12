"""Route A: committed plans required; default prints JSON without subprocesses."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import run_stage1b_poc as common
from prototypes.prism_v1_harness.apply_overlay import apply_overlay

SOURCE = Path(__file__).resolve().parents[1]
REPO = common.REPO
PIP = 'https://mirrors.ustc.edu.cn/pypi/simple'
TB41 = 'terminal-bench/terminal-bench@4.1.0'
REM13 = ['atrx-vep-crispr','bun-sourcemap-leak','cad-model','ctr-optimization','embedding-drift-monitor','layout-config-recreation','mp-checkpoint-consolidation','music-harmony','payments-pipeline-fix','photonic-waveguide-routing','pretrain-shard-corruption','production-planning','risk-scorer-replay']
ENV = dict(RRSI_APT_MIRROR='mirrors.ustc.edu.cn',RRSI_PIP_MIRROR=PIP,RRSI_PERSIST_MIRRORS='1',LITELLM_LOCAL_MODEL_COST_MAP='True')


def task_sets():
    groups=common.task_sets()
    if not set(REM13) <= set(groups[1][2]) or len(set(REM13)) != 13:
        raise ValueError('remaining subset differs from frozen Core30')
    return dict(tb21_32=groups[0][2],tb41_core30=groups[1][2],tb41_rem13=list(REM13))


def specification(exp_id):
    tasks=task_sets()
    if exp_id=='routea_tb41_base_core30_rem13':
        return dict(protocol_id='tb41_ood_v1_rem13_n4_envmatched',env_only=True,
                    worktree='<REMOTE_WORKSPACE>/rrsi-worktrees/base_env_v2',
                    remote_dir='<REMOTE_WORKSPACE>/rrsi/runs_routea_v3/base_tb41_rem13',
                    task_sets={'tb41_rem13':tasks['tb41_rem13']})
    if exp_id=='routea_prism_v1_envmatched_n4':
        return dict(protocol_id='routea_prism_v1_envmatched_n4_v1',env_only=False,
                    worktree='<REMOTE_WORKSPACE>/rrsi-worktrees/prism_poc_v2',
                    remote_dir='<REMOTE_WORKSPACE>/rrsi/runs_routea_v3/prism_v1',
                    task_sets={k:tasks[k] for k in ('tb21_32','tb41_core30')})
    raise ValueError('unknown Route A experiment')


def build_runtime_env(base_env,worktree,repo):
    env=common.build_runtime_env(base_env,worktree,repo)
    env.update(ENV)
    return env


def build_launch_cmd(job,dataset,tasks,n,worktree,out,reasoning_effort=None):
    from prototypes.prism_v2_evolve.rrsi_backend import validate_reasoning_effort
    validate_reasoning_effort(reasoning_effort)
    if n not in (4,2): raise ValueError('Route A concurrency must be 4 or repair 2')
    cmd=common.build_launch_cmd(job,dataset,tasks,n,worktree,out)
    if '--agent-timeout-multiplier' in cmd:
        cmd[cmd.index('--agent-timeout-multiplier')+1]='0.125'
    if reasoning_effort is not None:cmd+=['--agent-kwarg',f'reasoning_effort={reasoning_effort}']
    return cmd+['--verifier-env','UV_DEFAULT_INDEX='+PIP]


def verify_plan(path):
    plan=common.read_json(path)
    spec=specification(plan['exp_id'])
    expected=dict(spec,model=common.MODEL,provider='provider_a',k=1,n=4,repair_n=2,
                  symmetric_env=ENV,tb41_agent_timeout_multiplier=0.125)
    for key,value in expected.items():
        if plan.get(key)!=value: raise ValueError('plan mismatch: '+key)
    for key in ('question','hypothesis','budget','stop_conditions'):
        if not plan.get(key): raise ValueError('missing plan field: '+key)
    head=common.git(SOURCE,'rev-parse','HEAD')
    if common.git(SOURCE,'status','--porcelain','--untracked-files=normal'):
        raise ValueError('commit clean release and plan before launch')
    rel=path.resolve().relative_to(SOURCE).as_posix()
    if json.loads(common.git(SOURCE,'show',head+':'+rel))!=plan:
        raise ValueError('plan is not committed')
    return plan,spec,head


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--plan',type=Path)
    args=parser.parse_args(argv)
    if not args.execute:
        print(json.dumps(dict(n=4,repair_n=2,k=1,model=common.MODEL,provider='provider_a',
            symmetric_env=ENV,tb41_timeout_sec=3600,experiments={e:specification(e) for e in
            ('routea_tb41_base_core30_rem13','routea_prism_v1_envmatched_n4')}),indent=2))
        return 0
    if sys.platform!='linux' or args.plan is None: parser.error('Linux and --plan required')
    plan,spec,head=verify_plan(args.plan)
    if 'finish_core30.py' in common.capture(['ps','-eo','args=']):
        raise RuntimeError('existing repair still active')
    if urlsplit(os.environ.get('OPENAI_BASE_URL','')).hostname not in ('provider_a','provider_a') or not os.environ.get('OPENAI_API_KEY'):
        raise RuntimeError('operator must supply provider_a provider environment')
    commit=common.git(REPO,'rev-parse','699dd65^{commit}')
    if common.git(REPO,'rev-parse','HEAD')!=commit or common.git(REPO,'symbolic-ref','--short','HEAD')!='main':
        raise RuntimeError('protected main must remain at 699dd65')
    # Audited run_eval forwards EXTRA unchanged. Recheck pinned script locally on execution host.
    script=common.git(REPO,'show','699dd65:domains/coding/scripts/run_eval.sh')
    for anchor in ('EXTRA+=("$1")','"${EXTRA[@]}"','harbor" run'):
        if anchor not in script: raise RuntimeError('run_eval forwarding anchor changed')
    worktree,out=Path(spec['worktree']),Path(spec['remote_dir'])
    if worktree.exists() or out.exists(): raise RuntimeError('refusing existing worktree/output')
    images=common.cached_images(task_sets()['tb41_core30'])
    if common.adaptive_concurrency(4)<4: raise RuntimeError('insufficient headroom for fixed n=4')
    worktree.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['git','-C',str(REPO),'worktree','add','--detach',str(worktree),commit],check=True)
    apply_overlay(worktree,check=True,env_only=spec['env_only'])
    apply_overlay(worktree,env_only=spec['env_only'])
    env=build_runtime_env(os.environ,worktree,REPO)
    helpers=common.evaluator_helpers(worktree)
    out.mkdir(parents=True)
    status=dict(release_commit=head,worktree_commit=commit,harness_base_commit='25ef34c',harness_dirty=True,
                protocol_id=plan['protocol_id'],symmetric_env=ENV,images=images,stages={})
    def save(): (out/'status.json').write_text(json.dumps(status,indent=2)+'\n')
    save()
    for name,tasks in spec['task_sets'].items():
        dataset=TB41 if name.startswith('tb41') else 'terminal-bench/terminal-bench-2-1'
        def launch(job,selected,n):
            if common.adaptive_concurrency(n)<n: raise RuntimeError('insufficient concurrency headroom')
            with (out/(job+'.log')).open('x') as log:
                return subprocess.run(build_launch_cmd(job,dataset,selected,n,worktree,out,plan.get('reasoning_effort')),
                    cwd=worktree/'domains/coding',env=env,stdout=log,stderr=subprocess.STDOUT).returncode
        rc=launch(name,tasks,4)
        dirs=[out/'jobs'/name]; result=common.grade(dirs,tasks,helpers)
        repair=result['repair_tasks']
        if repair:
            repair_rc=launch(name+'_rep1',repair,2)
            dirs.append(out/'jobs'/(name+'_rep1'));result=common.grade(dirs,tasks,helpers)
            result['repair_rc']=repair_rc
        status['stages'][name]=dict(result,rc=rc,k=1,n=4,repair_n=2,dataset=dataset)
        save()
    if common.git(REPO,'rev-parse','HEAD')!=commit: raise RuntimeError('main changed concurrently')
    return int(any(s['missing'] for s in status['stages'].values()))


if __name__=='__main__': raise SystemExit(main())
