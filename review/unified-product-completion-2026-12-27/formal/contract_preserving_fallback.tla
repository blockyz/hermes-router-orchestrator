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
   (ModelCapabilities, ModelModes) so that contract preservation is genuinely
   checked.

   Model B corrections (this mission):
   - InitialModel is a genuinely selected model that satisfies the contract
     (not "none"), so FallbackChangesModel is meaningful.
   - At least one compatible fallback candidate AND one deliberately
     incompatible candidate are included, so the state space explores
     rejection of an incompatible candidate.
   - A fallback requires a newly pending classified failure (pending_failure
     is not "none").
   - Consuming a fallback clears the pending-failure authorization; another
     fallback requires another failure.
   - prev_model tracks the model preceding the most recent fallback so the
     model-change property is meaningful.
   - fallback_count is bounded by failures_total (fallback count cannot
     exceed the number of recorded failures).
*)

VARIABLES 
    selected_model,      (* Currently selected model or "none" *)
    prev_model,          (* Model preceding the most recent fallback *)
    fallback_count,      (* Number of fallback attempts *)
    failures_total,      (* Total number of classified failures recorded *)
    pending_failure,     (* Newly pending classified failure or "none" *)
    required_capability, (* Contract capability requirement *)
    execution_mode       (* Contract execution mode requirement *)

CONSTANTS 
    Models,               (* Set of model identifiers *)
    FailureCategories,    (* Set of failure categories *)
    Capabilities,         (* Set of capability identifiers *)
    ExecutionModes,       (* Set of execution modes *)
    InitialModel,         (* Initial selected model (must satisfy contract) *)
    InitialCapability,    (* Initial capability requirement *)
    InitialMode           (* Initial execution mode requirement *)

(* 
   Capability and execution-mode mappings, defined as TLA+ operators so they
   can be configured in the model file (not the config file, which does not
   support function construction syntax).

   Model diversity:
   - "model-1": initial model. Compatible with the contract.
   - "model-2": compatible fallback candidate. Satisfies the contract.
   - "model-3": deliberately incompatible candidate. Does NOT satisfy the
     contract's capability requirement (has "reasoning", not "tool-calling").
*)
ModelCapabilities == [m \in Models |->
    IF m = "model-1" THEN {"tool-calling"}
    ELSE IF m = "model-2" THEN {"tool-calling"}
    ELSE {"reasoning"}]

ModelModes == [m \in Models |->
    IF m = "model-1" THEN {"ONE_SHOT", "AGENTIC", "ANY"}
    ELSE IF m = "model-2" THEN {"ONE_SHOT", "ANY"}
    ELSE {"ONE_SHOT", "ANY"}]

TypeOK ==
    /\ selected_model \in Models \union {"none"}
    /\ prev_model \in Models \union {"none"}
    /\ fallback_count \in 0..3
    /\ failures_total \in 0..4
    /\ pending_failure \in FailureCategories \union {"none"}
    /\ required_capability \in Capabilities
    /\ execution_mode \in ExecutionModes

Init ==
    /\ selected_model = InitialModel
    /\ prev_model = InitialModel
    /\ fallback_count = 0
    /\ failures_total = 0
    /\ pending_failure = "none"
    /\ required_capability = InitialCapability
    /\ execution_mode = InitialMode

(* Model has required capability (real mapping, not constant true) *)
HasCapability(m, cap) == cap \in ModelCapabilities[m]

(* Model supports execution mode (real mapping, not constant true) *)
SupportsMode(m, mode) == mode \in ModelModes[m]

(* Failure occurs - contract unchanged, sets pending_failure authorization.
   Always enabled while a model is active; the failure counter is capped at
   4 to keep the state space finite without creating a deadlock. *)
Fail(f) ==
    /\ f \in FailureCategories
    /\ selected_model \in Models
    /\ pending_failure' = f
    /\ failures_total' = IF failures_total < 4 THEN failures_total + 1 ELSE failures_total
    /\ selected_model' = selected_model
    /\ prev_model' = prev_model
    /\ fallback_count' = fallback_count
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Fallback to different model - MUST satisfy ORIGINAL contract.
   Requires a newly pending classified failure. Consumes the pending-failure
   authorization. Tracks the preceding model. *)
Fallback(m) ==
    /\ m \in Models
    /\ selected_model \in Models            (* Fallback only from an active model *)
    /\ m # selected_model                    (* Different model identity *)
    /\ pending_failure # "none"              (* Newly pending classified failure required *)
    /\ fallback_count < 3                    (* Bounded attempts *)
    /\ HasCapability(m, InitialCapability)   (* Preserves capability requirement *)
    /\ SupportsMode(m, InitialMode)          (* Preserves execution mode *)
    /\ selected_model' = m
    /\ prev_model' = selected_model          (* Track preceding model *)
    /\ fallback_count' = fallback_count + 1
    /\ pending_failure' = "none"             (* Consume the pending failure *)
    /\ failures_total' = failures_total
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Final failure - terminal for any classified failure.
   Preserves failure classification for audit. Enabled for any pending
   failure so the bounded-attempts limit does not create a deadlock. *)
FinalFailure ==
    /\ pending_failure # "none"
    /\ selected_model \in Models
    /\ selected_model' = "none"
    /\ prev_model' = selected_model
    /\ fallback_count' = fallback_count
    /\ failures_total' = failures_total
    /\ pending_failure' = pending_failure   (* Preserve failure classification *)
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

(* Reset - returns to the initial state after a final failure. This makes the
   model non-terminal so deadlock checking can remain enabled. In a real
   system, after a final failure the task may be retried or restarted. *)
Reset ==
    /\ selected_model = "none"
    /\ selected_model' = InitialModel
    /\ prev_model' = InitialModel
    /\ fallback_count' = 0
    /\ failures_total' = 0
    /\ pending_failure' = "none"
    /\ required_capability' = required_capability
    /\ execution_mode' = execution_mode

Next ==
    \/ \E f \in FailureCategories : Fail(f)
    \/ \E m \in Models : Fallback(m)
    \/ FinalFailure
    \/ Reset

Spec == Init /\ [][Next]_<<selected_model, prev_model, fallback_count, failures_total, pending_failure, required_capability, execution_mode>>

(* INVARIANTS *)

(* Contract requirements are immutable across all transitions *)
CapabilityImmutable == required_capability = InitialCapability
ModeImmutable == execution_mode = InitialMode

(* A selected model always satisfies the original contract. When selected_model
   = "none" (final failure), the invariant does not apply. *)
SelectedModelSatisfiesContract ==
    /\ selected_model \in Models
    => /\ HasCapability(selected_model, InitialCapability)
       /\ SupportsMode(selected_model, InitialMode)

(* Fallback preserves contract: when a model IS selected after a fallback, it
   satisfies the original contract. When selected_model = "none" (final
   failure), the invariant does not apply. *)
FallbackPreservesContract ==
    /\ fallback_count > 0
    /\ selected_model \in Models
    => /\ HasCapability(selected_model, InitialCapability)
       /\ SupportsMode(selected_model, InitialMode)

(* Fallback count cannot exceed the number of recorded failures *)
FallbackCountBoundedByFailures == fallback_count <= failures_total

(* Fallback changes model identity: when a model IS selected after a fallback,
   it is different from the model preceding the most recent fallback. When
   selected_model = "none" (final failure), the invariant does not apply. *)
FallbackChangesModel ==
    /\ fallback_count > 0
    /\ selected_model \in Models
    => selected_model # prev_model

=============================================================================
