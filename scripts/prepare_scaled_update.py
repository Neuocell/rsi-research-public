#!/usr/bin/env python3
"""Read-only fetch of completed Step-4 metadata; prepare reviewable run records.

Does not register results, launch experiments, alter providers or read secrets.
"""
import argparse
import copy
import json
from pathlib import Path
import subprocess
import expctl as e
from import_audit import metric

REMOTE = r'''
import json,pathlib,datetime
root=pathlib.Path('<REMOTE_WORKSPACE>/rrsi/runs_scaled')
def read(p): return json.loads(p.read_text())
out={'observed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'summary':read(root/'scaled_comparison_summary.json'),'arms':{}}
for arm in ['vanilla','v2_2']:
 p=root/arm/'coding'
 h=[json.loads(s) for s in (p/'history.jsonl').read_text().splitlines() if s.strip()]
 out['arms'][arm]={'history':h,'evals':{}}
 for f in p.glob('r*/*/eval.json'): out['arms'][arm]['evals'][str(f.relative_to(p))]=read(f)
print(json.dumps(out))
'''

def prepare(bundle, output, allow_partial_ood=False):
    summary=bundle['summary']; track=e.TRACKS[4]
    protocol=e.read(e.ROOT/'configs/protocols/tb21_tracks.json')['tracks'][track]
    e.require(summary['evolve_tasks']==protocol['evolve_tasks'] and summary['heldout_ood_tasks']==protocol['ood_tasks'], 'task split changed')
    for key in ('vanilla','rrsi_v2_2'): e.require(summary[key]['rounds_completed']==5,'both arms must complete 5 rounds')
    ood=summary['heldout_ood']
    for key in ('base','vanilla_final','v2_2_final'):
        m=metric(ood[key]); e.metric(m)
        e.require(m['total_trials']==32,'OOD trial denominator must be 32')
        if ood[key].get('missing', 0) != 0:
            e.require(allow_partial_ood, 'OOD incomplete or missing (use --allow-partial-ood explicitly)')
    output=Path(output)
    for eid,arm,sk,ok in [('scaled_vanilla','vanilla','vanilla','vanilla_final'),('scaled_v22','v2_2','rrsi_v2_2','v2_2_final')]:
        d=e.ROOT/'experiments'/track/eid
        r=copy.deepcopy(e.read(d/'run_record.json')); sm=summary[sk]
        missing = int(ood[ok].get('missing', 0) or 0)
        status = 'completed_evolve_and_ood' if missing == 0 else f'completed_evolve_and_ood_{missing}_missing'
        r.update(status=status,observed_at_utc=bundle['observed_at_utc'],search_summary=sm,
                 trajectory=sm['trajectory'],rollouts=sm['total_rollouts'],duration_sec=sm['wall_s'],best_commit=sm['incumbent_commit'])
        r['ood_eval']=dict(status='completed',task_count=32,k=1,protocol_id='scaled_disjoint_ood32',missing=missing,baseline=metric(ood['base']),best=metric(ood[ok]))
        by_round={a['round']:a for a in r['rounds']}
        for step in sm['trajectory'][1:]:
            t=step['t']-1
            rd=by_round.get(t,dict(round=t,candidates=[]))
            # Newly completed candidates retain every edit row and actual eval.
            history=[h for h in bundle['arms'][arm]['history'] if h.get('t')==t and h.get('variant')]
            old={c['variant']:c for c in rd['candidates']}
            for variant in sorted({h['variant'] for h in history}):
                hs=[h for h in history if h['variant']==variant]
                c=old.get(variant,{'variant':variant})
                c.update(history_rows=hs,history_row_count=len(hs),components=sorted({h['component'] for h in hs if h.get('component')}),accepted=any(h.get('accepted') for h in hs),outcomes=sorted({h['outcome'] for h in hs if h.get('outcome')}))
                ev=bundle['arms'][arm]['evals'].get(f'r{t}/{variant}/eval.json')
                if ev is not None: c['full_evaluation']=ev
                old[variant]=c
            rd.update(metric(step)); rd.update(round=t,candidates=list(old.values()),adjudicated=True,
                accepted=any(c.get('accepted') for c in old.values()),components=sorted({z for c in old.values() for z in c.get('components',[])}),
                rollouts=step.get('rollouts_spent'),duration_sec=step.get('wall_s'))
            # Resolve current incumbent evaluation by its job, including carried-forward incumbents.
            job=step.get('job','')
            ev=None
            if job.startswith('r') and len(job)>2: ev=bundle['arms'][arm]['evals'].get(f'{job[:-1]}/{job[-1]}/eval.json')
            if ev:
                m=metric(ev); rd.update(pass_count=m['pass_count'],total_trials=m['total_trials'])
            by_round[t]=rd
        r['rounds']=[by_round[t] for t in sorted(by_round)]
        final=sm['trajectory'][-1]; job=final['job']
        ev=bundle['arms'][arm]['evals'].get(f'{job[:-1]}/{job[-1]}/eval.json')
        e.require(ev is not None,'final incumbent eval missing')
        r['best']=metric(ev); r['best']['commit']=sm['incumbent_commit']
        r['source_normalized_run_note']='Historical import snapshot; current canonical fields refreshed from Step-4 bundle.'
        e.validate(e.read(d/'plan.json'),r,track,eid)
        e.atomic(output/(eid+'.json'),e.dumps(r))
    e.atomic(output/'step4_bundle.json',e.dumps(bundle))
    print('Prepared 2 complete records; review diff, then register-run --force. No registry mutated.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True); g.add_argument('--fetch',action='store_true'); g.add_argument('--bundle',type=Path)
    p.add_argument('--output',type=Path,default=e.ROOT/'incoming.local')
    p.add_argument('--allow-partial-ood',action='store_true',help='Permit recorded OOD missing slots; strict missing==0 remains the default.')
    a=p.parse_args()
    if a.fetch:
        proc=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','-o','ClearAllForwardings=yes','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','remote-runner','python3','-'],input=REMOTE.encode(),capture_output=True,timeout=60,check=True)
        e.require(not e.SECRET.search(proc.stdout),'secret in remote output; refusing import')
        b=json.loads(proc.stdout)
    else: b=e.read(a.bundle)
    prepare(b,a.output,a.allow_partial_ood)

if __name__=='__main__': main()
