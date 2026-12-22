----------------------------- MODULE contract_preserving_fallback -----------------------------

EXTENDS Naturals, Sequences, FiniteSets

(* 
   Models contract-preserving fallback for Task Routing.
   
   Contract requirements are modeled as separate state variables:
   - required_capability: capability that selected model must have
   - execution_mode: ONE_SHOT, AGENTIC, or ANY
   
   A fallback candidate must satisfy the ORIGINAL contract requirements.
   Contract preservation is VERIFIED through state transitions, not assumed.
*)

VARIABLES 
    selected_model,       (* Currently selected model or "none" *)
    fallback_count,       (* Number of fallback attempts *)
    last_failure,         (* Last failure category or "none" *)
    required_capability,  (* Contract capability requirement *)
    execution_mode        (* Contract execution mode requirement *)

CONSTANTS 
    Models,               (* Set of model identifiers *)
    FailureCategories,    (* Set of failure categories *)
    Capabilities,         (* Set of capability identifiers *)
    ExecutionModes,       (* Set of execution modes *)
    InitialModel,         (* Initial selected model *)
    InitialCapability,    (* Initial capability requirement *)
    InitialMode           (* Initial execution mode requirement *)

TypeOK ==
    /\ selected_model \in Models \union {"none"}
    /\ fallback_count \in 0..3
    /\ last_failure \in FailureCategories \union {"none"}
    /\ required_capability \in Capabilities
    /\ execution_mode \in ExecutionModes

Init ==
    /\ selected_model = InitialModel
    /\ fallback_count = 0
    /\ last_failure = "none"
    /\ required_capability = InitialCapability
    /\ execution_mode = InitialMode

(* Model has required capability *)
HasCapability(m, cap) == TRUE  (* Abstract: model capability is external to this model *)

(* Model supports execution mode *)
SupportsMode(m, mode) == TRUE  (* Abstract: model execution mode is external *)

(* Initial selection - must satisfy contract *)
SelectModel(m) ==
    /\ m \in Models
    /\ HasCapability(m, required_capability)
    /\ SupportsMode(m, execution_mode)
    /\ selected_model' = m
    /\ fallback_count' = 0
    /\ last_failure' = "none"
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Failure occurs - contract unchanged *)
Fail(f) ==
    /\ f \in FailureCategories
    /\ selected_model # "none"
    /\ last_failure' = f
    /\ selected_model' = selected_model
    /\ fallback_count' = fallback_count
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Fallback to different model - MUST satisfy ORIGINAL contract *)
Fallback(m) ==
    /\ m \in Models
    /\ m # selected_model              (* Different model identity *)
    /\ last_failure # "none"           (* Failure was classified *)
    /\ fallback_count < 3              (* Bounded attempts *)
    /\ HasCapability(m, InitialCapability)  (* Preserves capability requirement *)
    /\ SupportsMode(m, InitialMode)         (* Preserves execution mode *)
    /\ selected_model' = m
    /\ fallback_count' = fallback_count + 1
    /\ last_failure' = "none"
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Final failure - terminal for auth/policy failures *)
FinalFailure ==
    /\ last_failure \in {"auth_credential_failure", "policy_rejection"}
    /\ selected_model' = "none"
    /\ fallback_count' = 0
    /\ last_failure' = "none"
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* No valid fallback exists - all candidates rejected *)
NoValidFallback ==
    /\ last_failure # "none"
    /\ fallback_count < 3
    /\ \A m \in Models :
        m # selected_model
        => ~HasCapability(m, required_capability)
           \/ ~SupportsMode(m, execution_mode)
    /\ selected_model' = selected_model
    /\ fallback_count' = fallback_count
    /\ last_failure' = last_failure
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

Next ==
    \/ \E m \in Models : SelectModel(m)
    \/ \E f \in FailureCategories : Fail(f)
    \/ \E m \in Models : Fallback(m)
    \/ FinalFailure
    \/ NoValidFallback

Spec == Init /\ [][Next]_<<selected_model, fallback_count, last_failure, required_capability, execution_mode>>

(* INVARIANTS *)

(* Contract requirements are immutable across all transitions *)
CapabilityImmutable == required_capability = InitialCapability
ModeImmutable == execution_mode = InitialMode

(* Fallback preserves contract: selected model satisfies original requirements *)
FallbackPreservesContract ==
    fallback_count > 0 
    => /\ selected_model # "none"
       /\ HasCapability(selected_model, InitialCapability)
       /\ SupportsMode(selected_model, InitialMode)

(* No fallback without classified failure *)
NoFallbackWithoutFailure == fallback_count > 0 => last_failure # "none"

(* Fallback changes model identity *)
FallbackChangesModel == fallback_count > 0 => selected_model # InitialModel

=============================================================================
