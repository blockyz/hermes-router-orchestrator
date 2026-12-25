"""Regression test: model_map route liveness vs live CLIProxyAPI catalog.

Documents and pins the Koskon route-mismatch defect (see
docs/koskon-route-mismatch-and-b0-preparation.md, tasks 1-2):

  * E:/hermes/config.yaml model_map options point at koskon model names;
  * the koskon provider is disabled in D:/cliproxy/config.yaml;
  * the live gateway catalog (fixture: fixtures/live_catalog_20261225.json,
    captured 2026-12-25) therefore lacks those models;
  * nothing in the dispatch chain validated the route against the catalog,
    so the routes remained "active" in Hermes config.

All tests are deterministic and offline: the catalog is a checked-in
fixture. One test additionally replays the REAL E:/hermes/config.yaml text
when present (skip when absent) to keep the regression pinned to the live
machine state.
"""
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from router.liveness import (  # noqa: E402
    LIVE,
    STALE_DISABLED,
    UNKNOWN,
    UNRESOLVED,
    dead_route_options,
    load_catalog_ids,
    parse_model_map_options,
    stale_routes,
)

FIXTURE = Path(__file__).parent / "fixtures" / "live_catalog_20261225.json"

# Exact option->model mapping of E:/hermes/config.yaml as of 2026-12-24 06:50
# (mtime of that file; see report section 1 mapping table).
TODAY_OPTIONS = {
    "sealion-coding": "sealion coding",
    "fast-code": "coder flash koskon",
    "deep-debug": "nemo 3 ulrta koskon",
    "deep-reasoning": "nemo 3 ulrta koskon",
}


def _catalog():
    d = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return load_catalog_ids(d)


# ---------------------------------------------------------------- today's state

def test_today_state_exactly_three_stale_koskon_routes():
    """The 2026-12-25 mismatch: 3 of 4 agentic routes dead, 1 live."""
    catalog = _catalog()
    findings = {r["option"]: r for r in stale_routes(TODAY_OPTIONS, catalog)}
    assert findings["sealion-coding"]["state"] == LIVE
    assert findings["fast-code"]["state"] == STALE_DISABLED
    assert findings["deep-debug"]["state"] == STALE_DISABLED
    assert findings["deep-reasoning"]["state"] == STALE_DISABLED
    assert "disabled" in findings["fast-code"]["reason"]


def test_dead_set_fail_closed():
    dead = dead_route_options(TODAY_OPTIONS, _catalog())
    assert dead == {"fast-code", "deep-debug", "deep-reasoning"}


def test_b0_post_state_all_live():
    """After B0 re-enables koskon (catalog +5 alias names), no dead routes."""
    catalog = _catalog() | {
        "gemma 4 koskon",
        "coder flash koskon",
        "nemo 3 ulrta koskon",
        "semo super koskon",
        "nemo light koskon",
    }
    assert dead_route_options(TODAY_OPTIONS, catalog) == set()


# ---------------------------------------------------------------- parser checks

SYNTHETIC_CONFIG = """\
delegation:
  max_concurrent_children: 4
  backend: model_map
  backends:
    model_map:
      options:
        - name: sealion-coding
          description: 'Agentic route: sealion coding.'
          provider: cli-proxy
          model: sealion coding
        - name: fast-code
          description: 'Agentic route: coder flash koskon.'
          provider: cli-proxy
          model: coder flash koskon
        - name: orphan-option
          description: 'entry without model line'
          provider: cli-proxy
"""


def test_parser_extracts_options_and_models():
    m = parse_model_map_options(SYNTHETIC_CONFIG)
    assert m == {
        "sealion-coding": "sealion coding",
        "fast-code": "coder flash koskon",
    }


def test_parser_drops_entries_without_model():
    m = parse_model_map_options(SYNTHETIC_CONFIG)
    assert "orphan-option" not in m
    findings = stale_routes({"orphan-option": ""}, _catalog())
    assert findings[0]["state"] == UNRESOLVED


# ---------------------------------------------------------------- fail-closed

def test_empty_catalog_is_unknown_not_live():
    findings = stale_routes({"fast-code": "coder flash koskon"}, [])
    assert findings[0]["state"] == UNKNOWN


def test_registry_annotation_appears_in_reason():
    reg = {"nemo 3 ulrta koskon": {"removed": False, "usage_mode": "active"}}
    findings = stale_routes({"deep-debug": "nemo 3 ulrta koskon"}, _catalog(), registry=reg)
    assert findings[0]["state"] == STALE_DISABLED
    assert "usage_mode=active" in findings[0]["reason"]


# ---------------------------------------------------------------- live replay

def test_replay_real_hermes_config_against_today_fixture():
    """Pin the regression to the real machine state (deterministic: the
    config text is parsed offline; the catalog is the checked-in fixture)."""
    real = Path("E:/hermes/config.yaml")
    if not real.exists():
        pytest.skip("E:/hermes/config.yaml not present on this host")
    options = parse_model_map_options(real.read_text(encoding="utf-8"))
    assert options.get("fast-code") == "coder flash koskon"
    assert options.get("deep-debug") == "nemo 3 ulrta koskon"
    findings = {r["option"]: r for r in stale_routes(options, _catalog())}
    assert findings["fast-code"]["state"] == STALE_DISABLED
    assert findings["sealion-coding"]["state"] == LIVE
