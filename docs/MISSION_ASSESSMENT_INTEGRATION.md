# Static evidence ingestion and four derived matrices — 2026-12-30

## Outcome and boundaries

Implemented an explicit, offline `assess_evidence` operation and canonical matrices A–D. All views derive from the same assessment reports and validation records, not separate routing configuration. Unreviewed evidence remains descriptive/INDETERMINATE; submitted labels cannot manufacture independent evidence. No Provider traffic, live qualification, ledger/profile edits, activation, automatic scoring, commits or pushes were performed by this worker.

Source: `X:/hermes-router-orchestrator`, existing `master`, baseline HEAD `2f1e2c9824935adc1403efbcda8c5f1ca450e7b1` tracking `origin/master`. Start verified root/branch/upstream/HEAD/status/worktrees/remotes. The pre-existing stale prunable worktree registration was untouched. Other workers own recovery/public CLI files and shared status/index/note.

## Exact APIs and trust semantics

- `router.intelligence.query(db, {"assess_evidence": bundle})` bypasses SQLite entirely. The JSON operation **never** accepts trust or an operator flag as adjudication authority.
- `router.scoring_evidence.assess_evidence(bundle, *, trusted_review=None)` is the trusted-application boundary. Only authorized application/operator code may supply the keyword review. This is a dependency-injected external attestation, **not** source verification, a digital signature, authentication or a new evaluator. An application that derives it from model/Skill JSON violates the boundary.
- Review requires the exact canonical `bundle_sha256`, reviewer, source, reviewed_at, and per-assessment entries keyed by assessment ID. These entries explicitly attest independence, adjudication validity, population representativeness, direct role/mode evidence, exact capability states and source references. Operational totals and pairwise comparability require separate attestations. Changing any bundle field invalidates an existing review.
- `fingerprint(value)` uses deterministic JSON (sorted keys, compact separators, no NaN) and SHA256. Bundle, original evidence snapshot and trusted review fingerprints remain in the result.
- Existing `score_snapshot` and `router.scoring.assess` remain compatibility **caller-assertion arithmetic**, visibly labelled as such. They do not become trusted ingestion or activated preference.
- Existing ledger `evidence_review` is unchanged and returns conditional observations/NOT_PRODUCED. It cannot infer rubric grades, independent scenarios, scenario comparability or benchmark representativeness. No ledger-to-qualified-benchmark adapter is claimed.

### Bundle schema

`{"purpose":"SYNTHETIC"|"EXISTING_EVIDENCE", "inventory":[...], "snapshots":[...]}`. Synthetic tests explicitly use SYNTHETIC identities and purpose. Each snapshot retains the existing `router.scoring.assess` schema: versioned policy/inventory/evidence/date, canonical profile and candidates. Candidate fingerprints require explicit revision, serving configuration, acceptance method, scenario set, prompt/context reference, tool/adapter environment, generation settings, budgets, retry/fallback policy and observation date. Unknown/missing fingerprint fields and identity/serving mismatches block strong qualification rather than becoming defaults.

Each inventory row identifies exact route/model/provider/revision/serving, separate Main assignment and operational designation, and optional `facts`. Capability facts are lists of `{value, provenance, source, observed_at, unit?}` under the allowlisted Matrix C fields. Both conflicting claims survive; missing values display UNKNOWN, conflicts display CONFLICTING and conservatively block the Route's assessment. Documentation/configuration are never promoted to independent behavioral proof. No inferred context arithmetic or cross-unit conversion is used.

## Contract traceability

