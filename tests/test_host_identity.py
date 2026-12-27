import json

import pytest

from desktop_router.test_managed import child, job  # noqa: F401
from desktop_router.worker import execute


def test_host_loss(job, tmp_path):  # noqa: F811
    _, rows, wire = job
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))

    def send(key, text="release"):
        return execute(
            {"task": text, "contract": {"tasks": [child()]}},
            tmp_path,
            catalog,
            tmp_path / "config.yaml",
            {r["model_id"] for r in rows},
            wire,
            origin=key,
        )

    result = send("one")
    assert result["parent_accepted"]
    assert send("one") == result and wire.post.call_count == 1
    with pytest.raises(ValueError):
        send("one", "other")
    assert send("two")["run_id"] != result["run_id"] and wire.post.call_count == 2


@pytest.mark.parametrize("failure", ["parent", "timeout", "crash"])
def test_no_replay(job, tmp_path, failure):  # noqa: F811
    _, rows, wire = job
    catalog = tmp_path / "registry.json"
    catalog.write_text(json.dumps({"models": rows}))

    def send():
        return execute(
            {"task": "work", "contract": {"tasks": [child()], "joined": "different"}},
            tmp_path,
            catalog,
            tmp_path / "config.yaml",
            {"z"},
            wire,
            origin="same",
        )

    if failure == "crash":
        wire.post.side_effect = SystemExit()
        with pytest.raises(SystemExit):
            send()
        assert send()["status"] == "UNKNOWN"
    else:
        if failure == "timeout":
            wire.post.side_effect = TimeoutError()
        first = send()
        assert not first["parent_accepted"] and send() == first
        if failure == "parent":
            assert first["artifacts"]["build"]["content"] == "ok"
    assert wire.post.call_count == 1


def _race(home, barrier, queue):
    import os

    from desktop_router.test_managed import reply
    from desktop_router.worker import KEY
    from router import registry

    registry.ROUTER_DB = str(home / "ledger.db")
    os.environ[KEY] = "offline"
    os.environ["ROUTER_MAIN_MODEL"] = "ordinary"

    class Wire:
        def post(self, *args):
            queue.put("sent")
            return reply()

    barrier.wait(timeout=20)
    result = execute(
        {"task": "work", "contract": {"tasks": [child()]}},
        home,
        home / "registry.json",
        home / "config.yaml",
        {"z"},
        Wire(),
        origin="one",
    )
    queue.put(result["status"])


def test_two_workers(tmp_path):
    import multiprocessing as mp

    from desktop_router.test_managed import route

    (tmp_path / "registry.json").write_text(
        json.dumps({"models": [route("z", "koskon")]})
    )
    (tmp_path / "config.yaml").write_text("{}")
    barrier = mp.Barrier(2)
    queue = mp.Queue()
    workers = [
        mp.Process(target=_race, args=(tmp_path, barrier, queue)) for _ in range(2)
    ]
    for proc in workers:
        proc.start()
    for proc in workers:
        proc.join(30)
        assert proc.exitcode == 0
    events = [queue.get(timeout=3) for _ in range(3)]
    assert events.count("sent") == 1 and "SUCCEEDED" in events and queue.empty()
