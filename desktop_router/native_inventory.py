"""Load explicit native bindings from trusted operator inventory, never tool JSON."""
import json
import sqlite3
from collections import Counter
from contextlib import closing

from router.capacity import allocations
from router.registry import init_router_db
from router.requirement_evidence import install_requirement_evidence
from router.scheduler import Scheduler


def _meaningful(value):
    return (isinstance(value, str) and value == value.strip()
            and bool(value) and value.upper() not in {'UNKNOWN', 'CONFLICTING'})


def valid_binding(native):
    """Require attributed binding and a meaningful reviewed evidence reference.

    A reference is provenance, not proof of per-wire enforcement or settlement.
    """
    return isinstance(native, dict) and all(
        _meaningful(native.get(key)) for key in ('provider', 'model', 'route', 'rate_evidence'))


def prepare(catalog_path, db_path):
    rows = json.loads(catalog_path.read_text(encoding='utf-8'))['models']
    limits = allocations(rows)
    selected = []
    for row in rows:
        native = row.get('native_binding')
        if (not isinstance(native, dict) or row.get('enabled') is not True
                or row.get('removed') or row.get('reserved') or row.get('excluded')
                or row.get('access_policy', 'NORMAL') != 'NORMAL'
                or row.get('verification_status') != 'verified'
                or row.get('tool_calling') is not True
                or row.get('verified_method') != 'AGENTIC'
                or row.get('provider') in {'pirouter', 'freeai', 'xai-oauth', 'codex-oauth', 'copilot-oauth'}
                or row.get('shared_quota_group') not in limits
                or limits[row['shared_quota_group']]['rpm'] < 5
                or not valid_binding(native)
                or native['provider'] != row.get('provider')
                or not all(_meaningful(row.get(k)) for k in
                           ('model_id', 'provider', 'shared_quota_group', 'evidence_source',
                            'verified_capability', 'verified_task_class'))):
            continue
        selected.append(row)
    if len({r['model_id'] for r in selected}) != len(selected):
        raise ValueError('Ambiguous native inventory')
    init_router_db(db_path)
    # Dedicated native routing tables share the existing ledger, not global env.
    # Update only attributed native inventory rows, preserving all history/holds.
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS native_inventory_models (model_id TEXT PRIMARY KEY)')
        # Invalidate only this adapter's prior projections, never reservation or
        # execution history. A refreshed route must not inherit old suitability.
        for (model,) in db.execute('SELECT model_id FROM native_inventory_models').fetchall():
            db.execute("UPDATE capability_evidence SET evidence_state='UNVERIFIED' WHERE model_id=?", (model,))
            db.execute("UPDATE catalog SET live=0, availability='UNKNOWN' WHERE model_id=?", (model,))
        for row in selected:
            model, provider, pool = row['model_id'], row['provider'], row['shared_quota_group']
            # Existing non-native evidence for this identity also cannot qualify
            # the newly bound native transport.
            db.execute("UPDATE capability_evidence SET evidence_state='UNVERIFIED' WHERE model_id=?", (model,))
            db.execute('INSERT OR IGNORE INTO native_inventory_models VALUES(?)', (model,))
            db.execute('INSERT OR REPLACE INTO catalog VALUES(?,?,?,?,?,?,1,0,NULL)',
                       (model, provider, pool, model, row['native_binding']['model'], 'AVAILABLE'))
            db.execute('INSERT OR REPLACE INTO access_policy VALUES(?,?,NULL)', (model, 'NORMAL'))
            db.execute('INSERT OR REPLACE INTO capability_evidence '
                       '(model_id,capability_group,task_class,adapter,tool_calling,evidence_source,evidence_state) '
                       "VALUES(?,?,?,'AGENTIC','VERIFIED',?,'VERIFIED')",
                       (model, row['verified_capability'], row['verified_task_class'], row['evidence_source']))
            install_requirement_evidence(
                db, model_id=model, provider=provider,
                upstream_model_id=row['native_binding']['model'],
                route=row['native_binding']['route'], adapter='AGENTIC',
                capability_group=row['verified_capability'], task_class=row['verified_task_class'],
                evidence=row.get('requirement_evidence'))
    def state():
        # Re-read so revocation or changed capacity is effective before claim.
        current = json.loads(catalog_path.read_text(encoding='utf-8'))['models']
        counts = Counter(r.get('model_id') for r in current)
        allowed = {r['model_id']: r for r in current
                   if counts[r.get('model_id')] == 1 and r in selected}
        return {'providers': {r['provider']: True for r in allowed.values()},
                'models': {k: r['provider'] for k, r in allowed.items()},
                'routes': {k: r['native_binding']['route'] for k, r in allowed.items()},
                'bindings': {k: r['shared_quota_group'] for k, r in allowed.items()},
                'allocations': allocations(current)}
    scheduler = Scheduler(str(db_path), state_provider=state)
    scheduler.inventory_order = tuple(r['model_id'] for r in selected)
    return scheduler, {r['model_id']: r['native_binding'] for r in selected}
