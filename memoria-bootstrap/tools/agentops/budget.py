#!/usr/bin/env python3
"""Local Codex JSONL budget monitor. No model calls, no process termination."""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens', 'total_tokens')
ZERO = dict.fromkeys(FIELDS, 0)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MAX_META = 1024 * 1024


def utc(value):
    if not isinstance(value, str):
        return None
    try:
        d = datetime.fromisoformat(value.replace('Z', '+00:00'))
        return d.astimezone(timezone.utc) if d.tzinfo else None
    except ValueError:
        return None


def metadata(path):
    # Rollout metadata is normally the first complete line. Do not search prompts.
    try:
        with path.open('rb') as f:
            line = f.readline(MAX_META + 1)
        if len(line) > MAX_META or not line.endswith(b'\n'):
            return None
        event = json.loads(line)
        if event.get('type') != 'session_meta':
            return None
        p = event.get('payload') or {}
        if not isinstance(p, dict) or not isinstance(p.get('id'), str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,120}', p['id']):
            return None
        source = p.get('source')
        sub = source.get('subagent') if isinstance(source, dict) else None
        spawn = sub.get('thread_spawn') if isinstance(sub, dict) else None
        parent = spawn.get('parent_thread_id') if isinstance(spawn, dict) else None
        return {'id': p['id'], 'parent': parent if isinstance(parent, str) else None,
                'started': p.get('timestamp') or event.get('timestamp'), 'cwd': p.get('cwd')}
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def files(directory, since=None):
    if not directory.is_dir():
        return []
    result = []
    for p in directory.rglob('*.jsonl'):
        try:
            if p.is_file() and (since is None or p.stat().st_mtime >= since):
                result.append(p.resolve())
        except OSError:
            continue
    return sorted(set(result))


def counts(event):
    if event.get('type') != 'event_msg':
        return None
    p = event.get('payload') or {}
    if not isinstance(p, dict) or p.get('type') != 'token_count':
        return None
    info = p.get('info') or {}
    u = info.get('total_token_usage') if isinstance(info, dict) else None
    if not isinstance(u, dict):
        return None
    return {k: u.get(k) if type(u.get(k)) is int and u[k] >= 0 else None for k in FIELDS}


def delta(a, b):
    return {k: b[k] - a[k] if a.get(k) is not None and b.get(k) is not None and b[k] >= a[k] else None for k in FIELDS}


class Reader:
    """Tail complete JSONL lines; keep only counters and bounded profiler rows."""
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.meta = metadata(self.path)
        if not self.meta:
            raise ValueError(f'No supported session_meta: {self.path}')
        self.offset = 0
        self.identity = None
        self.last = ZERO.copy()
        self.updates = 0
        self.seen = 0
        self.bad = 0
        self.tool_calls = 0
        self.tool_outputs = 0
        self.tool_output_bytes = 0
        self.top_outputs = []
        self.top = []
        self.context_input = None
        self.pending = False
        self.epoch = None

    def poll(self, profile_after=0, output_after=0):
        with self.path.open('rb') as f:
            st = os.fstat(f.fileno())
            identity = (st.st_dev, st.st_ino)
            if self.identity is not None and identity != self.identity or st.st_size < self.offset:
                raise ValueError('log replaced/truncated; baseline invalid')
            self.identity = identity
            f.seek(self.offset)
            self.pending = False
            while True:
                start = f.tell()
                line = f.readline()
                if not line:
                    break
                if not line.endswith(b'\n'):
                    self.pending = True
                    break
                self.offset = f.tell()
                try:
                    e = json.loads(line)
                    if not isinstance(e, dict):
                        raise ValueError('not object')
                    u = counts(e)
                    p = e.get('payload') or {}
                    if u is not None:
                        if not any(v is not None for v in u.values()):
                            self.bad += 1
                            continue
                        if any(u[k] is not None and self.last[k] is not None and u[k] < self.last[k] for k in FIELDS):
                            raise RuntimeError('cumulative counter decreased; aggregation unsafe')
                        if u['cached_input_tokens'] is not None and u['input_tokens'] is not None and u['cached_input_tokens'] > u['input_tokens']:
                            raise RuntimeError('cached input exceeds input')
                        if u['reasoning_output_tokens'] is not None and u['output_tokens'] is not None and u['reasoning_output_tokens'] > u['output_tokens']:
                            raise RuntimeError('reasoning exceeds output')
                        d = delta(self.last, u)
                        self.seen += 1
                        if any(v is not None and v > 0 for v in d.values()):
                            self.updates += 1
                            if self.updates > profile_after:
                                self.top.append({'usage_update':self.updates, 'input_delta':d['input_tokens'],
                                                 'output_delta':d['output_tokens'], 'cached_delta':d['cached_input_tokens'],
                                                 'timestamp':e.get('timestamp') if utc(e.get('timestamp')) else None})
                                self.top = sorted(self.top, key=lambda x:x['input_delta'] if x['input_delta'] is not None else -1, reverse=True)[:3]
                        self.last = u
                        self.context_input = d['input_tokens']
                    elif e.get('type') == 'response_item' and isinstance(p, dict):
                        if p.get('type') in ('function_call', 'custom_tool_call'):
                            self.tool_calls += 1
                        elif p.get('type') in ('function_call_output', 'custom_tool_call_output'):
                            self.tool_outputs += 1
                            self.tool_output_bytes += len(line)
                            if self.tool_outputs > output_after:
                                self.top_outputs.append({'output_event':self.tool_outputs, 'jsonl_bytes':len(line)})
                                self.top_outputs = sorted(self.top_outputs,key=lambda x:x['jsonl_bytes'],reverse=True)[:3]
                except (ValueError, TypeError, AttributeError):
                    self.bad += 1
        return self

    def snap(self):
        return {'id':self.meta['id'], 'path':str(self.path), 'counters':self.last.copy(),
                'updates':self.updates, 'seen':self.seen, 'bad':self.bad,
                'tool_calls':self.tool_calls, 'tool_outputs':self.tool_outputs,
                'tool_output_bytes':self.tool_output_bytes, 'offset':self.offset, 'identity':list(self.identity or ())}


