#!/usr/bin/env python3
"""One-time, provenance-preserving import of the 2026-12-07 read-only audit.

Usage: python scripts/import_audit.py AUDIT.json
Never reads credential files or connects to the remote host.
"""
import hashlib
import json
from pathlib import Path
import re
import sys
import expctl as e

def clean(v):
    if isinstance(v,dict):
        return {k:clean(a) for k,a in v.items() if k not in ('key_suffix','credential_source','log')}
    if isinstance(v,list): return [clean(a) for a in v]
    if isinstance(v,str): return re.sub(r'sk-[A-Za-z0-9]{16,}[A-Za-z0-9_-]*','[REDACTED]',v)
    return v

def metric(v):
    v = v or {}
    extra = v.get('extra') or {}
    return dict(v, S=v.get('S'), C=v.get('C'),
                pass_count=v.get('pass_count',v.get('passes',extra.get('total_passes'))),
                total_trials=v.get('total_trials',v.get('n_expected',v.get('n_trials',extra.get('n_trials')))))

def classify(path):
    if 'feasibility' in path or 'coding-pilot' in path: return e.TRACKS[1]
    if 'runs_scaled' in path: return e.TRACKS[4]
    if 'runs_formal' in path: return e.TRACKS[3]
    if 'runs_cmp' in path: return e.TRACKS[2]
    return e.TRACKS[0]

