# Local reuse and conflicts

The workspace map predates multiple code changes. Inventory fingerprints capture observed scopes, not remote protection or ownership. Organizational boundaries follow .github/docs/repo-boundaries.md and hardware-workflow.md.

|Source inspected|Reuse decision|Gap|
|---|---|---|
|.github/.github/workflows/reusable-contract-check.yml, docs/branch-protection.md|Continue using owner checks for L1|Actual protection and required App unknown|
|jcheng-interfaces/interface_manifest.json and learning capability.yaml|Compare current d2185f40… hash and >=0.5,<0.6 pin|Workspace guide still describes v0.2.0. JAH documents are private engineering records only|
|jcheng-system jcheng_system_core/safety.py and docs/SAFETY.md|Respect latching and unknown outcomes in offline reviews|No authority for hardware|
|jcheng-skills registry.py Catalog|Keep robot providers separate from agent instructions|No implicit plugin imports|
|jcheng-learning validate/engine.py and tests/test_validate.py|Use validate_dataset at pinned source, DQ-T03 and valid input, existing tests|DQ-X01 skipped in v1. Boolean index equality needs reproduction|
|jcheng-studio backend/tests/test_gateway_v1.py|Defer gateway integration|No equally bounded manifest fixture identified here|
|jcheng-benchmark runner.py run_suite|Keep ecosystem scoring with benchmark owner|Local harness overhead measured separately|
|jcheng-research/AGENTS.md, learning HXE-E01 protocol|Preserve frozen groups and primary metrics|No authority to adjust or rerun that research|
|jcheng-ops engineering/activity/cli.py|Use existing ess-base-ops checkout 2fc4e9c and task/run IDs|Top-level checkout lacks activity. Isolate export, no credential or publication|
|jcheng-manipulation, design|Historical only, no runtime dependency|Same upstream listed twice. No changes|

Central remote existence, default branch and owners remain unknown. Isolated local build only. The working copy of learning has untracked paths. Use Git objects only for pilot code. First sandbox smoke failed DQ-P06 with uv.lock omitted. Rechecking with a read-only lock preserves the business assertion.
