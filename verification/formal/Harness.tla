-------------------------- MODULE Harness --------------------------
EXTENDS Naturals
VARIABLES frozen, grant, candidate, evidence, accepted, unsafe
vars == <<frozen, grant, candidate, evidence, accepted, unsafe>>
Init == /\ frozen = FALSE /\ grant = TRUE /\ candidate = 0
        /\ evidence = 0 /\ accepted = FALSE /\ unsafe = FALSE
Freeze == /\ ~frozen /\ frozen' = TRUE
          /\ UNCHANGED <<grant, candidate, evidence, accepted, unsafe>>
Revoke == /\ grant /\ grant' = FALSE
          /\ UNCHANGED <<frozen, candidate, evidence, accepted, unsafe>>
Submit == /\ frozen /\ ~accepted /\ grant /\ candidate < 2
          /\ candidate' = candidate + 1
          /\ UNCHANGED <<frozen, grant, evidence, accepted, unsafe>>
Arrive == /\ ~accepted /\ evidence' \in 1..candidate
          /\ UNCHANGED <<frozen, grant, candidate, accepted, unsafe>>
Accept == /\ ~accepted /\ frozen /\ candidate > 0 /\ evidence > 0
          /\ evidence = candidate
          /\ grant
          /\ accepted' = TRUE /\ unsafe' = ~grant
          /\ UNCHANGED <<frozen, grant, candidate, evidence>>
Next == Freeze \/ Revoke \/ Submit \/ Arrive \/ Accept \/ UNCHANGED vars
FrozenFirst == accepted => frozen
Bound == accepted => evidence = candidate
Authorized == ~unsafe
====================================================================
