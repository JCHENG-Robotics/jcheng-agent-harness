# Bounded safety model

TLC v1.7.4 release, GitHub tlaplus/tlaplus. Published SHA1 bee4a54f3ee3d4afc347c3240ec2d9e93b075104. The runner checks the independently recorded SHA-256. Execute python3 verification/formal/check.py /path/to/tla2tools.jar.

One task, two ordered candidate attempts, late evidence from either submitted attempt, interleaved revocation and freeze. Stuttering is allowed, no fairness, liveness or physical timing assumptions. Grant models the last authorization observation. Submit maps to new candidate replay. Accept maps to the candidate check and grant recheck in verdict and thaw. A later revocation has no retrospective effect in this abstraction. No proof of atomic authorization against external races, signature soundness, real controller behavior or implementation refinement.
