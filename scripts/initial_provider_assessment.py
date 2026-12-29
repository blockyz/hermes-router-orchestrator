"""Explicit offline initial documentation assessment; no runtime writeback."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def assess(provider, facts):
    """Score documentation coverage, never model quality, with unknowns visible."""
    rate = facts.get('RPM', '')
    numbers = [float(x.replace(',', '')) for x in re.findall(r'\d[\d,]*(?:\.\d+)?', rate)]
    rpm = min(numbers) if numbers and not rate.startswith('~') else None
    # Five declared fields, equal coverage weights; absence is a gap, not failure.
    fields = {
        'rate': bool(numbers),
        'quota': any(k in facts for k in ('RPD', 'Daily/Monthly Token Limit', 'TPM')),
        'context': bool(re.search(r'\d', facts.get('Context', ''))),
        'models': bool(facts.get('Models')),
        'tools': bool(facts.get('Tool calling')),
    }
    retired = provider.casefold() in ('pirouter', 'freeai')
    screen = ('EXCLUDED' if retired else 'BELOW_MINIMUM' if numbers and min(numbers) < 5
              else 'DOCUMENTED_RATE_CANDIDATE' if rpm is not None else 'RATE_UNRESOLVED')
    return {'provider': provider, 'facts': facts, 'provenance': 'OWNER_SUPPLIED_DOCUMENTATION_SUMMARY',
            'documentation_coverage_score': sum(fields.values()) * 20,
            'coverage_dimensions': fields, 'quality_score': None, 'operational_score': None,
            'missing_fields': [k for k, v in fields.items() if not v],
            'rpm_documented_lower': rpm, 'agentic_rate_screen': screen,
            'designation': 'RETIRED_EXCLUDED' if retired else 'DOCUMENTARY_CANDIDATE',
            'automatic_update': False, 'dispatch_enabled': False,
            'account_headroom': 'UNKNOWN', 'tool_workflow': 'UNKNOWN'}


def build(source):
    text = source.read_text(encoding='utf-8-sig')
    entries = []
    name, facts = None, {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if ':' not in line:
            if name:
                entries.append(assess(name, facts))
            name, facts = line, {}
        else:
            key, value = line.split(':', 1)
            facts[key] = value.strip()
    if name:
        entries.append(assess(name, facts))
    if not entries or len(entries) != len({r['provider'] for r in entries}):
        raise ValueError('Empty or duplicate provider inventory')
    return {'policy': 'owner-static-documentary-v1', 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'source': source.name, 'automatic_update': False, 'live_provider_tests': 0,
            'method': '20 points per supplied rate/quota/numeric context/model/tool documentation dimension; coverage only, not quality or routing rank',
            'providers': sorted(entries, key=lambda r: (-r['documentation_coverage_score'], r['provider']))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = build(args.source)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f"Assessed {len(result['providers'])} providers; no inference; no registry activation")
