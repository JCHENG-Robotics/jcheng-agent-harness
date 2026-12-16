# Verification and limitations

## REAL179 R2 launcher regression · 2026-12-15

The external reviewer ran the unchanged official command in a fresh terminal. The original tool shell inherited extra file descriptors. The terminal transcript and driver recorded exit 0 after 659 seconds. The reviewer used the frozen RC3 kit, with direct log redirection and the original descriptor and isolation checks. The review covered all 179 episodes and 358 views.

The three core JSON files matched the earlier external replay and the developer R2 run byte for byte. All three eight-entry evidence manifests verified. Recomputing the summary with the original checker reproduced the returned bytes. This closes the launcher-specific P1 for R2. Report and host identity remain unauthenticated.

The run did not evaluate metadata QC v2. All 179 episodes remain quarantined. Conversion fidelity, physical timing, action and calibration evidence, training eligibility, Phase 11, Phase 21 and release remain unresolved.

## RC2 reviewer return · 2026-12-14

The supplied unsigned DeepSeek observation for commit `93cb650ea10b5f6a9c5d2e1f6980f2e438f4a988` matched all eight synthetic observations when recomputed with RC2. The observation and its checksum came through the same message. The reviewer reports using a CPython 3.12.16 overlay after the host 3.12.3 venv bootstrap failed. Identity and runtime remain declared. No real business trial, hardware or L3 conclusion follows.

The original source archive reproduces tree `812e6eae790a2712debc2d16b6d7e80a7f57468f` for that commit. The RC3 follow-up requires new evidence. Its local tests cover policy refusals, isolation, evidence binding and revision history. See [verification levels](assurance.md).

## Historical 0.1.1 results

**Verified locally** against engineering commit 8ed0e92b18cada4e452cb39597085ba7c523baf5. **System acceptance BLOCKED**. Rebuilding from a clean local clone and running 36 tests against the installed wheel produced the same bytes as the earlier installation. The complete build output is ../.local/rebuild3.log. Local receipts under evidence/NN.json link to dated raw logs. Historical hashes describe the incremental source at that phase, so later changes may supersede individual file digests.

|Area|Observation|Limit|
|---|---|---|
|A01–02|19 local checkout observations including the alternate ops checkout. Six upstream repositories, 25 fixed files and seven cached wheel hashes checked|Read-only inventory. No remote protection proof or outbound license|
|A03–06|CLI, contracts, duplicate keys, time, paths, concurrent create, profile denials, resume, cycle, trigger and hostile skill tests. 15 reachable procedures and eight task classes|Only two repository adapters, seven ordered workflows. General task execution not covered|
|A07–08|Expected baseline failure, candidate and control, timeout, crash, stdout forgery, changed test, altered freeze, missing outputs, false signed result, wrong SHA and self-review tested|Local rehearsal signatures only. Independent owner and real cross-identity replay pending|
|A09|TLC 2.19 at v1.7.4 generated 51 states, 18 distinct. Removing binding violated Bound. Removing revocation violated Authorized. Python regressions replayed the corresponding mistakes|One task and two attempts. See verification/formal/README.md for assumptions|
|A10|Constructed control traces inhibited stale, lost, reordered, conflicting and late inputs. The namespace test observed only loopback|No supervisor approval of simulated stops or physical evidence|
|A11|Fixed CPU hashing fixture, 41 samples per condition, 15 hashes per sample. Final median times were 1.413 ms, 1.441 ms and 17.809 ms for the injected slow case. Outcomes within and regression|Harness microbenchmark only. No application timing claim|
|A12|Normalized channel metadata, unknown actions, group leakage and a frozen MAE replay tested|No media truth, model training, calibrations or real experimental outcome verified|
|A13–14|One source walkthrough and sandbox regression proposal. Real Codex CLI 0.177.4 observed instructions and skill paths in root and child with two prompts|No human promotion, desktop or model selection evidence|
|A15–16|CI claim fixtures denied changes. G1 real-repo comparison reproduced and rolled back. Two-version install drill passed|No authenticated check run, external reviewer, ecosystem rollout or publication|

## Corrections and remaining gaps

- Missing uv.lock caused a real DQ-P06 failure. Restoring the read-only mount preserved the business gate.
- Comparing pip freeze strings included absolute file URLs. Compare the installed versions and the wheel bytes separately.
- The initial sandbox root allowed temporary writes outside the scratch path. Remounting it read-only now causes an actual write error.
- The first adoption did not enforce its declared read-only restriction. A signed explicit profile is now frozen and checked. See [the pilot](pilot.md).
- Guarding against a forged signature alone was insufficient. The final gate reinterprets signed raw observations and rejects a contradictory PASS.
- Other unverified areas include adversarial host filesystem races, protected external identity and provider verification, arbitrary business checks, attestations on a different machine, major-version migration and end-to-end model invocation. The source-level event log and DAG checkpoints cannot by themselves issue a verdict.

The matrix and phase states refer to observed subsets. No single local test establishes v1.0 acceptance.
