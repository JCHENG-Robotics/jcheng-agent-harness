# JCHENG Agent Harness

Experimental · 0.1.1 local preview · 2026-12-13. [简体中文](README.zh-CN.md)

JAH validates typed engineering tasks, routes them to locked procedures, runs bounded offline checks on Git objects, and compares signed results. It has no model API, scheduler, service, device or runtime ROS dependency. Independent acceptance and release are **BLOCKED**. See [verification](docs/verification.md) and the [real-repository pilot](docs/pilot.md).

## Try it locally

Run from the repository root. The wheelhouse here is a sibling of this checkout. Use a new virtual environment.

```bash
bash tools/install.sh .venv ../.local/wheels
.venv/bin/jah doctor --repo .
.venv/bin/jah task validate --task tests/fixtures/task.json
.venv/bin/jah route --task tests/fixtures/task.json
.venv/bin/jah domain --kind playbook --input tests/fixtures/task.json
.venv/bin/python -B -m unittest discover -s tests -v
```

The example task contains illustrative hashes. The fixture suite creates real commits, fresh local keys and actual probe hashes. For a full local comparison run the [pilot instructions](docs/pilot.md). Keep all pilot outputs private. No sample document grants authority.

## Guides

[Architecture](docs/architecture.md) · [Installation and rollback](docs/install.md) · [CLI and domain APIs](docs/user.md) · [Developer and skill authoring](docs/development.md) · [Integration](docs/integration.md) · [Security](docs/security.md) · [Upstreams](docs/adr/0001-upstream.md) · [Notices](third_party/NOTICE.md) · [Release readiness](docs/release/readiness.md)

The working [plan](MASTER_PLAN.md), [status](IMPLEMENTATION_STATUS.yaml), [requirements](REQUIREMENTS_TRACEABILITY.yaml), [verification matrix](VERIFICATION_MATRIX.yaml), [risks](RISK_REGISTER.md), [blockers](BLOCKERS.md), [decisions](DECISIONS.md) and [handoff](HANDOFF.md) are for local recovery. No outbound license selected.
