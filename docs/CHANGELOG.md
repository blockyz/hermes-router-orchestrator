# Change Log — Consolidated Project Reference

## 2026-12-22 — Replacement candidate v2

This release consolidates and updates the previous project-reference package with the latest user-approved decisions and reported audit findings.

### Added / clarified

- Explicit 3-goal value proposition: best practical quality, maximum practical speed to accepted result, and optimal total resource consumption.
- Two-system separation and precise authority boundary between Scoring, Scheduler and Orchestrator.
- Single-Task Default, per-Task route selection, and independence of Task count, Execution Mode, Parent Strategy, and physical dispatch admission.
- One-shot alternative rules for restrictive routes such as 1 RPM; no artificial decomposition or quota evasion.
- Parallel Safety versus Execution Admission; declared access versus verified access versus enforced isolation.
- Provider/Model/Route/account/shared quota scopes.
- Grant helper concurrency evidence versus Hook bypass distinction.
- Current Stage 0/1 authorization and explicit Stage 2 pending status.
- Cloud-reported 78-test results, six reported immediate defects, false-positive test discovery, RPM/ranking/Shadow findings, all labeled as reported—not independently verified.
- Task versus Attempt versus Reservation UNKNOWN and reconciliation distinction.
- Acceptance labels, cancellation, restart recovery, partial Agentic workspace effects, late responses, fairness and Job-level budgets as open policy/test requirements.
- Full original Cloud 132-scenario catalog preserved unchanged.
- Safe Project Reference replacement mission with archive and evidence-preservation steps.

### Preserved invariants

- Canonical Bible remains exactly 15 principles.
- Phase 3 remains `IN PROGRESS — NOT ACCEPTED`.
- Pre-4 and Phase 4 remain `NOT STARTED`.
- Main model/working state, protected Core, credentials, DB, and live services remain protected.
