"""Prism-v2 frozen plan. No subprocesses/files written in default dry-run."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_routea_clean as route
from scripts import run_stage1b_poc as common

ROOT=Path(__file__).resolve().parents[1]
EXP_ID='prism_v2_tb21_evolve49_ood32'
PROTOCOL='prism_v2_clean699dd65_envmatched_n4_v1'
WORKTREE='<REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve'
OUT='<REMOTE_WORKSPACE>/rrsi/runs_prism_v2'


def frozen_config(reasoning_effort=None):
    from prototypes.prism_v2_evolve.rrsi_backend import validate_reasoning_effort
    validate_reasoning_effort(reasoning_effort)
    data=common.read_json(ROOT/'configs/protocols/tb21_tracks.json')['tracks']['scaled_49evolve_32ood']
    evolve,ood=data['evolve_tasks'],data['ood_tasks']
    if len(evolve)!=49 or len(ood)!=32 or len(set(evolve+ood))!=81:
        raise ValueError('frozen partition mismatch')
    config=dict(protocol_id=PROTOCOL,exp_id=EXP_ID,model='openai/gpt-6-sol',provider='provider_a',
        roles={r:'openai/gpt-6-sol' for r in ('Policy','Proposer','Analyst','Critic')},
        worktree=WORKTREE,remote_dir=OUT,worktree_base_commit='699dd65',harness_base_commit='25ef34c',
        n=4,T=5,k=2,ood_k=1,m_gen=4,v2_m_stage1=3,v2_stage1_max_frontier=20,
        v2_stage1_sentinel=4,stage2_candidates=2,churn_penalty=0.03,
        symmetric_env=dict(route.ENV,UV_DEFAULT_INDEX=route.PIP),
        evolve_tasks=evolve,ood_tasks=ood,
        native_adapter_status='verified_699dd65',repo_clone='<REMOTE_WORKSPACE>/rrsi-worktrees/prism_v2_evolve',
        selection_delta=0.04,max_attempts=5000)
    if reasoning_effort is not None:config['reasoning_effort']=reasoning_effort
    return config


def build_runtime_env(base_env,worktree=Path(WORKTREE),repo=common.REPO):
    env=route.build_runtime_env(base_env,worktree,repo)
    env.update(UV_DEFAULT_INDEX=route.PIP,RRSI_EVAL_CONCURRENCY='4')
    return env


def verify_plan(path,*,require_committed=True):
    plan=common.read_json(path);expected=frozen_config()
    for key,value in expected.items():
        if plan.get(key)!=value:raise ValueError('frozen plan mismatch: '+key)
    for key in ('question','hypothesis','budget','stop_conditions','metrics_5d'):
        if not plan.get(key):raise ValueError('incomplete plan: '+key)
    if require_committed:
        head=common.git(ROOT,'rev-parse','HEAD')
        if common.git(ROOT,'status','--porcelain','--untracked-files=normal'):
            raise ValueError('release and plan must be committed and clean')
        rel=Path(path).resolve().relative_to(ROOT).as_posix()
        if json.loads(common.git(ROOT,'show',head+':'+rel))!=plan:
            raise ValueError('uncommitted plan')
    return plan


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--plan',type=Path)
    args=parser.parse_args(argv)
    if args.dry_run and args.execute:parser.error('choose dry-run or execute')
    if not args.execute:
        print(json.dumps(frozen_config(),indent=2));return 0
    if sys.platform!='linux' or args.plan is None:parser.error('--execute requires Linux and --plan')
    plan=verify_plan(args.plan)
    from prototypes.prism_v2_evolve.rrsi_backend import execute_native
    config=frozen_config(plan.get('reasoning_effort'))
    if 'search_reasoning_effort' in plan:config['search_reasoning_effort']=plan['search_reasoning_effort']
    config['release_commit']=common.git(ROOT,'rev-parse','HEAD')
    execute_native(config)
    return 0


if __name__=='__main__':raise SystemExit(main())
