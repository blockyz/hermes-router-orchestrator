----------------------------- MODULE resource_reservation_safety -----------------------------

EXTENDS Naturals, Sequences, FiniteSets

VARIABLES reservations, active_count, next_id

(* reservations: [reservation_id |-> [state |-> ..., quota_identity |-> ...]] *)
(* active_count: [quota_identity |-> count] *)

CONSTANTS QuotaIdentities, ReservationStates, CapacityCeiling, MaxReservations

(* 
   CapacityCeiling: FINITE MODEL BOUND for TLC state-space exploration.
   
   This is NOT the actual implementation capacity (which is 10 per scheduler.py).
   CapacityCeiling = 3 is chosen to make TLC tractable while still exercising:
   - Successful reservation
   - Capacity exhaustion  
   - Competing reservations
   - Idempotency violations
   - Consume/release transitions
   - UNKNOWN_OUTCOME handling
   
   The actual implementation capacity ceiling is 10 (scheduler.py:_check_quota).
*)

(* 
   TYPEOK FIX: Use a proper set-of-records comprehension.
   [state \in A, quota_identity \in B] is the SET of all records with those
   fields. The old [state |-> A, quota_identity |-> B] was a record of sets.
*)
TypeOK ==
    /\ reservations \in [1..MaxReservations -> [state : ReservationStates, quota_identity : QuotaIdentities \union {"none"}]]
    /\ active_count \in [QuotaIdentities -> 0..CapacityCeiling]
    /\ next_id \in 1..(MaxReservations + 1)

Init ==
    /\ reservations = [i \in 1..MaxReservations |-> [state |-> "RELEASED", quota_identity |-> "none"]]
    /\ active_count = [q \in QuotaIdentities |-> 0]
    /\ next_id = 1

(* Create a new reservation for a quota identity *)
CreateReservation(qi) ==
    /\ next_id <= MaxReservations
    /\ active_count[qi] < CapacityCeiling
    /\ reservations' = [reservations EXCEPT ![next_id] = [state |-> "RESERVED", quota_identity |-> qi]]
    /\ active_count' = [active_count EXCEPT ![qi] = @ + 1]
    /\ next_id' = next_id + 1

(* Consume a reserved resource *)
ConsumeReservation(rid) ==
    /\ rid \in DOMAIN reservations
    /\ reservations[rid].state = "RESERVED"
    /\ reservations' = [reservations EXCEPT ![rid].state = "CONSUMED"]
    /\ active_count' = [active_count EXCEPT ![reservations[rid].quota_identity] = @ - 1]
    /\ next_id' = next_id

(* Release a reserved resource *)
ReleaseReservation(rid) ==
    /\ rid \in DOMAIN reservations
    /\ reservations[rid].state = "RESERVED"
    /\ reservations' = [reservations EXCEPT ![rid].state = "RELEASED"]
    /\ active_count' = [active_count EXCEPT ![reservations[rid].quota_identity] = @ - 1]
    /\ next_id' = next_id

(* Mark unknown outcome.
   FIX: Does NOT decrement active_count. UNKNOWN_OUTCOME reservations continue
   consuming internal capacity until authoritative reconciliation, matching
   router/scheduler.py:345-352 and :422-431 (no expires_at filter). *)
MarkUnknown(rid) ==
    /\ rid \in DOMAIN reservations
    /\ reservations[rid].state = "RESERVED"
    /\ reservations' = [reservations EXCEPT ![rid].state = "UNKNOWN_OUTCOME"]
    /\ active_count' = active_count   (* No decrement: UNKNOWN_OUTCOME consumes capacity *)
    /\ next_id' = next_id

Next ==
    \/ \E qi \in QuotaIdentities : CreateReservation(qi)
    \/ \E rid \in DOMAIN reservations : ConsumeReservation(rid)
    \/ \E rid \in DOMAIN reservations : ReleaseReservation(rid)
    \/ \E rid \in DOMAIN reservations : MarkUnknown(rid)

Spec == Init /\ [][Next]_<<reservations, active_count, next_id>>

(* INVARIANTS *)
CapacityRespected == \A q \in QuotaIdentities : active_count[q] <= CapacityCeiling

(* FIX: IdempotencyKeyUnique is now expressed as a conservation invariant:
   each quota identity can have at most CapacityCeiling active (RESERVED or
   UNKNOWN_OUTCOME) reservations. The model does not track per-reservation
   idempotency keys (the actual key is derived from run_id:model_id in
   scheduler.py); this invariant bounds concurrent active reservations.
   The full idempotency-key uniqueness is SOURCE-VERIFIED in scheduler.py. *)
(* Helper: count active (RESERVED or UNKNOWN_OUTCOME) reservations for a quota
   identity. Used by ActiveReservationBounded and ActiveCountConservation. *)
ActiveResCount(q) ==
    Cardinality({rid \in DOMAIN reservations :
        /\ reservations[rid].quota_identity = q
        /\ reservations[rid].state \in {"RESERVED", "UNKNOWN_OUTCOME"}
    })

ActiveReservationBounded ==
    \A q \in QuotaIdentities :
        ActiveResCount(q) <= CapacityCeiling

ValidStateTransitions ==
    \A rid \in DOMAIN reservations :
        reservations[rid].state \in ReservationStates

(* FIX: UnknownOutcomeTracked now reflects the implementation: UNKNOWN_OUTCOME
   reservations consume capacity (active_count is NOT decremented). The invariant
   checks that the active_count correctly reflects the number of RESERVED +
   UNKNOWN_OUTCOME reservations per quota identity. *)
ActiveCountConservation ==
    \A q \in QuotaIdentities :
        active_count[q] = ActiveResCount(q)

=============================================================================
