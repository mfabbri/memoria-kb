"""Deterministic Research First dispatcher; no model, network or archival IO.
The planner remains authority for selected work; this compiles only declared offline
contracts. A compiled proposal never grants authorization or closes a workstream.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import tempfile

PLANNING = 'memoria-bootstrap/planning/'
CONTRACTS = PLANNING + 'research-task-contracts.json'
REGISTRY = 'memoria-sources/registry/camalanca_fonti.yaml'
MAX_CONFIG = 256 * 1024
MAX_PLANNER = 64 * 1024 * 1024
MAX_ARTIFACT = 32 * 1024
LAYERS = {'source_profiles': 'search_profile', 'source_strategies': 'search_strategy',
          'source_result_logic': 'result_logic', 'source_detail_logic': 'detail_logic'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_path(root, relative):
    p = Path(relative)
    require(not p.is_absolute() and not p.drive and '..' not in p.parts, 'unsafe repo-relative path')
    resolved = (root / p).resolve()
    require(resolved.is_relative_to(root.resolve()), 'path escapes repository')
    return resolved


def read_bytes(root, relative, limit=MAX_CONFIG):
    p = safe_path(root, relative)
    with p.open('rb') as f:
        b = f.read(limit + 1)
    require(len(b) <= limit, f'config exceeds local size limit: {relative}')
    return b


def load_json(root, relative, limit=MAX_CONFIG):
    d = json.loads(read_bytes(root, relative, limit).decode('utf-8-sig'))
    require(isinstance(d, dict), f'expected JSON object: {relative}')
    return d


def sha(b):
    return hashlib.sha256(b).hexdigest()


def repo_text_sha(b):
    # Git checkout line endings and UTF-8 BOM are not semantic source drift.
    return sha(b.decode('utf-8-sig').replace('\r\n','\n').encode('utf-8'))


def resolve_task(root):
    work = load_json(root, PLANNING + 'current-work.json', MAX_PLANNER)
    plan = load_json(root, PLANNING + 'research-delivery-plan.json')
    require(work.get('status') == 'completed' and (work.get('verification') or {}).get('result') == 'passed'
            and (work.get('next_action') or {}).get('mode') == 'recalculate',
            'planner not at completed/passed/recalculate; selected/active work requires explicit reconciliation')
    require(plan.get('kind') == 'research_delivery_priority' and plan.get('status') == 'proposed_not_selected'
            and plan.get('default_mode') == 'research' and plan.get('authorization_granted') is False
            and plan.get('canonical_apply_allowed') is False, 'invalid or changed research-plan gate')
    candidate = plan.get('next_candidate')
    rows = [c for c in plan.get('candidates', []) if c.get('id') == candidate]
    require(len(rows) == 1 and rows[0].get('state') == 'not_selected', 'candidate not uniquely proposed')
    predecessor = (work.get('increment') or {}).get('id')
    contracts = load_json(root, CONTRACTS)
    require(contracts.get('schema_version') == 1, 'unsupported task contract schema')
    matches = [t for t in contracts.get('tasks', []) if t.get('candidate') == candidate and t.get('predecessor') == predecessor]
    require(len(matches) == 1, f'no unique offline task contract for candidate {candidate}; do not start an agent')
    task = matches[0]
    require(task.get('kind') == 'offline_discovery_plan', 'unsupported automatic task kind; no model fallback')
    require(task.get('artifact', '').startswith(PLANNING) and task['artifact'].endswith('.json'), 'invalid task output path')
    out = safe_path(root, task['artifact'])
    require(out.parent == safe_path(root, PLANNING) and out.name not in {'current-work.json','research-delivery-plan.json','research-task-contracts.json'}, 'cannot overwrite planner or contracts')
    return task, {'candidate': candidate, 'predecessor': predecessor, 'planner_status': 'completed', 'verification': 'passed', 'authorization_granted': False}


def compile_context(root, task):
    # PyYAML is already an engine dependency. Never execute YAML tags or shell commands.
    try:
        import yaml
    except ImportError as exc:
        raise ValueError('PyYAML missing in existing project venv; do not install automatically') from exc
    bindings = {}
    def read_yaml(relative):
        raw = read_bytes(root, relative)
        bindings[relative] = repo_text_sha(raw)
        try:
            d = yaml.safe_load(raw.decode('utf-8-sig'))
        except yaml.YAMLError as exc:
            raise ValueError(f'invalid YAML: {relative}') from exc
        require(isinstance(d, dict), f'invalid YAML mapping: {relative}')
        return d
    registry = read_yaml(REGISTRY)
    require(isinstance(registry.get('sources'), list) and isinstance(registry.get('enabled_sources'), list), 'registry structure changed')
    rows = []
    seen = set()
    query_ids = set()
    b = task.get('budget', {})
    maximums = {'queries_per_source':5, 'http_attempts_total':60, 'response_bytes_total':10485760,
                'candidates_total':10, 'wall_seconds':1800, 'retries':0}
    require(set(b) == set(maximums) and all(type(b[k]) is int and (b[k] == 0 if k == 'retries' else 0 < b[k] <= m) for k,m in maximums.items()), 'invalid/out-of-scope proposal budget')
    require(0 < len(task.get('sources', [])) <= 3, 'source scope exceeds first campaign')
    for spec in task['sources']:
        sid = spec['source_id']
        require(sid.isascii() and sid.replace('_','').isalnum() and sid not in seen, 'invalid/duplicate source id')
        seen.add(sid)
        found = [s for s in registry['sources'] if s.get('id') == sid]
        require(len(found) == 1 and sid in registry['enabled_sources'], f'source missing, duplicate or disabled: {sid}')
        source = found[0]
        legal = source.get('legal_policy') or {}
        require(legal.get('allow_mass_extraction') is False and legal.get('attribution_required') is True, f'legal policy changed: {sid}; review required')
        layer_docs = {}
        for folder, key in LAYERS.items():
            relative = f'memoria-sources/{folder}/{sid}.yaml'
            d = read_yaml(relative).get(key)
            require(isinstance(d, dict) and d.get('source_id') == sid, f'source declaration mismatch: {relative}')
            layer_docs[folder] = d
        profile = layer_docs['source_profiles']
        strategy = layer_docs['source_strategies']
        require(source.get('search_profile_path') == f'source_profiles/{sid}.yaml' and strategy.get('profile_path') == f'source_profiles/{sid}.yaml', f'profile reference changed: {sid}')
        require(profile.get('engine') == strategy.get('engine'), f'profile/strategy engine mismatch: {sid}')
        fields = {f['id'] for f in profile['fields']}
        attempts = {a['id']: a for a in strategy['attempts']}
        require(0 < len(spec['queries']) <= b['queries_per_source'], f'query count out of bounds: {sid}')
        for q in spec['queries']:
            require(q.get('id') and q['id'] not in query_ids, 'duplicate/missing query id')
            query_ids.add(q['id'])
            require(isinstance(q.get('fields'), dict) and q['fields'] and set(q['fields']) <= fields
                    and all(isinstance(v,str) and v.strip() and len(v) <= 200 for v in q['fields'].values()), f'unknown or invalid query field: {sid}/{q["id"]}')
            if 'strategy_attempt' in q:
                require(q['strategy_attempt'] in attempts and set(q['fields']) <= set(attempts[q['strategy_attempt']]['fields']), f'unknown attempt: {sid}/{q["id"]}')
            if sid == 'atlante_stragi':
                maps = [x for x in strategy.get('place_mappings', []) if x.get('id') == 'atlante-place-purocielo-ca-marcone']
                require(len(maps) == 1 and all(q['fields'].get(k) == v for k,v in maps[0]['fields'].items()), 'Atlante place mapping changed; require human replan')
        rows.append({**spec, 'access_type':source['access_type'], 'search_url':source['url_template'],
                     'legal_policy':legal, 'profile_engine':profile['engine'],
                     'strategy_attempts_available':list(attempts), 'independence_status':'unassessed'})
    bindings[CONTRACTS] = repo_text_sha(read_bytes(root, CONTRACTS))
    return rows, bindings


def build_plan(root, task, selection):
    sources, bindings = compile_context(root, task)
    require(task.get('gate', {}).get('state') == 'blocked_for_live' and task['gate'].get('reasons'), 'missing fail-closed live gate')
    result = {'schema_version':1, 'kind':'research_discovery_proposal', 'task_id':task['id'],
              'status':'prepared_not_authorized', 'selection':selection, 'objective':task['objective'],
              'allowed_operations_after_approval':['discovery_only'], 'network_authorized':False,
              'download_authorized':False, 'canonical_apply_allowed':False, 'review_authorized':False,
              'execution_ready':False, 'budget':task['budget'], 'sources':sources, 'input_normalized_text_sha256':bindings,
              'ledger_output':'external data root / risultati/runs / unique authorized run ID; no run created by preparation',
              'ledger_fields':task['ledger_fields'], 'candidate_fields':task['candidate_fields'],
              'cache_policy':task['cache_policy'], 'stop_conditions':task['stop_conditions'],
              'execution_gate':task['gate'], 'historical_claims_created':0}
    encoded = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8') + b'\n'
    require(len(encoded) <= MAX_ARTIFACT, 'compiled context exceeds size limit; no model or writes')
    return result, encoded


def publish_exclusive(path, raw):
    # Atomic no-overwrite publication; hard link is supported by NTFS and POSIX.
    fd, temp = tempfile.mkstemp(prefix='.r2b-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.link(temp, path)
    finally:
        os.unlink(temp)


def run(root, *, check=False):
    root = Path(root).resolve()
    task, selection = resolve_task(root)
    plan, encoded = build_plan(root, task, selection)
    path = safe_path(root, task['artifact'])
    if path.exists():
        actual = read_bytes(root, task['artifact'], MAX_ARTIFACT)
        # Compare semantic JSON, not CRLF or formatting; tamper/drift never overwrites.
        require(json.loads(actual.decode('utf-8-sig')) == plan, 'existing proposal differs from compiled contract; review drift, never overwrite automatically')
        state = 'proposal_validated_live_blocked'
    elif check:
        state = 'ready_to_prepare_offline'
    else:
        publish_exclusive(path, encoded)
        require(json.loads(read_bytes(root, task['artifact'], MAX_ARTIFACT)) == plan, 'persisted proposal validation failed')
        state = 'proposal_created_live_blocked'
    return {'workflow_status':state,'task':task['id'],'candidate':selection['candidate'],
            'artifact':task['artifact'],'proposal_sha256':sha(encoded),'compiled_context_bytes':len(encoded),
            'query_count':sum(len(s['queries']) for s in plan['sources']),
            'source_count':len(plan['sources']),'model_invocations':0,'network_requests':0,
            'authorization_granted':False,'execution_ready':False,'blockers':task['gate']['reasons'],
            'next':task['gate']['next']}

# An authorized development objective is separate from the historical discovery
# proposal. It lives in the existing delivery plan, not in the model prompt.
def delivery_goal(root, proposal):
    plan = load_json(root, PLANNING + 'research-delivery-plan.json')
    goal = plan.get('development_objective')
    if goal is None:
        return None
    require(isinstance(goal, dict) and goal.get('authorized') is True
            and goal.get('authorization') == 'offline_development_only',
            'development objective not explicitly authorized')
    require(goal.get('candidate') == proposal['candidate']
            and goal.get('proposal_task') == proposal['task']
            and goal.get('proposal_sha256') == proposal['proposal_sha256'],
            'development objective does not bind current validated proposal')
    require((goal.get('model'), goal.get('effort'), goal.get('budget_profile'))
            == ('gpt-6-luna', 'low', 'delivery'), 'unsupported automatic model/budget; no escalation')
    require(goal.get('test_path') == 'memoria-engine/tests/test_research_campaign.py',
            'unknown development validation contract')
    require(isinstance(goal.get('id'), str) and goal['id'] and isinstance(goal.get('objective'), str)
            and isinstance(goal.get('read_set'), list) and isinstance(goal.get('acceptance'), list),
            'invalid development objective')
    require(all(isinstance(x, str) for x in goal['read_set'] + goal['acceptance']), 'invalid goal text')
    require(len(delivery_prompt(goal)) <= 6000, 'development objective too large')
    return goal


def delivery_prompt(goal):
    return (goal['id'] + '\n' + goal['objective'] + '\nRead set:\n- '
            + '\n- '.join(goal['read_set']) + '\nAcceptance:\n- '
            + '\n- '.join(goal['acceptance']))


def delivery_directory(directory, goal):
    # Fingerprint binds the objective and plan; new runs never overwrite receipts.
    return directory / 'delivery' / sha(json.dumps(goal, sort_keys=True, ensure_ascii=False).encode('utf-8'))


def delivery_status(directory, goal):
    p = delivery_directory(directory, goal)
    attempts = sorted(p.glob('attempt-*.json'), key=lambda x: x.stat().st_mtime)
    return {'objective_id': goal['id'], 'model_requested': goal['model'],
            'effort_requested': goal['effort'], 'budget_profile': goal['budget_profile'],
            'attempts': len(attempts), 'active_lock': (p / 'running.lock').exists(),
            'last_attempt': json.loads(attempts[-1].read_bytes()) if attempts else None,
            'live_authorized': False}


def claim_delivery(directory, goal, resume, run_id):
    p = delivery_directory(directory, goal)
    p.mkdir(parents=True, exist_ok=True)
    lock = p / 'running.lock'
    # Exclusive lock, fail closed on interrupted/crashed orchestrator.
    with lock.open('x', encoding='utf-8') as f:
        f.write(run_id + '\n')
    try:
        previous = list(p.glob('attempt-*.json'))
        require(not previous or resume, 'objective already attempted; no automatic retry. Use -Continue only after reviewing the blocker/budget.')
        attempt = p / ('attempt-' + run_id + '.json')
        with attempt.open('x', encoding='utf-8') as f:
            json.dump({'run_id': run_id, 'status': 'running'}, f)
        return lock, attempt
    except BaseException:
        lock.unlink()
        raise


def verify_delivery(root, proposal, goal, cli):
    """Independent local gate; no live source operation and no model.

    This invokes the expected offline tests and real CLI preview. It is not a
    certification of live source rights or a substitute for PR review.
    """
    import subprocess
    import sys
    test = safe_path(root, goal['test_path'])
    if not test.is_file():
        return {'passed': False, 'reason': 'expected offline campaign tests not present'}
    if cli is None:
        return {'passed': False, 'reason': 'product CLI missing'}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    tests = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', str(test)],
                           cwd=root/'memoria-engine', env=env, stdin=subprocess.DEVNULL, timeout=300)
    if tests.returncode:
        return {'passed': False, 'reason': 'offline campaign tests failed', 'exit_code': tests.returncode}
    for subcommand in ('campaign-preview', 'campaign-run'):
        p = subprocess.run([str(cli), 'sources', subcommand, '--help'], cwd=root, env=env,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        if p.returncode:
            return {'passed': False, 'reason': 'CLI contract missing: ' + subcommand}
    p = subprocess.run([str(cli), 'sources', 'campaign-preview', '--input', str(safe_path(root, proposal['artifact']))],
                       cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    if p.returncode or len(p.stdout) > 1024*1024:
        return {'passed': False, 'reason': 'offline CLI preview failed or exceeded output bound'}
    try:
        preview = json.loads(p.stdout)
    except (ValueError, TypeError):
        return {'passed': False, 'reason': 'offline CLI preview is not JSON'}
    if not (isinstance(preview, dict) and preview.get('network_authorized') is False
            and preview.get('execution_ready') is False and preview.get('query_count') == proposal['query_count']
            and preview.get('source_count') == proposal['source_count']):
        return {'passed': False, 'reason': 'preview does not preserve proposal/gates'}
    return {'passed': True, 'status': 'offline_implementation_verified', 'live_authorized': False,
            'next': 'Review PR; verify rights/access and authorize a supported bounded campaign separately.'}
