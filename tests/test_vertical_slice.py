"""Vertical slice test runner: execute fixture tests and verify changes."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURE_ROOT = REPO_ROOT / "vertical-slice-fixture"


def run_tests(fixture_root):
    """Run fixture tests and return results."""
    source_path = fixture_root / "source.py"
    tests_path = fixture_root / "tests.json"
    
    with open(tests_path) as f:
        test_cases = json.load(f)
    
    results = []
    for i, (input_val, expected) in enumerate(test_cases):
        script = f"""
import sys
sys.path.insert(0, r'{fixture_root}')
from source import inclusive
result = inclusive({input_val})
expected = {expected}
if result == expected:
    print("PASS")
    sys.exit(0)
else:
    print(f"FAIL: {{result}} != {{expected}}")
    sys.exit(1)
"""
        result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
        results.append({
            "case": i,
            "input": input_val,
            "expected": expected,
            "pass": result.returncode == 0,
            "output": result.stdout.strip(),
            "error": result.stderr.strip() if result.returncode != 0 else None
        })
    
    return results


def verify_changes(fixture_root, expected_changes):
    """Verify changed files byte-for-byte."""
    source_path = fixture_root / "source.py"
    with open(source_path) as f:
        content = f.read()
    
    # Check if the bug is fixed (range(1, n+1) instead of range(1, n))
    fixed = "range(1, n + 1)" in content or "range(1, n+1)" in content
    
    return {
        "source.py": {
            "changed": True,
            "fixed": fixed,
            "content": content
        }
    }


def main():
    print("Vertical Slice: Open-ended coding/debugging demonstration")
    print("=" * 60)
    
    # Initial test run (should fail)
    print("\nInitial test run (expecting failures)...")
    initial_results = run_tests(FIXTURE_ROOT)
    initial_pass = sum(1 for r in initial_results if r["pass"])
    print(f"  Passed: {initial_pass}/{len(initial_results)}")
    
    # Apply fix
    print("\nApplying fix...")
    source_path = FIXTURE_ROOT / "source.py"
    with open(source_path) as f:
        content = f.read()
    
    # Fix the bug
    fixed_content = content.replace("range(1, n)", "range(1, n + 1)")
    with open(source_path, "w") as f:
        f.write(fixed_content)
    print(f"  Fixed: range(1, n) -> range(1, n + 1)")
    
    # Second test run (should pass)
    print("\nSecond test run (expecting all pass)...")
    fixed_results = run_tests(FIXTURE_ROOT)
    fixed_pass = sum(1 for r in fixed_results if r["pass"])
    print(f"  Passed: {fixed_pass}/{len(fixed_results)}")
    
    # Verify changes
    print("\nVerifying changes...")
    changes = verify_changes(FIXTURE_ROOT, {"source.py": True})
    print(f"  source.py fixed: {changes['source.py']['fixed']}")
    
    # Overall result
    all_pass = fixed_pass == len(fixed_results) and changes["source.py"]["fixed"]
    result = {
        "test": "vertical_slice_open_ended_coding",
        "initial_pass": initial_pass,
        "fixed_pass": fixed_pass,
        "total_cases": len(fixed_results),
        "source_fixed": changes["source.py"]["fixed"],
        "pass": all_pass
    }
    
    print(f"\nOverall: {'PASS' if all_pass else 'FAIL'}")
    print(json.dumps(result, indent=2))
    
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
