"""Keep the public entrypoint short, truthful and runnable without providers."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_readme_distinguishes_current_demo_from_live_acceptance():
    text = (ROOT / 'README.md').read_text(encoding='utf-8')
    assert '## Quickstart' in text
    assert '```mermaid' in text
    assert 'scripts/native_cli_acceptance.py --review --controls' in text
    assert 'Product Complete: NO' in text
    assert 'ONE_SHOT' in text and 'HYBRID' in text
    assert 'License' in text
    assert '110-second execution budget' not in text
    assert len(text.encode('utf-8')) < 6500


def test_resume_note_is_bounded_and_preserves_recovery_authority():
    text = (ROOT / 'note.md').read_text(encoding='utf-8')
    assert len(text.encode('utf-8')) < 14000
    assert '328ad8423290550e0f46e69cb914a7dcf09566f9' in text
    assert 'git show' in text
    assert '32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff' in text
    assert 'T2' in text and 'T3' in text and 'T4' in text
    assert 'UNKNOWN' in text


def test_ci_is_explicitly_offline_and_uses_windows():
    text = (ROOT / '.github/workflows/offline-checks.yml').read_text(encoding='utf-8')
    assert 'windows-latest' in text
    assert 'check_canonical_docs.py' in text
    assert 'tests/test_repository_onboarding.py' in text
    assert 'tests/test_scoring_math.py' in text
    assert 'permissions:\n  contents: read' in text
    assert 'hermes.exe chat' not in text
