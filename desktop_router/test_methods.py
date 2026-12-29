"""Dual-mode routes keep independent method/capability evidence."""
from desktop_router.test_managed import child, job, reply  # noqa: F401
from router import registry


def test_dual_mode_evidence():
    row={'model_id':'main','provider':'sealion','usage_mode':'active','enabled':True,
         'managed_worker':True,'verification_status':'verified','shared_quota_group':'sealion',
         'verified_method':'AGENTIC','verified_capability':'ROUTINE_CODING',
         'evidence_source':'observed:agentic','tool_calling':True,
         'method_evidence':{'ONE_SHOT':{'capability':'ONE_SHOT_TEXT','source':'observed:one-shot'}}}
    assert registry.managed_evidence(row).adapter=='AGENTIC'
    text=registry.managed_evidence(row,mode='ONE_SHOT')
    assert text.adapter=='ONE_SHOT' and text.capability_group=='ONE_SHOT_TEXT'
    assert registry.managed_evidence(row,mode='INVALID') is None
    row['method_evidence']['ONE_SHOT']['source']=''
    assert registry.managed_evidence(row,mode='ONE_SHOT') is None


def test_dual_mode_main_receives_scoped_recovery_grant(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [rows[0], rows[-1]]
    main = rows[-1]
    main.update(verified_method='AGENTIC', verified_capability='ROUTINE_CODING',
                tool_calling=True,
                method_evidence={'ONE_SHOT': {'capability': 'ONE_SHOT_TEXT',
                                              'source': 'observed:one-shot'}})
    wire.post.side_effect = [reply(code=503), reply()]
    result = run(child(), recover=True)
    attempts = result['task_outputs']['build']['attempts']
    assert [a['selected_model'] for a in attempts] == ['z', 'sealion coding']
    assert attempts[-1]['role'] == 'main_worker'
    assert result['parent_accepted'], result['task_outputs']


def test_dual_mode_main_when_no_specialist_exists(job):  # noqa: F811
    run, rows, wire = job
    rows[:] = [rows[-1]]
    rows[0].update(verified_method='AGENTIC', verified_capability='ROUTINE_CODING',
                   tool_calling=True,
                   method_evidence={'ONE_SHOT': {'capability': 'ONE_SHOT_TEXT',
                                                 'source': 'observed:one-shot'}})
    result = run(child(), recover=True)
    attempts = result['task_outputs']['build']['attempts']
    assert result['parent_accepted']
    assert len(attempts) == wire.post.call_count == 1
    assert attempts[0]['role'] == 'main_worker'
    assert attempts[0]['selected_model'] == 'sealion coding'
