# JCHENG Agent Harness

**1.0.0rc3 · Local release candidate** · [Source installation](docs/install.md) · [Offline kit in Chinese](docs/rc.md)

Start with `.venv/bin/jah assurance l1 --suite`. [Verification levels](docs/assurance.md) cover L1 local checks, L2 independent replay and L3 protected verdicts. Only L3 uses the existing formal decision path.

After installation try `.venv/bin/jah check --task examples/task.json` or `.venv/bin/jah qc --input examples/qc.json`. Both commands run offline without keys. The candidate is unpublished and requires fresh evidence.

The development branch adds [streaming batch QC](docs/rc.md). Run `jah qc --input examples/qc-batch.json --records examples/qc-views.jsonl --format text` with a fresh installation. The fixture has one pending review and exits 4. Replay archived receipts with the frozen RC3 build.

## Hosted version

**v0.1.1 · Engineering Preview** · Private repository · [简体中文](README.zh-CN.md)

JAH is the **Engineering Infrastructure Layer** for JCHENG-Robotics. It validates engineering task contracts, selects versioned review procedures, runs bounded offline checks on Git objects and checks signed evidence against frozen criteria. It can also run in a standalone checkout outside the organization.

| Gate | Status | Evidence still needed |
|---|---|---|
| Phase 11 · Independent review | **BLOCKED** | Protected reviewer identity, a clean independent replay and signed findings for the exact candidate |
| Phase 21 · Business pilot | **BLOCKED** | Owner-approved integration, independent verification, a trusted verdict and rollback evidence for the real repository |
| v1.0 · Release | **HOLD** | All mandatory phase and system gates, protected CI, license decision and explicit release approval |

The [pilot](docs/pilot.md) exercised a real validator with synthetic offline inputs. Developer checks and advisory CI cannot grant formal acceptance. Keep adoption optional until independent review and the business pilot pass and each repository owner approves integration.

## Scope

JAH has its own source, version, CI, installation, removal and release cycle. Robot runtime components must remain independent of JAH. Its CLI and JSON contracts require no model provider, hosted platform, ROS service, API credentials, Paperclip, Noodle or resident agent orchestrator. Adapters are optional. The current isolated runner targets Linux. See [responsibilities and platform limits](docs/ecosystem.md).

## Standalone quick start

Use a trusted source checkout on x86-64 Linux with CPython 3.12, venv, Git, OpenSSL 3 and working bubblewrap user namespaces. Set `WHEELHOUSE` to the absolute path of a reviewed directory containing the seven locked wheels. [Prepare dependencies](docs/install.md) separately if needed. No sibling repository or developer evidence directory is required.

```bash
python3 -I -B tools/supply.py "$WHEELHOUSE"
bash tools/install.sh .venv "$WHEELHOUSE"
.venv/bin/jah doctor --repo .
.venv/bin/jah task validate --task tests/fixtures/task.json
.venv/bin/jah route --task tests/fixtures/task.json
.venv/bin/jah domain --kind playbook --input tests/fixtures/task.json
.venv/bin/python -I -B -m unittest discover -s tests -v
```

The fixture suite creates disposable Git commits and test identities. Keep outputs private. To remove the CLI from this dedicated environment, run `.venv/bin/python -I -m pip uninstall -y jcheng-agent-harness` after rolling back any approved managed files. See [installation and rollback](docs/install.md).

## Provenance and use

The frozen JAH source is `8ed0e92b18cada4e452cb39597085ba7c523baf5`. Later documentation and packaging aids preserve that commit. The separate learning candidate is identified in the [pilot record](docs/pilot.md). Raw evidence, review packets, signing material and business checkouts stay outside this repository. References to local paths in historical reports describe the original build environment.

No outbound open-source license has been approved for JAH. Keep this preview internal. Third-party terms and attributions remain in [NOTICE](third_party/NOTICE.md), the [source register](third_party/sources.lock.json) and [dependency licenses](third_party/licenses).

[Architecture](docs/architecture.md) · [CLI](docs/user.md) · [Development and skills](docs/development.md) · [Integration](docs/integration.md) · [Security](docs/security.md) · [Upstream review](docs/adr/0001-upstream.md) · [Verification](docs/verification.md) · [Release readiness](docs/release/readiness.md)

[Plan](MASTER_PLAN.md) · [Status](IMPLEMENTATION_STATUS.yaml) · [Requirements](REQUIREMENTS_TRACEABILITY.yaml) · [Verification matrix](VERIFICATION_MATRIX.yaml) · [Risks](RISK_REGISTER.md) · [Blockers](BLOCKERS.md) · [Decisions](DECISIONS.md) · [Handoff](HANDOFF.md)
