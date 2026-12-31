"""Check local Markdown targets in the canonical current documentation set."""
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
CURRENT = (
    'AGENTS.md', 'README.md', 'note.md', 'docs/README.md',
    'docs/PRODUCT_DEFINITION.md', 'docs/PRODUCT_CONTRACT.md',
    'docs/PROJECT_STATUS.md', 'docs/06-model-provider-intelligence-and-scoring.md',
    'docs/RELEASE_GATES_2026-12-30.md', 'docs/REQUIREMENT_TRACEABILITY.md',
    'docs/SCORING_IMPLEMENTATION_AUDIT.md', 'docs/CANONICAL_CLI_EVIDENCE.md',
    'docs/DOCUMENTATION_MIGRATION.md', 'docs/CLI_OPERATOR_GUIDE.md',
    'docs/NATIVE_OWNERSHIP_GAPS.md', 'skills/advanced-router-orc/SKILL.md',
)


def check():
    errors = []
    links = 0
    for name in CURRENT:
        path = ROOT / name
        if not path.is_file():
            errors.append(f'{name}: missing current document')
            continue
        text = path.read_text(encoding='utf-8-sig')
        for match in re.finditer(r'(?<!!)\[[^\]]+\]\(([^)]+)\)', text):
            target = match.group(1).split(' "', 1)[0].strip('<>')
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:', target) or target.startswith('#'):
                continue
            target = unquote(target.split('#', 1)[0])
            if not target:
                continue
            links += 1
            if not (path.parent / target).exists():
                errors.append(f'{name}: missing link target {target}')
    return links, errors


if __name__ == '__main__':
    count, failures = check()
    print(f'{len(CURRENT)} current documents; {count} local links; {len(failures)} errors')
    for failure in failures:
        print(failure)
    raise SystemExit(bool(failures))
