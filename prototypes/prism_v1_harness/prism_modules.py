"""Conditional, host-side Prism modules. Python stdlib only; no benchmark IDs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

# Exact Stage 1-A predicate, including its fixed 6500-byte tail window.
DIAGNOSTIC = re.compile(
    r'traceback|(?:fatal\s+)?error\b|assert(?:ionerror|ion failed|\s)|'
    r'\bFAILED\b|\bFAIL:|undefined reference|compiler|compilation|'
    r'exit(?:ed)?\s+(?:status|code)|\b\d+\s+(?:failed|passed)|'
    r'test.*(?:failure|summary)|segmentation fault', re.I)


def prefix_only_find_new_content(previous, current):
    if previous is None:
        return None
    previous = previous.rstrip()
    return current[len(previous):] if current.startswith(previous) else None


def tail_diagnostic(output, max_bytes=10000):
    b = output.encode('utf-8')
    return len(b) > max_bytes and bool(DIAGNOSTIC.search(b[-6500:].decode('utf-8', 'ignore')))


def conditional_limit_output(output, max_bytes=10000):
    """Hard rendered-byte cap, including marker; no broken Unicode boundaries."""
    if max_bytes < 128:
        raise ValueError('budget must be at least 128 bytes')
    b = output.encode('utf-8')
    if len(b) <= max_bytes:
        return output
    active = tail_diagnostic(output, max_bytes)
    h, t = (max_bytes * 30 // 100, max_bytes * 65 // 100) if active else (max_bytes // 2, max_bytes // 2)
    while True:
        first = b[:h].decode('utf-8', 'ignore')
        last = b[-t:].decode('utf-8', 'ignore') if t else ''
        omitted = len(b) - len(first.encode()) - len(last.encode())
        rendered = f'{first}\n[... output limited to {max_bytes} bytes; {omitted} interior bytes omitted ...]\n{last}'
        excess = len(rendered.encode()) - max_bytes
        if excess <= 0:
            return rendered
        # Ordinary outputs retain symmetric content after reserving marker space.
        h = max(0, h - (excess + 1) // 2)
        t = max(0, t - excess // 2)


CONTRACT_TRIGGERS = tuple(re.compile(p, re.I) for p in (
    r'\b(?:protobuf|protocol buffers?|proto3|proto2)\b',
    r'\b(?:json|xml|avro|structured[- ]output)\s+schema\b',
    r'\bschema\s+(?:validation|verification|contract|mismatch|fields?)\b',
    r'\b(?:serializ|deserializ)(?:ation|e|er|ing)\b',
    r'\b(?:interface|field|data|api)\s+contract\b|\bcontract[- ](?:verification|validation)\b',
    r'\b(?:Stan|CmdStan|PyStan)\b.{0,80}\b(?:MCMC|sampling|posterior|model)\b',
    r'\bMCMC\b.{0,80}\b(?:Stan|CmdStan|PyStan)\b',
))


def evaluate_contract_predicate(instruction='', observation=''):
    return any(p.search(text) for p in CONTRACT_TRIGGERS for text in (instruction, observation))


def build_conditional_contract_hint(instruction='', observation=''):
    if not evaluate_contract_predicate(instruction, observation):
        return ''
    return ('Contract check: compare required fields, types, shapes and serialization '
            'with the original specification; validate a minimal structured example '
            'and any sampling diagnostics before declaring completion.')


class FieldContract:
    """Bounded explicit request/declaration check derived from e67496d.

    Host-side only: never registers or advertises an LLM tool schema.
    """
    def __init__(self, instruction):
        self.expected = {}
        self.fired = False
        for match in re.finditer(r'\bmessage\s+(?:named\s+)?([A-Za-z]\w*)\b([^\n]{0,300})', instruction, re.I):
            clause = re.split(r'\breturns?\b', match.group(2), maxsplit=1, flags=re.I)[0]
            fields = re.findall(r'\b(?:a|an)\s+([A-Za-z_]\w*)\s*\(\s*(?:string|int|integer|float|bool|boolean)\s*\)', clause, re.I)
            if fields:
                self.expected[match.group(1)] = set(fields)

    def check(self, declarations):
        if self.fired:
            return ''
        mismatches = []
        for name, body in re.findall(r'\bmessage\s+([A-Za-z]\w*)\s*\{([^{}]{0,2000})\}', declarations, re.S):
            actual = set(re.findall(r'\b(?:string|int32|int64|uint32|uint64|float|double|bool|bytes)\s+([A-Za-z_]\w*)\s*=', body))
            expected = self.expected.get(name, set())
            missing = expected - actual
            if missing and actual.intersection(expected):
                mismatches.append(f'{name}: missing explicit fields {", ".join(sorted(missing))}')
        if not mismatches:
            return ''
        self.fired = True
        return 'Interface contract check: ' + '; '.join(mismatches[:3])

    @staticmethod
    def inspect_json(text, required_fields=()):
        """Inspect supplied JSON only; never read files or execute declarations."""
        try:
            value = json.loads(text)
        except (ValueError, TypeError):
            return {'valid_json': False, 'missing_fields': None}
        return {'valid_json': True, 'missing_fields': sorted(set(required_fields) - set(value)) if isinstance(value, dict) else list(required_fields)}


class SoftStallGuard:
    """Returns a nudge or empty string. No termination, process or timeout API."""
    def __init__(self, threshold=800000, min_growth=20000, consecutive=3, cooldown=5, max_fires=2):
        self.threshold, self.min_growth = threshold, min_growth
        self.consecutive, self.cooldown, self.max_fires = consecutive, cooldown, max_fires
        self.last_tokens = 0
        self.last_signature = None
        self.streak = self.fires = 0
        self.last_fire = -cooldown
        self.last_turn = -1

    def observe(self, output, cumulative_tokens, turn_idx, no_progress=False):
        if turn_idx <= self.last_turn:
            return ''
        self.last_turn = turn_idx
        lines = [x.strip().lower() for x in output.splitlines() if DIAGNOSTIC.search(x)]
        normalized = re.sub(r'\b(?:0x[0-9a-f]+|\d+)\b', '#', '\n'.join(lines[-3:]))
        signature = hashlib.sha256(normalized.encode()).hexdigest() if lines else None
        stalled = no_progress or (signature is not None and signature == self.last_signature)
        growth = cumulative_tokens - self.last_tokens
        self.streak = self.streak + 1 if stalled and growth >= self.min_growth else 0
        self.last_tokens, self.last_signature = cumulative_tokens, signature
        if (cumulative_tokens > self.threshold and self.streak >= self.consecutive
                and turn_idx - self.last_fire >= self.cooldown and self.fires < self.max_fires):
            self.fires += 1
            self.last_fire = turn_idx
            return ('Pause to reflect and compact: summarize confirmed facts, avoid repeating '
                    'the failing command, choose a different check, and verify exit criteria '
                    'before spending more turns. Continue with that plan.')
        return ''


class PrismTelemetry:
    def __init__(self, log_dir):
        self.path = Path(log_dir) / 'prism_telemetry.jsonl'
        self.write_errors = 0

    def record(self, pre_trunc_bytes, post_trunc_bytes, active_modules, soft_stall_fired, turn_idx):
        row = dict(pre_trunc_bytes=pre_trunc_bytes, post_trunc_bytes=post_trunc_bytes,
                   active_modules=list(active_modules), soft_stall_fired=bool(soft_stall_fired), turn_idx=turn_idx)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open('a', encoding='utf-8') as f:
                f.write(json.dumps(row, separators=(',', ':')) + '\n')
        except OSError:
            self.write_errors += 1  # Telemetry must never kill a trial or enter its prompt.


class PrismRuntime:
    def __init__(self, instruction, log_dir, previous=None):
        self.instruction = instruction
        self.contract = None
        self.pending_hint = ''
        self.telemetry = PrismTelemetry(log_dir)
        same_trial = previous is not None and previous.telemetry.path.resolve() == self.telemetry.path.resolve()
        self.guard = previous.guard if same_trial else SoftStallGuard()
        self.turn_offset = max(0, self.guard.last_turn) if same_trial else 0
        self.token_offset = self.guard.last_tokens if same_trial else 0
        if same_trial:
            self.guard.streak = 0
            self.guard.last_signature = None
        self.last_output_digest = None
        self.activate('')

    def activate(self, observation):
        if self.contract is None and evaluate_contract_predicate(self.instruction, observation):
            self.contract = FieldContract(self.instruction)
            self.pending_hint = build_conditional_contract_hint(self.instruction, observation)

    def take_hint(self):
        hint, self.pending_hint = self.pending_hint, ''
        return hint

    def limit(self, output, max_bytes, turn_idx):
        self.activate(output)  # Before truncation: do not lose triggers in omitted interior.
        result = conditional_limit_output(output, max_bytes)
        modules = ['prefix_only']
        if tail_diagnostic(output, max_bytes):
            modules.append('tail_diagnostic')
        if self.contract is not None:
            modules.append('contract')
        self.telemetry.record(len(output.encode()), len(result.encode()), modules, False, turn_idx)
        return result

    def after_turn(self, output, commands, cumulative_tokens, turn_idx):
        self.activate(output)
        parts = [self.take_hint()]
        if self.contract is not None:
            parts.append(self.contract.check(commands))
        digest = hashlib.sha256(output.encode()).hexdigest()
        nudge = self.guard.observe(output, cumulative_tokens + self.token_offset, turn_idx + self.turn_offset,
                                   no_progress=digest == self.last_output_digest)
        self.last_output_digest = digest
        if nudge:
            parts.append(nudge)
            self.telemetry.record(None, None, ['prefix_only', 'soft_stall'] +
                                  (['contract'] if self.contract is not None else []), True, turn_idx)
        return '\n\n'.join(p for p in parts if p)
