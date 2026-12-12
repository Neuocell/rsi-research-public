"""Observed paired flips, not claims of identified causal effects."""
from __future__ import annotations
import json
import math
from pathlib import Path


def mean_reward(value):
    """Numbers, reward sequences, or {'rewards': [...]} from an adapter.

    Unknown/incomplete measurements stay unknown; never coerce them to zero.
    """
    if isinstance(value, dict):
        if value.get('missing', 0):
            return None
        value = value.get('rewards', value.get('reward'))
    if isinstance(value, (list, tuple)):
        values = [mean_reward(v) for v in value]
        if not values or any(v is None for v in values):
            return None
        return sum(values) / len(values)
    if value is None:
        return None
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError('reward must be finite and in [0,1]')
    return float(value)


def paired_flips(inc_per_task, cand_per_task):
    plus, minus, unknown, paired = [], [], [], []
    for task in sorted(set(inc_per_task) | set(cand_per_task)):
        old, new = mean_reward(inc_per_task.get(task)), mean_reward(cand_per_task.get(task))
        if old is None or new is None:
            unknown.append(task)
        else:
            paired.append(task)
            if new > old:
                plus.append(task)
            elif new < old:
                minus.append(task)
    return dict(T_plus=plus, T_minus=minus, churn_ratio=len(minus)/max(1,len(plus)),
                paired_tasks=paired, unknown_tasks=unknown)


class CausalSIMStore:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else None
        self.entries = []
        if self.path is not None and self.path.exists():
            for line in self.path.read_text(encoding='utf-8').splitlines():
                row = json.loads(line)
                if any((x['round'], x['variant']) == (row['round'], row['variant']) for x in self.entries):
                    raise ValueError('duplicate Causal-SIM candidate key')
                self.entries.append(row)

    def record(self, *, round, variant, scope, trigger_condition, mechanism,
               inc_per_task, cand_per_task, token_delta_pct=None,
               narrowed_from=None, outcome='evaluated', evidence_stage='stage2'):
        if type(round) is not int or round < 1 or not variant:
            raise ValueError('invalid round/variant')
        if token_delta_pct is not None and (type(token_delta_pct) not in (float,int) or not math.isfinite(token_delta_pct)):
            raise ValueError('invalid token delta')
        row = dict(round=round, variant=variant, scope=scope,
                   trigger_condition=trigger_condition, mechanism=mechanism,
                   token_delta_pct=token_delta_pct, narrowed_from=narrowed_from,
                   outcome=outcome, evidence_stage=evidence_stage,
                   **paired_flips(inc_per_task,cand_per_task))
        prior = next((x for x in self.entries if (x['round'],x['variant']) == (round,variant)), None)
        if prior is not None:
            if prior != row:
                raise ValueError('conflicting record; finalize one evidence stage per candidate')
            return prior
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open('a',encoding='utf-8') as f:
                f.write(json.dumps(row,sort_keys=True,allow_nan=False)+'\n')
        self.entries.append(row)
        return row

    def render_for_proposer(self, limit=8):
        def line(e):
            return (f"- r{e['round']}/{e['variant']} [{e['scope']}; {e['evidence_stage']}]: "
                    f"+{e['T_plus']} / -{e['T_minus']}; trigger={e['trigger_condition']}; "
                    f"mechanism={e['mechanism']}; outcome={e['outcome']}; unknown={e['unknown_tasks']}")
        gains = sorted((e for e in self.entries if e['T_plus'] and not e['T_minus']),
                       key=lambda e:(-len(e['T_plus']),e['round'],e['variant']))
        traps = sorted((e for e in self.entries if e['T_minus']),
                       key=lambda e:(-e['churn_ratio'],-e['round'],e['variant']))
        narrowed = [e for e in gains if e['narrowed_from'] and e['outcome'] in ('accepted','narrowing_verified')]
        sections = ['Causal-SIM: paired observations, not causal proof. Task IDs are evidence only; never use as runtime gates.']
        for title, rows in [('Monotonic gains to preserve',gains),('Regression traps to avoid',traps),('Successful Patch-to-Guard (+G/-L -> +G\'/0)',narrowed)]:
            sections.extend(['### '+title]+[line(e) for e in rows[:limit]])
        return '\n'.join(sections)
