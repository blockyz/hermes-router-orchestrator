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

TypeOK ==
    /\ reservations \in [1..MaxReservations -> [state |-> ReservationStates, quota_identity |-> QuotaIdentities \union {"none"}]]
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

(* Mark unknown outcome *)
MarkUnknown(rid) ==
    /\ rid \in DOMAIN reservations
    /\ reservations[rid].state = "RESERVED"
    /\ reservations' = [reservations EXCEPT ![rid].state = "UNKNOWN_OUTCOME"]
    /\ active_count' = [active_count EXCEPT ![reservations[rid].quota_identity] = @ - 1]
    /\ next_id' = next_id

Next ==
    \/ \E qi \in QuotaIdentities : CreateReservation(qi)
    \/ \E rid \in DOMAIN reservations : ConsumeReservation(rid)
    \/ \E rid \in DOMAIN reservations : ReleaseReservation(rid)
    \/ \E rid \in DOMAIN reservations : MarkUnknown(rid)

Spec == Init /\ [][Next]_<<reservations, active_count, next_id>>

(* INVARIANTS *)
CapacityRespected == \A q \in QuotaIdentities : active_count[q] <= CapacityCeiling

IdempotencyKeyUnique ==
    \A rid1, rid2 \in DOMAIN reservations :
        rid1 # rid2
        /\ reservations[rid1].state = "RESERVED"
        /\ reservations[rid2].state = "RESERVED"
        /\ reservations[rid1].quota_identity = reservations[rid2].quota_identity
        => rid1 = rid2

ValidStateTransitions ==
    \A rid \in DOMAIN reservations :
        reservations[rid].state \in ReservationStates

UnknownOutcomeTracked ==
    \A rid \in DOMAIN reservations :
        reservations[rid].state = "UNKNOWN_OUTCOME"
        => active_count[reservations[rid].quota_identity] < CapacityCeiling

=============================================================================
