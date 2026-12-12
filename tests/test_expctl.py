import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC=importlib.util.spec_from_file_location('expctl',Path(__file__).resolve().parents[1]/'scripts/expctl.py')
e=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(e)

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='rrsi-test-')
        self.root=Path(self.temp.name)
        (self.root/'.gitignore').write_text('.env*\n!.env.example\n__pycache__/\n',encoding='utf-8')
        e.create(self.root,e.TRACKS[0],'test','Test','Vanilla','model')
        self.path=self.root/'experiments'/e.TRACKS[0]/'test'
    def tearDown(self): self.temp.cleanup()
    def build(self):
        for n,c in e.generated(self.root).items(): e.atomic(self.root/'results'/n,c)
    def test_provenance_validation_and_scaffolding(self):
        p=e.read(self.path/'plan.json'); r=e.read(self.path/'run_record.json')
        for obj in (p,r):
            self.assertIsNone(obj['reasoning_effort'])
            self.assertIsNone(obj['search_reasoning_effort'])
            self.assertEqual(obj['model_requested'],'model')
            self.assertIsNone(obj['model_returned'])
            self.assertEqual(obj['sampling_params'],dict(temperature=None,top_p=None,seed=None))
            for effort in (None,)+e.PROVENANCE_REASONING_EFFORTS:
                obj.update(reasoning_effort=effort,search_reasoning_effort=effort,
                           model_returned='gpt-6.1-sol',sampling_params={'temperature':None})
                e.validate(p,r,e.TRACKS[0],'test')
            for key,value in [('reasoning_effort','ultra'),('search_reasoning_effort','bad'),
                              ('reasoning_effort',[]),('model_returned',3),
                              ('model_requested',False),('sampling_params',[])]:
                old=obj[key];obj[key]=value
                with self.assertRaisesRegex(ValueError,key):e.validate(p,r,e.TRACKS[0],'test')
                obj[key]=old
        notes=(self.path/'notes.md').read_text(encoding='utf-8')
        self.assertIn('reasoning_effort',notes);self.assertIn('model_returned',notes)
        self.assertEqual(e.main(['--root',str(self.root),'new-exp','--track',e.TRACKS[0],
                               '--exp-id','cli_test','--title','Test','--arm','Base','--model','alias']),0)
        self.assertEqual(e.read(self.path.parent/'cli_test/plan.json')['model_requested'],'alias')

    def test_create_duplicate_and_traversal(self):
        with self.assertRaises(ValueError): e.create(self.root,e.TRACKS[0],'test','x','x','x')
        with self.assertRaises(ValueError): e.create(self.root,e.TRACKS[0],'../bad','x','x','x')
    def test_register_idempotent_and_overwrite(self):
        r=e.read(self.path/'run_record.json'); r['status']='completed'
        self.assertEqual(e.register(self.root,e.TRACKS[0],'test',r),'registered')
        self.assertEqual(e.register(self.root,e.TRACKS[0],'test',r),'unchanged')
        r['status']='amended'
        with self.assertRaises(ValueError): e.register(self.root,e.TRACKS[0],'test',r)
        self.assertEqual(e.register(self.root,e.TRACKS[0],'test',r,True),'registered')
    def test_schema_isolation_and_metric(self):
        p=e.read(self.path/'plan.json'); r=e.read(self.path/'run_record.json')
        r['track']=e.TRACKS[1]
        with self.assertRaises(ValueError): e.validate(p,r,e.TRACKS[0],'test')
        r['track']=e.TRACKS[0]; r['baseline']=dict(S=.8,C=20,pass_count=1,total_trials=2)
        with self.assertRaises(ValueError): e.validate(p,r,e.TRACKS[0],'test')
    def test_deterministic_and_freshness(self):
        self.assertEqual(e.generated(self.root),e.generated(self.root))
        self.build(); e.verify(self.root)
        (self.root/'results/summary_overview.md').write_text('manual edit',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'stale/edited'): e.verify(self.root)
    def test_missing_notes(self):
        (self.path/'notes.md').write_text('',encoding='utf-8')
        with self.assertRaises(ValueError): e.records(self.root)
    def test_secrets_ignored_and_untracked(self):
        fake='sk-'+'A'*20
        (self.root/'.env.local').write_text(fake,encoding='utf-8')
        e.scan(self.root)
        (self.root/'leak.txt').write_text(fake,encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'secret pattern'): e.scan(self.root)
        with self.assertRaises(ValueError): e.atomic(self.root/'blocked.txt',fake)
    def test_staged_scan_if_git_available(self):
        p=subprocess.run(['git','init','-b','main',str(self.root)],capture_output=True)
        if p.returncode: self.skipTest('Git initialization denied by environment')
        (self.root/'tracked.txt').write_text('safe',encoding='utf-8')
        subprocess.run(['git','-C',str(self.root),'add','tracked.txt'],check=True,capture_output=True)
        self.assertEqual(e.scan(self.root,staged=True),1)
        (self.root/'tracked.txt').write_text('sk-'+'B'*20,encoding='utf-8')
        subprocess.run(['git','-C',str(self.root),'add','tracked.txt'],check=True,capture_output=True)
        (self.root/'tracked.txt').write_text('safe working copy',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'secret pattern'): e.scan(self.root,staged=True)
    def test_ood_denominator(self):
        p=e.read(self.path/'plan.json'); r=e.read(self.path/'run_record.json')
        r['ood_eval']=dict(status='completed',task_count=32,k=1,baseline=dict(S=.5,C=1,pass_count=8,total_trials=16),best=dict(S=.5,C=1,pass_count=8,total_trials=16))
        with self.assertRaisesRegex(ValueError,'OOD denominator'): e.validate(p,r,e.TRACKS[0],'test')
    def test_extra_generated_file(self):
        self.build()
        (self.root/'results/manual.md').write_text('not generated',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'unexpected generated'): e.verify(self.root)

if __name__=='__main__': unittest.main()
