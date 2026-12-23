# Hermes Mission — Replace the Canonical Project Reference Safely

**Mission type:** Documentation migration only.  
**Workspace:** `E:\hermes`  
**Target:** `E:\hermes\docs\project-reference\`  
**Backup:** `E:\hermes\docs\project-reference-archive\2026-12-22-pre-replacement\`  
**Authorization:** User requested replacement of the previous Project Reference documents. This mission authorizes document backup, migration, and removal of superseded Markdown files from the active Project Reference root only. It does not authorize source/test/config/runtime changes.

## 1. Objective

Replace the active Project Reference set with the supplied updated package, ensuring no unique useful content is lost. The updated package includes the 15-principle Bible, project overview/value, architecture, policies, use cases, the full Cloud 132-scenario catalog, verification plan, scoring plan, current audit findings, authorizations, and open decisions.

## 2. Mandatory first step: inventory and backup

1. List every file and folder currently under `E:\hermes\docs\project-reference\`.
2. Read every Markdown file in the active root, including `advanced-router-bible.md`, `SYSTEM-ARCHITECTURE.md`, any `06`–`12` specifications/reports, and any unknown extra reference.
3. Create the backup directory outside the active root:
   `E:\hermes\docs\project-reference-archive\2026-12-22-pre-replacement\`
4. Copy every existing active-root Markdown file byte-for-byte into the archive, preserving original filename. Produce SHA-256 hashes for source and backup. Do not overwrite an existing archive; choose a collision-safe suffix if it exists.
5. Do not delete or overwrite any file until the backup is verified and unique information has been reconciled.

## 3. Content reconciliation — no information loss

Map old content into the new package:

- old Bible / advanced router principles -> `advanced-router-bible.md`;
- old System Architecture -> `SYSTEM-ARCHITECTURE.md` and `01-target-architecture.md`;
- old request lifecycle/behavior specifications -> `01-target-architecture.md` and `02-execution-policies-and-ownership.md`;
- old evaluation/request corpus -> `03-use-cases-and-scenario-catalog.md` and `04-cloud-test-scenarios-132-fa.md`;
- old verification/traceability -> `05-verification-and-acceptance-plan.md`;
- old formal scope/assumptions -> `05-verification-and-acceptance-plan.md` and `09-open-decisions-and-state-policy.md`;
- old Phase 3 implementation/specification report -> `08-reported-audit-findings-and-evidence.md`, preserving exact evidence/claims and status;
- Phase 3-A source reconciliation report -> preserve as a separate evidence artifact, not as a superseded architecture statement.

If any existing file contains unique facts, decisions, test output, model/provider inventory, hashes, TLA+ output references, or source evidence not represented in the new set, do not discard it. Add the information to the relevant new document with provenance or preserve the original as a supporting evidence artifact outside the active reference root.

## 4. Evidence artifacts must not be destroyed

Do not permanently delete source audit evidence, raw test logs, TLC outputs, formal models, manifests, hashes, or Phase completion reports. If such Markdown evidence files currently sit in the active Project Reference root, copy them byte-for-byte to an appropriate evidence folder such as:

`E:\hermes\docs\project-evidence\phase-3\`

Verify hashes before removing the duplicate from the active Project Reference root. Do not convert a reported finding into a verified claim during migration.

## 5. Install new canonical package

Copy the supplied updated Markdown files directly into:

`E:\hermes\docs\project-reference\`

Do not create language subfolders. Verify every expected file exists and all internal links resolve. Preserve the original Persian Cloud 132-scenario catalog exactly; do not truncate or rewrite its scenario rows.

## 6. Remove superseded active-root documents

Only after:

- complete inventory;
- verified archive backup;
- content reconciliation;
- preservation/migration of evidence artifacts;
- successful installation and link validation;

remove old/superseded Markdown files from the **active `project-reference` root only**. Keep them in the archive. Do not use a blanket deletion outside this exact folder. Do not delete directories/files from `router`, `orchestrator`, `formal`, `tests`, project evidence, credentials, database, logs, or other workspace locations.

Do not remove the new files just installed. Do not permanently destroy archived originals.

## 7. Status and authorization integrity

Keep all statuses exactly as documented:

- Phase 3: `IN PROGRESS — NOT ACCEPTED`.
- Phase 3-A: report reportedly created; review/acceptance pending.
- Stage 0 and Stage 1: authorized only within exact boundaries in `07-roadmap-status-and-authorizations.md`.
- Stage 2 fixes: not authorized.
- Stage 3 onward: not authorized until separate approvals and prerequisites.
- Pre-4 and Phase 4: not started.

No source code, tests, configuration, credentials, DB, services, runtime behavior, Provider settings, or formal models may be modified by this documentation mission.

## 8. Required migration report

Create `E:\hermes\docs\project-reference\MIGRATION-REPORT-2026-12-22.md` after migration. Include:

- pre-migration file inventory;
- archive path and hashes;
- files installed;
- old files removed from active root and their archive destinations;
- evidence files relocated and hashes;
- unique content reconciled and any unresolved omissions;
- link validation result;
- confirmation that only active Project Reference documentation changed;
- confirmation that no source/tests/config/DB/credential/service/runtime artifact changed;
- any blocker requiring user decision.

## 9. Stop condition

After the migration report is complete, STOP. Do not run tests, implement fixes, start Phase 3-B, or perform any other work.
