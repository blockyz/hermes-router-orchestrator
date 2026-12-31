"""Offline metadata sync: no dispatch, scoring or profile mutation."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import route_snapshot

ROOT = Path(__file__).resolve().parents[1]


def load_sync():
    spec = importlib.util.spec_from_file_location(
        "registry_assessment", ROOT / "scripts/registry_assessment.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fixture_files(tmp_path):
    data = {
        "date": "2026-12-31", "export": [], "live": [], "references": {},
        "registry": [{"provider": "p", "model_id": "m", "legacy_checks": {
            "coding": "4/4", "review": "2/3 (historical)", "unknown": "UNKNOWN"
        }}],
        "attempts": [{"provider": "p", "alias": "m", "category": "coding",
                      "mode": "AGENTIC", "kind": "initial", "duration_s": 2}],
    }
    registry = {"version": 7, "models": [
        {"provider": "p", "model_id": "m", "enabled": False,
         "evaluation": {"score": 72}, "benchmark": {"secret": "preserve"},
         "phase1c": {"tests": "4/4"}, "phase1d": {"tests": "7/7"}},
        {"provider": "other", "model_id": "m", "enabled": True},
        {"provider": "p", "model_id": "alias", "upstream_model_id": "m"},
    ]}
    paths = [tmp_path / name for name in ("registry.json", "snapshot.json", "input.json")]
    for path, value in zip(paths, [registry, route_snapshot.build(data), data], strict=True):
        path.write_text(json.dumps(value), encoding="utf8")
    return paths, registry, data


def test_checked_in_snapshot_matches_input_recomputation():
    data = json.loads((ROOT / "docs/route-input.json").read_bytes())
    snapshot = json.loads((ROOT / "docs/route-snapshot.json").read_bytes())
    assert route_snapshot.build(data) == snapshot


def test_exact_identity_metadata_only_and_idempotence(tmp_path):
    sync = load_sync()
    paths, before, _ = fixture_files(tmp_path)
    original = paths[0].read_bytes()
    report = sync.synchronize(*paths)
    assert report["changed_records"] == 1
    assert report["mode"] == "DRY_RUN"
    assert paths[0].read_bytes() == original
    result = sync.synchronize(*paths, apply=True)
    assert result["mode"] == "APPLIED"
    after = json.loads(paths[0].read_bytes())
    meta = after["models"][0].pop("initial_assessment")
    assert after == before
    assert meta["quality"] == "NOT_PRODUCED"
    assert meta["qualification"] == "INDETERMINATE"
    assert meta["historical_check_categories"] == 2
    assert meta["historical_checks_passed"] == 6
    assert meta["historical_checks_total"] == 7
    assert meta["historical_checks_unparsed"] == 1
    assert meta["historical_attempt_count"] == 1
    assert meta["snapshot_sha256"] == hashlib.sha256(paths[1].read_bytes()).hexdigest()
    assert meta["input_sha256"] == hashlib.sha256(paths[2].read_bytes()).hexdigest()
    written = paths[0].read_bytes()
    assert sync.synchronize(*paths, apply=True)["changed_records"] == 0
    assert paths[0].read_bytes() == written


@pytest.mark.parametrize("source", [0, 2])
def test_duplicate_exact_identities_rejected(tmp_path, source):
    sync = load_sync()
    paths, _, _ = fixture_files(tmp_path)
    doc = json.loads(paths[source].read_bytes())
    rows = doc["models" if source == 0 else "registry"]
    rows.append(dict(rows[0]))
    paths[source].write_text(json.dumps(doc), encoding="utf8")
    original = paths[0].read_bytes()
    with pytest.raises(ValueError, match="duplicate"):
        sync.synchronize(*paths, apply=True)
    assert paths[0].read_bytes() == original


@pytest.mark.parametrize("bad", ['{}', '{"models": [null]}',
                                  '{"models":[],"models":[]}',
                                  '{"models":[],"bad":NaN}', 'not JSON'])
def test_malformed_registry_rejected(tmp_path, bad):
    sync = load_sync()
    paths, _, _ = fixture_files(tmp_path)
    paths[0].write_text(bad, encoding="utf8")
    with pytest.raises(ValueError):
        sync.synchronize(*paths, apply=True)
    assert paths[0].read_text() == bad


@pytest.mark.parametrize("field,value", [("registry", None), ("attempts", [{}]),
                                         ("date", "bad-date"), ("export", None)])
def test_malformed_input_rejected(tmp_path, field, value):
    sync = load_sync()
    paths, _, data = fixture_files(tmp_path)
    original = paths[0].read_bytes()
    data[field] = value
    paths[2].write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ValueError):
        sync.synchronize(*paths, apply=True)
    assert paths[0].read_bytes() == original


def test_snapshot_is_recomputed_not_trusted(tmp_path):
    sync = load_sync()
    paths, _, _ = fixture_files(tmp_path)
    data = json.loads(paths[1].read_bytes())
    data["profile_default"]["quality"] = 99
    paths[1].write_text(json.dumps(data), encoding="utf8")
    with pytest.raises(ValueError, match="recomputation"):
        sync.synchronize(*paths, apply=True)


def test_freshness_prevents_replace_and_cleans_staging(tmp_path, monkeypatch):
    sync = load_sync()
    paths, _, _ = fixture_files(tmp_path)
    original = sync.os.fsync

    def concurrent_edit(fd):
        original(fd)
        paths[0].write_text('{"models": [], "concurrent": true}', encoding="utf8")

    monkeypatch.setattr(sync.os, "fsync", concurrent_edit)
    with pytest.raises(ValueError, match="changed"):
        sync.synchronize(*paths, apply=True)
    assert json.loads(paths[0].read_bytes())["concurrent"] is True
    assert not list(tmp_path.glob(".registry-assessment-*"))


def test_cli_dry_run_and_apply(tmp_path):
    paths, _, _ = fixture_files(tmp_path)
    command = [sys.executable, str(ROOT / "scripts/registry_assessment.py"),
               "--registry", str(paths[0]), "--snapshot", str(paths[1]), "--input", str(paths[2])]
    before = paths[0].read_bytes()
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["mode"] == "DRY_RUN"
    assert paths[0].read_bytes() == before
    result = subprocess.run([*command, "--apply"], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout)["changed_records"] == 1


def test_inventory_assessment_projection_is_bounded_and_allowlisted(tmp_path):
    spec = importlib.util.spec_from_file_location("worker", ROOT / "skills/model-intelligence/worker.py")
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    home = tmp_path / "home"
    path = home / "skills/model-routing-policy/registry.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"models": [{"provider": "p", "model_id": "m",
        "initial_assessment": {
            "schema_version": 1, "quality": "NOT_PRODUCED", "qualification": "INDETERMINATE",
            "source": "offline review", "date": "2026-12-31",
            "historical_checks_passed": 4, "historical_checks_total": 4,
            "historical_attempt_count": 1, "api_key": "secret-outer",
            "historical_check_categories": {"api_key": "secret-nested"},
            "input_sha256": "x" * 2049,
        }, "benchmark": {"api_key": "secret-benchmark"}}]}), encoding="utf8")
    result = worker._configured_registry(home, load_sync()._unique)
    meta = result["models"][0]["initial_assessment"]
    assert meta["quality"] == "NOT_PRODUCED"
    assert meta["historical_checks_total"] == 4
    assert set(meta["invalid_fields"]) == {"historical_check_categories", "input_sha256"}
    assert "secret-" not in json.dumps(result)
    assert "benchmark" not in result["models"][0]


def test_attempt_counts_do_not_transfer_across_provider_or_upstream(tmp_path):
    sync = load_sync()
    paths, _, data = fixture_files(tmp_path)
    data["attempts"][0]["provider"] = "other"
    paths[2].write_text(json.dumps(data), encoding="utf8")
    paths[1].write_text(json.dumps(route_snapshot.build(data)), encoding="utf8")
    sync.synchronize(*paths, apply=True)
    rows = json.loads(paths[0].read_bytes())["models"]
    assert rows[0]["initial_assessment"]["historical_attempt_count"] == 0
    assert "initial_assessment" not in rows[1]
    assert "initial_assessment" not in rows[2]


@pytest.mark.parametrize("value", [None, [], "9/4", "0/0", "x" * 2049])
def test_invalid_legacy_checks_rejected(tmp_path, value):
    sync = load_sync()
    paths, _, data = fixture_files(tmp_path)
    data["registry"][0]["legacy_checks"] = {"coding": value}
    paths[2].write_text(json.dumps(data), encoding="utf8")
    before = paths[0].read_bytes()
    with pytest.raises(ValueError):
        sync.synchronize(*paths, apply=True)
    assert paths[0].read_bytes() == before


def test_atomic_replace_failure_preserves_registry(tmp_path, monkeypatch):
    sync = load_sync()
    paths, _, _ = fixture_files(tmp_path)
    before = paths[0].read_bytes()

    def fail(*args):
        raise OSError("injected replace failure")

    monkeypatch.setattr(sync.os, "replace", fail)
    with pytest.raises(OSError):
        sync.synchronize(*paths, apply=True)
    assert paths[0].read_bytes() == before
    assert not list(tmp_path.glob(".registry-assessment-*"))
