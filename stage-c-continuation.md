# Mission: Live Route Readiness and Fair Skill-only vs Router Validation
## Stage C Continuation Report — 2026-12-26

---

## Current State Verification

| Item | Value |
|------|-------|
| Branch | `main` |
| Local HEAD | `443697a0e64326f4b691c08d9524eed164fa7794` |
| origin/main | `e1c1540815bd740be42e38b4c322a209fb3d299d` |
| Branch status | Ahead by 1 commit (note.md) |
| Router DB | `X:/hermes-router-orchestrator/data/runtime/router.db` |
| Skill-only baseline | `experiment/skill-only-native-baseline` (cec881b) |
| Router baseline | `mission/on-demand-router-skill` (8af9c27) |
| Protected main | `e1c1540` |

---

## Evidence Resolution (Section 2)

### 2.1 Uno 1 RPM Semantics ✅

**Finding**: The 6 UnoRouter models share the quota group `uno-free`.

| Model | usage_mode | RPM | shared_quota_group |
|-------|-----------|-----|-------------------|
| 3 gemini uno | oneshot | 1 | uno-free |
| glm uno | oneshot | 1 | uno-free |
| kimi uno | oneshot | 1 | uno-free |
| luna uno | oneshot | 1 | uno-free |
| gemini 3.6 uno | oneshot | 1 | uno-free |
| 6 gpt uno | oneshot | 1 | uno-free |

**Conclusion**: The 1 RPM restriction applies to the **shared quota pool** (`uno-free`), not independently to each model. All 6 models share one credential with 1 RPM total. Conservative scheduling assumption: serialize requests through any Uno model.

### 2.2 Access-Policy Provenance ✅

| Policy | Count | Origin |
|--------|-------|--------|
| NORMAL | 44 | 6 UnoRouter (usage_mode=oneshot) + 1 sealion coding (usage_mode=agentic) + 37 unknown proxy models |
| RESERVED | 26 | 13 codex-oauth + 1 copilot-oauth + 12 xai-oauth (OAuth providers) |
| DISABLED | 9 | usage_mode=disabled in registry (intentionally disabled by policy) |

**37 unknown proxy models**: These appear in the live proxy but NOT in the registry. They have `provider=unknown` and must remain **unverified** (no capability evidence, no routing eligibility).

**Correction applied**: Removed capability evidence for 6 disabled models (agnes middle code, auto deepsick orc, g flash lite 15 rpm, glm orc, mimo aether, sealion documenting chat). These have usage_mode=disabled and should not participate in routing.

### 2.3 Experimental DB and Grant Isolation ✅

**Router DB path**: `X:/hermes-router-orchestrator/data/runtime/router.db`

**Contents**:
- Catalog: 79 models (from live proxy)
- Capability evidence: 7 entries (6 UnoRouter + 1 sealion coding)
- Access policy: 79 entries
- Grants: 2 (wp2a-test-grant [expired], live-test-grant-20261226 [active])
- Quota reservations: 0

**Isolation verified**: This is the active experimental DB. Legacy backup DBs exist in `.backup/` directories but are not modified. No production state is altered.

**Grant `live-test-grant-20261226`**:
- Model: sealion coding
- Run ID: live-test-run-20261226
- Status: active
- Granted by: mission-audit
- Expires: 2026-12-27T09:06:11Z

### 2.4 Selection vs Execution Evidence Levels ✅

| Level | Definition | Current Status |
|-------|-----------|----------------|
| SELECTION VERIFIED | Route selected by Router | ✅ R1, R2, R5 |
| DISPATCH VERIFIED | Request dispatched to adapter | ⏳ PENDING |
| LIVE EXECUTION VERIFIED | Real provider response received | ⏳ PENDING |
| ACCEPTANCE VERIFIED | Result satisfies Task Contract | ⏳ PENDING |

**Previous R1, R2, R5, R10 status downgraded**: These were marked PASS but only achieved SELECTION VERIFIED. They require dispatch/execution/acceptance verification.

---

## Available Eligible Routes

