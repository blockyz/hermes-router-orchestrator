--------------------------- MODULE DispatchFence ---------------------------
EXTENDS Naturals, FiniteSets
CONSTANT Requests, Slots
VARIABLES phase, sent, width
vars == <<phase, sent, width>>
Holding == {r \in Requests : phase[r] \in {"held", "sent", "unknown"}}
Init == /\ width = Slots
        /\ phase = [r \in Requests |-> "new"]
        /\ sent = [r \in Requests |-> 0]
Move(r, dest) == phase' = [phase EXCEPT ![r] = dest]
Step(r) ==
    \/ /\ phase[r] \in {"new", "rejected"}
       /\ Cardinality(Holding) < width
       /\ Move(r, "held") /\ UNCHANGED sent
    \/ /\ phase[r] = "held"
       /\ Cardinality(Holding) <= width
       /\ Move(r, "sent") /\ sent' = [sent EXCEPT ![r] = @ + 1]
    \/ /\ phase[r] = "held" /\ Move(r, "released") /\ UNCHANGED sent
    \/ /\ phase[r] = "sent"
       /\ \E dest \in {"consumed", "unknown", IF sent[r] = 1 THEN "rejected" ELSE "released"} : Move(r, dest)
       /\ UNCHANGED sent
    \/ /\ phase[r] = "unknown" /\ Move(r, "reconciled") /\ UNCHANGED sent
Next == \/ /\ (\E r \in Requests : Step(r))
           /\ UNCHANGED width
        \/ /\ width' \in 1..Slots
           /\ UNCHANGED <<phase,sent>>
ClaimSafe == [][(sent' # sent) => Cardinality(Holding) <= width]_vars
Spec == Init /\ [][Next]_vars
Capacity == Cardinality(Holding) <= Slots
Bounded == \A r \in Requests : sent[r] <= 2
UnknownFence == \A r \in Requests : \A n \in 1..2 :
    [](phase[r] = "unknown" /\ sent[r] = n =>
       (r \in Holding /\ [](sent[r] = n /\ phase[r] \in {"unknown", "reconciled"})))
=============================================================================