"""Prism orchestration by composition, with an explicit native RRSI adapter contract.

No imports of unavailable rrsi modules and no guessed native method signatures.
Backend methods named here are THIS package's interface, not rrsi's public API.
A verified native adapter must map them to Run, propose/review/evaluate/aggregate,
_stage2_confirm_reuse and select_round at the pinned revision before live use.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
from typing import Protocol

from .causal_sim import CausalSIMStore, paired_flips, mean_reward
from .patch_to_guard import (should_narrow,build_narrowing_brief,
                            select_narrowed_subset,is_narrowing_accepted)
from .scope_portfolio import build_prism_slots,rank_stage1_churn_aware,trunk_fast_track


@dataclass
class Candidate:
    variant: str
    scope: str
    trigger_condition: str
    mechanism: str
    diff_text: str
    edits: list
    base_commit: str
    commit: str
    narrowed_from: str | None = None


@dataclass
class Evaluation:
    per_task: dict
    tokens: dict  # strictly positive measured per-task totals, otherwise None
    attempts: int  # ACTUAL new attempts including failures/retries, not reused trials
    total_tokens: int | None  # all new attempts, not only selected positive records
    wall_sec: float
    provenance: dict  # candidate commit, task IDs, k, model, provider, environment


class RRSIBackend(Protocol):
    """Native implementation must enforce clean branches and ledger-bound trial reuse."""
    incumbent_commit: str
    incumbent: Evaluation
    def sim_context(self) -> str: ...
    def propose(self, slot: dict, *, base_commit: str, sim_context: str, brief: str | None) -> Candidate: ...
    def fast_smoke(self,candidate: Candidate) -> bool: ...
    def review_calibrated(self,candidate: Candidate) -> bool: ...
    def offline_io_check(self,candidate: Candidate) -> bool: ...
    def stage1_subset(self,*,frontier: int,sentinel: int) -> list[str]: ...
    def evaluate(self,candidate: Candidate,tasks: list[str],*,k: int) -> Evaluation: ...
    def stage2_confirm_reuse(self,candidate: Candidate,tasks: list[str],*,k: int,prior: Evaluation) -> Evaluation: ...
    def select_round(self,incumbent: Evaluation,candidates: dict[str,Evaluation]) -> str | None: ...
    def accept(self,candidate: Candidate,evaluation: Evaluation) -> None: ...
    def update_frontier(self,evaluation: Evaluation) -> None: ...
    def heldout(self,name: str,tasks: list[str],*,k: int) -> Evaluation: ...


def paired_cost_pct(old,new,tasks):
    pairs=[(old.tokens.get(t),new.tokens.get(t)) for t in tasks]
    pairs=[(a,b) for a,b in pairs if a is not None and b is not None and a>0 and b>0]
    return (100*(sum(b for _,b in pairs)/sum(a for a,_ in pairs)-1)) if pairs else None


class PrismV2Runner:
    """Composes a backend; never mutates the native Run class or loop source."""
    def __init__(self,backend,config,output,*,offline_io=True):
        self.backend,self.config,self.output=backend,config,Path(output)
        self.offline_io=offline_io
        self.store=CausalSIMStore(self.output/'causal_sim.jsonl')
        completed=getattr(backend,'completed_rounds',[])
        self._next_round=len(completed)+1
        if not hasattr(backend,'completed_rounds') and (self.store.entries or (self.output/'prism_v2_metrics.jsonl').exists()):
            raise ValueError('existing run evidence; implicit resume forbidden')

    def _check_eval(self,e,tasks,commit,k):
        if set(e.per_task)!=set(tasks): raise ValueError('evaluation task-set mismatch')
        p=e.provenance
        for key,want in dict(commit=commit,k=k,model=self.config['model'],provider=self.config['provider'],
                             environment=self.config['symmetric_env']).items():
            if p.get(key)!=want: raise ValueError('evaluation provenance mismatch: '+key)
        if p.get('task_ids')!=list(tasks): raise ValueError('task order/provenance mismatch')
        if type(e.attempts) is not int or e.attempts<0 or e.wall_sec<0:
            raise ValueError('invalid measured attempt/time accounting')
        for value in e.per_task.values(): mean_reward(value)
        for value in e.tokens.values():
            if value is not None and (type(value) not in (int,float) or value<0):
                raise ValueError('invalid measured tokens')

    def _round_v2(self,t,dry_run=False):
        cfg=self.config
        slots=build_prism_slots(cfg['m_gen'],{'proposals_remaining':cfg['m_gen']},cfg.get('untried',[]),{})
        if dry_run: return dict(round=t,slots=slots,stage1_survivors=cfg['v2_m_stage1'])
        if t!=self._next_round or t>cfg['T']: raise ValueError('round order mismatch')
        backend=self.backend
        if hasattr(backend,'begin_round'): backend.begin_round(t)
        base=backend.incumbent_commit; incumbent=backend.incumbent
        self._check_eval(incumbent,cfg['evolve_tasks'],base,cfg['k'])
        prior_store=CausalSIMStore()
        prior_store.entries=[e for e in self.store.entries if e['round']<t]
        context=backend.sim_context()+'\n'+prior_store.render_for_proposer()
        candidates={}; evidence={}; final_stage={}; outcomes={}; seen=set(); measured=[]
        def admit(candidate):
            if candidate.base_commit!=base or not candidate.commit:
                raise ValueError('candidate must branch from frozen round incumbent')
            digest=hashlib.sha256(candidate.diff_text.encode()).hexdigest()
            if digest in seen or not candidate.diff_text.strip(): return False
            seen.add(digest)
            if not backend.fast_smoke(candidate) or not backend.review_calibrated(candidate): return False
            io=any(x in candidate.diff_text for x in ('tmux_session.py','_limit_output_length','truncat'))
            if io and self.offline_io and not backend.offline_io_check(candidate): return False
            return True
        for slot in slots:
            candidate=backend.propose(slot,base_commit=base,sim_context=context,brief=None)
            if candidate.variant!=slot['variant'] or candidate.scope!=slot['scope']:
                raise ValueError('proposer changed reserved identity/scope')
            if admit(candidate): candidates[candidate.variant]=candidate
        tasks=backend.stage1_subset(frontier=cfg['v2_stage1_max_frontier'],sentinel=cfg['v2_stage1_sentinel'])
        if not tasks or len(tasks)!=len(set(tasks)) or len(tasks)>24 or not set(tasks)<=set(cfg['evolve_tasks']):
            raise ValueError('invalid Stage-1 subset or OOD leakage')
        # Reserve Trunk racing. Rotate the other scopes deterministically over rounds.
        vids=list(candidates)
        trunk=[v for v in vids if candidates[v].scope=='trunk']
        rest=[v for v in vids if v not in trunk]
        if rest:
            offset=(t-1)%len(rest);rest=rest[offset:]+rest[:offset]
        race=(trunk+rest)[:cfg['v2_m_stage1']]
        metrics={}
        for vid in race:
            c=candidates[vid];e=backend.evaluate(c,tasks,k=1)
            self._check_eval(e,tasks,c.commit,1);measured.append(e)
            evidence[vid]=e;final_stage[vid]='stage1';outcomes[vid]='stage1_not_promoted'
            flips=paired_flips({x:incumbent.per_task[x] for x in tasks},e.per_task)
            paired=flips['paired_tasks']
            ds=sum(mean_reward(e.per_task[x])-mean_reward(incumbent.per_task[x]) for x in paired)/len(tasks)
            metrics[vid]=dict(scope=c.scope,dS_anchored=ds,dC_paired=paired_cost_pct(incumbent,e,paired),
                              t_minus=flips['T_minus'],paired_complete=not flips['unknown_tasks'])
        ranked=rank_stage1_churn_aware(metrics,cfg['churn_penalty'])
        promoted=ranked[:cfg['stage2_candidates']]
        for vid in ranked:
            if trunk_fast_track(metrics[vid]) and vid not in promoted: promoted.append(vid)
        # At most one narrowed child per round. Cheap check is not full confirmation.
        for vid in ranked:
            signal=should_narrow(incumbent.per_task,evidence[vid].per_task)
            if signal is None: continue
            parent=candidates[vid];child_id=vid+'g'
            subset=select_narrowed_subset(signal['t_plus'],signal['t_minus'],tasks,max_tasks=10)
            slot=dict(variant=child_id,scope='conditional',trigger_condition='narrowed runtime predicate')
            child=backend.propose(slot,base_commit=base,sim_context=context,
                brief=build_narrowing_brief(vid,parent.diff_text,signal['t_plus'],signal['t_minus'],parent.edits))
            if child.variant!=child_id: raise ValueError('narrowed child identity mismatch')
            child.narrowed_from=vid
            if admit(child):
                candidates[child_id]=child
                e=backend.evaluate(child,subset,k=1);self._check_eval(e,subset,child.commit,1);measured.append(e)
                evidence[child_id]=e;final_stage[child_id]='narrowing_subset'
                ok,details=is_narrowing_accepted(incumbent.per_task,e.per_task,signal['t_plus'],signal['t_minus'])
                outcomes[child_id]='narrowing_verified' if ok else 'narrowing_rejected'
                if ok: promoted.append(child_id)
            break
        confirmed={}
        for vid in dict.fromkeys(promoted):
            c=candidates[vid]
            e=backend.stage2_confirm_reuse(c,cfg['evolve_tasks'],k=cfg['k'],prior=evidence[vid])
            self._check_eval(e,cfg['evolve_tasks'],c.commit,cfg['k']);measured.append(e)
            evidence[vid]=e;final_stage[vid]='stage2';outcomes[vid]='rejected'
            # Missing evidence cannot promote a candidate as a confirmed improvement.
            if not paired_flips(incumbent.per_task,e.per_task)['unknown_tasks']: confirmed[vid]=e
        winner=backend.select_round(incumbent,confirmed)
        if winner is not None and winner not in confirmed: raise ValueError('selector returned unconfirmed candidate')
        for vid,e in evidence.items():
            c=candidates[vid]
            if vid==winner: outcomes[vid]='accepted'
            self.store.record(round=t,variant=vid,scope=c.scope,trigger_condition=c.trigger_condition,
                mechanism=c.mechanism,inc_per_task={x:incumbent.per_task[x] for x in e.per_task},
                cand_per_task=e.per_task,token_delta_pct=paired_cost_pct(incumbent,e,e.per_task),
                narrowed_from=c.narrowed_from,outcome=outcomes[vid],evidence_stage=final_stage[vid])
        if winner is not None: backend.accept(candidates[winner],confirmed[winner])
        backend.update_frontier(backend.incumbent)
        chosen=backend.incumbent
        flips=paired_flips(incumbent.per_task,chosen.per_task)
        row=dict(round=t,winner=winner,incumbent_before=base,incumbent_after=backend.incumbent_commit,
            dimensions=dict(success=dict(task_mean_sum=sum(mean_reward(v) or 0 for v in chosen.per_task.values()),
                total_tasks=len(cfg['evolve_tasks']),unknown_tasks=flips['unknown_tasks']),
                cost=dict(paired_token_delta_pct=paired_cost_pct(incumbent,chosen,cfg['evolve_tasks'])),
                churn=flips,narrowing=dict(children=[v for v in evidence if candidates[v].narrowed_from],
                                          outcomes={v:outcomes[v] for v in evidence if candidates[v].narrowed_from}),
                compute=dict(new_attempts=sum(e.attempts for e in measured),
                    total_tokens=sum(e.total_tokens for e in measured) if all(e.total_tokens is not None for e in measured) else None,
                    evaluation_wall_sec=sum(e.wall_sec for e in measured),
                    evaluation_wall_complete=all(e.provenance.get("wall_complete",True) for e in measured),
                    proposer_critic_cost='backend usage ledger; not included in evaluation-only totals')))
        self.output.mkdir(parents=True,exist_ok=True)
        if hasattr(backend,'finish_round'): backend.finish_round(row)
        path=self.output/'prism_v2_metrics.jsonl'
        rows=[json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []
        rows=[r for r in rows if r['round']<t]+[row]
        temp=path.with_suffix('.tmp')
        temp.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows),encoding='utf-8')
        temp.replace(path)
        self._next_round+=1
        return row


def run_prism_v2_loop(backend,config,output):
    runner=PrismV2Runner(backend,config,output)
    rounds=[x['metrics'] for x in getattr(backend,'completed_rounds',[])]
    if rounds:
        path=Path(output)/'prism_v2_metrics.jsonl'
        temp=path.with_suffix('.tmp')
        temp.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rounds),encoding='utf-8')
        temp.replace(path)
    rounds += [runner._round_v2(t) for t in range(runner._next_round,config['T']+1)]
    ood=backend.heldout('ood_tb21_32',config['ood_tasks'],k=1)
    runner._check_eval(ood,config['ood_tasks'],backend.incumbent_commit,1)
    result=dict(status='completed',final_commit=backend.incumbent_commit,rounds=rounds,
                ood=dict(per_task=ood.per_task,tokens=ood.tokens,attempts=ood.attempts,
                         total_tokens=ood.total_tokens,wall_sec=ood.wall_sec,provenance=ood.provenance))
    (Path(output)/'prism_v2_summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return result
