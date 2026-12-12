"""Scope allocation and stage-1 score units: dS fraction; dC paired percent."""
import math


def build_prism_slots(m_gen=4,budget=None,untried=(),meta_state=None):
    if type(m_gen) is not int or m_gen<4:
        raise ValueError('four reserved scope slots require m_gen>=4')
    if budget is not None and budget.get('proposals_remaining',m_gen)<m_gen:
        raise ValueError('insufficient proposal budget for reserved portfolio')
    untried=sorted(set(untried))
    slots=[]
    for i in range(m_gen):
        scope='trunk' if i==0 else 'conditional' if i in (1,2) else 'exploration'
        slots.append(dict(variant=chr(65+i),scope=scope,
            objective={'trunk':'Tier-0 universal I/O and execution reliability; output_plumbing/context_mgmt; zero regressions',
                       'conditional':'Tier-1 runtime predicate-gated tool/recovery/contract; zero prompt/schema tokens when dormant',
                       'exploration':'Untried components or tail-token blowup reduction'}[scope],
            components=['output_plumbing','context_mgmt'] if i==0 else
                       ['recovery'] if i==1 else ['contract_verification'] if i==2 else untried or ['tail_cost'],
            trigger_condition='always-on, zero-regression discipline' if i==0 else 'general observable runtime state; default dormant',
            meta_state=dict(meta_state or {})))
    return slots


def trunk_fast_track(metric):
    return (metric.get('scope')=='trunk' and not metric.get('t_minus')
            and metric.get('paired_complete',True)
            and (metric['dS_anchored']>0 or (metric.get('dC_paired') is not None and metric['dC_paired']<0)))


def rank_stage1_churn_aware(candidates_metrics,churn_penalty=0.03):
    if churn_penalty<0: raise ValueError('negative churn penalty')
    rows=[]
    items=candidates_metrics.items() if isinstance(candidates_metrics,dict) else ((r['variant'],r) for r in candidates_metrics)
    for variant,m in items:
        ds=m['dS_anchored']; dc=m.get('dC_paired')
        if not math.isfinite(ds) or (dc is not None and not math.isfinite(dc)):
            raise ValueError('nonfinite ranking metric')
        score=ds-churn_penalty*len(m.get('t_minus',[]))-0.005*max(0,dc or 0)
        rows.append((variant,score))
    return [v for v,_ in sorted(rows,key=lambda x:(-x[1],x[0]))]
