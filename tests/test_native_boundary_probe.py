"""Read-only boundary inventory must never turn API presence into admission proof."""
import importlib.util
from pathlib import Path


def load_probe():
    path = Path(__file__).resolve().parents[1] / "scripts/native_boundary_probe.py"
    assert path.is_file(), "Missing deterministic native boundary probe"
    spec = importlib.util.spec_from_file_location("native_boundary_probe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_missing_source_fails_closed(tmp_path):
    probe = load_probe()
    report = probe.inspect_source(tmp_path)
    assert report["integration_ready"] is False
    assert report["status"] == "BLOCKED"
    assert report["missing_files"]
    assert report["inference_calls"] == 0
    assert probe.exit_code(report) != 0


def test_source_inventory_never_executes_or_leaks_literals(tmp_path):
    probe = load_probe()
    relative = "providers/base.py"
    source = tmp_path / relative
    source.parent.mkdir(parents=True)
    source.write_text(
        'raise RuntimeError("SECRET_SENTINEL")\n'
        'class ProviderProfile:\n'
        '    def create_client(self, **kwargs): pass\n'
        '    # def build_client_kwargs_extras(self): pass\n',
        encoding="utf-8",
    )
    report = probe.inspect_source(tmp_path)
    import json
    assert "SECRET_SENTINEL" not in json.dumps(report)
    assert report["capabilities"]["provider_client"]["present"] is True
    assert report["capabilities"]["provider_client_defaults"]["present"] is False
    assert len(report["source_files"][relative]["sha256"]) == 64
    assert report["integration_ready"] is False


def test_malformed_source_has_safe_actionable_error(tmp_path):
    probe = load_probe()
    path = tmp_path / "providers/base.py"
    path.parent.mkdir(parents=True)
    path.write_text('class SECRET_SENTINEL(:', encoding="utf-8")
    report = probe.inspect_source(tmp_path)
    assert report["source_errors"] == [{"path": "providers/base.py", "error": "SyntaxError"}]
    assert report["action"]


def test_complete_symbol_inventory_still_requires_semantic_evidence(tmp_path):
    probe = load_probe()
    grouped = {}
    for relative, symbol in probe.CAPABILITIES.values():
        grouped.setdefault(relative, []).append(symbol)
    for relative, symbols in grouped.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        declarations = []
        classes = {}
        for symbol in symbols:
            if "." in symbol:
                owner, method = symbol.split(".")
                classes.setdefault(owner, []).append(f"    def {method}(self): pass\n")
            else:
                declarations.append(f"def {symbol}(): pass\n")
        declarations += [f"class {name}:\n" + "".join(methods) for name, methods in classes.items()]
        path.write_text("".join(declarations), encoding="utf-8")
    report = probe.inspect_source(tmp_path)
    assert all(item["present"] for item in report["capabilities"].values())
    assert report["missing_files"] == []
    assert set(report["guarantees"].values()) == {"UNVERIFIED"}
    assert probe.exit_code(report) == 2


def test_cli_prints_json_and_nonzero_without_imports(tmp_path, capsys):
    import json
    probe = load_probe()
    assert probe.main(["--source-root", str(tmp_path)]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report == probe.inspect_source(tmp_path)
    assert report["imports_installed_code"] is False
    assert report["upstream_contract"]["status"] == "PROPOSED_NOT_SHIPPED_API"
