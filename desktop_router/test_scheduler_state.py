"""Native in-process scheduling must not mutate ambient route state."""
from router.scheduler import Scheduler


def test_scheduler_accepts_request_local_trusted_state(tmp_path):
    state = {'providers': {'native': True}, 'models': {'model': 'native'}}
    scheduler = Scheduler(str(tmp_path / 'router.db'), state_provider=lambda: state)
    assert scheduler._state() is state


def test_scheduler_default_remains_existing_snapshot(monkeypatch):
    from router import scheduler as module
    state = {'ordinary': True}
    monkeypatch.setattr(module, 'snapshot', lambda: state)
    assert Scheduler()._state() is state
