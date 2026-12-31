"""Keep owner decisions discoverable at mandatory resume/acceptance entrypoints."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_windows_cli_only_is_explicit_at_resume_and_operator_entrypoints():
    for name in ('AGENTS.md', 'note.md', 'docs/PRODUCT_CONTRACT.md',
                 'docs/PRODUCT_DEFINITION.md', 'docs/CLI_OPERATOR_GUIDE.md',
                 'skills/advanced-router-orc/SKILL.md'):
        text = (ROOT / name).read_text(encoding='utf-8')
        assert 'CLI' in text, name
        assert 'Docker' in text and 'WSL' in text, name
        assert 'Desktop' in text, name


def test_skill_declares_fixture_limits_are_not_product_request_limits():
    text = (ROOT / 'skills/advanced-router-orc/SKILL.md').read_text(encoding='utf-8')
    assert 'User Request → Skill → Successful Delivery' in text
    assert 'fixture' in text
    assert 'Hermes owns native retries' in text
    assert 'not universal request restrictions' in text
    assert 'X:/hermes-router-orchestrator' in text
    assert 'origin/master' in text