def main():
    source = Path(sys.argv[1])
    raw = source.read_bytes(); x = clean(json.loads(raw.decode('utf-8-sig'))); n = x['normalized']
    root = e.ROOT
    def save(path,value): e.atomic(root/path,e.dumps(value))
    summaries=n['comparison_summaries']
    scaled=next(v for k,v in summaries.items() if 'scaled_' in k)
    formal=next(v for k,v in summaries.items() if 'formal_comparison_v2_2_' in k)
    small=next(v for k,v in summaries.items() if 'runs_cmp' in k)
    reasons=['100% BadGatewayError external content filter','100% BadGatewayError external content filter',
             '55% BadGatewayError external content filter','100% 1800s VerifierTimeoutError',
             'offline verifier fixture unavailable','gpt-6-sol cyber-security policy block',
             'offensive chosen-plaintext key recovery policy exclusion','offensive linear cryptanalysis key recovery policy exclusion']
    protocols={'schema_version':1,'source_sha256':hashlib.sha256(raw).hexdigest(),
               'source':'_audit_105_snapshot.json / normalized + run_scaled_comparison.py',
               'all_tb21_tasks':n['run_tracks'][0]['task_ids'],
               'quarantine':[dict(task_id=t,reason=r) for t,r in zip(scaled['quarantine_excluded'],reasons)],
               'tracks':{t:{'subsets':{}} for t in e.TRACKS}}
    for r in n['run_tracks']:
        protocols['tracks'][classify(r['path'])]['subsets'][r['path']]={'task_ids':r['task_ids'],'task_count':r['task_count'],'k':r['k'],'planned_rounds':r['planned_rounds'],'models':r['policy_models_observed_in_job_configs']}
    protocols['tracks'][e.TRACKS[4]].update(evolve_tasks=scaled['evolve_tasks'],ood_tasks=scaled['heldout_ood_tasks'],ood_k=1,quarantine_count=8,
        evolve_strata=dict(hard=7,frontier=9,near_ceiling=7,easy=26),ood_strata=dict(hard=2,frontier=5,near_ceiling=5,easy=20))
    protocols['tracks'][e.TRACKS[3]].update(evolve_tasks=formal['evolve_tasks'],ood_tasks=formal['heldout_ood_tasks'],ood_k=1,naming_note='Historical track name refers to 16 OOD tasks; evolve actually has 20 tasks, k=2.')
    assert len(protocols['all_tb21_tasks'])==89 and len(scaled['evolve_tasks'])==49 and len(scaled['heldout_ood_tasks'])==32
    assert not set(scaled['evolve_tasks']) & set(scaled['heldout_ood_tasks'])
    assert set(scaled['evolve_tasks']+scaled['heldout_ood_tasks']+scaled['quarantine_excluded'])==set(protocols['all_tb21_tasks'])
    save('configs/protocols/tb21_tracks.json',protocols)
    save('docs/evidence/audit_manifest.json',dict(source_sha256=hashlib.sha256(raw).hexdigest(),audit_started_at_utc=x['audit_started_at_utc'],audit_completed_at_utc=x['audit_completed_at_utc'],coverage=n['coverage'],job_roots=x['evidence']['job_roots'],anomalies=n['anomalies'],metric_definitions=n['metric_definitions'],repositories={p:v['git'] for p,v in x['repositories'].items()}))
    # Preserve all 160 job metadata records and all normalized evaluations, not trajectories/logs.
    save('docs/evidence/job_inventory.json',n['job_inventory'])
    save('docs/evidence/evaluation_metrics.json',n['evaluation_metrics'])
    save('docs/evidence/comparison_summaries.json',summaries)
    selected={p:v for p,v in x['evidence']['artifacts'].items() if '/rrsi_v2_feasibility/' in p or '/runs_scaled/vanilla/coding/r2/A/' in p or '/runs_scaled/v2_2/coding/' in p and any(z in p for z in ('stage1_summary','critic','proposal.json'))}
    save('docs/evidence/mechanism_and_feasibility.json',selected)
    imported=[]
    def emit(track,eid,title,arm,path,model,baseline,best,rounds,status,task_count,k,**extra):
        repo=next((p for p in sorted(x['repositories'],key=len,reverse=True) if path.startswith(p+'/') or path==p),None)
        head=x['repositories'][repo]['git']['head']['stdout'].strip() if repo else ''
        p=dict(schema_version=1,track=track,exp_id=eid,title=title,arm=arm,model=model,protocol_id=extra.pop('protocol_id',track),source='docs/evidence/audit_manifest.json')
        r=dict(schema_version=1,track=track,exp_id=eid,origin='imported',remote_host='remote-runner',remote_path=path,
               repo_git_commit=head or None,repo_git_commit_scope='repository HEAD at audit; not necessarily launch commit',
               harness_base_commit=baseline.get('commit'),best_commit=best.get('commit'),task_count=task_count,k=k,model=model,
               provider='provider_b' if track==e.TRACKS[0] or 'pilot_' in eid else 'provider_c',rounds=rounds,status=status,
               baseline=metric(baseline),best=metric(best),rollouts=None,duration_sec=None,ood_eval=None,
               observed_at_utc=x['audit_completed_at_utc'],unknown_policy='null means not recorded; no inferred zero',**{})
        r.update(extra)
        e.validate(p,r,track,eid)
        d=Path('experiments')/track/eid
        save(d/'plan.json',p); save(d/'run_record.json',r)
        e.atomic(root/d/'notes.md',f'# {title}\n\n来源：105 只读审计，时间 {x["audit_completed_at_utc"]}。\n\n远端：`{path}`。状态：`{status}`。任务数 {task_count}，k={k}，模型 `{model}`。\n\n基线 S={r["baseline"]["S"]}；当前接受 incumbent S={r["best"]["S"]}、C={r["best"]["C"]}。best 不是历史峰值；空值表示无记录。候选明细、缺失数与分母见 run_record.json，完整 job 元数据见 docs/evidence/job_inventory.json。\n\n导入时未启动、终止或修改远端实验。不同 protocol_id 不合并计分；rollout 总数为 runner 报告的搜索口径，不包含所有 API 调用、基线、OOD 与重试。历史结论冲突见 docs/FINDINGS_AND_LESSONS.md。\n')
        imported.append(dict(track=track,exp_id=eid,remote_path=path))
    ids=['vanilla_reproduction','scaled_v22','scaled_vanilla','ab_vanilla','ab_v20','formal_v22','formal_vanilla','formal_v21','pilot_mixed','pilot_coding']
    for r,eid in zip(n['run_tracks'],ids):
        path=r['path']; track=classify(path)
        arm='RRSI-v2.2' if 'v22' in eid else 'RRSI-v2.1' if 'v21' in eid else 'RRSI-v2.0' if 'v20' in eid else 'Vanilla RRSI'
        summary=scaled if 'scaled' in eid else formal if 'formal' in eid else small if 'ab_' in eid else {}
        skey='rrsi_v2_2' if 'v22' in eid else 'rrsi_v2_1' if 'v21' in eid else 'rrsi_v2' if 'v20' in eid else 'vanilla'
        sm=summary.get(skey,{})
        if eid=='ab_v20': sm=summary.get('rrsi_v2',summary.get('v2',{}))
        base=dict(r['baseline'],commit=r['trajectory'][0]['commit'])
        best=dict(r['incumbent_evaluation'] or r['incumbent'] or base,commit=r['incumbent'].get('commit') if r['incumbent'] else base['commit'])
        rounds=[]
        for rd in r['rounds']:
            step=next((a for a in r['trajectory'] if a['t']==rd['round']+1),{})
            ev=next((a['full_evaluation'] for a in rd['candidates'] if a.get('accepted') and a.get('full_evaluation')),None)
            rr=metric(step)
            if ev: rr.update(metric(ev)); rr.update(S=step.get('S',ev['S']),C=step.get('C',ev['C']))
            if step and rr['pass_count'] is None:
                known=next((a for a in [base,best]+[c.get('full_evaluation') for q in r['rounds'] for c in q['candidates']] if a and a.get('job')==step.get('job')),None)
                if known: rr.update(pass_count=metric(known)['pass_count'],total_trials=metric(known)['total_trials'])
            rr.update(round=rd['round'],accepted=any(c.get('accepted') for c in rd['candidates']) if rd['adjudicated'] else None,
                      components=sorted({c for a in rd['candidates'] for c in a['components']}),rollouts=step.get('rollouts_spent'),duration_sec=step.get('wall_s'),candidates=rd['candidates'],adjudicated=rd['adjudicated'])
            rounds.append(rr)
        ood=None
        if 'formal' in eid:
            key='v2_2_final' if 'v22' in eid else 'v2_final' if 'v21' in eid else 'vanilla_final'
            ood=dict(status='completed',task_count=16,k=1,baseline=metric(formal['heldout_ood']['base']),best=metric(formal['heldout_ood'][key]),protocol_id='formal_ood16',reuse_baseline=eid=='formal_v21')
        if 'scaled' in eid: ood=dict(status='pending',task_count=32,k=1,protocol_id='scaled_disjoint_ood32')
        emit(track,eid,arm+' / '+eid,arm,path,r['policy_models_observed_in_job_configs'][0],base,best,rounds,r['status'],r['task_count'],r['k'],
             protocol_id='pilot_'+str(r['task_count'])+'task' if 'pilot' in eid else 'formal_evolve20' if 'formal' in eid else track,
             rollouts=sm.get('total_rollouts',1780 if eid=='vanilla_reproduction' else None),duration_sec=sm.get('wall_s') or None,
             ood_eval=ood,trajectory=r['trajectory'],calibration=r['calibration'],search_summary=sm,
             source_normalized_run=r,job_paths=[j['path'] for j in n['job_inventory'] if j['path'].startswith(path+'/jobs/')])
    for job in n['job_inventory']:
        name=job['path'].split('/')[-1]
        if job['path'].startswith('<REMOTE_WORKSPACE>/rrsi/runs/coding/jobs/') and name in ('base','base_stable','base_targeted'):
            v=job.get('rrsi_evaluation') or {}
            emit(e.TRACKS[0],'baseline_'+name,'89题基线组装 '+name,'baseline',job['path'],'openai/gpt-6.2-sol',v,v,[],job['status'],89,2,protocol_id='baseline_recovery89',job_metadata=job)
        if 'heldout_repeat' in name:
            v=job.get('rrsi_evaluation') or {}
            emit(e.TRACKS[1],name,'四题同集独立重复 '+name,'repeat',job['path'],'openai/gpt-6.2-sol',v,v,[],job['status'],4,job['k'],protocol_id='pilot_same4_repeat',job_metadata=job,provider='provider_b')
    f=n['feasibility']
    for name,key in [('exp1_adaptive_eval','adaptive_eval'),('exp1c_turn_replay','turn_replay'),('exp2_challenger_cat','challenger_micro'),('exp3_portfolio_proposals','portfolio'),('exp4_critic_and_meta','critic')]:
        emit(e.TRACKS[1],name,'组件可行性 '+name,'feasibility',f['path']+'/'+name+'.json','openai/gpt-6-sol',{}, {},[], 'completed_feasibility',f[key].get('n_tasks',f[key].get('task_count')),None,
             protocol_id=name,metrics=f[key],model_evidence='docs/archive/rrsi_v2_feasibility_report.md; JSON artifacts do not record model',harness_base_commit=None,provider='provider_c')
    save('docs/evidence/import_coverage.json',dict(experiments=imported,job_count=len(n['job_inventory']),job_roots=x['evidence']['job_roots'],all_jobs_preserved_in='docs/evidence/job_inventory.json',normalized_evaluations=len(n['evaluation_metrics'])))
    print('Imported',len(imported),'experiments;',len(n['job_inventory']),'job metadata records; all 89 tasks partition checked')

if __name__=='__main__': main()