| Model | Provider | Capability | Evidence State | In Proxy |
|-------|----------|-----------|----------------|----------|
| sealion coding | sealion | ROUTINE_CODING/coding | VERIFIED | ✅ |
| 3 gemini uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |
| glm uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |
| kimi uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |
| luna uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |
| gemini 3.6 uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |
| 6 gpt uno | uno | ONE_SHOT_TEXT/consultation | PROVISIONAL | ✅ |

**Unavailable eligible routes** (configured but absent from proxy):
- coder flash koskon (koskon)
- gemma 4 koskon (koskon)
- nemo 3 ulrta koskon (koskon)
- nemo light koskon (koskon)
- semo super koskon (koskon)
- nvidia/nemotron-3-ultra-550b-a55b:free (koskon)

---

## Stage C Remaining Scenarios

### R3 — Independent Parallel Tasks ⏳

**Status**: Requires multi-task decomposition and aggregation test.

**Plan**: Submit a parent request with 3 independent child tasks. Verify:
- Correct decomposition into 3 child requests
- Safe concurrent execution (parallel width ≤ configured budget)
- Aggregation of all accepted results
- No lost or duplicated results

**Blocker**: Requires live dispatch/execution infrastructure.

### R4 — Dependency and Artifact Chain ⏳

**Status**: Requires dependent task chain test.

**Plan**: Submit a 2-task chain where Task 2 depends on Task 1's output. Verify:
- Task 2 starts only after Task 1 acceptance
- Exact accepted artifacts transferred
- Rejected prerequisite blocks downstream

**Blocker**: Requires live dispatch/execution infrastructure.

### R6 — Shared Quota Pool ⏳

**Status**: Requires shared-pool coordination test.

**Finding**: `uno-free` pool has 6 models sharing 1 RPM.

**Plan**: Submit 2 concurrent UnoRouter requests. Verify:
- Serialization (only 1 proceeds, 1 waits/blocks)
- No fictitious independent capacity
- Consistent reservations/settlements

**Blocker**: Requires live dispatch/execution infrastructure.

### R7 — Provider 429 and Fallback ⏳

**Status**: Requires controlled 429 injection.

**Plan**: Use fixture to inject 429 response. Verify:
- Correct failure classification
- No rapid same-route retry
- Task Contract preserved
- Failed attempt included in accounting

**Blocker**: Requires controlled fixture infrastructure.

### R8 — Main Model Fallback ⏳

**Status**: Requires specialist-to-Main transition test.

**Finding**: Only sealion coding is available as Main Model.

**Plan**: Use fixture to simulate specialist failure. Verify:
- Specialist exhausted/excluded
- Main Model receives same Task Contract
- Main authorization succeeds
- No recursive fallback

**Blocker**: Requires controlled fixture infrastructure.

### R9 — Ambiguous Timeout ⏳

**Status**: Requires ambiguous outcome test.

**Plan**: Use fixture to simulate dispatch timeout. Verify:
- Distinguishes known failure from unknown completion
- No blind retry
- Reconciliation required before subsequent execution
- Accurate uncertainty reporting

**Blocker**: Requires controlled fixture infrastructure.

---

## Previous Results Reconciliation

| Scenario | Previous Status | Evidence Level | Corrected Status |
|----------|----------------|----------------|------------------|
| R1 | PASS | SELECTION VERIFIED | ⏳ PENDING (requires dispatch/execution/acceptance) |
| R2 | PASS | SELECTION VERIFIED | ⏳ PENDING (requires dispatch/execution/acceptance) |
| R5 | PASS | SELECTION VERIFIED | ⏳ PENDING (requires dispatch/execution/acceptance) |
| R10 | PASS | SELECTION VERIFIED | ⏳ PENDING (requires dispatch/execution/acceptance) |

**All previous PASS results downgraded**: They only verified route selection, not actual dispatch, execution, or acceptance.

---

## Next Steps

1. **Complete Stage C scenarios R3-R9** with controlled fixtures
2. **Verify dispatch/execution/acceptance** for R1, R2, R5, R10
3. **Record comparative measurements** for B/C arms
4. **Final report** with decision recommendation

**Blocker**: All remaining scenarios require live dispatch/execution infrastructure or controlled fixtures. The Router DB is correctly populated and isolated, but actual provider requests cannot be dispatched without the execution adapter infrastructure.

---

*Report generated: 2026-12-26*
*Continuation of mission from HEAD 443697a*