def zeros(reader):
    return {**reader.snap(), 'counters':ZERO.copy(), 'updates':0, 'seen':0, 'bad':0,
            'tool_calls':0, 'tool_outputs':0, 'tool_output_bytes':0, 'offset':0}


def summarize(r, b):
    if r.meta['id'] != b['id'] or list(r.identity) != b['identity'] or r.offset < b['offset'] or r.updates < b['updates'] or r.seen < b['seen']:
        raise ValueError('baseline identity/counter mismatch')
    u = delta(b['counters'], r.last)
    i, c, o = (u[k] for k in FIELDS[:3])
    bad = r.bad > b['bad'] or b['bad'] > 0
    invalid = any(u[k] is None for k in FIELDS[:3]) or (i is not None and c is not None and c > i)
    observed = r.seen > 0
    if not observed:
        u=dict.fromkeys(FIELDS,None);i=c=o=None
    return {**u, 'uncached_input_tokens':i-c if i is not None and c is not None and c <= i else None,
            'input_plus_output':i+o if i is not None and o is not None else None,
            'usage_updates':r.updates-b['updates'], 'tool_calls_observed':r.tool_calls-b['tool_calls'],
            'tool_outputs_observed':r.tool_outputs-b['tool_outputs'],
            'tool_output_jsonl_bytes':r.tool_output_bytes-b['tool_output_bytes'],
            'largest_tool_output_events':r.top_outputs,
            'status':'partial' if bad or invalid else 'observed' if observed else 'waiting_for_usage',
            'pending_line':r.pending, 'top_input_updates':r.top,
            'last_input_delta':r.context_input if r.updates>b['updates'] else None}


def get_limits(tier):
    cfg = json.loads((HERE/'budget_limits.json').read_text(encoding='utf-8'))
    limits = cfg['tiers'][tier]
    if any(type(x) is not int or x < 0 for x in limits.values()) or not 0 < cfg['warning_fraction'] < 1:
        raise ValueError('invalid budget config')
    return limits, cfg['warning_fraction']


def evaluate(metrics, limits, fraction):
    hits = []
    for k, limit in limits.items():
        v = metrics.get(k)
        if v is None:
            continue
        # workers=0 means no worker allowed; other limits are checkpoints on reaching the threshold.
        if (v > limit if k == 'workers' else v >= limit):
            hits.append({'metric':k, 'value':v, 'limit':limit, 'level':'checkpoint'})
        elif k != 'workers' and v >= fraction * limit:
            hits.append({'metric':k, 'value':v, 'limit':limit, 'level':'warning'})
    return hits


