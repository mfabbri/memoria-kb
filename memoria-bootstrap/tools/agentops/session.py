#!/usr/bin/env python3
"""One interactive Codex launch, exact fresh-session correlation and local audit."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone

import budget
import observed
import route
import workflow
import diagnosis

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATA = r'P:\Comune\Me.Mo.Ri.a'
TIERS = {'economy': 'economy', 'standard': 'standard', 'expert': 'expert'}
MAX_PREFIX = 4 * 1024 * 1024
PROMPT = '''Applica AGENTS.md. Esegui il task esplicito, non riselezionare la roadmap. CLI memoria per archivistica; non simulare review, approval o apply. Leggi solo target e contratti necessari. Nessuna rete o acquisizione implicita. Consegna artefatto verificabile/test o blocker specifico. Audit fuori LLM, nessun worker Economy; checkpoint cooperativo.'''


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, obj):
    fd, name = tempfile.mkstemp(prefix='.status-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=True, indent=2)
            f.write('\n')
        # Windows readers may briefly prevent replacement; retry only on local status IO.
        for attempt in range(3):
            try:
                os.replace(name, path)
                break
            except PermissionError:
                if attempt == 2:
                    raise
                time.sleep(.05)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def state_root(root):
    home = Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local/state')
    key = hashlib.sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()[:16]
    path = (home/'MeMoRiA'/'AgentOps'/key).resolve()
    if path.is_relative_to(root):
        raise ValueError('audit directory must be outside repository')
    return path


def launcher(root):
    paths = [root/'memoria-engine/.venv/Scripts/memoria.exe', root/'memoria-engine/.venv/bin/memoria']
    return next((p for p in paths if p.is_file()), None)


def preflight(root, data, mode, required=(), *, check_cli=True):
    route.repo_root(root)
    result = {'repo': 'ok', 'mode': mode, 'cli': 'not_checked', 'data_root': 'not_checked', 'catalog': 'not_checked', 'required_files': []}
    cli = launcher(root)
    if not cli:
        raise ValueError('launcher memoria missing in memoria-engine/.venv; repair product installation, no Python module fallback')
    if check_cli:
        p = subprocess.run([str(cli), '--help'], cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        if p.returncode:
            raise ValueError(f'memoria --help failed (exit {p.returncode}); repair launcher first')
    result['cli'] = 'ok'
    if mode == 'research' or required:
        data = data.resolve(strict=True)
        if data.is_relative_to(root):
            raise ValueError('data root must be outside repository')
        # Read-only access checks, no domain parsing and no write probes.
        with os.scandir(data/'risultati'/'runs') as it:
            next(it, None)
        result['data_root'] = 'readable'
        with (data/'database'/'evidence.sqlite').open('rb') as f:
            if f.read(16) != b'SQLite format 3\x00':
                raise ValueError('catalog is not a readable SQLite file')
        result['catalog'] = 'readable_header_only'
        for name in required:
            rel = Path(name)
            if rel.is_absolute() or rel.drive or '..' in rel.parts:
                raise ValueError('required file must be relative to data root')
            p = (data/rel).resolve(strict=True)
            if not p.is_relative_to(data):
                raise ValueError('required file escapes data root')
            with p.open('rb') as f:
                if not f.read(1):
                    raise ValueError(f'required file is empty: {name}')
            result['required_files'].append({'path':name,'readable':True})
    result['native'] = route.check_native(root)
    result['scope'] = 'ordinary terminal only; no Codex sandbox or historical validation'
    return result


def build_prompt(run_id, mode, tier, task, data):
    workers = {'economy':'zero worker; se serve Sol/Astra, termina e proponi escalation motivata',
               'standard':'normalmente zero worker, massimo uno per lavoro indipendente sostanziale',
               'expert':'massimo due worker indipendenti, niente ricorsione'}[tier]
    if not task.strip():
        raise ValueError('LLM requires an explicit concrete task; use deterministic resume')
    objective = task
    return (f'MMR_AGENTOPS_RUN={run_id}\n{PROMPT}\nModalita: {mode}; tier {tier}; {workers}.\n'
            f'Data root: {data}\nObiettivo: {objective}')


def contains_launch(path, marker):
    """Only a user-message event can establish attribution; never match a tool result.
    Stop at a bounded prefix. Unsupported logs remain unattributed.
    """
    try:
        with path.open('rb') as f:
            consumed = 0
            while consumed < MAX_PREFIX:
                line = f.readline(MAX_PREFIX - consumed + 1)
                if not line or not line.endswith(b'\n') or len(line) > MAX_PREFIX-consumed:
                    return False
                consumed += len(line)
                try:
                    e = json.loads(line)
                    if not isinstance(e, dict):
                        continue
                    p = e.get('payload') or {}
                    if not isinstance(p, dict):
                        continue
                    texts = []
                    if e.get('type') == 'event_msg' and p.get('type') == 'user_message':
                        texts = [p.get('message')]
                    elif e.get('type') == 'response_item' and p.get('type') == 'message' and p.get('role') == 'user':
                        texts = [c.get('text') for c in p.get('content', []) if isinstance(c, dict) and c.get('type') in ('input_text','text')]
                    if any(isinstance(t,str) and t.splitlines() and t.splitlines()[0] == marker for t in texts):
                        return True
                except (ValueError,TypeError,AttributeError):
                    continue
    except OSError:
        pass
    return False


def matching(sessions, root, launched, marker):
    matches = []
    for path in budget.files(sessions, launched.timestamp()-2):
        m = budget.metadata(path)
        started = budget.utc(m.get('started')) if m else None
        if (not m or m['parent'] or not started or started.timestamp() < launched.timestamp()-2 or
            not isinstance(m.get('cwd'), str) or Path(m['cwd']).resolve() != root):
            continue
        if contains_launch(path, marker):
            matches.append(path)
    return matches


class Monitor:
    def __init__(self, path, root, sessions, launched, run_id, tier, model, effort):
        self.path, self.root, self.sessions, self.launched = path, root, sessions, launched
        self.marker = f'MMR_AGENTOPS_RUN={run_id}'
        self.run_id = run_id
        self.data = {'schema_version':1,'run_id':run_id,'started_at':launched.isoformat(),
                     'phase':'running','tier':tier,'model_requested':model,'effort_requested':effort,
                     'model_observation':{'status':'unavailable','models':[]},'attribution':'waiting_for_exact_session',
                     'session_id':None,'budget':None,'exit_code':None,'checkpoint_seen':False,
                     'coverage':'best effort local logs; no quota inference or forced stop'}
        self.state = None
        self.readers = {}
        self.notified = set()
        self.stop = threading.Event()
        self.error = None

    def write(self):
        self.data['updated_at'] = now()
        atomic_json(self.path,self.data)

    def sample(self, final=False):
        # Reconfirm ambiguity at close; do not attach to unrelated recent sessions.
        if self.data['attribution'] == 'ambiguous':
            return
        if self.state is None or final:
            matches = matching(self.sessions,self.root,self.launched,self.marker)
            if len(matches) > 1:
                self.data.update(attribution='ambiguous',session_id=None,budget=None,checkpoint_seen=False,model_observation={'status':'unavailable','models':[]})
                self.state = None
                return
            if not matches:
                if self.state is not None:
                    self.data.update(attribution='lost_at_close',session_id=None,budget=None,checkpoint_seen=False)
                    self.state = None
                return
            path = matches[0]
            if self.state is None:
                r = budget.Reader(path).poll()
                if r.bad:
                    raise ValueError('malformed initial session log')
                limits, fraction = budget.get_limits(self.data['tier'])
                since = budget.utc(r.meta['started'])
                self.state = {'parent':budget.zeros(r),'since':since.isoformat(),'tier':self.data['tier'],
                              'limits':limits,'warning_fraction':fraction,'sessions_dir':str(self.sessions),'sum_disjoint':False}
                self.readers = {r.path:r}
                self.data.update(attribution='exact_user_marker',session_id=r.meta['id'])
            elif Path(self.state['parent']['path']) != path:
                self.data.update(attribution='changed_at_close',session_id=None,budget=None,checkpoint_seen=False)
                self.state = None
                return
        if self.state is None:
            return
        report = budget.report(self.state,self.readers)
        self.data['attribution'] = 'exact_user_marker'
        self.data['budget'] = report
        if final and (report['parent']['pending_line'] or any(w['pending_line'] for w in report['workers'])):
            self.data['final_log_incomplete'] = True
        if report['status'] == 'checkpoint':
            self.data['checkpoint_seen'] = True
        if report['status'] in ('warning','checkpoint') and report['status'] not in self.notified:
            self.notified.add(report['status'])
            message='noninteractive run; inspect budget, Ctrl+C only if needed' if self.data['tier']=='delivery' else 'use /exit at the next safe checkpoint'
            print(f'\n[AgentOps] {report["status"].upper()}: {message}; see memoria-status.ps1. No forced stop.',file=sys.stderr,flush=True)
        if final:
            self.data['model_observation'] = observed.observe(Path(self.state['parent']['path']))
            # Never claim exact billing attribution; compare only logged model identifiers.
            models = self.data['model_observation']['models']
            self.data['requested_model_seen'] = any(m['model'] == self.data['model_requested'] for m in models) if models else None

    def safe_sample(self, final=False):
        try:
            if self.error is None:
                self.sample(final)
        except (OSError,ValueError,RuntimeError,KeyError,TypeError) as e:
            self.data['monitor_error'] = type(e).__name__
            self.data['budget'] = None
            self.data['attribution'] = 'partial_error'
            self.data['checkpoint_seen'] = False
            self.error = type(e).__name__
        self.write()

    def watch(self):
        # Thread is local to this process, no detached jobs; keep monitoring after checkpoints.
        while not self.stop.is_set():
            try:
                self.safe_sample()
            except OSError as e:
                self.error = type(e).__name__
                print('[AgentOps] Status write unavailable; monitor may be incomplete.',file=sys.stderr,flush=True)
                return
            self.stop.wait(2)

    def finish(self, code, phase):
        self.data.update(exit_code=code,phase=phase,finished_at=now())
        self.safe_sample(final=True)
        if self.error:
            self.data['monitor_error'] = self.error
        if self.data['attribution'] == 'waiting_for_exact_session':
            self.data['attribution'] = 'unavailable_no_exact_session'
        self.write()


def print_status(s, raw=False):
    if raw:
        print(json.dumps(s,indent=2)); return
    print(f"Run: {s['run_id']} | {s['phase']} | {s['tier']} | requested: {s['model_requested']}/{s['effort_requested']}")
    print(f"Attribution: {s['attribution']} | updated: {s['updated_at']} | exit: {s.get('exit_code')}")
    b = s.get('budget')
    if b:
        p=b['parent']; print(f"Budget: {b['status']} | input={p['input_tokens']} | cached={p['cached_input_tokens']} | noncached={p['uncached_input_tokens']} | output={p['output_tokens']} | input+output={p['input_plus_output']} | workers={len(b['workers'])}")
        for w in b['workers']:
            print(f"Worker {w['id']}: input={w['input_tokens']} | noncached={w['uncached_input_tokens']} | output={w['output_tokens']} (separate)")
        for h in b['hits']:
            print('Limit: '+json.dumps(h,ensure_ascii=True))
        if s.get('checkpoint_seen'): print('Checkpoint reached (cooperative, no forced stop).')
    else:
        print('Usage: unavailable/pending; never estimated from another session.')
    models = s.get('model_observation',{}).get('models',[])
    print('Observed: '+(', '.join(f"{m['model']}/{m['effort']}" for m in models) if models else 'unavailable'))
    if s.get('final_log_incomplete'): print('Final log has an incomplete line; coverage is partial.')
    if s.get('monitor_error'): print(f"Monitor incomplete: {s['monitor_error']}")
    if s.get('other_unfinished_runs'): print('Other unfinished records (select -RunId if needed): '+', '.join(s['other_unfinished_runs']))
    if s['phase'] == 'running': print('Running = last recorded phase, not proof of process liveness.')


def get_status(directory, run_id=None):
    if run_id:
        if not isinstance(run_id,str) or str(uuid.UUID(run_id)) != run_id:
            raise ValueError('invalid run ID')
        files = [directory/run_id/'status.json']
    else:
        files = sorted(directory.glob('*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    if not files:
        raise ValueError('no v2.5 sessions recorded')
    if not run_id:
        rows = [json.loads(p.read_bytes()) for p in files]
        latest = max(rows,key=lambda r:r['started_at'])
        other = [r['run_id'] for r in rows if r.get('phase') == 'running' and r['run_id'] != latest['run_id']]
        if other:
            latest = {**latest, 'other_unfinished_runs': other}
        return latest
    return json.loads(files[0].read_bytes())


def decode(v):
    return base64.b64decode(v,validate=True).decode('utf-8') if v else ''


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['start','check','status','audit'])
    p.add_argument('--repo-root',type=Path,default=ROOT)
    p.add_argument('--data-root',type=Path,default=Path(DEFAULT_DATA))
    p.add_argument('--mode',choices=['research','development'],default='research')
    p.add_argument('--tier',choices=list(TIERS),default='economy')
    p.add_argument('--task-b64');p.add_argument('--reason-b64')
    p.add_argument('--require-file',action='append',default=[])
    p.add_argument('--run-id');p.add_argument('--json',action='store_true')
    p.add_argument('--continue-delivery',action='store_true')
    a=p.parse_args(argv)
    try:
        root=route.repo_root(a.repo_root)
        directory=state_root(root)
        if a.action=='audit':
            if a.run_id:
                raise ValueError('audit covers latest three exact parent sessions; no RunId')
            sessions=(Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'sessions').resolve()
            print(json.dumps(diagnosis.recent(root,directory,sessions,contains_launch),indent=2));return 0
        if a.action=='status':
            if a.run_id:
                print_status(get_status(directory,a.run_id),a.json);return 0
            try:
                current=workflow.run(root,check=True)
                goal=workflow.delivery_goal(root,current)
                if goal:
                    current['development']=workflow.delivery_status(directory,goal)
            except (OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError) as exc:
                current={'workflow_status':'blocked','reason':str(exc)}
            try:
                previous=get_status(directory)
            except ValueError:
                previous=None
            if a.json:
                print(json.dumps({'current_workflow':current,'last_llm_session_historical':previous},indent=2))
            else:
                print(json.dumps(current,indent=2))
                if previous:
                    print('Last LLM session (historical; not the deterministic resume):')
                    print_status(previous)
            return 0
        task,reason=decode(a.task_b64),decode(a.reason_b64)
        auto_goal=None
        ticket=None
        if a.continue_delivery and (a.action!='start' or task.strip()):
            raise ValueError('Continue applies only to the automatic development objective')
        if len(task)>6000 or len(reason)>1000: raise ValueError('task/reason too long; use a bounded objective')
        if a.mode=='development' and not task.strip(): raise ValueError('development requires explicit task')
        if a.tier!='economy' and (not reason.strip() or not task.strip()): raise ValueError('escalation requires explicit task and reason')
        if not task.strip():
            if a.mode!='research' or a.tier!='economy' or reason or a.require_file:
                raise ValueError('automatic resume is offline Research only; explicit options require a concrete task')
            # This path deliberately precedes Codex lookup, native validation and
            # data-root preflight: no product command, model or data access needed.
            proposal=workflow.run(root,check=a.action=='check')
            auto_goal=workflow.delivery_goal(root,proposal)
            if auto_goal is None:
                if a.continue_delivery:
                    raise ValueError('no authorized development objective to continue')
                print(json.dumps(proposal,indent=2));return 0
            state=workflow.delivery_status(directory,auto_goal)
            print(json.dumps({**proposal,'development':state},indent=2),flush=True)
            if a.action=='check':
                return 0
            if state['active_lock']:
                raise ValueError('development objective has an active or interrupted lock; inspect before retry')
            # Reuse completed code without another model call, even after a prior failed run.
            gate=workflow.verify_delivery(root,proposal,auto_goal,launcher(root))
            if gate['passed']:
                print(json.dumps({'development_gate':gate,'model_invocations':0},indent=2));return 0
            if state['attempts'] and not a.continue_delivery:
                raise ValueError('previous development attempt incomplete; inspect result, then -Continue only if needed')
            task=workflow.delivery_prompt(auto_goal)
            a.mode='development'
            # Model and budget are independent. Never infer a more expensive model.
            a.tier='economy'
            print('Authorized offline objective: '+auto_goal['id']+' | Luna/low | one noninteractive run',flush=True)
        model,effort=route.ROUTES[TIERS[a.tier]]
        result=preflight(root,a.data_root,a.mode,a.require_file)
        cmd=route.codex_command()
        if auto_goal:
            help_result=subprocess.run(cmd+['exec','--help'],capture_output=True,timeout=30)
            help_text=(help_result.stdout+help_result.stderr).decode('utf-8',errors='replace')
            if help_result.returncode or not all(flag in help_text for flag in ('--model','--sandbox','--config','workspace-write')):
                raise ValueError('installed codex exec does not expose required flags; no model launched')
        print(json.dumps({**result,'model_requested':model,'effort_requested':effort,'tier':a.tier,'codex':'found'},indent=2),flush=True)
        if a.action=='check':
            print('Preflight only; no Codex launch or data writes.');return 0
        run_id=str(uuid.uuid4()); run_dir=directory/run_id;run_dir.mkdir(parents=True,exist_ok=False)
        sessions=(Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'sessions').resolve()
        prompt=build_prompt(run_id,a.mode,a.tier,task,'not used (offline development)' if auto_goal else a.data_root.resolve())
        if reason: prompt+='\nMotivo della escalation: '+reason
        cli=launcher(root)
        if cli is None: raise ValueError('CLI disappeared after preflight')
        # Only the Codex child inherits this PATH. Do not edit global PATH or sandbox.
        child_env={**os.environ,'PATH':str(cli.parent)+os.pathsep+os.environ.get('PATH','')}
        # Preflight preserves the existing sandbox/approval/config and does not authorize work.
        launched=datetime.now(timezone.utc)
        monitor_tier=auto_goal['budget_profile'] if auto_goal else a.tier
        m=Monitor(run_dir/'status.json',root,sessions,launched,run_id,monitor_tier,model,effort)
        if auto_goal:
            ticket=workflow.claim_delivery(directory,auto_goal,a.continue_delivery,run_id)
            m.data['objective_id']=auto_goal['id']
        m.write();print(f'Run ID: {run_id}\nAudit: {m.path}\n'+('Noninteractive development; no automatic retry.' if auto_goal else 'Use /exit to finish; live status: .\\memoria-status.ps1'),flush=True)
        watcher=threading.Thread(target=m.watch,daemon=True);watcher.start()
        code=None;phase='launch_failed'
        try:
            args=cmd+(['exec'] if auto_goal else [])+['--model',model,'-c',f'model_reasoning_effort="{effort}"']
            if auto_goal:
                args+=['--sandbox','workspace-write']
            code=subprocess.run(args+['--',prompt],cwd=root,env=child_env).returncode
            phase='exited'
        except KeyboardInterrupt:
            phase='interrupted';code=130
        except OSError as exc:
            phase='launch_failed';code=2
            print('Codex launch failed: '+type(exc).__name__,file=sys.stderr)
        finally:
            m.stop.set();watcher.join()
            # Final tail read even if Codex finished before the first polling interval.
            time.sleep(.5)
            m.finish(code,phase);print_status(m.data)
            print(f'Audit: {m.path}',flush=True)
        if auto_goal:
            gate={'passed':False,'reason':'agent did not exit successfully','exit_code':code}
            if phase=='exited' and code==0:
                try:
                    # Reject plan or authority drift before executing the independent gate.
                    current=workflow.run(root,check=True)
                    if workflow.delivery_goal(root,current)!=auto_goal:
                        raise ValueError('development objective changed during execution')
                    gate=workflow.verify_delivery(root,current,auto_goal,launcher(root))
                except (OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError,subprocess.SubprocessError) as exc:
                    gate={'passed':False,'reason':'independent gate error: '+type(exc).__name__}
            lock,attempt=ticket
            atomic_json(attempt,{'run_id':run_id,'status':'verified' if gate['passed'] else 'incomplete',
                                 'finished_at':now(),'gate':gate,'checkpoint_seen':m.data.get('checkpoint_seen'),
                                 'usage_status':m.data.get('attribution')})
            lock.unlink()
            print(json.dumps({'development_gate':gate,'live_authorized':False},indent=2),flush=True)
            return 0 if gate['passed'] else (130 if code==130 else 2)
        return code
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print(f'BLOCKED: {e}',file=sys.stderr);return 2


if __name__=='__main__':
    raise SystemExit(main())
