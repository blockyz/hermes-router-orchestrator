# Bounded formal checks

Temurin 21.0.13.1, canonical router/formal pairs (unchanged since 5c64d86). For each M from that directory: `java -jar E:/tools/tlaplus/tla2tools.jar -metadir <fresh scratch>/M -config M.cfg M.tla`. SHA-256 below from Git Bash. Existing terminal-state deadlock settings unchanged. No Python, provider, Main ordering or Desktop equivalence proof. minimal_test* are syntax/toy examples, alternate routing configs are reduced checks of the same module.

## DispatchFence — exit 0

```
SPECIFICATION Spec
CONSTANTS Requests = {a,b,c}
          Slots = 2
INVARIANTS Capacity Bounded
PROPERTY UnknownFence
2abb3e1c6aaeba59fa65407a1fdf2b8dab221053cfd1255a7a132d44671c9f97 *DispatchFence.cfg
bbb741be776476be3a8868b86466fc451ba8979fed14e60d40c31dbb7ff63af6 *DispatchFence.tla
Progress(22) at 2026-12-26 03:44:04: 8,668 states generated, 3,159 distinct states found, 0 states left on queue.
Model checking completed. No error has been found.
8668 states generated, 3159 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 22.
```

## candidate_authorization_lifecycle — exit 0

```
SPECIFICATION Spec

INVARIANT TypeOK
INVARIANT EligibleCandidatesValid
INVARIANT RegistrationNotEligible
INVARIANT ActivationRequiresAuthorization
INVARIANT RetiredNotEligible

CONSTANTS
    Candidates = {"candidate-1", "candidate-2"}
    LifecycleStates = {"registered", "activated", "deactivated", "retired"}
    AuthorizationStates = {"pending", "granted", "revoked"}

CHECK_DEADLOCK FALSE
(* Deadlock exception: this bounded model reaches terminal states where all
   candidates are retired, so no transitions are possible. Deadlock is expected,
   not a bug. *)
2a70eb41b0ae498c46cced9f2b12b365be4624a1b42109753816702e4af2a091 *candidate_authorization_lifecycle.cfg
53c6ffcb72ed8d2f2339d59266bb2846b326eccc38487ab28f0472885aafa622 *candidate_authorization_lifecycle.tla
Model checking completed. No error has been found.
183 states generated, 49 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 7.
```

## contract_preserving_fallback — exit 0

```
SPECIFICATION Spec

INVARIANT TypeOK
INVARIANT CapabilityImmutable
INVARIANT ModeImmutable
INVARIANT SelectedModelSatisfiesContract
INVARIANT FallbackPreservesContract
INVARIANT FallbackCountBoundedByFailures
INVARIANT FallbackChangesModel

CONSTANTS
    Models = {"model-1", "model-2", "model-3"}
    FailureCategories = {"policy_rejection", "quota_exhausted", "network_failure", "auth_credential_failure"}
    Capabilities = {"tool-calling", "streaming", "reasoning"}
    ExecutionModes = {"ONE_SHOT", "AGENTIC", "ANY"}
    InitialModel = "model-1"
    InitialCapability = "tool-calling"
    InitialMode = "ONE_SHOT"

CHECK_DEADLOCK TRUE
d709a20339303994c45779178a5d7e6ad0a12f31f05edadc5931293e1da48322 *contract_preserving_fallback.cfg
7c250a2bcccd28f6697094e9db9f96e04c3d605be1d9c0cf358a106fbd932e03 *contract_preserving_fallback.tla
Model checking completed. No error has been found.
317 states generated, 90 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 9.
```

## resource_reservation_safety — exit 0

```
SPECIFICATION Spec

INVARIANT TypeOK
INVARIANT CapacityRespected
INVARIANT ActiveReservationBounded
INVARIANT ValidStateTransitions
INVARIANT ActiveCountConservation

CONSTANTS
    QuotaIdentities = {"cred-A", "cred-B"}
    ReservationStates = {"RESERVED", "CONSUMED", "RELEASED", "UNKNOWN_OUTCOME"}
    CapacityCeiling = 3
    MaxReservations = 4

CHECK_DEADLOCK FALSE
(* Deadlock exception: this bounded model reaches terminal states where all
   reservations are in terminal states (CONSUMED/RELEASED/UNKNOWN_OUTCOME) and
   next_id = MaxReservations + 1, so no transitions are possible. Deadlock is
   expected, not a bug. *)
ed11d9363c2f61cbf79c2a9b6d34f43e93a9651ac5762a7418f09c7d524a1276 *resource_reservation_safety.cfg
07df1f4c8c48e75373b60596ced3c5debbd7f5f56d5f9b8b222d54a2a34a0bbb *resource_reservation_safety.tla
Model checking completed. No error has been found.
14361 states generated, 4617 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 9.
```

## routing_eligibility — exit 0

```
SPECIFICATION Spec

INVARIANT TypeOK
INVARIANT SelectedModelEligible
INVARIANT NoUnauthorizedSelected
INVARIANT RegistrationNotEligibility

CONSTANTS
    Models = {"model-1", "model-2"}
    EvidenceStates = {"UNVERIFIED", "PROVISIONAL", "VERIFIED", "REJECTED"}
    LifecycleStates = {"active", "retired"}
    AccessPolicies = {"NORMAL", "RESERVED", "DISABLED", "QUARANTINED"}

CHECK_DEADLOCK FALSE
(* Deadlock exception: this bounded model reaches terminal states where all
   models are retired/rejected/quarantined and no transitions are possible.
   Deadlock is expected, not a bug. *)
1fc09852219047184802318de3d238306a651f4870f324d4d8db66fde400045d *routing_eligibility.cfg
5fa16bd2cd498a3f41d73dc1682ae7541d48899461f678392dfee7e987ffe5b9 *routing_eligibility.tla
Model checking completed. No error has been found.
8041 states generated, 1152 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 9.
```
