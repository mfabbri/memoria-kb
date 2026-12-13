#!/usr/bin/env python3
"""Conservative local router. Preview by default; no model call to classify."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import tomllib
from datetime import datetime, timezone
import tempfile

ROUTES = {
    'startup': ('gpt-6.2-sol', 'medium'),
    'economy': ('gpt-6-luna', 'low'),
    'standard': ('gpt-6.2-sol', 'medium'),
    'complex': ('gpt-6.2-sol', 'high'),
    'expert': ('gpt-6.2-astra', 'medium'),
    'visual': ('gpt-6.1-terra', 'medium'),
    'deterministic': (None, None),
}
AGENTS = {
    'mmr-scanner': ('gpt-6-luna', 'low'),
    'mmr-docs-reviewer': ('gpt-6-luna', 'low'),
    'mmr-docs-editor': ('gpt-6-luna', 'low'),
    'mmr-implementer': ('gpt-6.2-sol', 'medium'),
    'mmr-test-reviewer': ('gpt-6.2-sol', 'medium'),
    'mmr-architect': ('gpt-6.2-astra', 'medium'),
}
FIXED = {'git diff --check': 'git-diff-check', 'riepilogo planner': 'planner-summary',
         'planner summary': 'planner-summary'}
RISK = re.compile(r'\b(roadmap|planner|review|claim|evidenz\w*|fonte|fonti|provenance|canon\w*|database|schema|migration|migraz\w*|regression\w*|auth\w*|sicurezza|segreti|credent\w*|ocr|pcloud|live|architett\w*|conflitt\w*|implement\w*|acquis\w*|pubblic\w*|test\w*|deploy|cancell\w*|elimin\w*|rimuov\w*|sovrascriv\w*)\b', re.I)
ECONOMY = re.compile(r'^(?:trova (?:il file|il percorso|la definizione)|individua (?:il file|il percorso|la definizione)|correggi (?:un|il) refuso|locate (?:the file|the definition)|fix (?:a|the) typo)\b', re.I)

def classify(task, kind='auto', reason=None):
    text = ' '.join(task.casefold().split())
    if not text:
        raise ValueError('empty task')
    if kind == 'auto':
        if text in FIXED:
            kind, why = 'deterministic', 'allowlisted fixed command'
        elif re.search(r'\b(avvi[oa]|riprendi|start|resume)\b.{0,50}\b(roadmap|sessione|research first)\b', text):
            kind, why = 'startup', 'session coordination'
        elif len(text) <= 180 and ECONOMY.match(text) and not RISK.search(text) and not re.search(r'[;\n]|\b(e poi|inoltre|anche|and then)\b', task, re.I):
            kind, why = 'economy', 'bounded simple request pattern'
        else:
            kind, why = 'standard', 'substantive or ambiguous task; conservative default'
    else:
        why = 'explicit task class'
    if kind in ('complex','expert','visual') and not (reason and reason.strip()):
        raise ValueError('explicit escalation requires --reason')
    if kind == 'deterministic' and text not in FIXED:
        raise ValueError('deterministic execution supports only allowlisted tasks; use memoria CLI directly for others')
    model, effort = ROUTES[kind]
    if kind=='startup':
        model,effort=None,None
        why='deterministic research resume; no model'
    return {'kind':kind,'model_requested':model,'effort_requested':effort,'classification':why,
            'fixed_command':FIXED.get(text) if kind=='deterministic' else None,
            'model_observed':None, 'fallback':'none'}

def check_native(root):
    cfg = tomllib.loads((root/'.codex/config.toml').read_text(encoding='utf-8-sig'))
    a = cfg.get('agents', {})
    if cfg.get('features',{}).get('multi_agent') is False:
        raise ValueError('multi_agent explicitly disabled; reconcile configuration')
    if (cfg.get('model'),cfg.get('model_reasoning_effort')) != ROUTES['startup']:
        raise ValueError('parent config is not Sol/medium; reconcile .codex/config.toml')
    if a.get('enabled',True) is not True or a.get('max_concurrent_threads_per_session') != 2 or 'max_threads' in a:
        raise ValueError('native agents need enabled=true and max_concurrent_threads_per_session=2, without legacy max_threads')
    if (a.get('default_subagent_model'),a.get('default_subagent_reasoning_effort')) != ROUTES['economy']:
        raise ValueError('default subagent config is not Luna/low')
    if cfg.get('skills',{}).get('max_context_tokens') != 2000:
        raise ValueError('skills.max_context_tokens differs from existing validator')
    if cfg.get('plan_mode_reasoning_effort') != 'medium':
        raise ValueError('plan mode must be medium for existing validator')
    for fname, pair in AGENTS.items():
        p = root/'.codex/agents'/f'{fname}.toml'
        d = tomllib.loads(p.read_text(encoding='utf-8-sig'))
        name = fname.replace('-','_')
        if d.get('name') != name or not d.get('description') or not d.get('developer_instructions') or (d.get('model'),d.get('model_reasoning_effort')) != pair:
            raise ValueError(f'agent configuration mismatch: {fname}')
        if a.get(name,{}).get('config_file') != f'agents/{fname}.toml':
            raise ValueError(f'legacy registration required by existing validator: {name}')
    return {'status':'config_verified','workers':2,'native_agents':list(AGENTS),'runtime':'not_verified'}

def repo_root(path):
    root = path.resolve(strict=True)
    p = subprocess.run(['git','rev-parse','--show-toplevel'],cwd=root,capture_output=True,text=True,check=True)
    if Path(p.stdout.strip()).resolve()!=root or not (root/'memoria-bootstrap/planning/current-work.json').is_file():
        raise ValueError('run from Me.Mo.Ri.A repository root')
    return root

def codex_command():
    # Windows npm shims execute through cmd.exe; do not send prompts through shell.
    found = shutil.which('codex.exe') or shutil.which('codex')
    if not found:
        raise ValueError('Codex CLI not on PATH')
    p = Path(found)
    if p.suffix.lower() in ('.cmd','.bat','.ps1'):
        js = p.parent/'node_modules'/'@openai'/'codex'/'bin'/'codex.js'
        node = shutil.which('node.exe') or shutil.which('node')
        if not node or not js.is_file() or Path(node).suffix.lower() in ('.cmd','.bat','.ps1'):
            raise ValueError('unsupported Codex shell shim; install native codex.exe or official npm package with node.exe')
        return [node,str(js)]
    return [str(p)]

def command_for(route,task,root):
    if route['kind']=='startup':
        return [sys.executable,'-B',str(root/'memoria-bootstrap/tools/agentops/session.py'),'start','--repo-root',str(root)]
    if route['fixed_command']=='git-diff-check':
        return ['git','diff','--check']
    if route['fixed_command']=='planner-summary':
        return [sys.executable,str(root/'memoria-bootstrap/planning/current-work-summary.py')]
    # Do not change approval, sandbox, hooks, service tier or other features.
    return codex_command()+['--model',route['model_requested'],'-c',f'model_reasoning_effort="{route["effort_requested"]}"','--',task]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo-root',type=Path,default=Path.cwd())
    p.add_argument('--task')
    p.add_argument('--kind',choices=['auto',*ROUTES],default='auto')
    p.add_argument('--reason',help='required for explicit complex/expert/visual selection; not logged')
    p.add_argument('--run',action='store_true',help='explicitly launch; no retries')
    p.add_argument('--confirm-model',help='optional expected model guard')
    p.add_argument('--check-native',action='store_true')
    p.add_argument('--receipt-dir',type=Path,help='optional external directory for sanitized launch receipt')
    args=p.parse_args(argv)
    try:
        root=repo_root(args.repo_root)
        if args.check_native:
            print(json.dumps(check_native(root),indent=2)); return 0
        if args.task is None: raise ValueError('--task required')
        route=classify(args.task,args.kind,args.reason)
        if args.confirm_model and args.confirm_model!=route['model_requested']:
            raise ValueError('selected model differs from --confirm-model')
        print(json.dumps({**route,'mode':'run' if args.run else 'preview'},indent=2),flush=True)
        if not args.run: return 0
        if route['kind'] not in ('deterministic','startup'): check_native(root)
        receipt=None
        if args.receipt_dir:
            d=args.receipt_dir.resolve()
            if d.is_relative_to(root): raise ValueError('receipt directory must be outside repo')
            d.mkdir(parents=True,exist_ok=True)
            fd,path=tempfile.mkstemp(prefix='route-',suffix='.json',dir=d)
            import os
            os.close(fd); receipt=Path(path)
        start=time.monotonic(); exitcode=None
        try:
            cmd=command_for(route,args.task,root)
            exitcode=subprocess.run(cmd,cwd=root,check=False).returncode
            return exitcode
        finally:
            if receipt:
                receipt.write_text(json.dumps({**route,'exit_code':exitcode,'duration_seconds':round(time.monotonic()-start,3),'recorded_at':datetime.now(timezone.utc).isoformat(),'usage':'unavailable; inspect session JSONL separately'},indent=2)+'\n',encoding='utf-8')
                print(f'Receipt: {receipt}',flush=True)
    except (OSError,ValueError,subprocess.SubprocessError) as e:
        print(f'BLOCKED: {e}',file=sys.stderr); return 2
    except KeyboardInterrupt:
        print('Interrupted; no retry.',file=sys.stderr); return 130

if __name__=='__main__': raise SystemExit(main())
