----------------------------- MODULE routing_eligibility -----------------------------

EXTENDS Naturals, Sequences, FiniteSets

VARIABLES model_evidence, model_lifecycle, model_policy, selected_model

(* model_evidence: [model_id |-> evidence_state] *)
(* model_lifecycle: [model_id |-> active/retired] *)
(* model_policy: [model_id |-> NORMAL/RESERVED/DISABLED/QUARANTINED] *)

CONSTANTS Models, EvidenceStates, LifecycleStates, AccessPolicies

TypeOK ==
    /\ model_evidence \in [Models -> EvidenceStates]
    /\ model_lifecycle \in [Models -> LifecycleStates]
    /\ model_policy \in [Models -> AccessPolicies]
    /\ selected_model \in Models \union {"none"}

Init ==
    /\ model_evidence = [m \in Models |-> "UNVERIFIED"]
    /\ model_lifecycle = [m \in Models |-> "active"]
    /\ model_policy = [m \in Models |-> "NORMAL"]
    /\ selected_model = "none"

(* Evidence transitions *)
VerifyEvidence(m) ==
    /\ model_evidence[m] \in {"UNVERIFIED", "PROVISIONAL"}
    /\ model_evidence' = [model_evidence EXCEPT ![m] = "VERIFIED"]
    /\ model_lifecycle' = model_lifecycle
    /\ model_policy' = model_policy
    /\ selected_model' = selected_model

PromoteToProvisional(m) ==
    /\ model_evidence[m] = "UNVERIFIED"
    /\ model_evidence' = [model_evidence EXCEPT ![m] = "PROVISIONAL"]
    /\ model_lifecycle' = model_lifecycle
    /\ model_policy' = model_policy
    /\ selected_model' = selected_model

DowngradeEvidence(m) ==
    /\ model_evidence[m] = "VERIFIED"
    /\ model_evidence' = [model_evidence EXCEPT ![m] = "REJECTED"]
    /\ model_lifecycle' = model_lifecycle
    /\ model_policy' = model_policy
    /\ selected_model' = IF selected_model = m THEN "none" ELSE selected_model

(* Lifecycle transitions *)
RetireModel(m) ==
    /\ model_lifecycle[m] = "active"
    /\ model_lifecycle' = [model_lifecycle EXCEPT ![m] = "retired"]
    /\ model_evidence' = model_evidence
    /\ model_policy' = model_policy
    /\ selected_model' = IF selected_model = m THEN "none" ELSE selected_model

(* Policy transitions *)
DisableModel(m) ==
    /\ model_policy[m] \in {"NORMAL", "RESERVED"}
    /\ model_policy' = [model_policy EXCEPT ![m] = "DISABLED"]
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ selected_model' = IF selected_model = m THEN "none" ELSE selected_model

EnableModel(m) ==
    /\ model_policy[m] = "DISABLED"
    /\ model_policy' = [model_policy EXCEPT ![m] = "NORMAL"]
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ selected_model' = selected_model

ReserveModel(m) ==
    /\ model_policy[m] = "NORMAL"
    /\ model_policy' = [model_policy EXCEPT ![m] = "RESERVED"]
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ selected_model' = selected_model

QuarantineModel(m) ==
    /\ model_policy[m] \in {"NORMAL", "RESERVED", "DISABLED"}
    /\ model_policy' = [model_policy EXCEPT ![m] = "QUARANTINED"]
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ selected_model' = IF selected_model = m THEN "none" ELSE selected_model

(* Selection - only eligible models *)
SelectEligible(m) ==
    /\ model_lifecycle[m] = "active"
    /\ model_evidence[m] = "VERIFIED"
    /\ model_policy[m] \in {"NORMAL", "RESERVED"}
    /\ selected_model' = m
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ model_policy' = model_policy

Deselect ==
    /\ selected_model # "none"
    /\ selected_model' = "none"
    /\ model_evidence' = model_evidence
    /\ model_lifecycle' = model_lifecycle
    /\ model_policy' = model_policy

Next ==
    \/ \E m \in Models : VerifyEvidence(m)
    \/ \E m \in Models : PromoteToProvisional(m)
    \/ \E m \in Models : DowngradeEvidence(m)
    \/ \E m \in Models : RetireModel(m)
    \/ \E m \in Models : DisableModel(m)
    \/ \E m \in Models : EnableModel(m)
    \/ \E m \in Models : ReserveModel(m)
    \/ \E m \in Models : QuarantineModel(m)
    \/ \E m \in Models : SelectEligible(m)
    \/ Deselect

Spec == Init /\ [][Next]_<<model_evidence, model_lifecycle, model_policy, selected_model>>

(* INVARIANTS *)
SelectedModelEligible ==
    selected_model # "none"
    => /\ model_lifecycle[selected_model] = "active"
       /\ model_evidence[selected_model] = "VERIFIED"
       /\ model_policy[selected_model] \in {"NORMAL", "RESERVED"}

NoUnauthorizedSelected ==
    selected_model # "none"
    => /\ model_evidence[selected_model] = "VERIFIED"
       /\ model_lifecycle[selected_model] = "active"

RegistrationNotEligibility ==
    \A m \in Models :
        model_evidence[m] \in {"UNVERIFIED", "PROVISIONAL"}
        => selected_model # m

=============================================================================
