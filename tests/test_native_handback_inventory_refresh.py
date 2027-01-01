"""Historical inventory rows must not become current specialist prerequisites."""
import json

from desktop_router.native_entry import invoke
from desktop_router.native_inventory import prepare
from scripts.native_cli_acceptance import inventory


def test_removed_review_inventory_does_not_block_unsent_current_handback(tmp_path):
    catalog, db = tmp_path / 'catalog.json', tmp_path / 'router.db'
    catalog.write_text(json.dumps(inventory(review=True)), encoding='utf-8')
    prepare(catalog, db)
    catalog.write_text(json.dumps(inventory()), encoding='utf-8')
    scheduler, bindings = prepare(catalog, db)
    result = invoke(None, scheduler, bindings, {'task': 'Review supplied API', 'contract': {
        'native': True, 'profile': {'capability': 'REVIEW', 'task_class': 'review'}}},
        db_path=db, session_id='original', invocation_id='fresh-job')
    assert result['main_handback']['ready'] is True
    assert result['main_handback']['reason_code'] == 'NO_QUALIFIED_SPECIALIST'
    assert result['main_handback']['dispatch_authorized'] is False
