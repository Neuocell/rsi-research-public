import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from prototypes.prism_v2_evolve.causal_sim import CausalSIMStore,paired_flips,mean_reward
from prototypes.prism_v2_evolve.patch_to_guard import *
from prototypes.prism_v2_evolve.scope_portfolio import *
from prototypes.prism_v2_evolve.driver import Candidate,Evaluation,PrismV2Runner,run_prism_v2_loop
from scripts import run_prism_v2 as cli


class AttributionTests(unittest.TestCase):
    def test_flips_means_and_unknown(self):
        f=paired_flips({'a':[0,1],'b':1,'c':0,'missing':1},{'a':[1,1],'b':0,'c':0,'missing':None})
        self.assertEqual(f['T_plus'],['a']);self.assertEqual(f['T_minus'],['b'])
        self.assertEqual(f['churn_ratio'],1);self.assertEqual(f['unknown_tasks'],['missing'])
        self.assertIsNone(mean_reward({'rewards':[1,None]}))
        self.assertEqual(paired_flips({'x':1},{'x':0})['churn_ratio'],1)
        for v in (float('nan'),float('inf'),-1,True):
            with self.assertRaises(ValueError):mean_reward(v)

    def test_store_persistence_dedup_and_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'sim.jsonl';s=CausalSIMStore(path)
            kw=dict(round=1,variant='A',scope='conditional',trigger_condition='error tail',mechanism='retain diagnostics',inc_per_task={'a':0,'b':1},cand_per_task={'a':1,'b':0})
            s.record(**kw);s.record(**kw)
            self.assertEqual(len(s.entries),1)
            with self.assertRaises(ValueError):s.record(**dict(kw,outcome='different'))
            s.record(**dict(kw,variant='Ag',cand_per_task={'a':1,'b':1},narrowed_from='A',outcome='accepted'))
            loaded=CausalSIMStore(path);self.assertEqual(loaded.entries,s.entries)
            text=loaded.render_for_proposer()
            for word in ('Monotonic','Regression traps','Successful Patch-to-Guard','error tail',"['b']",'Ag'):
                self.assertIn(word,text)


class NarrowingTests(unittest.TestCase):
    def setUp(self):
        self.inc={'a':0,'b':0,'c':1,'s':1}
        self.cand={'a':1,'b':1,'c':0,'s':1}

    def test_should_narrow(self):
        self.assertEqual(should_narrow(self.inc,self.cand),dict(t_plus=['a','b'],t_minus=['c'],churn_ratio=0.5))
        self.assertIsNone(should_narrow(self.inc,self.inc))
        self.assertIsNone(should_narrow(self.inc,self.cand,min_gains=3))

    def test_brief_and_subset(self):
        brief=build_narrowing_brief('A','diff',['a','b'],['c'],[{'edit':'data'}])
        for word in ('pi_m(x, s_t)','KEEP','zero prompt','Never hardcode','SAME incumbent'):
            self.assertIn(word,brief)
        self.assertEqual(select_narrowed_subset(['a','b'],['c','c'],['b','s']),['c','a','b','s'])
        with self.assertRaises(ValueError):select_narrowed_subset([],['a','b'],max_tasks=1)

    def test_acceptance_and_lingering_new_unknown(self):
        self.assertTrue(is_narrowing_accepted(self.inc,{'a':1,'b':0,'c':1,'s':1},['a','b'],['c'])[0])
        for candidate in (self.cand,{'a':1,'b':1,'c':1,'s':0},{'a':1,'b':1}, {'a':1,'b':1,'c':None},self.inc):
            self.assertFalse(is_narrowing_accepted(self.inc,candidate,['a','b'],['c'])[0])


class PortfolioTests(unittest.TestCase):
    def test_reserved_scopes(self):
        slots=build_prism_slots(untried=['z','x'])
        self.assertEqual([s['scope'] for s in slots],['trunk','conditional','conditional','exploration'])
        self.assertEqual(slots[-1]['components'],['x','z'])
        self.assertIn('output_plumbing',slots[0]['components'])
        with self.assertRaises(ValueError):build_prism_slots(3)
        with self.assertRaises(ValueError):build_prism_slots(budget={'proposals_remaining':2})

    def test_ranking_and_trunk(self):
        rows={'noisy':dict(scope='conditional',dS_anchored=.06,dC_paired=0,t_minus=['lost']),
              'monotonic':dict(scope='trunk',dS_anchored=.05,dC_paired=0,t_minus=[])}
        self.assertEqual(rank_stage1_churn_aware(rows),['monotonic','noisy'])
        self.assertTrue(trunk_fast_track(rows['monotonic']))
        self.assertTrue(trunk_fast_track(dict(rows['monotonic'],dS_anchored=0,dC_paired=-10)))
        self.assertFalse(trunk_fast_track(dict(rows['monotonic'],paired_complete=False)))


