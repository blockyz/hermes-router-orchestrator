"""The checked-in fixture must expose a real defect before the managed repair."""
import json
from pathlib import Path
from runpy import run_path


def test_fixture_has_endpoint_regression():
    root = Path(__file__).resolve().parents[1] / "vertical-slice-fixture"
    inclusive = run_path(str(root / "source.py"))["inclusive"]
    cases = json.loads((root / "tests.json").read_bytes())
    assert any(inclusive(n) != expected for n, expected in cases)