| Requirement | Implementation / deterministic verification |
|---|---|
| §§4/10 evidence applicability, fingerprints, unknown/conflict provenance | `scoring_evidence.assess_evidence`; digest binding, incomplete fingerprint, serving mismatch, repeated scenario, submitted unsupported assertion, NaN/duplicate/missing-route/fact validation tests |
| §§5/6/7 numerical gates and formula hierarchy | Existing `scoring.assess`, `scoring_math` unchanged; the ingester passes only reviewed flags/capabilities to the same formulas. Missing review disables confidence inference and quality-score production. |
| §9.1 Matrix A | `scoring_matrices.derive_matrices`: exact role/mode lists, separate Main state/designation, full profile/reference per cell; empty cells explicitly NOT_ASSESSED. No universal Coordinator summary is invented. |
| §9.2 Matrix B | Eleven mandatory workload columns as sparse lists; each entry retains mode/risk/complexity/subtype/cohort/snapshot. No Code Review→Security Review or ONE_SHOT→AGENTIC inheritance. |
| §9.3 Matrix C | Separate documented/configured/verified/reasoning/task-usable context, output/tools/protocol/reliability/adapter/serving/quota fields, sourced records and explicit unknown/conflict states. No fabricated limits. |
| §9.4 Matrix D | Full assessment endpoints/gates/counts/conditions/tiers/designations, assessed vs qualified single risk/complexity sets, capability states, scoped oriented pairwise relationships, metadata and measurements. |
| §9 all views same evidence | Shared assessment IDs, bundle SHA and per-assessment snapshot/profile links across A/B/C/D; sparse multi-profile test verifies references and no inheritance. |
| On-demand / advisory-only | `intelligence.query` pure branch, worker subprocess test with absent ledger/home, existing installed operator regression; dispatch/automatic_activation false, no scheduling imports or effects. |

No frozen rubric, confidence formula, normalization anchor, provisional weight, floor, margin, taxonomy or canonical principle was changed. Existing mathematical implementation audit remains the numerical formula reference; this change supplies validation/presentation, not new scoring mathematics. All calibration remains PROVISIONAL. Actual route quality and sustainable capacity remain unestablished.

## Verification

Tests were written and exercised RED before missing-operation/matrix/review-reference/orientation/invalid-adjudication fixes, then GREEN. Final commands from the source root:

```text
python3 -m ruff format router/scoring_evidence.py router/scoring_matrices.py tests/test_scoring_evidence*.py
python3 -m ruff check router/scoring_evidence.py router/scoring_matrices.py router/intelligence.py tests/test_scoring_evidence*.py
python3 -m mypy router/scoring_evidence.py router/scoring_matrices.py router/intelligence.py
python3 -B -m pytest -q tests/test_scoring*.py tests/test_intelligence*.py tests/test_model_intelligence*.py tests/test_installed_operator.py --basetemp=E:/hermes/cache/scratch/mi-assessment-final --junitxml=data/verification/assessment-integration/final.xml
```

Final observed: Ruff PASS; Mypy PASS (3 source files); **99 passed in 48.89 s**, exit 0. XML: `data/verification/assessment-integration/final.xml`. Earlier focused iteration: 66 passed in 24.80 s (`focused.xml`), superseded by final run. New tests: 15 cases in three `test_scoring_evidence*.py` modules, including real `python -IB skills/model-intelligence/worker.py` subprocess with no home/ledger mutation. This is not public Hermes CLI acceptance or live-provider evidence.

Installer trace: `desktop_router/install.py` copies `router/*.py` via glob; new modules require no hand-maintained manifest changes. Standalone Skill worker already forwards exactly one operation into `intelligence.query`; no worker code change required. Repository Skill documentation now distinguishes ingestion from compatibility arithmetic. Installed operator regression remains passing. Public CLI harness/installed parity are the parent/CLI worker's responsibility.

## Parent independent-review correction

Independent read-only review reproduced qualification with normalized UNKNOWN Route/revision, blank acceptance-method references and incomplete subtype. Parent added `tests/test_scoring_evidence_resolved.py` (24 cases), reproduced 14 failures before repair, then enforced meaningful string references and required resolved subtype. All 39 ingestion tests pass in 2.18 s; Ruff/Mypy pass. Earlier 99-test worker evidence predates this repair; final integrated/affected results are recorded in the parent verification report.

## Changed paths and remaining work

Created `router/scoring_evidence.py`, `router/scoring_matrices.py`, three `tests/test_scoring_evidence*.py`, this report and focused XML evidence. Modified `router/intelligence.py` and repository `skills/model-intelligence/SKILL.md`. No deletions/archive operations; no frozen contract/Bible/shared status/index/note changes.

No actual inventory assessment/review was fabricated. An authorized external reviewer still must substantiate evidence claims and supply the trusted-application review; there is deliberately no chat JSON shortcut or new operator activation console. Results are static and returned to the caller, not automatically persisted/promoted. Arbitrary free-text input should contain redacted references, never secrets or full prompts. Project-wide regression, public Hermes CLI acceptance, publication and Product Complete decision remain with parent. **This worker does not claim Product Complete.**
