# Review baseline

https://github.com/blockyz/hermes-router-orchestrator · `mission/router-operational-value-and-right-sizing` · `e94471b2c7cd491296667a85ada7b11c6001a564` · tree `f7500ea8b37f83756ea06f6f00b6f40228a9c854`. Detached candidate HEAD same; uncommitted 12-file snapshot identified by SHA-256 of changes.json `dc760baa3e1b5d6ae4e354483e8857b4e3c59483f9bc3dc9719ce52afbd0e4e4`. Historical local archive SHA-256 `e84cd136b55b3de56063497a431585f3d6e06e889cdbbe94f1c46a704493ddc4`. See changes.json for byte hashes and baseline-blobs.json for Git object IDs. Comparison limited to candidate paths, not the unrelated dirty tree.

|Git|File|Defect or constraint and checks|
|---|---|---|
|M|`router/capacity.py`|Request clock and unsupported quota fields: test_rate_request_not_completion, test_s43_token_ceiling|
|M|`router/scheduler.py`|Mixed cohorts: test_mixed_cohort|
|M|`router/intelligence.py`|Invocation history and MI type guards: test_s41_history, mi-final, types-fixed|
|M|`desktop_router/worker.py`|Run report failure, policy check, counters and proxy guard: test_s39_final_receipt, test_s38_revoked_before_send, test_s45_no_unreviewed_proxy, test_feedback_and_summary|
|M|`orchestrator/cliproxy_adapter.py`|Receipt transaction: test_s39_receipt_after_response|
|A|`desktop_router/test_receipts.py`|Regression definitions: S38, S39, S41, S45 and rate clock (regression.xml)|
|A|`desktop_router/test_unified.py`|Regression definitions: cohort, S39, S42 and S43 (regression.xml)|
|M|`desktop_router/test_managed.py`|Attempt/turn counts: test_feedback_and_summary|
|M|`scripts/host_delivery_probe.py`|Fixture proxy attestations: host2.log and host2/delivery-evidence.json|
|M|`skills/model-intelligence/worker.py`|Absent ledger and registration: inventory-red, registration-red, MI-B and mi-final|
|M|`skills/advanced-router-orc/SKILL.md`|Managed-only instructions: host2 and S45 exercise related behavior, not prose|
|M|`skills/model-intelligence/SKILL.md`|Inventory guidance: MI-B and mi-final exercise implementation, no prose gate|

## Preservation and publication

Original porcelain before and after packaging (identical; hashes in state.json):

```text
## mission/router-operational-value-and-right-sizing...origin/mission/router-operational-value-and-right-sizing [ahead 3]
 M docs/mission-completion/note.md
 M router/intelligence.py
 M skills/model-intelligence/SKILL.md
 M skills/model-intelligence/worker.py
?? docs/Hermes-Initial-Model-Intelligence-Assessment-2026-12-27.md
?? docs/Hermes-Initial-Model-Intelligence-Scoring-Contract-v1.0.md
?? docs/Hermes-Model-Intelligence-Implementation.patch
?? docs/Hermes-Provider-Route-Fact-Resolution-2026-12-27.md
?? docs/Hermes-Role-Suitability-Matrices-2026-12-27.md
?? docs/Hermes-Role-Suitability-Matrices-2026-12-27.xlsx
?? docs/Install-Model-Intelligence-Host-E2E.ps1
?? docs/Provider-Model-Assessment-2026-12-27.csv
?? docs/Provider-Model-Assessment-FactResolved-2026-12-27.csv
?? docs/Provider-Model-Inventory-Snapshot-2026-12-27.md
?? tests/test_intelligence_history_compat.py
?? tests/test_model_intelligence_e2e.py
?? tests/test_model_intelligence_workflow.py
```

The note appears modified in porcelain but has no content delta in `git diff --stat`. No changes to Main Model, global configuration, installed product or candidate during packaging. Two installed MI documentation files (SKILL.md, references/execution-traceability.md) differed from the historical inventory at intake; no attribution inferred. No unrelated files or commits carried over. The commit-relative diff necessarily includes pre-existing MI content within the three explicitly requested files; candidate.patch isolates the mission changes.

Publication list: one parentless commit, `HEAD` of `review/unified-product-completion-2026-12-27` — **review: archive Unified Product Completion evidence (2026-12-27)**. Its hash cannot be embedded in its own tree. Resolve with `git log --format='%H %s' -1` and verify `git rev-list --count HEAD` = 1. Commit and push refer only to this archive; the published copy is the push record, not a pre-commit claim of success. No merge, tag, release or activation. No main or development update. Local-only commits excluded: e94471b2c7cd491296667a85ada7b11c6001a564, cedce5acdce1a359c5e2ac3d14c938798ed7ee9e, 26c99c387b89dc6949ba1ab8993d5d0e23f79902. The baseline itself was not reachable from fetched GitHub branch heads; publication does not supply that history.