class FakeBackend:
    """Deterministic package-interface fake; NOT a native RRSI API emulator."""
    def __init__(self,cfg):
        self.cfg=cfg;self.incumbent_commit='base';self.events=[]
        self.initial={t:0 if i<4 else 1 for i,t in enumerate(cfg['evolve_tasks'])}
        self.incumbent=self.result(self.initial,'base',2)
    def result(self,per,commit,k):
        return Evaluation(dict(per),{t:100 for t in per},len(per)*k,len(per)*100,1,
            dict(commit=commit,k=k,task_ids=list(per),model=self.cfg['model'],provider=self.cfg['provider'],environment=self.cfg['symmetric_env']))
    def sim_context(self):return 'native SIM'
    def propose(self,slot,*,base_commit,sim_context,brief):
        self.events.append(('propose',slot['variant'],base_commit,brief))
        return Candidate(slot['variant'],slot['scope'],'runtime state','mechanism',slot['variant']+' diff',[],base_commit,base_commit+'_'+slot['variant'])
    def fast_smoke(self,c):return True
    def review_calibrated(self,c):return True
    def offline_io_check(self,c):return True
    def stage1_subset(self,*,frontier,sentinel):return self.cfg['evolve_tasks'][:8]
    def evaluate(self,c,tasks,*,k):
        per={t:self.incumbent.per_task[t] for t in tasks}
        selected=self.cfg['evolve_tasks']
        for t in selected[:(3 if c.variant.startswith('B') else 1)]:
            if t in per:per[t]=1
        if c.variant=='B' and selected[7] in per:per[selected[7]]=0
        self.events.append(('evaluate',c.variant,list(tasks),k))
        return self.result(per,c.commit,k)
    def stage2_confirm_reuse(self,c,tasks,*,k,prior):
        self.events.append(('confirm',c.variant,prior.provenance['commit']))
        result=self.evaluate(c,tasks,k=k)
        result.attempts-=len(prior.per_task)
        return result
    def select_round(self,incumbent,candidates):
        scores={v:sum(e.per_task.values()) for v,e in candidates.items()}
        if not scores:return None
        winner=max(scores,key=scores.get)
        return winner if scores[winner]>sum(incumbent.per_task.values()) else None
    def accept(self,c,e):self.incumbent_commit=c.commit;self.incumbent=e
    def update_frontier(self,e):self.events.append(('frontier',))
    def heldout(self,name,tasks,*,k):
        self.events.append(('heldout',name));return self.result({t:1 for t in tasks},self.incumbent_commit,k)


class DriverTests(unittest.TestCase):
    def test_five_rounds_narrowing_and_final_ood(self):
        cfg=cli.frozen_config();backend=FakeBackend(cfg)
        with tempfile.TemporaryDirectory() as tmp:
            summary=run_prism_v2_loop(backend,cfg,tmp)
            self.assertEqual(len(summary['rounds']),5)
            self.assertEqual(backend.events[-1],('heldout','ood_tb21_32'))
            self.assertEqual(len(summary['ood']['per_task']),32)
            self.assertTrue(any(e[0]=='propose' and e[1]=='Bg' for e in backend.events))
            self.assertTrue(any(e[0]=='confirm' and e[1]=='Bg' for e in backend.events))
            rows=[json.loads(l) for l in (Path(tmp)/'prism_v2_metrics.jsonl').read_text().splitlines()]
            self.assertEqual(set(rows[0]['dimensions']),{'success','cost','churn','narrowing','compute'})
            self.assertTrue((Path(tmp)/'prism_v2_summary.json').is_file())
            with self.assertRaises(ValueError):PrismV2Runner(backend,cfg,tmp)

    def test_unknown_and_wrong_provenance_fail_closed(self):
        cfg=cli.frozen_config();b=FakeBackend(cfg)
        with tempfile.TemporaryDirectory() as tmp:
            r=PrismV2Runner(b,cfg,tmp)
            e=b.result({'a':1},'wrong',1)
            with self.assertRaises(ValueError):r._check_eval(e,['a'],'right',1)
            b.stage1_subset=lambda **kw:[cfg['ood_tasks'][0]]
            with self.assertRaises(ValueError):r._round_v2(1)

    def test_driver_dry_round_no_calls_or_writes(self):
        cfg=cli.frozen_config()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'nonexistent'
            r=PrismV2Runner(None,cfg,path)
            self.assertEqual(len(r._round_v2(1,dry_run=True)['slots']),4)
            self.assertFalse(path.exists())


