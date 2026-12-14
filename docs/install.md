# Standalone installation, upgrade and removal

Use a clean, trusted source checkout on Linux x86-64 with CPython 3.12.3, venv, Git, OpenSSL 3 with Ed25519, bubblewrap with working user namespaces and a system interpreter at /usr/bin/python3. Python sources target 3.11+. The locked native rpds wheel targets CPython 3.12 on x86-64. A different platform needs a reviewed compatible lock. Learning probes additionally require system NumPy, Pillow, PyYAML, pytest and jsonschema. Formal checks use Java and the separately pinned TLC jar.

## Prepare dependencies

For offline use, assign `WHEELHOUSE` the absolute path to the reviewed directory of seven wheels supplied by your dependency custodian. Binary wheels, signing keys and issuer configuration are excluded from Git. No other JCHENG repository is needed.

On a separate machine authorized for package retrieval, the following commands prepare that directory from the trusted source tree. Use the target Python and architecture, check origins against [dependencies.json](../third_party/dependencies.json) and transfer only the verified wheels to the offline host. A mismatch or a missing wheel blocks installation.

```bash
set -euo pipefail
export WHEELHOUSE=$(mktemp -d)
FETCH_ENV=$(mktemp -d)
python3.12 -I -m venv "$FETCH_ENV"
"$FETCH_ENV/bin/python" -I -m pip download \
  --disable-pip-version-check --only-binary=:all: --no-deps --require-hashes \
  --dest "$WHEELHOUSE" -r requirements.lock
python3.12 -I -B tools/supply.py "$WHEELHOUSE"
```

## Install and test

Use a dedicated account and a private build directory. Verify release provenance out of band before installing any external artifact. The preview has no trusted release signature. From the checked-out repository root, with the verified wheel directory selected, run

```bash
set -euo pipefail
unset PYTHONPATH PYTHONHOME
python3 -I -B tools/supply.py "$WHEELHOUSE"
bash tools/install.sh .venv "$WHEELHOUSE"
.venv/bin/jah doctor --repo .
.venv/bin/jah task validate --task tests/fixtures/task.json
.venv/bin/jah route --task tests/fixtures/task.json
.venv/bin/python -I -B -m unittest discover -s tests -v
```

The installer refuses an existing environment, uses `--no-index` with locked hashes, builds in temporary staging and runs doctor and pip check. Keep the environment at its installation path. Namespace errors block execution. Do not relax isolation to pass the checks. Fixture identities are disposable and have no independent authority.

### Reproducing the frozen wheel

For a byte comparison, first verify the trusted source and choose the frozen Git commit `8ed0e92b18cada4e452cb39597085ba7c523baf5`. The original build recorded group-writable file modes. Reproduce them only inside a fresh owner-only parent directory using the original umask for both checkout and build. Keep signing material outside the build. The example uses a local Git clone, a new private directory and a fixed timestamp supplied by the installer.

```bash
set -euo pipefail
PRIVATE_BUILD=$(mktemp -d)
(
  umask 002
  git clone --no-local --no-checkout --no-tags . "$PRIVATE_BUILD/source"
  cd "$PRIVATE_BUILD/source"
  git switch --detach 8ed0e92b18cada4e452cb39597085ba7c523baf5
  bash tools/install.sh "$PRIVATE_BUILD/venv" "$WHEELHOUSE"
  cd "$PRIVATE_BUILD/venv"
  printf '%s  %s\n' 9dec30e6b328b1b1464d18c9641251ea2d233d9076d2c1f98a627e0b0dbd04a7 \
    jcheng_agent_harness-0.1.1-py3-none-any.whl | sha256sum -c -
)
```

An installation built with umask 022 can contain identical payloads and different archive permission metadata. A mismatched SHA-256 remains a failed byte comparison. Never replace the frozen digest or use a rebuild as independent acceptance.

## Upgrade and removal

1. Install the new version into a second fresh environment and verify its bundle hash. Preserve the old environment, lock and receipts. Roll back managed files before re-planning. Unknown contract versions fail closed.
2. For downgrade, select the earlier environment and restore only the managed files covered by its approved receipt. The historical drill used `bash tools/version-drill.sh WHEEL_DIRECTORY OLD_WHEEL NEW_WHEEL` with versions 0.1.0 and 0.1.1. Those local artifacts are outside the repository.
3. To uninstall after any approved rollback, run `.venv/bin/python -I -m pip uninstall -y jcheng-agent-harness` only in the dedicated environment. Human files, retained evidence and other packages remain. No service or global skill is installed. Archive or retire keys separately under owner policy.
