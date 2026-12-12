import ast
import asyncio
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from prototypes.prism_v1_harness import prism_modules as p
from prototypes.prism_v1_harness.apply_overlay import apply_overlay, BASE_HASHES, _wrap_apt_mirror_command
from scripts import counterfactual_io_replay as replay
from scripts import run_stage1b_poc as runner

FIXTURE = Path(__file__).parent / 'fixtures/prism_699dd65'


class PrismTests(unittest.TestCase):
    def test_prefix(self):
        self.assertEqual(p.prefix_only_find_new_content('old\n\n', 'old\nnew'), '\nnew')
        self.assertIsNone(p.prefix_only_find_new_content(None, 'new'))
        self.assertEqual(p.prefix_only_find_new_content('', 'new'), 'new')

    def test_duplicate_safety(self):
        for previous, current in [('prompt', 'error\nprompt\nnew'), ('a\nb', 'b\nnew'), ('a', 'xaaa')]:
            self.assertIsNone(p.prefix_only_find_new_content(previous, current))

    def test_replay_equivalence(self):
        for _, old, new, _, _ in replay.transition_cases():
            self.assertEqual(p.prefix_only_find_new_content(old, new), replay.find_new(old, new, 'r2A_final_c92c6d6'))
        self.assertEqual(p.DIAGNOSTIC.pattern, replay.DIAGNOSTIC.pattern)
        for output in ['a'*10001, 'error'+'a'*20000, 'a'*11000+'Traceback', '界'*4000+'exit code 1']:
            self.assertEqual(p.tail_diagnostic(output), replay.conditional(output))

    def test_short_unchanged(self):
        for text in ['', 'error', 'a'*10000, '界'*3000]:
            self.assertEqual(p.conditional_limit_output(text), text)
            self.assertFalse(p.tail_diagnostic(text))

    def test_long_nonerror_symmetric(self):
        out = p.conditional_limit_output('H'*10000+'T'*10000)
        self.assertFalse(p.tail_diagnostic('H'*10000+'T'*10000))
        self.assertLessEqual(len(out.encode()), 10000)
        self.assertLessEqual(abs(out.count('H')-out.count('T')), 1)

    def test_long_error_tail(self):
        text = 'H'*10000+'T'*10000+'\nAssertionError'
        out = p.conditional_limit_output(text)
        self.assertTrue(p.tail_diagnostic(text))
        self.assertTrue(out.startswith('H'*3000))
        self.assertTrue(out.endswith(text[-6500:]))
        self.assertLessEqual(len(out.encode()), 10000)

    def test_utf8_and_budget(self):
        for budget in [128, 129, 999, 10000]:
            for c in ['界', '🙂', 'é', 'a']:
                for suffix in ['', '\nerror: failed']:
                    out = p.conditional_limit_output(c*20000+suffix, budget)
                    self.assertLessEqual(len(out.encode()), budget)
                    self.assertNotIn('\ufffd', out)
        with self.assertRaises(ValueError):
            p.conditional_limit_output('abc', 0)

    def test_contract_dormant(self):
        for text in ['torch-tensor-parallelism', 'Implement tensor parallelism for torch tensors', 'Write a shell script and check exit status', 'List files using bash']:
            self.assertFalse(p.evaluate_contract_predicate(text))
            self.assertEqual(p.build_conditional_contract_hint(text), '')

    def test_contract_positive(self):
        for text in ['protobuf', 'JSON schema', 'schema validation', 'serialization', 'API contract', 'contract verification', 'Stan MCMC sampling', 'MCMC with CmdStan']:
            self.assertTrue(p.evaluate_contract_predicate(text), text)
            self.assertTrue(p.evaluate_contract_predicate('', text), text)
            self.assertTrue(p.build_conditional_contract_hint('', text))

    def test_no_benchmark_names_in_module(self):
        source = Path(p.__file__).read_text(encoding='utf-8-sig')
        for _, _, tasks in runner.task_sets():
            for task in tasks:
                self.assertNotIn(task, source)

    def test_field_contract(self):
        tool = p.FieldContract('protobuf message Request with a name (string) and an age (integer) returns a reply (string)')
        self.assertEqual(tool.check('message Request { string unrelated = 1; }'), '')
        self.assertIn('age', tool.check('message Request { string name = 1; }'))
        self.assertEqual(tool.check('message Request { string name = 1; }'), '')
        complete = p.FieldContract('message Request with a name (string)')
        self.assertEqual(complete.check('message Request { string name = 1; }'), '')

    def test_structured_inspection(self):
        self.assertEqual(p.FieldContract.inspect_json('{"a":1}', ['a','b'])['missing_fields'], ['b'])
        self.assertFalse(p.FieldContract.inspect_json('{')['valid_json'])

    def test_stall_cooldown_cap(self):
        g = p.SoftStallGuard()
        fired = [i for i in range(1,20) if g.observe('error: same 42', 800000+i*30000, i)]
        self.assertEqual(fired, [4, 9])
        self.assertEqual(g.fires, 2)
        self.assertEqual(g.observe('error: same', 2000000, 19), '')

    def test_stall_progress_low_growth(self):
        for tokens in [1000, 30000]:
            g = p.SoftStallGuard()
            for i in range(1,15):
                self.assertEqual(g.observe('successful progress '+str(i), i*tokens, i), '')
        g = p.SoftStallGuard()
        for i in range(1,15):
            self.assertEqual(g.observe('error repeated', 900000+i, i), '')

    def test_no_progress_nudge(self):
        g = p.SoftStallGuard()
        self.assertEqual(g.observe('', 810000, 1, True), '')
        self.assertEqual(g.observe('', 850000, 2, True), '')
        self.assertIn('Continue', g.observe('', 890000, 3, True))

    def test_runtime_telemetry_and_live_activation(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = p.PrismRuntime('Write a shell script', tmp)
            self.assertIsNone(r.contract)
            self.assertEqual(r.take_hint(), '')
            self.assertEqual(r.after_turn('ok', 'ls', 100, 1), '')
            raw = 'a'*6000+' protobuf '+'b'*10000
            r.limit(raw, 10000, 2)
            self.assertIsNotNone(r.contract)
            self.assertIn('Contract check', r.after_turn('ok', '', 200, 2))
            self.assertEqual(r.after_turn('new', '', 300, 3), '')
            rows = [json.loads(x) for x in r.telemetry.path.read_text().splitlines()]
            self.assertEqual(rows[0]['pre_trunc_bytes'], len(raw))
            self.assertLessEqual(rows[0]['post_trunc_bytes'], 10000)
            self.assertEqual(set(rows[0]), {'pre_trunc_bytes','post_trunc_bytes','active_modules','soft_stall_fired','turn_idx'})
            self.assertNotIn(raw, r.telemetry.path.read_text())

    def test_multistep_trial_preserves_fire_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            runtime = p.PrismRuntime('shell', tmp)
            for turn in range(1, 15):
                runtime.after_turn('error repeated', '', 800000+turn*30000, turn)
            self.assertEqual(runtime.guard.fires, 2)
            next_run = p.PrismRuntime('shell', tmp, previous=runtime)
            for turn in range(1, 15):
                self.assertEqual(next_run.after_turn('error repeated', '', turn*30000, turn), '')
            self.assertEqual(next_run.guard.fires, 2)
            other_trial = p.PrismRuntime('shell', Path(tmp)/'other', previous=next_run)
            self.assertEqual(other_trial.guard.fires, 0)

    def test_telemetry_io_failure_nonfatal(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp)/'file'; f.write_text('x')
            t = p.PrismTelemetry(f)
            t.record(1,1,[],False,0)
            self.assertEqual(t.write_errors, 1)


class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)/'harbor_terminus2'
        shutil.copytree(FIXTURE, self.root)

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}

    def test_exact_fixture_dryrun_idempotent(self):
        for name, digest in BASE_HASHES.items():
            self.assertEqual(hashlib.sha256((self.root/name).read_bytes()).hexdigest(), digest)
        before = self.snapshot()
        apply_overlay(self.root, check=True)
        self.assertEqual(self.snapshot(), before)
        apply_overlay(self.root)
        after = self.snapshot()
        apply_overlay(self.root)
        self.assertEqual(self.snapshot(), after)
        apply_overlay(self.root, check=True)
        for f in self.root.glob('*.py'):
            compile(f.read_text(), str(f), 'exec')
        self.assertEqual(before['__init__.py'], after['__init__.py'])

    def test_drift_rejected_before_any_writes(self):
        f = self.root/'terminus_2.py'; f.write_text(f.read_text()+'\n# drift\n')
        before = self.snapshot()
        with self.assertRaises(ValueError): apply_overlay(self.root)
        self.assertEqual(before, self.snapshot())

    def test_partial_overlay_and_module_drift(self):
        apply_overlay(self.root)
        shutil.copyfile(FIXTURE/'tmux_session.py', self.root/'tmux_session.py')
        apply_overlay(self.root)
        (self.root/'prism_modules.py').write_text('# wrong')
        with self.assertRaises(ValueError): apply_overlay(self.root)


    def test_mirror_shell_restore_and_fallback(self):
        git = shutil.which('git')
        bash = Path(git).parent.parent/'bin/bash.exe' if git else Path('missing')
        shell = str(bash) if bash.is_file() else shutil.which('sh')
        if not shell:
            self.skipTest('POSIX shell unavailable for container-command fixture')
        probe = subprocess.run([shell, '-c', 'exit 0'], capture_output=True, timeout=10)
        if probe.returncode:
            self.skipTest('POSIX shell cannot start in this environment')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            apt=root/'apt'; apt.mkdir()
            sources=apt/'sources.list'
            nested=apt/'sources.list.d'; nested.mkdir()
            deb822=nested/'debian.sources'
            original=b'deb https://deb.debian.org/debian stable main\n'
            other=b'URIs: http://security.ubuntu.com/ubuntu\n'
            for fail in (False,True):
                sources.write_bytes(original); deb822.write_bytes(other)
                marker=root/'attempts'
                if marker.exists(): marker.unlink()
                # First attempt sees mirror; fallback must see original sources.
                command = ('echo attempt >> attempts; '
                           'if grep -q mirrors.ustc.edu.cn ./apt/sources.list; then '
                           + ('exit 7' if fail else 'exit 0') + '; '
                           'else grep -q deb.debian.org ./apt/sources.list; fi')
                with patch.dict('os.environ',{'RRSI_APT_MIRROR':'mirrors.ustc.edu.cn'}):
                    wrapped=_wrap_apt_mirror_command(command,'apt-get')
                wrapped=wrapped.replace('/etc/apt','./apt')
                result=subprocess.run([shell,'-c',wrapped],cwd=tmp,capture_output=True,text=True,timeout=20)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(sources.read_bytes(),original)
                self.assertEqual(deb822.read_bytes(),other)
                self.assertEqual(len(marker.read_text().splitlines()),2 if fail else 1)
            # Absent paths remain absent even if an installer creates them and fails.
            shutil.rmtree(nested); sources.unlink()
            with patch.dict('os.environ',{'RRSI_APT_MIRROR':'mirrors.ustc.edu.cn'}):
                wrapped=_wrap_apt_mirror_command('mkdir -p ./apt/sources.list.d; echo new > ./apt/sources.list; exit 9','apt-get')
            result=subprocess.run([shell,'-c',wrapped.replace('/etc/apt','./apt')],cwd=tmp,capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,9)
            self.assertFalse(sources.exists())
            self.assertFalse(nested.exists())

    def test_apt_mirror_command_wrapper(self):
        command = 'DEBIAN_FRONTEND=noninteractive apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y tmux'
        for mirror in ('mirrors.ustc.edu.cn', 'mirror.example-2.org'):
            with patch.dict('os.environ', {'RRSI_APT_MIRROR': mirror}):
                wrapped = _wrap_apt_mirror_command(command, 'apt-get')
            self.assertNotEqual(wrapped, command)
            for required in ('mktemp -d', 'trap prism_cleanup EXIT', 'cp -a', 'prism_restore',
                             'rm -rf -- "$prism_backup"', 'sh -c '+repr(command),
                             'deb|security)\\.debian\\.org', 'archive|security)\\.ubuntu\\.com',
                             'http://'+mirror, 'apt-get update'):
                self.assertIn(required, wrapped)
            self.assertLess(wrapped.index('prism_restore || exit 1'), wrapped.rindex('sh -c'))
        for mirror in ('', 'bad/path', 'https://host', 'host:80', 'space host'):
            with patch.dict('os.environ', {'RRSI_APT_MIRROR': mirror}):
                self.assertEqual(_wrap_apt_mirror_command(command, 'apt-get'), command)
        with patch.dict('os.environ', {'RRSI_APT_MIRROR': 'mirrors.ustc.edu.cn'}):
            for manager in (None, 'dnf', 'apt'):
                self.assertEqual(_wrap_apt_mirror_command(command, manager), command)
        with patch.dict('os.environ', {}, clear=True):
            self.assertEqual(_wrap_apt_mirror_command(command, 'apt-get'), command)

    def test_patched_real_methods(self):
        apply_overlay(self.root)
        ns = dict(prefix_only_find_new_content=p.prefix_only_find_new_content, conditional_limit_output=p.conditional_limit_output)
        patched_tmux = (self.root/'tmux_session.py').read_text()
        self.assertIn('def _wrap_apt_mirror_command(', patched_tmux)
        self.assertIn('install_command = _wrap_apt_mirror_command(', patched_tmux)
        for file, method in [('tmux_session.py','_find_new_content'),('terminus_2.py','_limit_output_length')]:
            tree = ast.parse((self.root/file).read_text())
            node = next(n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==method)
            exec(compile(ast.Module(body=[node],type_ignores=[]), '<patched>', 'exec'), ns)
        self.assertEqual(asyncio.run(ns['_find_new_content'](SimpleNamespace(_previous_buffer='abc'), 'abcnew')), 'new')
        runtime = p.PrismRuntime('protobuf', self.root/'logs')
        obj = SimpleNamespace(_prism=runtime, _n_episodes=1)
        text = 'x'*20000+'error'
        self.assertEqual(ns['_limit_output_length'](obj,text), p.conditional_limit_output(text))
        source = (self.root/'terminus_2.py').read_text()
        self.assertIn('self._prism = PrismRuntime(instruction, self.logs_dir,', source)
        self.assertLess(source.index('prism_notice ='), source.index('# Record the step in trajectory'))
        self.assertIn('chat.total_input_tokens + chat.total_output_tokens', source)


    def test_real_run_initial_prompt_and_reset(self):
        apply_overlay(self.root)
        source = (self.root/'terminus_2.py').read_text(encoding='utf-8')
        node = next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.AsyncFunctionDef) and n.name=='run')
        node.decorator_list = []
        ns = dict(PrismRuntime=p.PrismRuntime, Chat=lambda *a,**kw: SimpleNamespace(),
                  datetime=__import__('datetime').datetime, timezone=__import__('datetime').timezone)
        exec(compile('from __future__ import annotations\n'+ast.unparse(node), '<real-run>', 'exec'),ns)
        class InitialPromptCaptured(Exception): pass
        class Agent:
            logs_dir = self.root/'logs'
            _llm = None
            _interleaved_thinking = False
            mcp_servers = []
            _prompt_template = '{instruction}\n{terminal_state}'
            def _reset_per_run_state(self):
                self._n_episodes=0; self._trajectory_steps=[]
            def _limit_output_length(self, text):
                return self._prism.limit(text,10000,0)
            async def _build_skills_section(self, env): return ''
        async def output(): return 'ready'
        agent=Agent(); agent._session=SimpleNamespace(get_incremental_output=output)
        captured=[]
        def step(**kw):
            captured.append(kw['message'])
            raise InitialPromptCaptured()
        ns['Step']=step
        for instruction in ['Implement tensor parallelism', 'Validate protobuf schema', 'Write a shell script']:
            with self.assertRaises(InitialPromptCaptured):
                asyncio.run(ns['run'](agent,instruction,None,SimpleNamespace()))
            if 'protobuf' in instruction:
                self.assertIn('Contract check:',captured[-1])
            else:
                self.assertEqual(captured[-1],instruction+'\nready')
                self.assertIsNone(agent._prism.contract)


