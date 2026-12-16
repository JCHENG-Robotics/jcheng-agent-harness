#!/usr/bin/env bash
# Read-only CI for an exact Git commit. An optional wheelhouse keeps the whole run offline.
set -euo pipefail
umask 077
unset PYTHONPATH PYTHONHOME JAH_HOME
export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
candidate=${1:?expected Git commit}
if [[ ! "$candidate" =~ ^[0-9a-f]{40}$ || "$(git rev-parse HEAD)" != "$candidate" ]]; then
  echo "candidate commit mismatch" >&2
  exit 2
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
bash tools/isolation.sh
python3.12 -I -m venv "$work/test"
export PATH="$work/test/bin:$PATH"
if [[ $# == 2 ]]; then
  wheels=$(realpath -e "$2")
else
  wheels="$work/wheels"
  python -I -m pip download --dest "$wheels" --only-binary=:all: --no-deps \
    --require-hashes -r requirements.lock
fi

export PIP_NO_INDEX=1
python -IB tools/supply.py "$wheels"
python -I -m pip install --no-index --find-links "$wheels" --require-hashes -r requirements.lock
make lint test
PYTHONPATH=src python -B tools/audit_system.py

name="jah-$(cat VERSION)-linux-x86_64"
for build in first second; do
  bash tools/package-rc.sh "$wheels" "$work/$build"
  (cd "$work/$build" && sha256sum --strict -c SHA256SUMS)
  python -IB tools/verify-source.py "$work/$build/source.tar.gz" "$work/$build/commit.raw" "$candidate"
done
cmp "$work/first/SHA256SUMS" "$work/second/SHA256SUMS"
cmp "$work/first/$name.tar.gz" "$work/second/$name.tar.gz"

mkdir "$work/unpacked"
tar -xzf "$work/first/$name.tar.gz" -C "$work/unpacked"
kit="$work/unpacked/$name"
bash "$kit/install.sh" "$work/installed"
jah="$work/installed/bin/jah"
"$jah" assurance l1 --suite --format text
status=0
"$jah" qc --input "$kit/examples/qc-invalid.json" --format text || status=$?
if [[ "$status" != 4 ]]; then
  echo "Expected invalid QC fixture to exit 4, got $status" >&2
  exit 1
fi
echo "Verified candidate $candidate"
cat "$work/first/SHA256SUMS"
