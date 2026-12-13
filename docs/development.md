# Developer and skill authoring guide

## Change control

Work in a new local branch. Inspect git status and changes, preserve all existing edits and record the task in jcheng-ops. Start with an expected failure, add the positive control, then rerun the original regressions. Never replace a frozen protocol or lower the original oracle. Keep the task identifier, increment the revision and use the previous freeze for amended requirements.

Use make lint test, PYTHONPATH=src python3 tools/audit_system.py, python3 tools/supply.py ../.local/wheels and the clean-build procedure in tools/rebuild.sh. The latter replays the recorded local candidate, requires the sibling recovery directory and is time-bounded by the approval. Use python3 verification/formal/check.py ../.local/tla2tools.jar for the finite model. Keep raw receipts locally. Do not check in private outputs, machine keys, raw captures or activity heartbeats.

## Add a locked procedure

1. Give skills/<name>/SKILL.md a unique jah-prefixed name and a narrow description. Include Input, Plan, Boundary and Exit headings and a relative references/procedure.md. Specify exact observations and refusal conditions.
2. Write executable checks in the protected registry and runner. The skill is inert guidance. Do not put commands from task text into argv. Add fixture, schema, target, work directory, exit interpretation, timeout and output budget. Add a deliberately wrong implementation.
3. After human inspection, record the byte SHA-256 for both files, an exact trigger and registered checks in skills/index.json. Add the skill to routes and its ordered playbook. New arbitrary handlers are not dynamically imported.
4. Test explicit and exact triggers, a near miss, modified content, duplicate name, symlink, missing input, denied capability and resume. Inspect the full plan and its reversal boundaries. Bump version and make a new signed bundle. Changing anything used by release_hash invalidates existing local approvals.

## Extend a repository

Start from the learning adapter in runner.py. Select allowed Git blobs, link the pinned revision and independent data provenance, and define the business entry point. Add positive and negative observations to interpret and harden the host comparison against forged success. Keep an unsupported repository blocked. No automatic general-purpose execution is provided. Measurement semantics belong to business owners.