class RunnerTests(unittest.TestCase):
    def test_default_no_subprocess(self):
        with patch.object(runner.subprocess, 'run', side_effect=AssertionError('side effect')):
            self.assertEqual(runner.main([]), 0)

    def test_runtime_env_strips_proxies_and_mirror_default(self):
        names=('http_proxy','https_proxy','all_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')
        base={name:'http://proxy.invalid:1234' for name in names}
        base.update({'KEEP_ME':'yes','OPENAI_API_KEY':'placeholder'})
        env=runner.build_runtime_env(base,Path('/worktree'),Path('/repo'))
        for name in names: self.assertNotIn(name,env)
        self.assertEqual(env['RRSI_APT_MIRROR'],'mirrors.ustc.edu.cn')
        self.assertEqual(env['KEEP_ME'],'yes')
        self.assertEqual(env['OPENAI_API_KEY'],'placeholder')
        explicit=dict(base,RRSI_APT_MIRROR='')
        self.assertEqual(runner.build_runtime_env(explicit,Path('/w'),Path('/r'))['RRSI_APT_MIRROR'],'')

    def test_timeout_multiplier_dataset_specific(self):
        _, tb21, tasks=runner.task_sets()[0]
        cmd=runner.build_launch_cmd('job',tb21,tasks[:1],8,Path('/worktree'),Path('/out'))
        self.assertNotIn('--agent-timeout-multiplier',cmd)
        _, tb41, tasks=runner.task_sets()[1]
        cmd=runner.build_launch_cmd('job',tb41,tasks[:1],8,Path('/worktree'),Path('/out'))
        idx=cmd.index('--agent-timeout-multiplier')
        self.assertEqual(cmd[idx+1],'0.0625')

    def test_frozen_denominators(self):
        self.assertEqual([len(t) for _,_,t in runner.task_sets()], [32,30])

    def test_adaptive(self):
        with patch.object(runner.shutil,'disk_usage',return_value=SimpleNamespace(free=60*2**30)):
            with patch.object(runner,'capture',return_value='\n'.join('net' for _ in range(25))):
                self.assertEqual(runner.adaptive_concurrency(),3)
                self.assertEqual(runner.adaptive_concurrency(2),2)
            with patch.object(runner,'capture',return_value='\n'.join('net' for _ in range(28))):
                with self.assertRaises(RuntimeError): runner.adaptive_concurrency()

    def test_grading_repair_keeps_denominator(self):
        helpers = dict(infra_failure=lambda r,t: r.get('infra',False), _reward=lambda r:r.get('reward'), _tokens=lambda r:r.get('tokens'))
        with tempfile.TemporaryDirectory() as tmp:
            base,repair=Path(tmp)/'base',Path(tmp)/'repair'
            for folder,task,data in [(base,'a',dict(reward=1,tokens=100)),(base,'b',dict(infra=True)),(repair,'b',dict(reward=0,tokens=200))]:
                d=folder/(task+'__id');d.mkdir(parents=True)
                (d/'result.json').write_text(json.dumps(dict(task_name=task,**data)))
            initial=runner.grade([base],['a','b','c'],helpers)
            self.assertEqual(initial['repair_tasks'],['b'])
            final=runner.grade([base,repair],['a','b','c'],helpers)
            self.assertEqual((final['pass_count'],final['total_trials'],final['missing'],final['token_n']),(1,3,1,2))
            self.assertEqual(final['C'],150)
            self.assertIsNone(final['per_task']['c']['reward'])


if __name__ == '__main__':
    unittest.main()
