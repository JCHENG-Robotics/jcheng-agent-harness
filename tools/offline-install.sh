#!/usr/bin/env bash
# Install the packaged RC into a new venv, offline. No global or user-site changes.
set -euo pipefail
unset PYTHONPATH PYTHONHOME
export PIP_CONFIG_FILE=/dev/null PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
umask 077
cd -- "$(dirname -- "$0")"
sha256sum --quiet --strict -c SHA256SUMS
target=${1:-"$PWD/.venv"}
[[ "$target" == /* && ! -e "$target" && ! -L "$target" ]] || {
  echo "Choose a new absolute path for this installation." >&2
  exit 3
}
if ! python3.12 -IB -c 'import ensurepip,platform,sys,venv
ensurepip.version()
sys.exit((platform.system(),platform.machine(),sys.implementation.name,sys.version_info[:2]) != ("Linux","x86_64","cpython",(3,12)))' 2>/dev/null; then
  echo '{"status":"blocked","reason":"Requires Linux x86_64 CPython 3.12 with venv and ensurepip (Ubuntu python3.12-venv)"}' >&2
  exit 5
fi
mkdir -- "$target"
if ! python3.12 -I -m venv "$target"; then
  echo '{"status":"blocked","reason":"venv creation failed, check ensurepip and writable space"}' >&2
  exit 5
fi
"$target/bin/python" -I -m pip install -q --no-index --no-cache-dir --no-deps --require-hashes -r wheels.lock
"$target/bin/python" -I -m pip check
"$target/bin/jah" --version
"$target/bin/jah" check --task examples/task.json >/dev/null
"$target/bin/jah" qc --input examples/qc.json >/dev/null
echo "Ready: $target/bin/jah"