class CLITests(unittest.TestCase):
    def test_dryrun(self):
        output=io.StringIO()
        with patch.object(cli.common,'git',side_effect=AssertionError('git')),contextlib.redirect_stdout(output):
            self.assertEqual(cli.main([]),0)
        cfg=json.loads(output.getvalue())
        self.assertEqual((len(cfg['evolve_tasks']),len(cfg['ood_tasks']),cfg['n'],cfg['T'],cfg['k']),(49,32,4,5,2))
        self.assertEqual(cfg['symmetric_env']['RRSI_PERSIST_MIRRORS'],'1')
        env=cli.build_runtime_env({'HTTPS_PROXY':'bad'})
        self.assertNotIn('HTTPS_PROXY',env);self.assertIn('UV_DEFAULT_INDEX',env)

    def test_plan_validation(self):
        path=cli.ROOT/'experiments/scaled_49evolve_32ood'/cli.EXP_ID/'plan.json'
        plan=cli.verify_plan(path,require_committed=False)
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/'plan.json';plan['n']=8;bad.write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError,'n'):cli.verify_plan(bad,require_committed=False)
        with patch.object(cli.common,'git',side_effect=['head',' M file']):
            with self.assertRaisesRegex(ValueError,'clean'):cli.verify_plan(path)

    def test_execution_preflight_guards(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        for platform,args in [('win32',['--execute','--plan','p']),('linux',['--execute'])]:
            with patch.object(cli.sys,'platform',platform),contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):cli.main(args)
        with patch.object(cli.sys,'platform','linux'),patch.object(cli,'verify_plan',side_effect=ValueError('mismatch')),patch.object(native,'execute_native') as execute:
            with self.assertRaisesRegex(ValueError,'mismatch'):cli.main(['--execute','--plan','p'])
            execute.assert_not_called()
        with patch.object(native.sys,'platform','linux'),patch.dict(native.os.environ,{},clear=True):
            with self.assertRaisesRegex(RuntimeError,'operator-supplied'):native.execute_native(cli.frozen_config())

    def test_execution_dispatches_only_after_plan_verification(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        with patch.object(cli.sys,'platform','linux'),patch.object(cli,'verify_plan',return_value={}) as check, \
             patch.object(cli.common,'git',return_value='release'),patch.object(native,'execute_native') as execute:
            self.assertEqual(cli.main(['--execute','--plan','plan.json']),0)
            check.assert_called_once()
            self.assertEqual(execute.call_args.args[0]['release_commit'],'release')


class NativeAdapterTests(unittest.TestCase):
    def test_env_models_commands(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        env=native.runtime_env({n:'bad' for n in ('http_proxy','https_proxy','all_proxy','HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')},Path('/candidate'))
        self.assertFalse(any(n.lower() in ('http_proxy','https_proxy','all_proxy') for n in env))
        self.assertEqual(env['RRSI_SEARCH_MODEL'],'openai/gpt-6-sol')
        self.assertEqual(env['RRSI_GUARD_ALLOW_RECLAIM'],'0')
        self.assertEqual(native.model_names('gpt-6-sol')['api'],'gpt-6-sol')
        for n in (4,2):
            cmd=native.launch_command(Path('/candidate'),Path('/runs'),'job',['a','b'],n=n)
            self.assertEqual(cmd[3:5],['1',str(n)])
            self.assertIn('UV_DEFAULT_INDEX='+native.PIP_INDEX,cmd)
        with self.assertRaises(ValueError):native.model_names('different')

    def test_conversion_matches_driver_provenance(self):
        from types import SimpleNamespace
        from prototypes.prism_v2_evolve import rrsi_backend as native
        cfg=cli.frozen_config();obj=object.__new__(native.NativeRRSIBackend);obj.config=cfg
        ev=SimpleNamespace(k=2,job='base',per_task={'a':SimpleNamespace(rewards=[1,0],missing=0,tokens=[12,None])})
        result=obj.convert(ev,'commit')
        with tempfile.TemporaryDirectory() as tmp:
            PrismV2Runner(None,cfg,tmp)._check_eval(result,['a'],'commit',2)
        self.assertEqual(result.tokens,{'a':12})
        cmd=native.build_harbor_cmd('/candidate','/runs','job',['a'],k=2,n=4)
        self.assertEqual(cmd[3:5],['2','4'])
        self.assertEqual(cmd[-2:],['--verifier-env','UV_DEFAULT_INDEX='+native.PIP_INDEX])

    def test_io_syntax_and_hard_truncation(self):
        from types import SimpleNamespace
        from prototypes.prism_v2_evolve import rrsi_backend as native
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);wt=root/'r1A';wt.mkdir()
            path=wt/'tmux_session.py'
            obj=object.__new__(native.NativeRRSIBackend)
            obj.t=1;obj.config={};obj.run=SimpleNamespace(wt_root=root)
            obj.domain=SimpleNamespace(harness_dir=lambda wt:wt)
            c=SimpleNamespace(variant='A',diff_text='+++ b/tmux_session.py')
            for code,want in [('def f(:',False),('def f(x): return x[:30]+x[-30:]',False),('def f(x): return x',True)]:
                path.write_text(code)
                self.assertEqual(obj.offline_io_check(c),want)

    def test_network_guard_keeps_frozen_concurrency(self):
        from types import SimpleNamespace
        from prototypes.prism_v2_evolve import rrsi_backend as native
        with patch.object(native.shutil,'disk_usage',return_value=SimpleNamespace(free=21*2**30)),patch.object(native.subprocess,'run',return_value=SimpleNamespace(stdout='bridge\n'*25)):
            with self.assertRaisesRegex(RuntimeError,'headroom'):native.network_capacity(4,wait_seconds=0)

    def test_task_isolation(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        cfg=cli.frozen_config();ev,ood=cfg['evolve_tasks'],cfg['ood_tasks']
        native.validate_task_scope(ev,ev,ood)
        native.validate_task_scope(ood,ev,ood,True)
        for ids,heldout in [(ood,False),(ev,True),([ev[0],ev[0]],False)]:
            with self.assertRaises(ValueError):native.validate_task_scope(ids,ev,ood,heldout)

    def test_exact_reference_sources_and_signatures(self):
        import ast
        from prototypes.prism_v2_evolve import rrsi_backend as native
        root=cli.ROOT/'_ref_699dd65'
        if not root.exists():self.skipTest('optional read-only reference removed by operator')
        manifest=native.verify_native_sources(root)
        for name,entry in manifest.items():
            if not name.endswith('.py'):continue
            tree=ast.parse((root/name).read_text(encoding='utf-8-sig'))
            actual={}
            for node in tree.body:
                if isinstance(node,ast.FunctionDef):actual[node.name]=ast.dump(node.args,include_attributes=False)
                elif isinstance(node,ast.ClassDef):
                    for f in node.body:
                        if isinstance(f,ast.FunctionDef):actual[node.name+'.'+f.name]=ast.dump(f.args,include_attributes=False)
            self.assertEqual(actual,entry['signatures'])
        script=(root/'domains/coding/scripts/run_eval.sh').read_text()
        for text in ('EXTRA+=("$1")','"${EXTRA[@]}"','-n "$N_CONCURRENT"'):
            self.assertIn(text,script)

    def test_slot_reuse_native_scoring_and_repairs(self):
        # Load the exact native functions/classes by AST without importing optional
        # provider dependencies or writing bytecode into the reference directory.
        import ast,sys,types
        from prototypes.prism_v2_evolve import rrsi_backend as native
        ref=cli.ROOT/'_ref_699dd65'
        if not ref.exists():self.skipTest('optional reference removed')
        evaluate_mod=types.ModuleType('rrsi.evaluate')
        with patch.dict(sys.modules,{'rrsi.evaluate':evaluate_mod}):
            exec(compile((ref/'rrsi/evaluate.py').read_text(),'<native evaluate>','exec'),evaluate_mod.__dict__)
            source=(ref/'domains/coding/adapter.py').read_text()
            tree=ast.parse(source)
            wanted={'_load_result','_reward','_tokens','infra_failure','_verifier_hit_agent_dpkg_lock'}
            nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in wanted]
            import re
            ns=dict(Path=Path,json=json,re=re,_INFRA_EXC=re.compile('docker|image',re.I),_AGENT_DPKG_LOCK='Could not get lock /var/lib/dpkg/lock-frontend')
            exec(compile(ast.Module(body=nodes,type_ignores=[]),'<native helpers>','exec'),ns)
            adapter=types.ModuleType('domains.coding.adapter')
            adapter.__dict__.update(ns)
            with patch.dict(sys.modules,{'domains.coding.adapter':adapter}):
                cfg=cli.frozen_config()
                obj=object.__new__(native.PrismDomainMixin)
                obj.config=cfg;obj._tasks=cfg['evolve_tasks'];obj._ood=cfg['ood_tasks'];obj.heldout_mode=False;obj.last_evidence={}
                launches=[]
                with tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp);ids=cfg['evolve_tasks'][:3]
                    def batch(wt,runs,job,tasks,n):
                        launches.append((job,list(tasks),n))
                        for task in tasks:
                            td=runs/'jobs'/job/(task+'__trial');td.mkdir(parents=True)
                            data=dict(task_name=task,verifier_result={'rewards':{'reward':1}},agent_result={'n_input_tokens':10,'n_output_tokens':2})
                            if task==ids[0] and not job.endswith('_repair'):
                                data['exception_info']={'exception_type':'RuntimeError','exception_message':'docker failed'}
                            (td/'result.json').write_text(json.dumps(data))
                        return dict(wall_sec=1)
                    obj._batch=batch
                    # Windows sandbox cannot create symlinks: copy fixture files instead.
                    def fixture_link(dst,target,target_is_directory=False):
                        import shutil
                        shutil.copytree(target,dst)
                    with patch.object(native,'git',return_value='candidate'),patch.object(Path,'symlink_to',fixture_link):
                        obj.run(root,root,'cand',ids[:2],1)
                        first=len(launches)
                        obj.run(root,root,'cand',ids,2)
                        count=len(launches)
                        obj.run(root,root,'cand',ids,2)
                    self.assertEqual(count,len(launches))
                    self.assertEqual([x for x in launches[first:] if x[0].startswith('cand_slot0')][0][1],[ids[2]])
                    self.assertTrue(any(x[2]==2 for x in launches))
                    per,extra=obj.score(root,'cand',ids,2)
                    ev=evaluate_mod.aggregate('cand',2,per,extra)
                    self.assertEqual((ev.S,ev.n_expected,ev.missing),(1.0,6,0))
                    self.assertEqual(ev.C,12)

    def test_cached_stage1_costs_do_not_absorb_stage2(self):
        import sys,types
        from unittest.mock import Mock
        from prototypes.prism_v2_evolve import rrsi_backend as native
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);vdir=root/'a';vdir.mkdir()
            (vdir/'eval_k1.json').write_text('{}')
            (vdir/'eval_k2.json').write_text('{}')
            old=dict(attempts=2,total_tokens=20,wall_sec=3,wall_complete=True)
            native.atomic(vdir/'measured_k1.json',old)
            ev=types.SimpleNamespace(per_task={'task':None},missing=0,S=1,C=10)
            module=types.ModuleType('rrsi.evaluate')
            module.evaluate=Mock(side_effect=AssertionError('must reuse saved evaluation'))
            module.EvalResult=types.SimpleNamespace(load=lambda path:ev)
            obj=object.__new__(native.PrismV2Backend)
            obj.rdir=root;obj.t=1;obj.native_evals={}
            obj.run=types.SimpleNamespace(wt_root=root,runs=root)
            obj.native_candidates={'a':types.SimpleNamespace(ev=None)}
            obj.convert=lambda *args:types.SimpleNamespace(provenance={})
            cand=types.SimpleNamespace(variant='a',commit='abc')
            with patch.dict(sys.modules,{'rrsi.evaluate':module}),patch.object(native,'git',return_value='abc'), \
                 patch.object(native,'job_costs',return_value=dict(attempts=5,total_tokens=70,wall_sec=9,wall_complete=True)):
                first=obj._evaluate(cand,['task'],1)
                second=obj._evaluate(cand,['task'],2)
                again=obj._evaluate(cand,['task'],1)
            self.assertEqual((first.attempts,first.total_tokens,again.total_tokens),(2,20,20))
            self.assertEqual((second.attempts,second.total_tokens,second.wall_sec),(3,50,6))
            self.assertEqual(native.read(vdir/'measured_k1.json'),old)

    def test_non_infra_reward_none_scores_zero_not_missing(self):
        import sys,types
        from dataclasses import dataclass
        from prototypes.prism_v2_evolve import rrsi_backend as native
        @dataclass
        class _TR:
            rewards:list;tokens:list;missing:int;extra:dict
        eval_mod=types.ModuleType('rrsi.evaluate');eval_mod.TaskResult=_TR
        adapter_mod=types.ModuleType('domains.coding.adapter')
        adapter_mod._load_result=lambda td:json.loads((td/'result.json').read_text()) if (td/'result.json').exists() else None
        adapter_mod._reward=lambda r:((r.get('verifier_result') or {}).get('rewards') or {}).get('reward')
        adapter_mod._tokens=lambda r:None if r.get('exception_info') else 100
        adapter_mod.infra_failure=lambda r,td:(r.get('exception_info') or {}).get('exception_type')=='RuntimeError'
        obj=object.__new__(native.PrismDomainMixin)
        with tempfile.TemporaryDirectory() as tmp:
            runs=Path(tmp)
            for name,payload in [
                ('t1__slot0',{'exception_info':{'exception_type':'VerifierTimeoutError'}}),
                ('t1__slot1',{'verifier_result':{'rewards':{'reward':1.0}}}),
                ('t2__slot0',{'exception_info':{'exception_type':'RuntimeError'}}),
                ('t2__slot1',{'verifier_result':{'rewards':{'reward':1.0}}}),
            ]:
                td=runs/'jobs/base'/name;td.mkdir(parents=True)
                (td/'result.json').write_text(json.dumps(payload))
            with patch.dict(sys.modules,{'rrsi.evaluate':eval_mod,'domains.coding.adapter':adapter_mod}):
                per,extra=obj.score(runs,'base',['t1','t2'],2)
        self.assertEqual((per['t1'].rewards,per['t1'].missing),([0.0,1.0],0))
        self.assertEqual((per['t2'].rewards,per['t2'].missing),([0.0,1.0],1))
        self.assertEqual(extra['total_passes'],2)

    def test_resume_driver_uses_completed_rounds(self):
        cfg=cli.frozen_config();backend=FakeBackend(cfg)
        with tempfile.TemporaryDirectory() as tmp:
            first=run_prism_v2_loop(backend,cfg,tmp)
            backend.completed_rounds=[{'round':r['round'],'metrics':r} for r in first['rounds']]
            before=sum(x[0]=='propose' for x in backend.events)
            second=run_prism_v2_loop(backend,cfg,tmp)
            self.assertEqual(len(second['rounds']),5)
            self.assertEqual(sum(x[0]=='propose' for x in backend.events),before)



