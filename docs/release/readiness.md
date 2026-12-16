# Release readiness · RC4

Use an isolated, clean checkout of the candidate. The project owner selected [Apache-2.0](../../LICENSE) for JAH on 2026-12-16. The [offline guide](../rc.md) covers installation, upgrade and rollback.

| Component | RC4 scope |
|---|---|
| Offline kit | Linux x86-64, CPython 3.12 with venv and ensurepip, Bash |
| Isolated checks | Git, OpenSSL 3, bubblewrap with user namespaces and /usr/bin/python3 |
| Data | Metadata QC v2. Replay RC3 evidence with the archived RC3 installation |
| Contracts | Major 1, Codex v1 adapter. Install each version in a separate environment |

## Candidate checks

```bash
bash tools/check-rc.sh "$CANDIDATE" "$WHEELHOUSE"
bash tools/package-rc.sh "$WHEELHOUSE" "$OUTPUT"
python3.12 -IB tools/verify-source.py "$OUTPUT/source.tar.gz" "$OUTPUT/commit.raw" "$CANDIDATE"
(cd "$OUTPUT" && sha256sum --strict -c SHA256SUMS)
```

Supply the full expected commit independently. Use a fresh output directory outside the checkout. The first command exercises isolation, tests, the two-build comparison, installation and negative QC. Hosted candidate jobs download only hash-locked wheels before offline installation. Inspect the printed SHA-256 values against the local build. The outer SHA256SUMS binds the commit object, source archive, kit, manifest and SBOM. The kit includes the seven dependencies, JAH wheel, license, third-party notices and an internal file inventory.

## Protected CI verification

On the protected verifier, use a reviewed installation from a protected ref. Obtain the current head from the provider at decision time. The external verifier authenticates the provider, checks the independent verdict and signs a `jah-ci-v1` claim using the verifier role. The protected authority supplies a `ci` object with repository, head, workflow_digest, app_id, run_id, attempt, protected_ref, freeze, bundle and version. Bundle is the SHA-256 of the exact kit archive. Refresh the binding on every head change or retry.

```bash
jah ci verify --candidate "$CURRENT_HEAD" --claim "$SIGNED_CLAIM" --bundle "$KIT_ARCHIVE"
```

The signed body includes those fields and kind, issued, expires, event, conclusion, cancelled and independent_verdict. Only a current, unrevoked, successful trusted-verification event with accepted independent verdict can match. Revoke a claim by adding its canonical body digest to the authority's revoked list. The command reports binding and always sets release_authorized to false. The hosted candidate jobs have no issuer keys. Formal publication still requires the protected required check, native acceptance, a release signature and approval for the same candidate.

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

No v1.0 tag, push, PR, deployment, formal release or repository creation. Before adoption resolve A04, A07–08, A10 and A13–16 with the appropriate owners, validate the remaining coverage limits in the [verification report](../verification.md), establish protected packaging and review provenance, and obtain approval for rollout and release. Do not promote developer keys to a trust root. Use the [installation guide](../install.md) and prior signed receipt for rollback.
