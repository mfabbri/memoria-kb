import json
from pathlib import Path
import shutil
import tempfile
import unittest
import os
from datetime import datetime, timezone
from unittest.mock import patch
import workflow
import diagnosis
import session

ROOT=Path(__file__).resolve().parents[3]
P=workflow.PLANNING

def write_json(path,d):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(d),encoding='utf-8')

class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        write_json(self.root/(P+'current-work.json'),{'status':'completed','increment':{'id':'r1-istoreco-human-review-20261213'},'verification':{'result':'passed'},'next_action':{'mode':'recalculate'},'session_notes':[{'old':'preserve'}]})
        write_json(self.root/(P+'research-delivery-plan.json'),{'kind':'research_delivery_priority','status':'proposed_not_selected','default_mode':'research','authorization_granted':False,'canonical_apply_allowed':False,'next_candidate':'R2','candidates':[{'id':'R2','state':'not_selected'}]})
        for path in [workflow.CONTRACTS,workflow.REGISTRY]+[f'memoria-sources/{layer}/{sid}.yaml' for layer in workflow.LAYERS for sid in ('memorie_locali','atlante_stragi','storia_memoria_bo')]:
            target=self.root/path
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/path,target)
        self.artifact=self.root/(P+'r2b-campaign-plan.json')

    def mutate(self,path,fn):
        d=json.loads(path.read_text(encoding='utf-8-sig'));fn(d);write_json(path,d)

    def test_check_read_only(self):
        r=workflow.run(self.root,check=True)
        self.assertEqual(r['workflow_status'],'ready_to_prepare_offline');self.assertFalse(self.artifact.exists());self.assertEqual(r['model_invocations'],0)

    def test_create_and_idempotent(self):
        planner=self.root/(P+'current-work.json');original=planner.read_bytes()
        r=workflow.run(self.root); data=self.artifact.read_bytes();self.assertEqual(r['query_count'],7)
        plan=json.loads(data);self.assertFalse(plan['network_authorized']);self.assertFalse(plan['execution_ready']);self.assertEqual(len(plan['input_normalized_text_sha256']),14)
        self.assertEqual(workflow.run(self.root)['workflow_status'],'proposal_validated_live_blocked');self.assertEqual(data,self.artifact.read_bytes());self.assertEqual(original,planner.read_bytes())

    def test_selected_or_failed_stops(self):
        p=self.root/(P+'current-work.json')
        for status in ('selected','in_progress','blocked'):
            self.mutate(p,lambda d:d.update(status=status))
            with self.assertRaises(ValueError):workflow.run(self.root)
        self.assertFalse(self.artifact.exists())

    def test_unknown_candidate_no_fallback(self):
        self.mutate(self.root/(P+'research-delivery-plan.json'),lambda d:d.update(next_candidate='R3',candidates=[{'id':'R3','state':'not_selected'}]))
        with self.assertRaisesRegex(ValueError,'no unique'):workflow.run(self.root)

    def test_authorized_or_canonical_stops(self):
        p=self.root/(P+'research-delivery-plan.json')
        for flag in ('authorization_granted','canonical_apply_allowed'):
            self.mutate(p,lambda d:d.update({flag:True}))
            with self.assertRaises(ValueError):workflow.run(self.root)
            self.mutate(p,lambda d:d.update({flag:False}))

    def test_budget_not_expanded(self):
        self.mutate(self.root/workflow.CONTRACTS,lambda d:d['tasks'][0]['budget'].update(http_attempts_total=61))
        with self.assertRaisesRegex(ValueError,'budget'):workflow.run(self.root)

    def test_invalid_query_field(self):
        self.mutate(self.root/workflow.CONTRACTS,lambda d:d['tasks'][0]['sources'][0]['queries'][0]['fields'].update(fake='1'))
        with self.assertRaisesRegex(ValueError,'query field'):workflow.run(self.root)

    def test_drift_no_overwrite(self):
        workflow.run(self.root); self.mutate(self.artifact,lambda d:d.update(network_authorized=True)); old=self.artifact.read_bytes()
        with self.assertRaisesRegex(ValueError,'differs'):workflow.run(self.root)
        self.assertEqual(old,self.artifact.read_bytes())

    def test_crlf_normalized(self):
        workflow.run(self.root);p=self.root/workflow.REGISTRY;p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
        self.assertEqual(workflow.run(self.root)['workflow_status'],'proposal_validated_live_blocked')

    def test_missing_layer(self):
        (self.root/'memoria-sources/source_detail_logic/atlante_stragi.yaml').unlink()
        with self.assertRaises(FileNotFoundError):workflow.run(self.root)

    def test_output_path_traversal(self):
        self.mutate(self.root/workflow.CONTRACTS,lambda d:d['tasks'][0].update(artifact=P+'../escape.json'))
        with self.assertRaises(ValueError):workflow.run(self.root)

    def test_default_session_no_codex_or_data_preflight(self):
        with patch.object(session.route,'repo_root',return_value=self.root), patch.object(session,'preflight',side_effect=AssertionError('unexpected preflight')), patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected Codex')):
            self.assertEqual(session.main(['start','--repo-root',str(self.root)]),0)
        self.assertTrue(self.artifact.exists())

    def test_legacy_startup_route_no_codex(self):
        r=session.route.classify('Riprendi la roadmap Research First')
        self.assertIsNone(r['model_requested'])
        with patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected Codex')):
            self.assertIn('start',session.route.command_for(r,'',self.root))

    def test_explicit_task_prompt_not_generic(self):
        with self.assertRaises(ValueError):session.build_prompt('r','research','economy','',self.root)
        self.assertIn('Obiettivo: task concreto',session.build_prompt('r','research','economy','task concreto',self.root))

    def test_default_check_no_codex_or_writes(self):
        with patch.object(session.route,'repo_root',return_value=self.root), patch.object(session,'preflight',side_effect=AssertionError('unexpected preflight')), patch.object(session.route,'codex_command',side_effect=AssertionError('unexpected Codex')):
            self.assertEqual(session.main(['check','--repo-root',str(self.root)]),0)
        self.assertFalse(self.artifact.exists())

