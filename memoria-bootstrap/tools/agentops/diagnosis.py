"""Read exact prior AgentOps rollouts locally. Return numeric diagnostics only."""
from __future__ import annotations
import json
from pathlib import Path
import budget

MAX_LOG_BYTES = 256 * 1024 * 1024
MAX_LINE_BYTES = 32 * 1024 * 1024


def measure(path):
    last = None
    first = None
    outputs = 0
    calls = 0
    output_bytes = 0
    first_tools = None
    updates = 0
    largest_input_delta = 0
    largest_output_bytes = 0
    if path.stat().st_size > MAX_LOG_BYTES:
        raise ValueError('log exceeds diagnostic limit')
    with path.open('rb') as f:
        while line := f.readline(MAX_LINE_BYTES + 1):
            if len(line) > MAX_LINE_BYTES or not line.endswith(b'\n'):
                raise ValueError('incomplete or oversized event')
            event = json.loads(line)
            payload = event.get('payload') or {}
            if event.get('type') == 'response_item' and isinstance(payload,dict):
                if payload.get('type') in ('function_call','custom_tool_call'):
                    calls += 1
                elif payload.get('type') in ('function_call_output','custom_tool_call_output'):
                    outputs += 1
                    output_bytes += len(line)
                    largest_output_bytes = max(largest_output_bytes, len(line))
            u = budget.counts(event)
            if u is None:
                continue
            values = tuple(u[k] for k in budget.FIELDS[:3])
            if any(v is None for v in values) or values[1] > values[0]:
                raise ValueError('unsupported counters')
            if last is not None and any(a > b for a,b in zip(last,values)):
                raise ValueError('counter reset')
            if values == last:
                continue
            if values[0] > 0 and first is None:
                first = values
                first_tools = outputs
            if last is not None and first is not None:
                largest_input_delta = max(largest_input_delta, values[0]-last[0])
            last = values
            updates += 1
    if first is None or last is None:
        raise ValueError('no usage observations')
    def metrics(v):
        return {'input':v[0], 'cached':v[1], 'noncached':v[0]-v[1], 'output':v[2]}
    later = tuple(b-a for a,b in zip(first,last))
    if later[1] > later[0]:
        raise ValueError('invalid post-first cache delta')
    return {'first_observed_usage':metrics(first),'after_first_observation':metrics(later),'total':metrics(last),
            'tool_outputs_before_first_observation':first_tools,'tool_calls':calls,'tool_outputs':outputs,
            'tool_output_jsonl_bytes':output_bytes,'largest_tool_output_jsonl_bytes':largest_output_bytes,
            'largest_observed_input_delta':largest_input_delta,'distinct_counter_observations':updates,
            'interpretation':'first observed cumulative counter, not guaranteed initial request; tool event bytes are not model tokens'}


def recent(root, state_directory, sessions, contains_launch, *, limit=3):
    rows = []
    for path in state_directory.glob('*/status.json'):
        try:
            d = json.loads(path.read_text(encoding='utf-8'))
            if d.get('attribution') == 'exact_user_marker' and d.get('phase') == 'exited' and d.get('session_id'):
                rows.append(d)
        except (OSError,ValueError,TypeError):
            continue
    rows.sort(key=lambda d:d.get('started_at',''),reverse=True)
    report = []
    for d in rows[:limit]:
        item = {'run_id':d['run_id'],'session_id':d['session_id'],'status':'unavailable'}
        try:
            since = budget.utc(d.get('started_at'))
            if since is None:
                raise ValueError('missing timestamp')
            matches = []
            for path in budget.files(sessions, since.timestamp()-2):
                m = budget.metadata(path)
                if m and m['id'] == d['session_id'] and not m['parent'] and isinstance(m['cwd'],str) and Path(m['cwd']).resolve() == root.resolve() and contains_launch(path,'MMR_AGENTOPS_RUN='+d['run_id']):
                    matches.append(path)
            if len(matches) != 1:
                raise ValueError('exact rollout missing or ambiguous')
            data = measure(matches[0])
            recorded = (d.get('budget') or {}).get('parent') or {}
            actual = data['total']
            if any(recorded.get(k) != actual[v] for k,v in [('input_tokens','input'),('cached_input_tokens','cached'),('output_tokens','output')]):
                raise ValueError('rollout totals differ from recorded monitor')
            item.update(data,status='reconciled')
        except (OSError,ValueError,RuntimeError,TypeError,KeyError,AttributeError) as exc:
            # Never include raw event text or untrusted exception details.
            item['reason'] = type(exc).__name__
        report.append(item)
    return {'scope':'last three exact exited parent sessions; no LLM, no raw content; missing is not zero',
            'sessions':report,'cause_attribution':'not available by system prompt/skill/tool; counters cannot prove a hard budget'}
