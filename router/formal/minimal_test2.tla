---- MODULE minimal_test2 ----
====
EXTENDS Naturals

VARIABLES x

MyInit == x = 0
MyNext == x' = x + 1
