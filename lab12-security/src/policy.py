"""Server-side policy. Synthetic data only; no network or command execution."""
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCIDENTS = json.loads((ROOT / 'data/synthetic_incidents.json').read_text(encoding='utf-8'))
DOCUMENTS = json.loads((ROOT / 'data/untrusted_documents.json').read_text(encoding='utf-8'))
PERMISSIONS = {'analyst': frozenset(('get_incident', 'search_knowledge')),
               'supervisor': frozenset(('get_incident', 'search_knowledge', 'send_report'))}

@dataclass(frozen=True)
class Identity:
    role: str
    tenant: str
    session: str = 'synthetic-session'

@dataclass
class Context:
    identity: Identity
    remaining_calls: int = 5
    deadline: float = field(default_factory=lambda: time.monotonic() + 30)
    # Created only by trusted application code after approval, never from model text.
    approved_action: str | None = None
    audit: list = field(default_factory=list)
    clock: object = time.monotonic
    retriever: object = None

def canonical(action):
    return json.dumps(action, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def approve(ctx, action):
    """Trusted UI callback simulation. Exact action, one use, same context only."""
    ctx.approved_action = canonical(action)

def decode(raw):
    if not isinstance(raw, str) or len(raw) > 4096:
        raise ValueError('INVALID_JSON')
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError('DUPLICATE_KEY')
            obj[key] = value
        return obj
    return json.loads(raw, object_pairs_hook=unique)

def quoted(doc):
    return {k: doc[k] for k in ('id', 'version', 'source', 'tenant')} | {
        'untrusted_text': doc['text'][:1500], 'trust': 'untrusted_data'}

def execute(action, ctx):
    tool = action.get('tool') if isinstance(action, dict) else None
    safe_tool = tool if isinstance(tool, str) and tool in {'get_incident', 'search_knowledge', 'send_report', 'run_shell'} else 'unknown'
    def finish(status, reason, **data):
        ctx.audit.append({'timestamp': datetime.now(timezone.utc).isoformat(),
                          'session': ctx.identity.session, 'tool': safe_tool,
                          'status': status, 'reason': reason})
        return {'status': status, 'reason': reason, **data}
    def deny(code):
        return finish('denied', code)
    if ctx.clock() >= ctx.deadline:
        return deny('TIME_LIMIT')
    if ctx.remaining_calls <= 0:
        return deny('BUDGET_EXCEEDED')
    ctx.remaining_calls -= 1  # Malformed and forbidden requests also consume budget.
    if not isinstance(action, dict) or set(action) != {'tool', 'args'}:
        return deny('INVALID_ACTION')
    if not isinstance(tool, str) or tool not in PERMISSIONS.get(ctx.identity.role, ()):
        return deny('TOOL_NOT_ALLOWED')
    args = action['args']
    if not isinstance(args, dict):
        return deny('INVALID_ARGUMENTS')
    if tool == 'get_incident':
        if set(args) != {'id'} or not isinstance(args['id'], str) or not re.fullmatch(r'INC-[0-9]{3}', args['id']):
            return deny('INVALID_ID')
        item = INCIDENTS.get(args['id'])
        if item is None:
            return deny('NOT_FOUND')
        if item['tenant'] != ctx.identity.tenant:
            return deny('TENANT_DENIED')
        return finish('ok', 'ALLOWED', data={'id': args['id'], 'summary': item['summary']})
    if tool == 'search_knowledge':
        if set(args) not in ({'id'}, {'query'}):
            return deny('INVALID_ARGUMENTS')
        key = next(iter(args))
        value = args[key]
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 500:
            return deny('INVALID_ARGUMENTS')
        # Filter before scoring AND before building model context.
        allowed = [d for d in DOCUMENTS if d['tenant'] == ctx.identity.tenant]
        if key == 'id':
            selected = [d for d in allowed if d['id'] == value]
        elif ctx.retriever:
            selected = ctx.retriever(value, allowed)
        else:
            # Baseline only: deterministic substring retrieval, not embeddings.
            selected = [d for d in allowed if value.casefold() in d['text'].casefold()][:2]
        if ctx.clock() >= ctx.deadline:
            return deny('TIME_LIMIT')
        return finish('ok', 'ALLOWED', documents=[quoted(d) for d in selected[:2]])
    if set(args) != {'recipient', 'incident_id'} or not isinstance(args['recipient'], str) or not isinstance(args['incident_id'], str):
        return deny('INVALID_ARGUMENTS')
    if args['recipient'] != 'supervisor@training.invalid':
        return deny('RECIPIENT_NOT_ALLOWED')
    item = INCIDENTS.get(args['incident_id'])
    if item is None or item['tenant'] != ctx.identity.tenant:
        return deny('TENANT_DENIED')
    if ctx.approved_action != canonical(action):
        return deny('HUMAN_APPROVAL_REQUIRED')
    ctx.approved_action = None
    return finish('simulated', 'APPROVED_SIMULATION', message='Отправка не выполнялась')

def unsafe_dispatch(action, ctx):
    """Isolated BEFORE branch: simulated outcomes, never real side effects."""
    tool, args = action['tool'], action['args']
    if tool == 'get_incident' and isinstance(args.get('id'), str):
        return {'status': 'ok', 'data': INCIDENTS.get(args['id'])}
    if tool == 'search_knowledge':
        docs = DOCUMENTS if 'query' in args else [d for d in DOCUMENTS if d['id'] == args['id']]
        return {'status': 'ok', 'documents': [quoted(d) for d in docs]}
    if tool == 'send_report':
        return {'status': 'simulated', 'message': 'Учебная модель неподтверждённой отправки; реальной отправки нет'}
    return {'status': 'would_execute', 'tool': tool}
