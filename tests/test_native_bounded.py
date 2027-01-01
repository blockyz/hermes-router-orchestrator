"""Compatibility/proposal tests only; no fabricated native integration receipts."""
import pytest

from desktop_router.native_bounded import (
    NativeBoundedUnavailable,
    inspect_native_bounded,
    refuse_unverified_bounded_dispatch,
)


def sources(tmp_path, complete_extra="", call_extra=""):
    agent = tmp_path / "agent"
    agent.mkdir()
    (agent / "plugin_llm.py").write_text(
        "raise RuntimeError('inspection must not import runtime')\n"
        "class PluginLlm:\n"
        f"    def complete(self, messages, *, provider=None, model=None{complete_extra}): pass\n",
        encoding="utf-8",
    )
    (agent / "auxiliary_client.py").write_text(
        f"def call_llm(*, messages, provider=None, model=None{call_extra}): pass\n",
        encoding="utf-8",
    )
    return tmp_path


def test_current_public_option_gap_blocks_dispatch_without_import(tmp_path):
    root = sources(tmp_path)
    before = {p: p.read_bytes() for p in root.rglob("*.py")}
    result = inspect_native_bounded(root)
    assert not result.proposed_option_present
    assert result.complete_parameters == ("messages", "provider", "model")
    assert result.enforcement == "NOT_VERIFIED"
    assert result.dispatch_supported is False
    with pytest.raises(NativeBoundedUnavailable, match="SAME_ROUTE_OPTION_MISSING"):
        refuse_unverified_bounded_dispatch(result)
    assert before == {p: p.read_bytes() for p in root.rglob("*.py")}
    assert not list(root.rglob("__pycache__"))


@pytest.mark.parametrize("complete_extra,call_extra,present", [
    (", same_route_only=False", "", False),
    ("", ", same_route_only=False", False),
    (", same_route_only=False", ", same_route_only=False", True),
    (", **kwargs", ", **kwargs", False),
])
def test_proposed_additive_option_needs_both_public_layers_and_behavioral_proof(
    tmp_path, complete_extra, call_extra, present,
):
    result = inspect_native_bounded(sources(tmp_path, complete_extra, call_extra))
    assert result.proposed_option_present is present
    assert result.dispatch_supported is False
    with pytest.raises(NativeBoundedUnavailable):
        refuse_unverified_bounded_dispatch(result)


def test_positional_only_and_keyword_only_parameters(tmp_path):
    root = sources(tmp_path)
    (root / "agent/auxiliary_client.py").write_text(
        "def call_llm(task, /, *, messages, same_route_only=False): pass\n", encoding="utf-8",
    )
    result = inspect_native_bounded(root)
    assert result.call_llm_parameters == ("task", "messages", "same_route_only")


@pytest.mark.parametrize("definition", [
    "class Other:\n    def complete(self): pass\n",
    "class PluginLlm:\n    def complete(self): pass\n    def complete(self): pass\n",
    "class PluginLlm: pass\nclass PluginLlm: pass\n",
])
def test_missing_or_ambiguous_api_is_not_compatibility(tmp_path, definition):
    root = sources(tmp_path)
    (root / "agent/plugin_llm.py").write_text(definition, encoding="utf-8")
    with pytest.raises(ValueError, match="not uniquely found"):
        inspect_native_bounded(root)


def test_absent_install_does_not_create_files(tmp_path):
    absent = tmp_path / "missing"
    with pytest.raises(FileNotFoundError):
        inspect_native_bounded(absent)
    assert not absent.exists()
