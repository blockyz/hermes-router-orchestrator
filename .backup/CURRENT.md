# Hermes Router & Orchestrator — Canonical Workspace Migration V1.0

**Status:** PASS — CANONICAL BASELINE VERIFIED

## Canonical Workspace

**Path:** `X:\hermes-router-orchestrator`

**Git Repository:** Initialized from scratch

**Current Branch:** `main`

**Baseline Commit:** `e51f8bd79edfe7b57bc73d3f8cfb64d5f1c30607`

**Final Commit:** `f867d7efa605c40d54cba7d287b2540a0776fabd`

**Project Version:** `v1.0.0`

## Source Provenance

- Product source migrated from `E:\hermes\router` and `E:\hermes\orchestrator`
- Source selection manifest: `.backup/manifests/SOURCE_SELECTION.csv` (actual SHA-256 hashes)
- Legacy snapshots preserved in `.backup/legacy-snapshots/`

## Remediation Completed

1. **Hook runtime paths** — no legacy E:/hermes dependencies
2. **ARTIFACT_ROOT** — derived from dag.py location
3. **.gitignore** — removed overly broad *.json pattern
4. **SOURCE_SELECTION.csv** — actual SHA-256 hashes
5. **Runtime files** — removed from Git (router.db, shadow_log.json)

## Backup Verification

- Legacy snapshots: `.backup/legacy-snapshots/`
- Legacy workspaces: `.backup/legacy-workspaces/`
- Manifests: `.backup/manifests/`
- Previous reports: `.backup/previous-reports/`
- Test runs: `.backup/test-runs/v1-0-0-verification-20261223/`

## Hermes Configuration Preservation

- Hermes Desktop configuration: RETAINED — unrelated to migration
- CLIProxyAPI configuration: RETAINED — unrelated to migration
- Provider settings: RETAINED — unrelated to migration
- Credentials: RETAINED — never committed or exposed

## Remote Synchronization Status

**GitHub Repository:** `blockyz/hermes-router-orchestrator` (private)

**Remote:** `origin` configured as `https://blockyz@github.com/blockyz/hermes-router-orchestrator.git`

**Push Status:** ✓ VERIFIED

## Repository-Scoped Authentication

**GitHub Account:** `blockyz`

**GH CLI Status:** ✓ Authenticated

**AskPass Script:** `scripts/git-askpass-blockyz.ps1`

## Phase 3 Acceptance Status

**NOT ACCEPTED** — V1.0.0 establishes repository baseline only.

## Verification Statuses

| Item | Status |
|------|--------|
| Canonical workspace created | VERIFIED |
| Git initialized from scratch | VERIFIED |
| Product source migrated | VERIFIED |
| Hook runtime paths remediated | VERIFIED |
| ARTIFACT_ROOT corrected | VERIFIED |
| .gitignore corrected | VERIFIED |
| SOURCE_SELECTION.csv with actual hashes | VERIFIED |
| Runtime files removed from Git | VERIFIED |
| GitHub repository created | VERIFIED |
| Remote configured | VERIFIED |
| Push to remote | VERIFIED |
| Full test suite executed | NOT VERIFIED |
| Runtime Hook activated | NOT VERIFIED |

## Final Readiness Verdict

**PASS — CANONICAL BASELINE VERIFIED**
