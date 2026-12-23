----------------------------- MODULE contract_preserving_fallback -----------------------------

EXTENDS Naturals, Sequences, FiniteSets

(* 
   Models contract-preserving fallback for Task Routing.
   
   Contract requirements are modeled as separate state variables:
   - required_capability: capability that selected model must have
   - execution_mode: ONE_SHOT, AGENTIC, or ANY
   
   A fallback candidate must satisfy the ORIGINAL contract requirements.
   Contract preservation is VERIFIED through state transitions, not assumed.
   
   Capability and execution-mode predicates are modeled via real mappings
   (Caps(m), Modes(m)) so that contract preservation is genuinely checked.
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

(* 
   Capability and execution-mode mappings, defined as TLA+ operators so they
   can be configured in the model file (not the config file, which does not
   support function construction syntax).
*)
ModelCapabilities == [m \in Models |-> 
    IF m = "model-1" THEN Capabilities ELSE {"tool-calling"}]

ModelModes == [m \in Models |-> 
    IF m = "model-1" THEN ExecutionModes ELSE {"ONE_SHOT", "ANY"}]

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

(* Model has required capability (real mapping, not constant true) *)
HasCapability(m, cap) == cap \in ModelCapabilities[m]

(* Model supports execution mode (real mapping, not constant true) *)
SupportsMode(m, mode) == mode \in ModelModes[m]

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

(* Fallback to different model - MUST satisfy ORIGINAL contract.
   last_failure is preserved (not reset) so NoFallbackWithoutFailure holds. *)
Fallback(m) ==
    /\ m \in Models
    /\ m # selected_model              (* Different model identity *)
    /\ last_failure # "none"           (* Failure was classified *)
    /\ fallback_count < 3              (* Bounded attempts *)
    /\ HasCapability(m, InitialCapability)  (* Preserves capability requirement *)
    /\ SupportsMode(m, InitialMode)         (* Preserves execution mode *)
    /\ selected_model' = m
    /\ fallback_count' = fallback_count + 1
    /\ last_failure' = last_failure    (* Preserve failure classification *)
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Final failure - terminal for auth/policy failures.
   Preserves failure classification for audit. *)
FinalFailure ==
    /\ last_failure \in {"auth_credential_failure", "policy_rejection"}
    /\ selected_model' = "none"
    /\ fallback_count' = fallback_count
    /\ last_failure' = last_failure    (* Preserve failure classification *)
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

Next ==
    \/ \E m \in Models : SelectModel(m)
    \/ \E f \in FailureCategories : Fail(f)
    \/ \E m \in Models : Fallback(m)
    \/ FinalFailure

Spec == Init /\ [][Next]_<<selected_model, fallback_count, last_failure, required_capability, execution_mode>>

(* INVARIANTS *)

(* Contract requirements are immutable across all transitions *)
CapabilityImmutable == required_capability = InitialCapability
ModeImmutable == execution_mode = InitialMode

(* Fallback preserves contract: when a model IS selected after a fallback, it
   satisfies the original contract. When selected_model = "none" (final
   failure), the invariant does not apply. *)
FallbackPreservesContract ==
    /\ fallback_count > 0
    /\ selected_model \in Models
    => /\ HasCapability(selected_model, InitialCapability)
       /\ SupportsMode(selected_model, InitialMode)

(* No fallback without classified failure *)
NoFallbackWithoutFailure == fallback_count > 0 => last_failure # "none"

(* Fallback changes model identity: when a model IS selected after a fallback,
   it is different from the initial model. When selected_model = "none" (final
   failure), the invariant does not apply. *)
FallbackChangesModel ==
    /\ fallback_count > 0
    /\ selected_model \in Models
    => selected_model # InitialModel

=============================================================================
