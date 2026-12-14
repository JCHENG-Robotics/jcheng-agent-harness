# Engineering Infrastructure Layer

**JCHENG-Robotics/jcheng-agent-harness · v0.1.1 Engineering Preview**

JAH owns the engineering workflow around a proposed change. It validates the engineering task, records the applicable criteria, checks a frozen candidate and links evidence to review. Its JSON records are local engineering formats. A JAH task does not define a robot task, a scenario success rule or permission to run a device.

## Ownership review

The following review uses local Git snapshots of the owning repositories. It establishes interface boundaries, without implying deployed integration or organization-wide approval.

|Owner and inspected source|Authority retained by that owner|JAH responsibility|
|---|---|---|
|`jcheng-skills` · `1875c73475b5` · `src/jcheng_skills/registry.py`|Robot skill catalogs, profiles, capabilities, provider bindings and their evidence|`src/jah/skills.py` verifies digest-locked engineering instructions and review procedures. No robot skill provider is loaded.|
|`jcheng-ops` · activity-enabled checkout `2fc4e9ca1cdd` · `engineering/activity/cli.py`|Agent Activity Registry, task and run IDs, shared activity records and operational tooling|`src/jah/adapters/activity.py` accepts optional declared references. A missing registry leaves the run unlinked. There is no secondary registry, automatic sync or robot service.|
|`jcheng-benchmark` · `f073ead6cb52` · `src/jcheng_benchmark/runner.py`|Suite execution, dataset denominators, metric calculation and thresholds for business benchmarks|`src/jah/benchmark.py` measures local harness cost and checks comparable sampling conditions. Its results cannot establish robot performance.|
|`jcheng-research` · `8de7942526e2` · `AGENTS.md` and report conventions|Research protocols, sources, experiment design, reporting and approval of scientific claims|`src/jah/research.py` checks a pinned protocol digest and a limited offline error metric. Experiment success stays undetermined. Frozen protocols stay with their owners.|
|`.github` · `847f7c53c159` · `docs/repo-boundaries.md` and `.github/workflows/reusable-release.yml`|Organization governance, reusable workflow contracts, branch rules and release policy|JAH owns two advisory CI workflows for this repository. Neither invokes the organization release workflow or installs a check elsewhere.|

## Deployment and adoption

- Source, signed version locks, CI, install and uninstall, upgrade and release decisions belong to the standalone JAH project. Organization policy and repository owner approvals still apply.
- The runtime dependency direction is fixed. No robot component may require JAH for installation, launch, health checks, motion, stop handling or continued operation. Removing JAH must leave robot operations independent.
- A local operator or any model can use the CLI and JSON contracts without a vendor API or resident orchestrator. Codex and activity integration are optional. Linux namespaces, Git and OpenSSL are concrete host requirements for the current verification backend. Other operating systems need a separately tested backend before comparable isolation can be claimed.
- Private hosting grants no formal acceptance. Keep all integrations opt-in and advisory. Phase 11 requires a protected independent review and verified replay. Phase 21 requires the owner-approved business pilot, evidence, trusted verdict, negative controls and rollback. Neither is complete. Only after these gates pass may owners separately consider repository admission and required checks.
- Publishing v1.0 still requires all mandatory phases, system criteria A01–A16, trusted CI and signatures, reproducible artifacts, independent review, license resolution and explicit release authorization. No receipt or policy threshold is changed by hosting this preview.

See the [architecture](architecture.md), [security assumptions](security.md), [pilot scope](pilot.md) and [release hold](release/readiness.md).
