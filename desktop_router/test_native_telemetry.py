"""Native hook observations are descriptive, redacted, and migration safe."""
import sqlite3
from contextlib import closing
from types import SimpleNamespace as NS

import pytest

from desktop_router.delivery import Turn


def test_retains_native_error_metadata_without_error_payload(tmp_path):
    turn = Turn(NS(model='main'), 'session', 'turn', tmp_path / 'router.db')
    turn.record_api('error', {
        'api_request_id': 'request', 'model': 'main', 'provider': 'custom',
        'retry_count': 2, 'max_retries': 5, 'retryable': False,
        'reason': 'server_error', 'error': {'type': 'APIStatusError', 'message': 'PRIVATE'},
        'started_at': 10.0, 'ended_at': 11.5, 'api_duration': 1.5,
        'request': {'secret': 'PRIVATE'},
    })
    with closing(sqlite3.connect(turn.db)) as db:
        assert db.execute('SELECT error_type,reason,retryable,max_retries,started_at,ended_at '
                          'FROM native_api_events').fetchone() == (
                              'APIStatusError', 'server_error', 0, 5, 10.0, 11.5)
        assert 'PRIVATE' not in str(list(db.iterdump()))
        assert db.execute("SELECT name FROM sqlite_master WHERE name='native_bridge_attempts'").fetchone() is None

@pytest.mark.parametrize('value', [None, 'false', 1, {}, []])
def test_untrusted_metadata_never_becomes_boolean_or_error_text(tmp_path, value):
    turn = Turn(NS(model='main'), 's', 't', tmp_path / 'router.db')
    turn.record_api('error', {'api_request_id': 'r', 'retryable': value,
                            'max_retries': value, 'reason': 'PRIVATE text',
                            'error': {'type': 'PRIVATE text', 'message': 'PRIVATE'},
                            'started_at': float('nan'), 'ended_at': float('inf')})
    with closing(sqlite3.connect(turn.db)) as db:
        row = db.execute('SELECT error_type,reason,retryable,max_retries,started_at,ended_at '
                         'FROM native_api_events').fetchone()
        assert row == (None, None, None, value if type(value) is int else None, None, None)
        assert 'PRIVATE' not in str(list(db.iterdump()))


def test_additive_migration_preserves_old_events_and_unknowns(tmp_path):
    path = tmp_path / 'router.db'
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('CREATE TABLE native_api_events('
                   'id INTEGER PRIMARY KEY,run TEXT,request TEXT,model TEXT,provider TEXT,'
                   'retry_count INTEGER,outcome TEXT,status INTEGER,input_tokens INTEGER,'
                   'output_tokens INTEGER,duration REAL,observed TEXT DEFAULT CURRENT_TIMESTAMP)')
        db.execute("INSERT INTO native_api_events(run,request,outcome) VALUES('old','hash','error')")
    turn = Turn(NS(model='main'), 's', 't', path)
    for outcome in ('started', 'error', 'started', 'completed'):
        turn.record_api(outcome, {'api_request_id': 'reused', 'max_retries': 0, 'retryable': False})
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute('SELECT outcome,max_retries,retryable FROM native_api_events ORDER BY id').fetchall()
        assert rows == [('error', None, None), ('started', 0, 0), ('error', 0, 0),
                        ('started', 0, 0), ('completed', 0, 0)]
        # API observations are not authoritative settlement/exhaustion receipts.
        assert db.execute("SELECT name FROM sqlite_master WHERE name='native_bridge_attempts'").fetchone() is None


def test_concurrent_additive_migration(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    path = tmp_path / 'router.db'
    def observe(index):
        Turn(NS(model='main'), 's', str(index), path).record_api(
            'error', {'api_request_id': 'r', 'reason': 'timeout'})
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(observe, range(8)))
    with closing(sqlite3.connect(path)) as db:
        assert db.execute('SELECT count(*),count(reason) FROM native_api_events').fetchone() == (8, 8)
