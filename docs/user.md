# Local user guide

For a first run, use the [README](../README.md). The CLI prints one JSON object. Use --format text for a concise QC summary or formatted output. Help and version are terminal text. Success 0, invalid input 2, permission 3, demonstrated rejection 4, missing or blocked 5, infrastructure 6. A blocked verdict never qualifies for delivery.

## Read-only QC

Use `jah qc --input examples/qc-batch.json --records examples/qc-views.jsonl --format text` on the development build. This synthetic example has two episodes, four views and one pending review. Exit 4 includes quarantine for missing evidence. Add `--out` with a new filename for a full JSON report. See [the batch input guide](rc.md). Single-document QC still accepts the original normalized input. Use the original installation and inputs for historical receipt hashes.

## Workflow

- `jah doctor --repo PATH` inspects the current resource digest, optional adoption and activity reference. Unmanaged is informational. `jah audit --repo PATH --out FILE` captures a local metadata snapshot. Online queries are disabled in this build.
- `jah task validate --task FILE` checks format. `jah route --task FILE` returns rule IDs, missing information, checks, skills and profile intersection. Use `jah skill --name jah-data-qc --task FILE` to read a locked procedure. Inputs cannot supply a command.
- For rehearsal only run `jah init-local --out NEW_PRIVATE_DIR` and point JAH_HOME at it. The directory must not live inside the candidate. The output contains role keys controlled by one identity. A real approval needs external authority.
- Use a signed repository adoption for the real learning path. `jah task freeze --task FILE --repo REPO --out FREEZE` binds the current profile. A revision adds --previous OLD_FREEZE. Probe inputs must use fixture.index with the SHA-256 of checks/offline/check.py. The documented runnable pilot constructs the full task automatically.
- `jah verify --repo REPO --freeze FREEZE --candidate SHA --out BUNDLE` requires a fresh output outside the candidate. Use `jah evidence validate --bundle BUNDLE`. The checks field describes comparison outcomes only.
- In a separate authorized environment run `jah review replay --repo REPO --freeze FREEZE --candidate SHA --out REPLAY`. The rehearsal helper `jah review record --bundle BUNDLE --replay REPLAY --out REVIEW` emits an automatic comparison without human findings. It does not provide independent identity. Use an independently signed reviewed receipt for actual acceptance.
- `jah review validate --bundle BUNDLE --replay REPLAY --review REVIEW` and `jah verdict --repo REPO --candidate SHA --freeze FREEZE --bundle BUNDLE --replay REPLAY --review REVIEW` verify all bindings. The rehearsal ends blocked. Keep the failed attempt. Fix the candidate on a new commit before retrying.

## Domain interfaces

Use `jah domain --kind KIND --input REQUEST.json --repo PATH`. All inputs use strict JSON and all examples are executable unit fixtures.

|Kind|Request fields|Return and scope|
|---|---|---|
|playbook|Validated task itself|Ordered plan and digest|
|qc|episodes, standard, digest|Per-episode reasons, review queue, provenance. See tests/test_qc.py|
|research|plan, digest, rows|MAE in thousandths by seed and range. See tests/test_research.py|
|control|frames, plan|Constructed simulation traces. See tests/test_control.py|
|benchmark|plan, baseline, candidate|Matched sample comparison. See verification/benchmark/run.py|
|how|commit, path, symbols|Python AST calls and branch lines. See tools/how.py|
|knowledge|Proposal itself|Reference checks only, no adoption. See knowledge/proposals/root.json|
|discovery|cwd|Project collision checks, no Codex invocation|

Values supplied by an operator to a domain command are exploratory. The caller must pin the reference digest independently for decision use. Configuring synthetic metadata as real does not establish real provenance.
