"""Explicit offline initial-assessment metadata sync; dry-run unless --apply.

Only unique exact (provider, model_id) Registry identities join input registry
rows. Attempt aliases are used only as exact model_id strings with the same
provider; no alias normalization or upstream inference. Counts are descriptive,
not task evaluations, independent trials, scores, qualification or authority.
"""

import argparse
import copy
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

# Support both `python scripts/registry_assessment.py` and module imports.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.route_snapshot import DOCS, build

MAX_BYTES = 8 * 1024 * 1024


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _constant(_):
    raise ValueError("Non-finite JSON number")


def _read(path):
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError("File exceeds size limit")
    return raw, json.loads(raw, object_pairs_hook=_unique, parse_constant=_constant)


def _identity(row, model_field="model_id"):
    if not isinstance(row, dict):
        raise ValueError("Invalid identity record")  # noqa: TRY004 - one validation error API
    values = (row.get("provider"), row.get(model_field))
    if any(not isinstance(v, str) or not v.strip() or len(v) > 512 for v in values):
        raise ValueError("Missing or invalid exact identity")
    return values


def _index(rows):
    if not isinstance(rows, list):
        raise ValueError("Records must be a list")  # noqa: TRY004 - validation error API
    result = {}
    for row in rows:
        key = _identity(row)
        if key in result:
            raise ValueError("Ambiguous duplicate provider/model identity")
        result[key] = row
    return result


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _unchanged_except_metadata(before, after):
    def stripped(document):
        result = copy.deepcopy(document)
        for row in result["models"]:
            row.pop("initial_assessment", None)
        return result
    if stripped(before) != stripped(after):
        raise ValueError("Non-metadata Registry change prohibited")


def _replace(path, content, expected):
    """Stage on the destination volume, then freshness-check immediately before replace.

    This is optimistic freshness, not an interprocess compare-and-swap lock;
    operators must exclude concurrent Registry writers while applying.
    """
    descriptor, name = tempfile.mkstemp(prefix=".registry-assessment-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, path.stat().st_mode)
        for source, digest in expected.items():
            if _digest(source.read_bytes()) != digest:
                raise ValueError("Source changed before write; rerun dry-run")
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def synchronize(registry, snapshot, input_path, *, apply=False):
    paths = [Path(p).absolute() for p in (registry, snapshot, input_path)]
    if any(p.is_symlink() for p in paths) or len({p.resolve() for p in paths}) != 3:
        raise ValueError("Distinct non-symlink source files required")
    raw_registry, current = _read(paths[0])
    raw_snapshot, assessment = _read(paths[1])
    raw_input, data = _read(paths[2])
    if not isinstance(current, dict) or not isinstance(data, dict):
        raise ValueError("Registry and input must be objects")  # noqa: TRY004 - validation error API
    installed = _index(current.get("models"))
    evidence = _index(data.get("registry"))
    observed_date = data.get("date")
    if not isinstance(observed_date, str) or date.fromisoformat(observed_date).isoformat() != observed_date:
        raise ValueError("Input requires ISO assessment date")
    attempts = data.get("attempts")
    if not isinstance(attempts, list):
        raise ValueError("Input attempts must be a list")  # noqa: TRY004 - validation error API
    counts = {}
    for attempt in attempts:
        key = _identity(attempt, "alias")
        counts[key] = counts.get(key, 0) + 1
    summaries = {}
    for key, row in evidence.items():
        checks = row.get("legacy_checks")
        if not isinstance(checks, dict) or len(checks) > 128:
            raise ValueError("Invalid legacy checks")
        categories = passed = total = unparsed = 0
        for label, value in checks.items():
            if len(label) > 128 or not isinstance(value, str) or len(value) > 2048:
                raise ValueError("Invalid legacy check value")
            match = re.fullmatch(r"(\d{1,9})/(\d{1,9})(?: \(.*\))?", value)
            if not match:
                unparsed += 1
                continue
            p, n = map(int, match.groups())
            if not 0 <= p <= n or not n:
                raise ValueError("Invalid historical check counts")
            categories += 1
            passed += p
            total += n
        summaries[key] = (categories, passed, total, unparsed)
    # Recompute all snapshot content, including its scoring-contract hash. No trust
    # in a caller-supplied snapshot label, and no network/runtime ledger access.
    try:
        rebuilt = build(data)
    except (KeyError, TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Invalid route input") from exc
    if assessment != rebuilt:
        raise ValueError("Snapshot does not match input recomputation")
    updated = copy.deepcopy(current)
    changed = 0
    for row in updated["models"]:
        key = _identity(row)
        if key not in evidence:
            continue
        categories, passed, total, unparsed = summaries[key]
        metadata = {
            "schema_version": 1,
            "source": "route-snapshot.json + route-input.json; offline recomputation",
            "snapshot_sha256": _digest(raw_snapshot),
            "input_sha256": _digest(raw_input),
            "contract_sha256_lf": rebuilt["sha256_lf"],
            "date": observed_date,
            "identity_match": "EXACT_PROVIDER_MODEL_ID",
            "quality": "NOT_PRODUCED",
            "qualification": "INDETERMINATE",
            "historical_interpretation": "DESCRIPTIVE_ONLY_NOT_SCORE_OR_QUALIFICATION",
            "historical_check_categories": categories,
            "historical_checks_passed": passed,
            "historical_checks_total": total,
            "historical_checks_unparsed": unparsed,
            "historical_attempt_count": counts.get(key, 0),
        }
        if row.get("initial_assessment") != metadata:
            row["initial_assessment"] = metadata
            changed += 1
    _unchanged_except_metadata(current, updated)
    content = (json.dumps(updated, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf8")
    expected = dict(zip(paths, map(_digest, (raw_registry, raw_snapshot, raw_input)), strict=True))
    if apply and changed:
        _replace(paths[0], content, expected)
    return {
        "mode": "APPLIED" if apply else "DRY_RUN",
        "changed_records": changed,
        "matched_records": len(installed.keys() & evidence.keys()),
        "unmatched_registry_records": len(installed.keys() - evidence.keys()),
        "registry_sha256_before": _digest(raw_registry),
        "registry_sha256_after": _digest(content) if changed else _digest(raw_registry),
        "interpretation": "Metadata only; no quality score, qualification or operational changes",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--snapshot", type=Path, default=DOCS / "route-snapshot.json")
    parser.add_argument("--input", type=Path, default=DOCS / "route-input.json")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        result = synchronize(args.registry, args.snapshot, args.input, apply=args.apply)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        # Never echo arbitrary Registry/input values (potentially private).
        parser.exit(2, "Assessment sync rejected: invalid, stale or unreadable local source.\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
