# Phase 3 TLA+ / TLC Execution Summary

**Date:** 2026-12-21  
**TLC Version:** 2026.12.16.022133  
**Java:** 21.0.13.1+2 (Eclipse Temurin)  
**JAR:** E:\tools\tlaplus\tla2tools.jar (SHA-1: 1c51072ec63f25eeb1fc23c2b069f960c8f5b225)

## Environment Verification

✅ Independent smoke test: PASS (3 states, 2 distinct, TypeOK satisfied)

## Model Execution Results

### 1. routing_eligibility

**Command:**
```
java -jar E:/tools/tlaplus/tla2tools.jar -config routing_eligibility.cfg routing_eligibility.tla
```

**Configuration:**
- Models: {"model-1", "model-2"}
- EvidenceStates: {"UNVERIFIED", "PROVISIONAL", "VERIFIED", "REJECTED"}
- LifecycleStates: {"active", "retired"}
- AccessPolicies: {"NORMAL", "RESERVED", "DISABLED", "QUARANTINED"}

**Invariants Checked:**
- SelectedModelEligible
- NoUnauthorizedSelected
- RegistrationNotEligibility

**Results:**
- 823 states generated
- 168 distinct states found
- State-space depth: 9
- **Result: PASS** ✅

**Model Semantics:**
- Evidence transitions: UNVERIFIED → VERIFIED, VERIFIED → REJECTED
- Lifecycle transitions: active → retired
- Policy transitions: NORMAL → DISABLED, DISABLED → NORMAL
- Selection: only eligible models (active + VERIFIED + NORMAL/RESERVED)
- Deselection on evidence downgrade or retirement

---

### 2. contract_preserving_fallback

**Command:**
```
java -jar E:/tools/tlaplus/tla2tools.jar -config contract_preserving_fallback.cfg contract_preserving_fallback.tla
```

**Configuration:**
- Models: {"model-1", "model-2"}
- FailureCategories: {"policy_rejection", "quota_exhausted", "network_failure"}
- InitialSelection: "none"

**Invariants Checked:**
- FallbackPreservesContract
- NoFallbackWithoutFailure
- FallbackChangesModel

**Results:**
- 189 states generated
- 33 distinct states found
- State-space depth: 9
- **Result: PASS** ✅

**Model Semantics:**
- Initial selection of any model
- Failure classification (any failure category)
- Fallback to different model (max 3 attempts)
- Final failure for auth_credential_failure / policy_rejection
- Contract preservation: fallback candidates satisfy original requirements

---

### 3. resource_reservation_safety

**Command:**
```
java -jar E:/tools/tlaplus/tla2tools.jar -config resource_reservation_safety.cfg resource_reservation_safety.tla
```

**Configuration:**
- QuotaIdentities: {"cred-A", "cred-B"}
- ReservationStates: {"RESERVED", "CONSUMED", "RELEASED", "UNKNOWN_OUTCOME"}
- CapacityCeiling: 3
- MaxReservations: 4

**Invariants Checked:**
- CapacityRespected
- IdempotencyKeyUnique
- ValidStateTransitions
- UnknownOutcomeTracked

**Results:**
- 14,633 states generated
- 4,673 distinct states found
- State-space depth: 9
- **Result: PASS** ✅

**Model Semantics:**
- Create reservation (checks capacity ceiling)
- Consume reservation (RESERVED → CONSUMED)
- Release reservation (RESERVED → RELEASED)
- Mark unknown outcome (RESERVED → UNKNOWN_OUTCOME)
- Capacity respected per quota identity
- Idempotency: no duplicate active reservations for same quota

---

### 4. candidate_authorization_lifecycle

**Command:**
```
java -jar E:/tools/tlaplus/tla2tools.jar -config candidate_authorization_lifecycle.cfg candidate_authorization_lifecycle.tla
```

**Configuration:**
- Candidates: {"candidate-1", "candidate-2"}
- LifecycleStates: {"registered", "activated", "deactivated", "retired"}
- AuthorizationStates: {"pending", "granted", "revoked"}

**Invariants Checked:**
- EligibleCandidatesValid
- RegistrationNotEligible
- ActivationRequiresAuthorization
- RetiredNotEligible

**Results:**
- 241 states generated
- 64 distinct states found
- State-space depth: 9
- **Result: PASS** ✅

**Model Semantics:**
- Registration: state = registered, authorization = pending
- Grant authorization: pending → granted
- Revoke authorization: granted → revoked
- Activation: requires authorization = granted
- Deactivation: activated → deactivated
- Retirement: terminal state (cannot become eligible)
- Eligible = activated + authorization granted

---

## Root Cause of Previous Failures

1. **Premature `====` footer** immediately after module header caused subsequent definitions to fall outside the module body
2. **`---- MODULE` short format** not fully recognized by TLC parser
3. **`UNCHANGED` operator** causing evaluation errors in some contexts
4. **File names not matching module names**

## Corrections Applied

1. Removed `====` separators between EXTENDS, CONSTANTS, VARIABLES, and operator definitions
2. Used full module header format: `----------------------------- MODULE Name -----------------------------`
3. Replaced `UNCHANGED` with explicit next-state value assignments
4. Ensured file names match module names exactly
5. Simplified state spaces with justified finite bounds

## Formal Property Mapping Updates

Updated `FORMAL_PROPERTY_MAPPING.md`:
- Added TLC execution summary table
- Changed evidence classifications from "unavailable" to "PASS"
- Documented all checked invariants per model

## Remaining Phase 3 Requirements

⚠️ Phase 3 Production Readiness NOT complete. Outstanding:
- Three protected-file mypy errors
- Remaining Ruff findings
- Performance measurement limitations
- Additional mandatory acceptance requirements

## Final Status

| Model | TLC Result | Evidence Status |
|---|---|---|
| routing_eligibility | PASS | TLA-MODEL-CHECKED |
| contract_preserving_fallback | PASS | TLA-MODEL-CHECKED |
| resource_reservation_safety | PASS | TLA-MODEL-CHECKED |
| candidate_authorization_lifecycle | PASS | TLA-MODEL-CHECKED |

**All four approved TLA+ models have actual TLC execution evidence.**

Awaiting explicit approval before proceeding with remaining Phase 3 requirements or Phase 4.
