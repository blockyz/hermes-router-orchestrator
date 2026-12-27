---
name: vertical-slice-fixture
description: Isolated fixture workspace for open-ended coding/debugging vertical slice demonstration.
---
Open-ended coding/debugging task in an isolated fixture workspace. No hardcoded output. Controlled provider if no authorized live provider.

**Fixture structure:**
- `source.py`: One pure Python function with a bug
- `tests.json`: Test cases (input, expected output)
- `README.md`: Task description and acceptance criteria

**Task:** Find and fix the bug in `source.py` so all test cases pass.

**Acceptance criteria:**
1. Modified `source.py` passes all test cases in `tests.json`
2. No changes outside the authorized workspace scope
3. Tests executed with exit code 0
4. Changed files verified byte-for-byte

**Data policy:** No secrets, credentials, or production data.
