#!/usr/bin/env python3
"""Read-only bounded planner view with separate research delivery priority."""
import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=Path(__file__).with_name('current-work.json'))
    parser.add_argument('--plan', type=Path, default=None)
    args = parser.parse_args()
    with args.file.open(encoding='utf-8') as stream:
        doc = json.load(stream)
    increment = doc.get('increment') or {}
    next_action = doc.get('next_action') or {}
    routing = doc.get('routing') or {}
    for key, value in (
        ('status', doc.get('status')),
        ('increment', increment.get('id')),
        ('title', increment.get('title')),
        ('updated_at', doc.get('updated_at')),
        ('verification', (doc.get('verification') or {}).get('result')),
        ('next_action', next_action.get('mode')),
        ('next_description', next_action.get('description')),
        ('routing_policy', routing.get('policy_version')),
        ('history_notes', len(doc.get('session_notes') or [])),
    ):
        print(f'{key}: {str(value)[:360]}')
    path = args.plan or args.file.with_name('research-delivery-plan.json')
    if not path.is_file():
        print('research_plan: unavailable; consult current-focus.md')
        return 0
    try:
        plan = json.loads(path.read_text(encoding='utf-8'))
        if plan.get('kind') != 'research_delivery_priority' or plan.get('status') != 'proposed_not_selected':
            raise ValueError('invalid plan')
        candidate = next(c for c in plan['candidates'] if c['id'] == plan['next_candidate'])
        if candidate.get('state') != 'not_selected' or plan.get('authorization_granted') is not False:
            raise ValueError('invalid candidate boundary')
    except (OSError, ValueError, TypeError, KeyError, StopIteration, AttributeError):
        print('research_plan: invalid; consult current-focus.md; do not select automatically')
        return 2
    print('priority_authority: current-focus.md (2026-12-12 direction)')
    print(f'default_mode: {plan["default_mode"]}')
    if doc.get('status') in ('completed', 'uninitialized', 'superseded'):
        print('next_description_scope: previous planner snapshot, not active priority')
        print(f'proposed_next: {candidate["id"]} — {candidate["title"]}')
        print(f'if_blocked: report blocker; propose {plan["fallback_candidate"]} for approval')
    else:
        print('proposed_next: not selected; verify current planner work against focus')
    print('authorization: none granted by plan; review and canonical apply distinct')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
