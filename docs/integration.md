# Integration and independent replay

Only exercise adoption on a fresh disposable checkout with the current authorization. The four managed paths are AGENTS.md, .agents/skills/jah-task/SKILL.md, .jah/lock.json and .jah/profile.yaml. The detached plan and owner-signed receipt stay outside the checkout. This design keeps original user text and raw receipts private. A separate .jah/managed.json is not written.

```bash
jah doctor --repo "$REPO"
jah integrate plan --repo "$REPO" --bundle "$BUNDLE" --out "$PLAN"
jah integrate apply --repo "$REPO" --bundle "$BUNDLE" --plan "$PLAN" --receipt "$RECEIPT"
jah doctor --repo "$REPO"
jah integrate rollback --repo "$REPO" --receipt "$RECEIPT"
```

Inspect the private plan before applying. A release envelope contains the lock schema, expiry and explicit profile. Omission defaults to read-only. Receipt creation precedes edits. An exact rerun has no changes. An interrupted update can be rolled back if each current file matches the recorded before or after contents. Unrecognized edits block rollback. The implementation uses per-file atomic replacement in an exclusively controlled checkout. It cannot resolve races with concurrent editors. Empty parent directories may remain.

## Trust provisioning

The local simulator provisions four Ed25519 keys and untrusted identity metadata via init-local. Only use it for this exercise. Production needs separate signing environments. The verdict process expects owner, verifier, reviewer and release public keys in a protected /etc/jah, a root-owned authority.json and no accessible private keys. Its fields are active, revoked approval IDs, actions, pinned standard digests, implementer and reviewer. A human_owner is required for knowledge promotion. External operator identity mapping, signed release provenance and reviewer independence have not been provisioned.

For an independent review, start with the same pinned JAH build, authorized signed task, clean business checkout at the exact candidate, identical managed file contents, and fresh replay output. Review the full diff, AC evidence and negative observations. Supply findings with severity, path, observation, reproduction and impact using contracts/review.schema.json. Verify the independently signed review and run verdict with the protected configuration. Do not transfer the developer keys or silently trust a local root. A different reviewer environment needs explicit mapping and verification before acceptance.

## Adapter scope

Use JAH_OPS, JAH_TASK_ID and JAH_RUN_ID to associate an already registered run. The adapter only inspects the CLI source and stores declared references. It never syncs or publishes. JSON clients can call jah.adapters.generic.request without a model. Codex discovery is exercised by bash tools/codex-smoke.sh in a network namespace with a disposable home. The host desktop and model execution are outside that check.
