import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('replay', Path(__file__).resolve().parents[1]/'scripts/counterfactual_io_replay.py')
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)


class ReplayTests(unittest.TestCase):
    def test_budget_and_unicode(self):
        for p, expected in zip(r.POLICIES, (10000, 6000, 9500, 10000, 10000)):
            output, kept, active = r.truncate('x'*20000, p)
            self.assertEqual(kept, expected)
            self.assertIn('interior bytes omitted', output)
            self.assertFalse(active)
            for text in ('', 'x'*10000, '界'*3333):
                self.assertEqual(r.truncate(text, p)[0], text)
            output, kept, _ = r.truncate('界'*5000, p)
            self.assertNotIn('\ufffd', output)
            self.assertLessEqual(kept, expected)

    def test_exact_base_bug_and_anchor_trap(self):
        self.assertEqual(r.find_new('abc\ndef', 'abc\ndef\nnew', r.POLICIES[0]), '\ndef\nnew')
        for p in (r.POLICIES[1], r.POLICIES[2], r.POLICIES[4]):
            self.assertEqual(r.find_new('abc\ndef', 'abc\ndef\nnew', p), '\nnew')
            self.assertIsNone(r.find_new('prompt', 'new error\nprompt\nnew', p))
        self.assertEqual(r.find_new('prompt', 'new error\nprompt\nnew', r.POLICIES[3]), '\nnew')
        self.assertIsNone(r.find_new('  ', 'new', r.POLICIES[3]))
        self.assertEqual(r.find_new(None, 'new', r.POLICIES[0]), 'new')

    def test_conditional_guard(self):
        p = r.POLICIES[4]
        for pattern in ('Traceback (most recent call last):', 'compiler error:', 'FAILED test_a', 'exit status 1'):
            text = 'x'*12000+'\n'+pattern
            self.assertTrue(r.conditional(text))
            self.assertEqual(r.truncate(text, p)[1], 9500)
        self.assertFalse(r.conditional('error: short'))
        self.assertFalse(r.conditional('error: old\n'+'x'*20000))
        self.assertTrue(r.conditional('界'*4000+'\nerror: utf8'))

    def test_retention_offsets_not_duplicate_substring(self):
        text = 'header\n'+'x'*7993+'\nerror: critical\n'+'z'*5999
        stats = r.new_stats(); r.observe(stats, text)
        self.assertEqual(stats[r.POLICIES[0]]['tail_all_retained_turns'], 0)
        self.assertEqual(stats[r.POLICIES[2]]['tail_all_retained_turns'], 1)
        self.assertEqual(stats[r.POLICIES[1]]['kept_bytes'], 6000)

    def test_runaway(self):
        def steps(error=True, cost=50000):
            return [dict(source='agent', metrics=dict(prompt_tokens=cost+i*1000, completion_tokens=10),
                         observation={'results':[{'content':'error: stalled 123' if error else 'success'}]}) for i in range(25)]
        self.assertTrue(r.runaway(steps())['flagged'])
        self.assertFalse(r.runaway(steps(False))['flagged'])
        self.assertFalse(r.runaway(steps(cost=10))['flagged'])
        self.assertFalse(r.runaway([{'source':'agent'}]*12)['flagged'])
        self.assertEqual(r.runaway([{'source':'agent'}])['missing_token_turns'], 1)

    def test_transition_oracle(self):
        result = r.replay_transitions(r.transition_cases())
        self.assertGreater(result[r.POLICIES[3]]['spurious_anchor_drops'], 0)
        self.assertEqual(result[r.POLICIES[2]]['spurious_anchor_drops'], 0)
        self.assertGreater(result[r.POLICIES[0]]['remaining_duplicate_bytes'], 0)

    def test_fixture_schema_and_no_raw_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative in r.GROUPS.values():
                trial = root/'runs_scaled'/relative/'fixture__123'
                (trial/'agent').mkdir(parents=True)
                (trial/'agent/trajectory.json').write_text(json.dumps({'steps':[{'source':'agent',
                    'observation':{'results':[{'content':'New Terminal Output:\nPRIVATE_FIXTURE_TEXT'}]},
                    'metrics':{'prompt_tokens':123,'completion_tokens':4}}],
                    'final_metrics':{'total_prompt_tokens':123,'total_completion_tokens':4}}))
                (trial/'result.json').write_text(json.dumps({'verifier_result':{'rewards':{'reward':1}}}))
            result = r.run(root, audit=False)
            encoded = json.dumps(result, allow_nan=False)
            self.assertNotIn('PRIVATE_FIXTURE_TEXT', encoded)
            self.assertEqual(result['schema_version'], 1)
            self.assertEqual(result['api_calls'], 0)
            self.assertEqual(result['groups']['evolve_base']['inventory']['terminal_observations'], 1)
            self.assertIsNone(result['tmux']['real_false_truncation_rate'])
            self.assertIsNone(result['groups']['heldout_base']['runaway']['precision'])


if __name__ == '__main__':
    unittest.main()
