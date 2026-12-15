# Resume the local mission

## Task A complete · 2026-12-15

Branch fix/task-a-readonly-qc implements metadata QC v2 at 593825b. See docs/rc.md and ../.local/task-a-20261215/REPORT.zh-CN.md. Use .venv-task-a/bin/jah for this development build and .venv-rc3 for historical receipts.

The external REAL179 R2 run completed A1. The launcher P1 is technically closed for that kit. See [scope and limitations](docs/verification.md) and the superseding local review at ../.local/r2-review-D8w0c9VV/REVIEW.zh-CN.md. The kit used frozen RC3. Independent QC v2 review remains outstanding. Keep the dataset quarantined. Conversion fixes belong to Task B. Phase 11, Phase 21 and release remain blocked.

## Previous RC3 boundary fixes

Branch fix/rc3-l2-boundaries contains unreleased changes after the RC3 review. See ../.local/review-rc3-sii0bW/REPORT.md in the original workspace. Only the frozen 79d7991ad4c531b5ea42db0b2212a539088c93e5 build received the external L2 return. Its eight synthetic observations matched. Identity and host remain unverified. Use .venv-rc3/bin/jah for that return. The development branch has local regression coverage only. Phase 11, Phase 21 and release remain blocked.

## Frozen RC3

Branch fix/rc2-review-findings uses 1.0.0rc3. See docs/assurance.md. Local receipt locations are relative to the original workspace only. Read ../.local/review-rc2-20261214/REPORT.md. The RC2 return was compared with the original RC2 CLI. Retain the previous binaries and requests for replay. No release or business authorization was granted.

## Previous RC2

Branch feature/verification-levels uses local 1.0.0rc2. See docs/assurance.md and ../.local/levels-20261214/REPORT.md. The local CLI is .venv-rc2/bin/jah. RC1 remains in .venv. No independent identity is certified by fixture tests. Phase 11, Phase 21 and release remain blocked.

## Previous RC1

Local 1.0.0rc1 runs on the delivery branch. Read docs/rc.md and ../.local/v1-delivery/REPORT.md. Keep the original preview and its review package separate. Never transfer a previous approval to this build.

## Historical 0.1.1 handoff

The technical candidate is 8ed0e92b18cada4e452cb39597085ba7c523baf5, version 0.1.1. The later documentation and audit commits do not change the tested wheel. Read MASTER_PLAN.md, IMPLEMENTATION_STATUS.yaml, VERIFICATION_MATRIX.yaml and BLOCKERS.md. Keep the existing run run-20261213T093900Z-f6eaee8b for provenance. Start a new activity run for subsequent work.

1. From this root run `../.local/env3/bin/jah doctor --repo .` and `../.local/env3/bin/python -B -m unittest discover -s tests -v`. Compare the digest with docs/release/readiness.md and the installed wheel with ../.local/preview-0.1.1/manifest.json. Source-only changes require fresh verification.
2. Check the phase receipts under evidence/00.json through evidence/23.json and the linked logs. Raw evidence and keys are intentionally local. Local helper ../.local/phase.py captured the original history. Do not overwrite that history. Keep superseding receipts separately.
3. Use ../.local/review-request for the sanitized local replay request. The business candidate is in ../.local/pilot-3/learning on fix/offline-index-20261213, SHA 8cb464b81efa6af0b1228028b2581ce59372d1ad. No remote is configured. All four installer files were rolled back. Earlier pilots are historical only.
4. Reopen Phase 11 with an actual independent identity, protected roots and owner-approved mapping. An operator indicated an environment exists. The entry path has not been supplied. Do not ask for secrets. Never reuse a local signer as independent. Freshly freeze after approval or expiry, then rerun the scope comparison. Resolve control owner semantics, knowledge promotion, desktop testing and CI governance separately.
5. G3, required gates and G4 remain blocked. No scope for real hardware, external publication, business repository edits, tag creation, branch protection changes or push. Preserve all local evidence and get separate owner authority before any new external action.

Local observations use 2026-12-13 Australia/Perth and UTC timestamps in receipts. The non-published activity export is segregated in ../.local. No other agent session is attributed to this task.
