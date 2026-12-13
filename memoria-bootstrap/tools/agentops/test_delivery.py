import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
import subprocess
import workflow
import session
import route

ROOT=Path(__file__).resolve().parents[3]
P=workflow.PLANNING

def write(path,d):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(d),encoding='utf-8')

class DeliveryTest(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup)
        self.root=Path(td.name)/'repo';self.root.mkdir()
        self.state=Path(td.name)/'state'
        self.plan=self.root/(P+'research-delivery-plan.json')
        write(self.root/(P+'current-work.json'),{'status':'completed','increment':{'id':'r1-istoreco-human-review-20261213'},'verification':{'result':'passed'},'next_action':{'mode':'recalculate'},'session_notes':['preserve']})
        plan=json.loads((ROOT/(P+'research-delivery-plan.json')).read_bytes());goal=plan.pop('development_objective')
        write(self.plan,plan)
        for path in [workflow.CONTRACTS,workflow.REGISTRY]+[f'memoria-sources/{layer}/{sid}.yaml' for layer in workflow.LAYERS for sid in ('memorie_locali','atlante_stragi','storia_memoria_bo')]:
            target=self.root/path;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,target)
        self.proposal=workflow.run(self.root)
        goal['proposal_sha256']=self.proposal['proposal_sha256'];plan['development_objective']=goal;write(self.plan,plan)
        self.goal=goal
    def mutate(self,**kwargs):
        p=json.loads(self.plan.read_bytes());p['development_objective'].update(kwargs);write(self.plan,p)
    def test_goal_bound(self):
        self.assertEqual(workflow.delivery_goal(self.root,self.proposal),self.goal)
        self.mutate(proposal_sha256='wrong')
        with self.assertRaisesRegex(ValueError,'does not bind'):workflow.delivery_goal(self.root,self.proposal)
    def test_no_live_permission_or_model_escalation(self):
        for values in ({'authorized':False},{'authorization':'live'},{'model':'gpt-6.2-sol'}):
            self.mutate(**{**self.goal,**values})
            with self.assertRaises(ValueError):workflow.delivery_goal(self.root,self.proposal)
    def test_claim_no_retry_and_lock(self):
        lock,attempt=workflow.claim_delivery(self.state,self.goal,False,'one')
        with self.assertRaises(FileExistsError):workflow.claim_delivery(self.state,self.goal,True,'two')
        lock.unlink()
        with self.assertRaisesRegex(ValueError,'no automatic retry'):workflow.claim_delivery(self.state,self.goal,False,'two')
        lock2,attempt2=workflow.claim_delivery(self.state,self.goal,True,'two')
        self.assertTrue(attempt.exists());self.assertNotEqual(attempt,attempt2);lock2.unlink()
    def test_check_no_llm(self):
        with patch.object(session.route,'repo_root',return_value=self.root),patch.object(session,'state_root',return_value=self.state),patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected model')),patch.object(workflow,'verify_delivery',side_effect=AssertionError('unexpected tests')):
            self.assertEqual(session.main(['check','--repo-root',str(self.root)]),0)
        self.assertFalse(self.state.exists())
    def test_existing_pass_no_llm(self):
        with patch.object(session.route,'repo_root',return_value=self.root),patch.object(session,'state_root',return_value=self.state),patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected model')),patch.object(workflow,'verify_delivery',return_value={'passed':True}):
            self.assertEqual(session.main(['start','--repo-root',str(self.root)]),0)
    def test_verify_no_test_no_command(self):
        with patch('subprocess.run',side_effect=AssertionError('unexpected command')):
            self.assertFalse(workflow.verify_delivery(self.root,self.proposal,self.goal,Path('memoria'))['passed'])
    def test_verify_tests_and_preview(self):
        test=self.root/self.goal['test_path'];test.parent.mkdir(parents=True);test.write_text('# fixture')
        okay=SimpleNamespace(returncode=0)
        preview={'network_authorized':False,'execution_ready':False,'query_count':7,'source_count':3}
        with patch('subprocess.run',side_effect=[okay,okay,okay,SimpleNamespace(returncode=0,stdout=json.dumps(preview).encode())]) as r:
            self.assertTrue(workflow.verify_delivery(self.root,self.proposal,self.goal,Path('memoria'))['passed']);self.assertEqual(r.call_count,4)
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=1)) as r:
            self.assertFalse(workflow.verify_delivery(self.root,self.proposal,self.goal,Path('memoria'))['passed']);self.assertEqual(r.call_count,1)
        preview['network_authorized']=True
        with patch('subprocess.run',side_effect=[okay,okay,okay,SimpleNamespace(returncode=0,stdout=json.dumps(preview).encode())]):
            self.assertFalse(workflow.verify_delivery(self.root,self.proposal,self.goal,Path('memoria'))['passed'])
    def test_fixed_default(self):
        self.assertEqual(route.classify('Implementa una integrazione con test')['model_requested'],'gpt-6-luna')
        self.assertEqual(route.classify('Riprendi la roadmap Research First')['model_requested'],None)
        with self.assertRaises(ValueError):route.classify('Implementa','standard')
        self.assertEqual(route.classify('Implementa','standard','explicit reason')['model_requested'],'gpt-6.2-sol')
    def test_automatic_exec_gate_and_receipt(self):
        mon=MagicMock();mon.data={};mon.path=self.state/'status.json'
        help_out=b'--model --sandbox --config workspace-write'
        with patch.object(session.route,'repo_root',return_value=self.root),patch.object(session,'state_root',return_value=self.state),patch.object(session,'preflight',return_value={'repo':'ok'}) as pre,patch.object(session.route,'codex_command',return_value=['codex']),patch.object(session,'launcher',return_value=Path('memoria')),patch.object(workflow,'verify_delivery',side_effect=[{'passed':False},{'passed':True}]),patch.object(session,'Monitor',return_value=mon) as m,patch.object(session,'print_status'),patch.object(session.time,'sleep'),patch.object(session.subprocess,'run',side_effect=[SimpleNamespace(returncode=0,stdout=help_out,stderr=b''),SimpleNamespace(returncode=0)]) as run:
            self.assertEqual(session.main(['start','--repo-root',str(self.root)]),0)
            self.assertEqual(pre.call_args.args[2],'development')
            self.assertEqual(m.call_args.args[-3:],('delivery','gpt-6-luna','low'))
            args=run.call_args.args[0];self.assertEqual(args[:2],['codex','exec']);self.assertIn('gpt-6-luna',args);self.assertIn('workspace-write',args)
            self.assertIn(self.goal['id'],args[-1])
        receipt=workflow.delivery_status(self.state,self.goal);self.assertEqual(receipt['last_attempt']['status'],'verified');self.assertFalse(receipt['active_lock'])
    def test_failed_attempt_not_retried(self):
        lock,attempt=workflow.claim_delivery(self.state,self.goal,False,'one');lock.unlink()
        with patch.object(session.route,'repo_root',return_value=self.root),patch.object(session,'state_root',return_value=self.state),patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected retry')),patch.object(workflow,'verify_delivery',return_value={'passed':False}):
            self.assertEqual(session.main(['start','--repo-root',str(self.root)]),2)

if __name__=='__main__':unittest.main(verbosity=2)
