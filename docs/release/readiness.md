# Release readiness · HOLD

Local 1.0.0rc3 is available for internal evaluation only. Build from a clean checkout with `bash tools/package-rc.sh "$WHEELHOUSE" /new/output` and compare archive hashes from two builds. The kit contains seven locked dependencies, JAH, notices, checksums and an unsigned manifest. No official signatures. The original acceptance requirements still apply to each exact candidate. See [quick start](../rc.md).

## 0.1.1 history

Private Engineering Preview hosting is authorized separately from release. The following record describes the 2026-12-13 local build. Its paths and original delivery status are historical. Phase 11 and Phase 21 remain blocked. See [current boundaries](../ecosystem.md) and [standalone reproduction](../install.md).

Local engineering candidate 0.1.1, source 8ed0e92b18cada4e452cb39597085ba7c523baf5. Wheel SHA-256 9dec30e6b328b1b1464d18c9641251ea2d233d9076d2c1f98a627e0b0dbd04a7. Launch the installed CLI at ../.local/env3/bin/jah. Local rebuild, rollback and test outputs are in ../.local/rebuild3.log and ../.local/drill.log. A signed local development manifest provides a tamper check only.

|Component|Exercised|Availability|
|---|---|---|
|Linux x86-64 CPython 3.12.3|Wheel, CLI and offline tests|Verified locally|
|Python 3.11, other architectures|Source declaration|Unverified, need compatible native wheels|
|JSON 1.0, Codex v1|Strict checks, JSON client, CLI discovery|Desktop and autonomous selection pending|
|0.1.0 ↔ 0.1.1|Install, upgrade, downgrade and uninstall|No supported major migration|
|GitHub, signed release, institutional review|Local policies and rehearsal|Blocked|

No v1.0 tag, push, PR, deployment, formal release or repository creation. Before adoption resolve A04, A07–08, A10 and A13–16 with the appropriate owners, validate the remaining coverage limits in the [verification report](../verification.md), establish protected packaging and review provenance, select an outbound license, and obtain approval for rollout and release. Do not promote developer keys to a trust root. Use the [installation guide](../install.md) and prior signed receipt for rollback.
