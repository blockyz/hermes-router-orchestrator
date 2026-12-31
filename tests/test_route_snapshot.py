import json
from pathlib import Path


def test_snapshot():
    from scripts.route_snapshot import build

    data = json.loads(Path("docs/route-input.json").read_text(encoding="utf8"))
    result = build(data)
    assert len(data["live"]) == 103 and len(data["registry"]) == 66
    assert len(result["routes"]) == 115
    assert result["profile_count"] == 8 * 2 * 3 * 4 * 3
    assert len({r["id"] for r in result["routes"]}) == 115
    assert "deepseek-v4.1-flash" in result["unresolved_live"]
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
