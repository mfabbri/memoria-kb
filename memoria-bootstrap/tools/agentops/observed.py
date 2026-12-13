#!/usr/bin/env python3
"""Extract explicit model IDs/effort from supplied Codex logs, never prompts."""
import argparse
import json
from pathlib import Path
import re

ID = re.compile(r'^[A-Za-z0-9._:-]{1,120}$')
def safe(s): return s if isinstance(s,str) and ID.fullmatch(s) else None

def observe(path):
    rows=set(); malformed=0
    try:
        with path.open(encoding='utf-8-sig') as f:
            for line in f:
                try:
                    e=json.loads(line)
                    if not isinstance(e,dict):continue
                    if e.get('type')=='turn_context':
                        p=e.get('payload') or {}; source='turn_context'
                    elif e.get('event') in ('SessionStart','SubagentStart','SubagentStop'):
                        p=e; source=e['event']
                    else:continue
                    if not isinstance(p,dict):continue
                    model=safe(p.get('model')); effort=safe(p.get('effort') or p.get('model_reasoning_effort'))
                    if model: rows.add((source,model,effort or 'unavailable'))
                except (ValueError,TypeError):malformed+=1
    except (OSError,UnicodeError):return {'status':'unavailable','models':[]}
    return {'status':'partial' if malformed and rows else 'observed' if rows else 'unavailable',
            'models':[{'source':a,'model':b,'effort':c} for a,b,c in sorted(rows)],'malformed_lines':malformed}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('files',nargs='+',type=Path)
    results=[observe(x) for x in dict.fromkeys(y.resolve() for y in p.parse_args().files)]
    print(json.dumps({'files':results,'note':'reported IDs only; not proof of effective billing model'},indent=2))
    return 0 if all(x['status']=='observed' for x in results) else 2
if __name__=='__main__':raise SystemExit(main())
