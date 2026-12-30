# Current CLI release gates — 2026-12-30

Baseline `1a8ce89492efba83ccb32bb8350fda8abbac2a23` on canonical `master`; current mission has not changed runtime behavior. Documentation/audit publication `e37ad7bab1ba76c174e7b6905ffa5d3eaa06f526` was pushed and independently remote-verified; the follow-up status checkpoint changes documentation only. These are capability gates, not a count of passed catalog scenarios. No Desktop gate or production activation.

| Gate | Current measured result | Scope / limitation |
|---|---|---|
| Full deterministic regression | CONTROLLED PASS: `python3 -B -m pytest -q --ignore=data --tb=short --junitxml=data/verification/canonical-docs-1230/full.xml`, exit 0; 967 tests + 3 subtests, 346.24 s | XML independently parsed: 967 testcase records, 0 failures, 0 errors; SHA256 `cfaea10588e733e4c5306a3f2e82122da0e3ce78f85943a8fca55a0f1ae3d95c`. No live-provider qualification inferred. |
| Existing Ruff scope | PASS: `python3 -m ruff check orchestrator router desktop_router wp2a_entry_point.py wp2a_fixture.py`, exit 0 | Source lint, not behavioral acceptance. |
| Existing configured Mypy | PASS: `python3 -m mypy orchestrator router wp2a_entry_point.py wp2a_fixture.py`, exit 0, 64 source files; MI worker separately 1 file PASS | `check_untyped_defs=False`, not strict whole-product proof. |
| Expanded Mypy including plugin | FAIL: 2 `no-redef` errors, `desktop_router/project.py:18` (`check_path`, `require`) | Expanded 84-file check is outside prior gate; unchanged baseline source has conditional import declarations. Retain limitation rather than report whole-product typing PASS. |
| Byte compilation | PASS: `python3 -m compileall -q orchestrator router desktop_router scripts skills/model-intelligence`, exit 0 | No execution proof. |
| Canonical doc links | PASS: canonical local-path checker, final count recorded at closeout | Historical provenance links, anchors and remote availability are outside this checker. |
| Public installed CLI | Metadata commands PASS; public managed-chat acceptance NOT RUN; see [CLI evidence](CANONICAL_CLI_EVIDENCE.md) | Direct AIAgent/Host smoke is supplemental, never public-command proof. |
| Requirement behavior gates | See [14-behavior traceability](REQUIREMENT_TRACEABILITY.md) | Distinguish implemented components, controlled tests, historical LIVE and unexercised public CLI surfaces. |
| Frozen scoring formula | NOT_IMPLEMENTED as a complete numerical pipeline; [audit](SCORING_IMPLEMENTATION_AUDIT.md) | `quality_score: NOT_PRODUCED`; metadata/operator preference and documentation coverage are not graded quality. |
| UNKNOWN no replay | Historical hybrid exposure held; read-only reconciliation in [CLI evidence](CANONICAL_CLI_EVIDENCE.md) | No provider call, release, alternate-pool escape or ambiguous replay. |
| Live-provider qualification | UNKNOWN / external verification limitation | Successful live hybrid, actual failure/fallback and upstream overlap/capacity not manufactured; unavailable access does not block deterministic implementation/publication. |

## Audit integration

Read-only retained ledger: 16 CONSUMED + 1 UNKNOWN_OUTCOME, one null Host report, SHA256 unchanged `9a79c7e192e5a75dbbcf14f08d0e08e98a3273ff79cec9d4c0f5e24ed9e3b723`. Public CLI version/help exit 0; 11 focused offline cases passed in 7.85 s. These cases are included in the full suite, not additional unique coverage. Existing persistent installs are stale; cold plugin absence/sticky intent, same-Run crash continuation and an egress-contained public-chat runner remain repository/integration work. They are not excused as provider-access limitations.

## Completion decision

**Product Complete NOT ESTABLISHED.** Current [status](PROJECT_STATUS.md) and [traceability](REQUIREMENT_TRACEABILITY.md) state concrete implementation/CLI gaps. Green regression and publication do not close these gaps. Preserve original scenario IDs, frozen scoring bytes, canonical 15 principles, provider evidence, source provenance and unresolved effects. No automatic rescoring, no normal-profile mutation.

[Historical release crosswalk](archive/canonicalization-baseline/RELEASE_GATES_2026-12-30.md) retains earlier exact Run identities and claims without promoting them to fresh current-tree evidence.