def external(path):
    p = Path(path).resolve()
    if p.is_relative_to(ROOT):
        raise ValueError('budget state must be outside the repository')
    return p


def discover(directory, parent, since):
    # Only direct children explicitly linked by session metadata, never infer by time alone.
    found = []
    for path in files(directory, since.timestamp() - 2):
        m = metadata(path)
        t = utc(m.get('started')) if m else None
        if m and m['parent'] == parent and t and t >= since:
            found.append(path)
    return found


def start(args):
    path = external(args.state)
    r = Reader(args.parent).poll()
    if r.meta['parent']:
        raise ValueError('parent log is a known child session')
    if r.bad or r.pending:
        raise ValueError('baseline has malformed or incomplete lines; retry when idle')
    now = datetime.now(timezone.utc)
    since = utc(r.meta['started']) if args.from_start else now
    if not since:
        raise ValueError('session start timestamp unavailable')
    if not args.from_start and any(r.last[k] is None for k in FIELDS[:3]):
        raise ValueError('baseline lacks input/cache/output counters')
    if not args.from_start and not r.seen:
        raise ValueError('no baseline counters; use --from-start only for a dedicated fresh session')
    limits, fraction = get_limits(args.tier)
    state = {'version':1, 'created':now.isoformat(), 'since':since.isoformat(), 'tier':args.tier,
             'parent':zeros(r) if args.from_start else r.snap(), 'limits':limits, 'warning_fraction':fraction,
             'sessions_dir':str(args.sessions_dir.resolve()), 'sum_disjoint':args.sum_disjoint}
    path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation: no accidental budget reset on resume.
    with path.open('x',encoding='utf-8') as f:
        json.dump(state,f,indent=2); f.write('\n')
    print(json.dumps({'status':'armed','tier':args.tier,'baseline':'from_session_start' if args.from_start else 'current_counters',
                      'parent_id':r.meta['id'],'limits':limits,'sum_disjoint':args.sum_disjoint,'state':str(path)},indent=2))
    return 0


def report(state, readers, extra=()):
    b = state['parent']; since = utc(state['since'])
    if not since:
        raise ValueError('invalid state date')
    def get(path, after=0, output_after=0):
        path = Path(path).resolve()
        if path not in readers:
            readers[path] = Reader(path)
        return readers[path].poll(profile_after=after, output_after=output_after)
    parent = get(b['path'], b['updates'], b['tool_outputs'])
    pm = summarize(parent,b)
    paths = set(discover(Path(state['sessions_dir']),b['id'],since)) | {Path(x).resolve() for x in extra}
    # Keep already discovered logs visible even when discovery has a temporary issue.
    paths |= set(readers) - {parent.path}
    workers = []
    ids = {b['id']}
    for path in sorted(paths):
        if path == parent.path:
            continue
        r = get(path)
        t = utc(r.meta['started'])
        if r.meta['parent'] != b['id'] or not t or t < since:
            raise ValueError('worker relationship or task start not verified; inspect separately')
        if r.meta['id'] in ids:
            raise ValueError('duplicate session ID across different logs; no aggregation')
        ids.add(r.meta['id'])
        workers.append({'id':r.meta['id'], **summarize(r,zeros(r))})
    keys = [*FIELDS,'uncached_input_tokens','input_plus_output','usage_updates','tool_calls_observed','tool_outputs_observed','tool_output_jsonl_bytes']
    combined = None
    if state['sum_disjoint']:
        rows = [pm,*workers]
        combined = {k:sum(row[k] for row in rows) if all(row[k] is not None for row in rows) else None for k in keys}
    metrics = {**(combined or pm), 'workers':len(workers)}
    hits = evaluate(metrics,state['limits'],state['warning_fraction'])
    # Even without a sum, a single worker can exhaust its economy allowance.
    eco, fraction = get_limits('economy')
    for w in workers:
        hits += [{**h,'worker_id':w['id']} for h in evaluate(w,{k:v for k,v in eco.items() if k != 'workers'},fraction)]
    partial = any(row['status']=='partial' for row in [pm,*workers])
    waiting = any(row['status']=='waiting_for_usage' for row in [pm,*workers])
    status = 'checkpoint' if any(h['level']=='checkpoint' for h in hits) else 'partial' if partial else 'warning' if hits else 'waiting_for_usage' if waiting else 'ok'
    return {'status':status,'tier':state['tier'],'parent':pm,'workers':workers,'combined':combined,
            'aggregation':'operator asserted disjoint counters; direct linked children observed' if combined is not None else 'none; parent and workers separate',
            'coverage':'observed supported logs only; delayed/missing events or unlinked workers possible',
            'hits':hits,'note':'usage_updates are positive cumulative snapshot changes, not exact model calls; reasoning included in output; no billing/plan quota inference'}


