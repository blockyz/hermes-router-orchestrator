----------------------------- MODULE candidate_authorization_lifecycle -----------------------------

EXTENDS Naturals, Sequences, FiniteSets

VARIABLES candidates, eligible_candidates

(* candidates: [candidate_id |-> [state |-> ..., authorization |-> ...]] *)
(* states: registered, activated, deactivated, retired *)
(* authorization: pending, granted, revoked *)

CONSTANTS Candidates, LifecycleStates, AuthorizationStates

(* 
   TYPEOK FIX: Use the TLA+ type notation [field : Set] for a set of records.
   [state : LifecycleStates, authorization : AuthorizationStates] is the SET of
   all records with those fields. The old [state |-> LifecycleStates,
   authorization |-> AuthorizationStates] was a record of sets.
*)
TypeOK ==
    /\ candidates \in [Candidates -> [state : LifecycleStates, authorization : AuthorizationStates]]
    /\ eligible_candidates \in SUBSET Candidates

Init ==
    /\ candidates = [c \in Candidates |-> [state |-> "registered", authorization |-> "pending"]]
    /\ eligible_candidates = {}

(* Register a new candidate *)
Register(c) ==
    /\ candidates[c].state = "registered"
    /\ candidates[c].authorization = "pending"
    /\ candidates' = [candidates EXCEPT ![c] = [state |-> "registered", authorization |-> "pending"]]
    /\ eligible_candidates' = eligible_candidates \ {c}

(* Grant authorization to a candidate *)
GrantAuth(c) ==
    /\ candidates[c].authorization = "pending"
    /\ candidates' = [candidates EXCEPT ![c].authorization = "granted"]
    /\ eligible_candidates' = IF candidates'[c].state = "activated" THEN eligible_candidates \union {c} ELSE eligible_candidates

(* Revoke authorization.
   FIX: If the candidate was activated, revocation also deactivates it.
   This ensures ActivationRequiresAuthorization holds: an activated candidate
   must have authorization = granted. *)
RevokeAuth(c) ==
    /\ candidates[c].authorization = "granted"
    /\ candidates' = [candidates EXCEPT ![c] = 
        [state |-> IF candidates[c].state = "activated" THEN "deactivated" ELSE candidates[c].state,
         authorization |-> "revoked"]]
    /\ eligible_candidates' = eligible_candidates \ {c}

(* Activate a candidate (requires authorization) *)
Activate(c) ==
    /\ candidates[c].state = "registered"
    /\ candidates[c].authorization = "granted"
    /\ candidates' = [candidates EXCEPT ![c].state = "activated"]
    /\ eligible_candidates' = eligible_candidates \union {c}

(* Deactivate a candidate *)
Deactivate(c) ==
    /\ candidates[c].state = "activated"
    /\ candidates' = [candidates EXCEPT ![c].state = "deactivated"]
    /\ eligible_candidates' = eligible_candidates \ {c}

(* Retire a candidate (terminal in this model) *)
Retire(c) ==
    /\ candidates[c].state \in {"registered", "activated", "deactivated"}
    /\ candidates' = [candidates EXCEPT ![c] = [state |-> "retired", authorization |-> "revoked"]]
    /\ eligible_candidates' = eligible_candidates \ {c}

(* 
   RETIREMENT ASSUMPTION: This model treats retirement as terminal.
   
   Architectural status: The approved architecture (02-the-bible.md:13) states
   retired candidates are not eligible. This model enforces:
   - Retired state => not in eligible_candidates
   - No reactivation transition exists
   
   This is NOT established as an irreversible architectural invariant.
   The model reflects the CURRENT implementation limitation: no reactivation
   mechanism exists. Future architecture could add reactivation with proper
   authorization.
*)

Next ==
    \/ \E c \in Candidates : Register(c)
    \/ \E c \in Candidates : GrantAuth(c)
    \/ \E c \in Candidates : RevokeAuth(c)
    \/ \E c \in Candidates : Activate(c)
    \/ \E c \in Candidates : Deactivate(c)
    \/ \E c \in Candidates : Retire(c)

Spec == Init /\ [][Next]_<<candidates, eligible_candidates>>

(* INVARIANTS *)
RegistrationNotEligible ==
    \A c \in Candidates :
        candidates[c].state = "registered" => c \notin eligible_candidates

ActivationRequiresAuthorization ==
    \A c \in Candidates :
        candidates[c].state = "activated" => candidates[c].authorization = "granted"

RetiredNotEligible ==
    \A c \in Candidates :
        candidates[c].state = "retired" => c \notin eligible_candidates

EligibleCandidatesValid ==
    \A c \in eligible_candidates :
        candidates[c].state = "activated" /\ candidates[c].authorization = "granted"

(* 
   NoInvalidTransitionToAuthorized is REMOVED: it referenced primed candidates'
   and was valid only as an action property, not a checkable invariant. The
   model already enforces the equivalent constraint structurally: GrantAuth
   requires authorization = "pending" (not "revoked"), so a revoked candidate
   cannot be re-authorized.
*)

=============================================================================