if __name__=='__main__':unittest.main()


class ReasoningProvenanceTests(unittest.TestCase):
    def test_effort_commands_and_frozen_plan(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        from scripts import run_routea_clean as route
        builders=[lambda effort:native.build_harbor_cmd('/work','/runs','job',['a'],reasoning_effort=effort),
                  lambda effort:route.build_launch_cmd('job','terminal-bench/terminal-bench-2-1',['a'],4,
                                                       Path('/work'),Path('/runs'),reasoning_effort=effort)]
        for build in builders:
            self.assertNotIn('--agent-kwarg',build(None))
            cmd=build('medium');self.assertEqual(cmd[cmd.index('--agent-kwarg')+1],'reasoning_effort=medium')
            with self.assertRaisesRegex(ValueError,'reasoning_effort'):build('xhigh')
        path=cli.ROOT/'experiments/scaled_49evolve_32ood'/cli.EXP_ID/'plan.json'
        plan=cli.verify_plan(path,require_committed=False)
        self.assertEqual(cli.frozen_config(),{k:plan[k] for k in cli.frozen_config()})
        self.assertNotIn('reasoning_effort',cli.frozen_config())
        self.assertEqual(cli.frozen_config('medium')['reasoning_effort'],'medium')

    def test_search_environment(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        key='RRSI_SEARCH_REASONING_EFFORT'
        self.assertEqual(native.runtime_env({key:'low'},'/work')[key],'low')
        self.assertEqual(native.runtime_env({},'/work',config={key:'high'})[key],'high')
        self.assertEqual(native.runtime_env({key:'low'},'/work',config={'search_reasoning_effort':'medium'})[key],'medium')
        self.assertNotIn(key,native.runtime_env({key:'low'},'/work',config={'search_reasoning_effort':None}))
        with self.assertRaisesRegex(ValueError,'reasoning_effort'):native.runtime_env({key:'invalid'},'/work')

    def test_usage_client_injection_and_observed_provenance(self):
        import os
        import sys
        from types import SimpleNamespace as NS
        from unittest.mock import Mock
        from prototypes.prism_v2_evolve import rrsi_backend as native
        usage=NS(completion_tokens_details=NS(reasoning_tokens=10),model_dump=lambda:{'completion_tokens':15})
        response=NS(model='gpt-6.1-sol',usage=usage)
        original=Mock(return_value=response)
        client=NS(chat=NS(completions=NS(create=original)))
        llm=NS(_clients={})
        modules={'httpx':NS(Client=Mock()),'openai':NS(OpenAI=Mock(return_value=client)),
                 'rrsi':NS(llm=llm)}
        env={'OPENAI_API_KEY':'test-placeholder','OPENAI_BASE_URL':'https://example.invalid',
             'RRSI_SEARCH_REASONING_EFFORT':'medium'}
        with tempfile.TemporaryDirectory() as tmp,patch.dict(sys.modules,modules),patch.dict(os.environ,env,clear=True):
            wrapped=native.install_usage_client(tmp)
            self.assertIs(wrapped.chat.completions.create(model='openai/gpt-6-sol'),response)
            self.assertEqual(original.call_args.kwargs['reasoning_effort'],'medium')
            wrapped.chat.completions.create(model='alias',reasoning_effort='high')
            self.assertEqual(original.call_args.kwargs['reasoning_effort'],'high')
            del os.environ['RRSI_SEARCH_REASONING_EFFORT']
            original.return_value=NS()
            wrapped.chat.completions.create(model='alias')
            self.assertNotIn('reasoning_effort',original.call_args.kwargs)
            rows=[json.loads(line) for line in (Path(tmp)/'search_usage.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows),3)
            for key,value in dict(model_requested='openai/gpt-6-sol',model_returned='gpt-6.1-sol',
                                  reasoning_effort='medium',reasoning_tokens=10).items():
                self.assertEqual(rows[0][key],value)
            self.assertIsNone(rows[2]['model_returned']);self.assertIsNone(rows[2]['reasoning_tokens'])
            os.environ['RRSI_SEARCH_REASONING_EFFORT']='invalid'
            with self.assertRaisesRegex(ValueError,'reasoning_effort'):wrapped.chat.completions.create(model='alias')
            self.assertEqual(original.call_count,3)

    def test_select_healthy_mirrors_failover_and_pip_index(self):
        from prototypes.prism_v2_evolve import rrsi_backend as native
        self.assertNotIn('mirrors.aliyun.com',native.APT_MIRROR_CANDIDATES)
        seen_apt=[];seen_pip=[]
        def fake_apt(host,timeout=5.0):
            seen_apt.append(host)
            return host=='mirrors.163.com'
        def fake_pip(url,timeout=5.0):
            seen_pip.append(url)
            return 'pypi.tuna.tsinghua.edu.cn' in url
        apt,pip=native.select_healthy_mirrors(apt_probe=fake_apt,pip_probe=fake_pip)
        self.assertEqual(apt,'mirrors.163.com')
        self.assertEqual(pip,'https://pypi.tuna.tsinghua.edu.cn/simple')
        self.assertEqual(seen_apt[:2],['mirrors.ustc.edu.cn','mirrors.163.com'])
        self.assertTrue(any('mirrors.aliyun.com' in u for u in seen_pip))
        cmd=native.build_harbor_cmd('/wt','/runs','j1',['t1'],1,4,pip_index=pip)
        self.assertIn('UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple',cmd)
