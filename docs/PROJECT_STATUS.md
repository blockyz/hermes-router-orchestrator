# Current project status — 2026-12-30

**Live website acceptance: BLOCKED.** The installed project Worker received HTTP 200 after the timeout fix, but the 8192-token response ended with `length` and no usable tool call. Temporary allocations were restored. See [mission handoff](../note.md) for CLI evidence, independent delivery and remaining requirements. This does not change the earlier narrower verdict below.

**Product Complete: GO for initial Windows CLI scope.** Not production activation or live qualification. [Verification and Run IDs](SKILL_CLI_VERIFICATION.md) · [gates](RELEASE_GATES_2026-12-30.md) · [traceability](REQUIREMENT_TRACEABILITY.md) · [handoff](../note.md).

Installed public CMD checks passed: default 11/11 and extended 18/18 including supplemental controls, 46/46 file parity. Regression 1093 passed plus three subtests, 1208.41 s. Ruff, configured Mypy (72), compilation and local link checks passed. No outstanding mandatory defect identified under the corrected contract.

- Explicit Skill dependency diagnostics passed for missing, disabled and incompatible `advanced-router-orc`. Use [explicit preload](CLI_OPERATOR_GUIDE.md); Hermes still runs Main. Synthetic instruction-following does not guarantee every model follows the Skill. Prior cold Host failures are historical observations, not fixed Host behavior.
- Native Agent, Tool and conversation recovery remain Hermes responsibilities. Router preserves managed evidence and fences unknown sends or incomplete effects. [Definitive fallback](MISSION_RECOVERY_CONTINUATION.md) requires fresh admission. Never reconstruct missing observations or replay to fill gaps.
- Public MI retrieved attributable observations from a disposable ledger. Default unattended Python can be denied; use an approved local operation. [Static assessment](MISSION_ASSESSMENT_INTEGRATION.md) and [numerical pipeline](SCORING_IMPLEMENTATION_AUDIT.md) remain advisory. Accept documentation initially; unresolved facts stay UNKNOWN. Live capability, source adjudication and empirical calibration remain separate evidence work. No automatic promotion.

## Preservation and boundaries

Retained SQLite read-only: integrity `ok`, 16 CONSUMED + 1 UNKNOWN_OUTCOME; SHA256 `9a79c7e192e5a75dbbcf14f08d0e08e98a3273ff79cec9d4c0f5e24ed9e3b723`. Historical hybrid Run `32cfccce314e36d82d7ea1f1dddecefbcd7d053821962aa0e1beaf5bdab625ff` must not be replayed/settled without authoritative reconciliation. Frozen Bible/scoring hashes unchanged at intake.

No live provider tests, quota probes, protected/retired route changes, credential/default-profile edits, persistent-home sync, Desktop acceptance, production activation, external source checkout or new branch. Prior detailed evidence remains linked from [documentation index](README.md); [previous final gates](MISSION_FINAL_VERIFICATION.md) are historical, not current-tree acceptance.
