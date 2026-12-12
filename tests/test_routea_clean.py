import ast
import asyncio
import json
from pathlib import Path
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from prototypes.prism_v1_harness import apply_overlay as overlay
from scripts import run_routea_clean as route

class RouteATests(unittest.TestCase):
    def test_env_only_exact_logic_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'pkg'
            shutil.copytree(Path('tests/fixtures/prism_699dd65'),target)
            before={p.name:p.read_bytes() for p in target.iterdir()}
            self.assertEqual(overlay.apply_overlay(target,check=True,env_only=True),['tmux_session.py'])
            self.assertEqual(before,{p.name:p.read_bytes() for p in target.iterdir()})
            overlay.apply_overlay(target,env_only=True)
            after={p.name:p.read_bytes() for p in target.iterdir()}
            self.assertEqual([n for n in before if before[n]!=after[n]],['tmux_session.py'])
            self.assertFalse((target/'prism_modules.py').exists())
            self.assertNotIn('prefix_only_find_new_content',after['tmux_session.py'].decode())
            overlay.apply_overlay(target,env_only=True)
            self.assertEqual(after,{p.name:p.read_bytes() for p in target.iterdir()})

    def test_persistent_validation_and_default(self):
        with patch.dict('os.environ',{},clear=True):
            self.assertEqual(overlay._persistent_mirror_command(),'')
        with patch.dict('os.environ',route.ENV,clear=True):
            command=overlay._persistent_mirror_command()
            self.assertIn('/etc/pip.conf',command)
            self.assertIn('index-url = '+route.PIP,command)
            self.assertNotIn('prism_restore || prism_status=1',command)
            self.assertIn('prism_restore || exit 1',command)
        for bad in ('http://host/path','https://host/','https://host/path;bad','https://user@host/path'):
            with patch.dict('os.environ',dict(route.ENV,RRSI_PIP_MIRROR=bad)):
                self.assertEqual(overlay._persistent_pip_command(),'')

    def test_preinstalled_tools_still_configured(self):
        source=Path('prototypes/prism_v1_harness/anchors/tmux_session.py').read_text()
        patched=overlay.transform('tmux_session.py',source,env_only=True)
        node=next(n for n in ast.walk(ast.parse(patched)) if isinstance(n,ast.AsyncFunctionDef) and n.name=='_install_recording_tools')
        ns={'_persistent_mirror_command':lambda:'configure-mirrors'}
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<test>','exec'),ns)
        calls=[]
        async def execute(**kw):
            calls.append(kw['command']);return SimpleNamespace(return_code=0)
        obj=SimpleNamespace(environment=SimpleNamespace(exec=execute),_remote_asciinema_recording_path=None,_logger=SimpleNamespace(debug=lambda *a:None))
        asyncio.run(ns['_install_recording_tools'](obj))
        self.assertEqual(calls,['configure-mirrors','tmux -V'])

    def test_runner_dryrun_and_settings(self):
        with patch.object(route.subprocess,'run',side_effect=AssertionError('subprocess')):
            self.assertEqual(route.main([]),0)
        env=route.build_runtime_env({n:'proxy' for n in ('http_proxy','https_proxy','all_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')},Path('/w'),Path('/r'))
        self.assertFalse(any(n.lower() in ('http_proxy','https_proxy','all_proxy') for n in env))
        for k,v in route.ENV.items():self.assertEqual(env[k],v)
        for dataset in (route.TB41,'terminal-bench/terminal-bench-2-1'):
            cmd=route.build_launch_cmd('job',dataset,['task'],4,Path('/w'),Path('/o'))
            self.assertEqual(cmd[3:5],['1','4'])
            self.assertIn('UV_DEFAULT_INDEX='+route.PIP,cmd)
            if dataset==route.TB41:self.assertEqual(cmd[cmd.index('--agent-timeout-multiplier')+1],'0.125')
            else:self.assertNotIn('--agent-timeout-multiplier',cmd)
        self.assertEqual([len(v) for v in route.task_sets().values()],[32,30,13])
