---- MODULE minimal_test4 ----
====
EXTENDS Naturals

VARIABLES x

MyInit == x = 0
MyNext == x' = x + 1
MyInv == x >= 0