class DiagnosticTest(unittest.TestCase):
    def test_first_and_later(self):
        def count(i,c,o):return {'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':i,'cached_input_tokens':c,'output_tokens':o}}}}
        events=[count(0,0,0),count(20000,10000,200),{'type':'response_item','payload':{'type':'function_call_output','output':'secret should never appear'}},count(50000,30000,500),count(50000,30000,500)]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'rollout.jsonl';p.write_text(''.join(json.dumps(e)+'\n' for e in events),encoding='utf-8'); r=diagnosis.measure(p)
            self.assertEqual(r['first_observed_usage']['noncached'],10000);self.assertEqual(r['after_first_observation']['noncached'],10000);self.assertEqual(r['tool_outputs'],1);self.assertNotIn('secret',json.dumps(r))
            with p.open('a') as f:f.write(json.dumps(count(1,0,0))+'\n')
            with self.assertRaises(ValueError):diagnosis.measure(p)

    def test_exact_status_and_log_reconcile(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'repo';root.mkdir();state=Path(td)/'state';logs=Path(td)/'logs';logs.mkdir()
            stamp=datetime.now(timezone.utc).isoformat();rid='r1';sid='s1'
            events=[{'type':'session_meta','payload':{'id':sid,'timestamp':stamp,'cwd':str(root),'source':'cli'}}, {'type':'event_msg','payload':{'type':'user_message','message':'MMR_AGENTOPS_RUN='+rid}}, {'type':'event_msg','payload':{'type':'token_count','info':{'total_token_usage':{'input_tokens':100,'cached_input_tokens':30,'output_tokens':7}}}}]
            log=logs/'exact.jsonl';log.write_text(''.join(json.dumps(e)+'\n' for e in events),encoding='utf-8')
            record={'run_id':rid,'session_id':sid,'started_at':stamp,'phase':'exited','attribution':'exact_user_marker','budget':{'parent':{'input_tokens':100,'cached_input_tokens':30,'output_tokens':7}}}
            write_json(state/rid/'status.json',record)
            result=diagnosis.recent(root,state,logs,session.contains_launch);self.assertEqual(result['sessions'][0]['status'],'reconciled')
            shutil.copyfile(log,logs/'ambiguous.jsonl')
            self.assertEqual(diagnosis.recent(root,state,logs,session.contains_launch)['sessions'][0]['status'],'unavailable')

if __name__=='__main__':unittest.main()
