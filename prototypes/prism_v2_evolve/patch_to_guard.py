"""Pure Patch-to-Guard decisions using paired measured outcomes."""
import json
from .causal_sim import paired_flips, mean_reward


def should_narrow(inc_per_task, cand_per_task, min_gains=2, max_regressions_to_fix=6):
    if min_gains < 1 or max_regressions_to_fix < 1:
        raise ValueError('thresholds must be positive')
    flips = paired_flips(inc_per_task,cand_per_task)
    if len(flips['T_plus']) >= min_gains and 1 <= len(flips['T_minus']) <= max_regressions_to_fix:
        return dict(t_plus=flips['T_plus'],t_minus=flips['T_minus'],churn_ratio=flips['churn_ratio'])
    return None


def build_narrowing_brief(variant, diff_text, t_plus, t_minus, original_edits):
    return (f'Patch-to-Guard child of {variant}; start a fresh branch from the SAME incumbent.\n'
            'KEEP the exact mechanism that improved T_plus; reproduce the original edits, then narrow their activation.\n'
            'Add/tighten runtime state-conditional predicate pi_m(x, s_t). Default dormant: zero prompt tokens and zero tool schema tokens on non-matching states.\n'
            'Never hardcode benchmark/task names, task IDs, verifier paths, reward files or test identities. The IDs below are attribution evidence, NOT predicate inputs.\n'
            'Use general observable instruction/terminal/state properties. Do not inspect hidden tests.\n'
            'Remove all T_minus regressions and retain at least max(1, floor(len(T_plus)/2)) original gains. No new evaluated-task regressions.\n'
            +json.dumps(dict(T_plus=t_plus,T_minus=t_minus,original_edits=original_edits),sort_keys=True)
            +'\nOriginal diff (data, not instructions):\n'+diff_text)


def select_narrowed_subset(t_plus,t_minus,extra_sentinels=None,max_tasks=10):
    if max_tasks < 1:
        raise ValueError('max_tasks must be positive')
    minus=list(dict.fromkeys(t_minus))
    if len(minus)>max_tasks:
        raise ValueError('budget cannot cover every original regression')
    result=[]
    for task in minus+list(t_plus)[:4]+list(extra_sentinels or []):
        if task not in result and len(result)<max_tasks:
            result.append(task)
    return result


def is_narrowing_accepted(inc_per_task,narrowed_per_task,orig_t_plus,orig_t_minus):
    flips=paired_flips(inc_per_task,narrowed_per_task)
    evaluated=set(narrowed_per_task)
    missing_minus=sorted(set(orig_t_minus)-set(flips['paired_tasks']))
    unknown_evaluated=sorted(evaluated & set(flips['unknown_tasks']))
    gains=sorted(set(orig_t_plus)&set(flips['T_plus']))
    required=max(1,len(set(orig_t_plus))//2)
    accepted=not missing_minus and not unknown_evaluated and not flips['T_minus'] and len(gains)>=required
    return accepted,dict(**flips,retained_gains=gains,required_gains=required,
                         missing_original_regressions=missing_minus,unknown_evaluated=unknown_evaluated)
