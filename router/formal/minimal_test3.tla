---- MODULE minimal_test3 ----
====
EXTENDS Naturals

VARIABLES x

(* Initial state *)
MyInit == x = 0

(* Next state relation *)
MyNext == x' = x + 1

(* Invariant *)
MyInv == x >= 0
