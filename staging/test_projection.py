import json
import os
import time

import pytest

from router.liveness import snapshot
from staging.projection import bind, publish, sync


@pytest.fixture
def home(tmp_path, monkeypatch):
    for k, v in bind(tmp_path).items():
        monkeypatch.setenv(k, v)
    for name, data in [
        (
            "config.yaml",
            {"delegation": {"backends": {"model_map": {"options": [ROW]}}}},
        ),
        (
            "provider.json",
            {"enabled": True, "provider": "loopback", "models": ["fixture"]},
        ),
    ]:
        (tmp_path / name).write_text(json.dumps(data))
    return tmp_path


ROW = {"name": "local", "model": "fixture", "provider": "loopback"}
REG = {
    "models": [
        {
            "model_id": "fixture",
            "route_name": "local",
            "provider": "loopback",
            "usage_mode": "agentic",
        }
    ]
}


@pytest.mark.parametrize(
    "case",
    [
        "ok",
        "disabled",
        "missing",
        "duplicate",
        "alias",
        "options",
        "bad",
        "stale",
        "digest",
        "atomic",
        "write",
        "rename",
        "ambiguous",
    ],
)
def test_projection(home, case, monkeypatch):
    cfg = home / "config.yaml"
    p = home / "provider.json"
    state = home / "routes.json"
    if case == "disabled":
        p.write_text(p.read_text().replace("true", "false"))
    if case == "missing":
        p.write_text(p.read_text().replace('["fixture"]', "[]"))
    if case == "duplicate":
        p.write_text(p.read_text().replace('["fixture"]', '["fixture","fixture"]'))
    if case == "alias":
        cfg.write_text(
            cfg.read_text().replace(
                json.dumps(ROW), json.dumps(ROW) + "," + json.dumps(ROW)
            )
        )
    if case == "options":
        cfg.write_text("{}")
    if case == "bad":
        p.write_text("{")
    if case in ("duplicate", "alias", "options", "bad"):
        with pytest.raises(ValueError):
            publish(home)
        assert not snapshot()
        return
    publish(home)
    if case == "stale":
        state.write_text(
            json.dumps({**snapshot(), "observed_at": int(time.time()) - 301})
        )
    if case == "digest":
        cfg.write_text(cfg.read_text() + " ")
    if case == "atomic":
        before = state.read_bytes()

        def fail(*args):
            raise OSError

        monkeypatch.setattr(os, "replace", fail)
        with pytest.raises(OSError):
            publish(home)
        assert state.read_bytes() == before and snapshot()
        return
    if case == "write":
        with pytest.raises(OSError):
            sync(REG, lambda _: os.replace(home / "absent", home / "out"))
        return
    rows = []
    reg = json.loads(json.dumps(REG))
    if case == "rename":
        reg["models"][0]["route_name"] = "different"
    if case == "ambiguous":
        reg["models"] *= 2
    if case == "ok":
        sync(reg, rows.extend)
        assert rows == [ROW]
    else:
        with pytest.raises(ValueError):
            sync(reg, rows.extend)
        assert not rows


def test_two_registry_entries_for_one_model(home):
    publish(home)
    rows = []
    with pytest.raises(ValueError):
        sync(
            {"models": [*REG["models"], {**REG["models"][0], "route_name": "second"}]},
            rows.extend,
        )
    assert not rows
