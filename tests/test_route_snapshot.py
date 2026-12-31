import json
from pathlib import Path


def test_duplicate_bindings_are_not_unique():
    from scripts.route_snapshot import build

    data = json.loads(Path("docs/route-input.json").read_text(encoding="utf8"))
    data["live"] = [{"owner": owner, "alias": "x"} for owner in ("a", "b", "b", "c", "d")]
    data["export"] = [dict(data["export"][0], name=owner, models=["x"], disabled=None)
                      for owner in ("a", "a", "b", "c", "e")]
    result = build(data)
    assert [(r["provider_label"], r["status"]) for r in result["reconciliation"]] == [
        ("a", "AMBIGUOUS"), ("b", "AMBIGUOUS"), ("c", "UNIQUE_LABEL"),
        ("d", "LIVE_ONLY"), ("e", "EXPORT_ONLY")]
    assert sum(len(r["live_rows"]) for r in result["reconciliation"]) == 5
    assert sum(len(r["export_ids"]) for r in result["reconciliation"]) == 5
    assert all(r["upstream"] == r["disabled"] == "UNKNOWN" for r in result["routes"])


def test_snapshot():
    from scripts.route_snapshot import build

    data = json.loads(Path("docs/route-input.json").read_text(encoding="utf8"))
    result = build(data)
    assert len(data["live"]) == 103 and len(data["registry"]) == 66
    assert len(data["export"]) == 42
    assert len(result["routes"]) == 110
    assert len(result["unresolved_bindings"]) == 35
    assert sum(r["listed"] for r in result["routes"]) == 68
    assert sum(r["disabled"] is False for r in result["routes"]) == 74
    assert sum(r["disabled"] == "UNKNOWN" for r in result["routes"]) == 10
    assert not result["dispatch_enabled"]
    assert len(result["provider_review"]) == 39
    assert result["provider_review"]["pirouter.ai"]["status"] == "RETIRED"
    assert result["provider_review"]["bynara.id"]["facts"]["rpm"] == 15
    assert result["provider_review"]["cohere.ai"]["facts"]["monthly_requests"] == 1000
    assert any(r["provider"] == "zro" and r["listed"] for r in result["routes"])
    assert all(r["model_facts"] == "UNKNOWN" for r in result["routes"]
               if r["alias"] == "google/gemma-4-31b-it")
    assert result["profile_count"] == 8 * 2 * 3 * 4 * 3
    assert len({r["id"] for r in result["routes"]}) == 110
    assert "deepseek-v4.1-flash" not in result["unresolved_live"]
    assert all(
        r["listed"] is False
        for r in result["routes"]
        if r["provider"] == "megaseek 10rpm"
    )
    assert all(
        r["agentic_screen"] == "BELOW_MINIMUM"
        for r in result["routes"]
        if r["provider"] == "uno"
    )
    assert result["profile_default"]["qualification"] == "INDETERMINATE"
    assert result["profile_default"]["quality"] == "NOT_PRODUCED"
    assert result["provisional_single_bound_n"]["LOW"] == 11
    assert result == json.loads(
        Path("docs/route-snapshot.json").read_text(encoding="utf8")
    )