def inspect(args):
    r = Reader(args.parent).poll()
    summary=summarize(r,zeros(r))
    print(json.dumps({'session_id':r.meta['id'],**summary},indent=2))
    return 0 if summary['status']=='observed' and not r.pending else 2


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    default=Path(os.environ.get('CODEX_HOME') or Path.home()/'.codex')/'sessions'
    a=sub.add_parser('list');a.add_argument('--sessions-dir',type=Path,default=default);a.add_argument('--hours',type=int,default=24);a.add_argument('--limit',type=int,default=20);a.add_argument('--repo',type=Path,default=Path.cwd())
    a=sub.add_parser('start');a.add_argument('--parent',required=True,type=Path);a.add_argument('--state',required=True,type=Path);a.add_argument('--tier',choices=['economy','standard','expert'],default='standard');a.add_argument('--from-start',action='store_true');a.add_argument('--sum-disjoint',action='store_true');a.add_argument('--sessions-dir',type=Path,default=default)
    a=sub.add_parser('inspect');a.add_argument('--parent',required=True,type=Path)
    for name in ('check','watch'):
        a=sub.add_parser(name);a.add_argument('--state',required=True,type=Path);a.add_argument('--worker',type=Path,action='append',default=[]);a.add_argument('--compact',action='store_true')
        if name=='watch':
            a.add_argument('--interval',type=float,default=15);a.add_argument('--max-seconds',type=float,default=3600)
    args=p.parse_args(argv)
    try:
        if args.cmd=='list':
            if args.hours<=0 or not 1<=args.limit<=200:raise ValueError('invalid list bounds')
            rows=[]
            for path in files(args.sessions_dir,time.time()-args.hours*3600):
                m=metadata(path)
                if m and isinstance(m['cwd'],str) and Path(m['cwd']).resolve()==args.repo.resolve():
                    rows.append({'id':m['id'],'parent':m['parent'],'started':m['started'],'path':str(path),'mtime':path.stat().st_mtime})
            rows.sort(key=lambda x:x['mtime'],reverse=True)
            print(json.dumps(rows[:args.limit],indent=2));return 0
        if args.cmd=='start':return start(args)
        if args.cmd=='inspect':return inspect(args)
        state=json.loads(external(args.state).read_text(encoding='utf-8'))
        if state['version']!=1:raise ValueError('unsupported state version')
        if args.cmd=='watch' and (args.interval<1 or args.max_seconds<=0):raise ValueError('invalid watch bounds')
        readers={}; last=None; began=time.monotonic()
        while True:
            row=report(state,readers,args.worker)
            if args.compact:
                row={k:row[k] for k in ('status','tier','hits','aggregation','coverage')} | {'parent_input':row['parent']['input_tokens'],'parent_uncached':row['parent']['uncached_input_tokens'],'parent_output':row['parent']['output_tokens'],'workers':len(row['workers']),'combined_input':row['combined']['input_tokens'] if row['combined'] else None}
            text=json.dumps(row,indent=None if args.compact else 2)
            if text!=last: print(text,flush=True);last=text
            if row['status']=='checkpoint':return 3
            if row['status']=='partial':return 2
            if args.cmd=='check':return 2 if row['status']=='waiting_for_usage' else 0
            if time.monotonic()-began>=args.max_seconds:
                print('WATCH ENDED: time limit reached; Codex not interrupted',file=sys.stderr);return 2
            time.sleep(min(args.interval,max(0,args.max_seconds-(time.monotonic()-began))))
    except (OSError,ValueError,RuntimeError,KeyError,TypeError) as e:
        print(f'BUDGET UNAVAILABLE: {e}',file=sys.stderr);return 2
    except KeyboardInterrupt:
        return 130

if __name__=='__main__':raise SystemExit(main())
