"""Synthetic, route-attributed capability proof; never live qualification."""
import sqlite3
import time
from contextlib import closing

import pytest

from router.registry import init_router_db
from router.scheduler import Scheduler, TaskContract


def inventory(tmp_path):
    path = tmp_path / 'requirements.db'
    init_router_db(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO catalog VALUES ('candidate','provider','pool','alias','upstream','AVAILABLE',1,0,NULL)")
        db.execute("INSERT INTO access_policy VALUES ('candidate','NORMAL',NULL)")
        db.execute("INSERT INTO capability_evidence "
                   "(model_id,capability_group,task_class,adapter,tool_calling,evidence_state) "
                   "VALUES ('candidate','ROUTINE_CODING','coding','AGENTIC','VERIFIED','VERIFIED')")
    state = {'providers': {'provider': True}, 'models': {'candidate': 'provider'},
             'routes': {'candidate': 'route-A'}}
    return path, Scheduler(str(path), state_provider=lambda: state), state


def eligible(scheduler, **requirements):
    contract = TaskContract(capability='ROUTINE_CODING', task_class='coding', **requirements)
    candidates = scheduler._discover_candidates(contract)
    return scheduler._filter_eligible(candidates, contract), candidates


def test_required_repository_fails_closed_without_route_evidence(tmp_path):
    _, scheduler, _ = inventory(tmp_path)
    selected, candidates = eligible(scheduler, required_repository_access=True)
    assert not selected
    assert 'unverified_repository_access' in candidates[0].rejection_reasons


def install(path, evidence=None, **identity):
    from router.requirement_evidence import install_requirement_evidence
    proof = {'state': 'VERIFIED', 'source': 'synthetic-review',
             'valid_until': int(time.time()) + 3600, 'context_tokens': 65536,
             'output_tokens': 8192, 'tools': ['read'], 'repository_access': True}
    if evidence is not None:
        proof.update(evidence)
    binding = {'model_id': 'candidate', 'provider': 'provider', 'upstream_model_id': 'upstream',
               'route': 'route-A', 'adapter': 'AGENTIC', 'capability_group': 'ROUTINE_CODING',
               'task_class': 'coding'}
    binding.update(identity)
    with closing(sqlite3.connect(path)) as db, db:
        return install_requirement_evidence(db, **binding, evidence=proof)


def test_exact_reviewed_repository_evidence_qualifies(tmp_path):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path)
    assert eligible(scheduler, required_repository_access=True)[0]


@pytest.mark.parametrize('requirements', [
    {'required_context_tokens': 65536}, {'required_output_tokens': 8192},
    {'required_tools': ['read']}, {'tools': ['read']},
])
def test_explicit_requirement_missing_proof_fails_closed(tmp_path, requirements):
    _, scheduler, _ = inventory(tmp_path)
    assert not eligible(scheduler, **requirements)[0]


def test_combined_exact_fit_and_subset_qualifies(tmp_path):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path)
    assert eligible(scheduler, required_repository_access=True, tools=['read'],
                    required_context_tokens=65536, required_output_tokens=8192)[0]


@pytest.mark.parametrize('identity', [
    {'provider': 'other'}, {'upstream_model_id': 'other'}, {'route': 'other'},
    {'adapter': 'ONE_SHOT'}, {'capability_group': 'OTHER'}, {'task_class': 'other'},
])
def test_other_identity_cannot_supply_evidence(tmp_path, identity):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path, **identity)
    assert not eligible(scheduler, required_repository_access=True)[0]


@pytest.mark.parametrize('evidence', [
    {'state': 'UNKNOWN'}, {'state': 'CONFLICTING'}, {'source': ''},
    {'source': 'UNKNOWN'}, {'valid_until': 0}, {'valid_until': True},
    {'context_tokens': True}, {'output_tokens': -1}, {'tools': 'read'},
    {'tools': ['']}, {'repository_access': 1},
])
def test_invalid_replacement_revokes_existing_proof(tmp_path, evidence):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path)
    assert not install(path, evidence)
    assert not eligible(scheduler, required_repository_access=True)[0]


@pytest.mark.parametrize('requirements', [
    {'required_context_tokens': 65537}, {'required_output_tokens': 8193},
    {'required_tools': ['write']}, {'tools': ['READ']},
    {'required_context_tokens': True}, {'required_output_tokens': 0},
])
def test_inadequate_evidence_fails_closed(tmp_path, requirements):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path)
    assert not eligible(scheduler, **requirements)[0]


def test_route_revocation_is_rechecked(tmp_path):
    path, scheduler, state = inventory(tmp_path)
    assert install(path)
    state['routes'].clear()
    assert not eligible(scheduler, required_repository_access=True)[0]


def test_expiry_after_projection_is_rechecked(tmp_path, monkeypatch):
    path, scheduler, _ = inventory(tmp_path)
    assert install(path)
    monkeypatch.setattr('router.requirement_evidence.time.time', lambda: time.time_ns() / 1e9 + 7200)
    assert not eligible(scheduler, required_repository_access=True)[0]


def test_descriptive_legacy_budget_is_not_a_new_requirement(tmp_path):
    _, scheduler, _ = inventory(tmp_path)
    assert eligible(scheduler, context_budget=65536)[0]
