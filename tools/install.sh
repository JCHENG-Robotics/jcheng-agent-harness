#!/bin/bash
set -euo pipefail
: "${1:?fresh venv path}" "${2:?offline wheelhouse}"
[[ ! -e "$1" && ! -L "$1" ]] || { echo "existing environment" >&2; exit 3; }
unset PYTHONPATH PYTHONHOME
export PIP_CONFIG_FILE=/dev/null
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 SOURCE_DATE_EPOCH=1704067200
if ! python3.12 -IB -c 'import ensurepip, venv; ensurepip.version()' 2>/dev/null; then
  echo '{"status":"blocked","reason":"CPython 3.12 needs venv and ensurepip"}' >&2
  exit 5
fi
python3.12 -I -m venv "$1"
py="$1/bin/python"
"$py" -m pip install -q --no-index --find-links "$2" --require-hashes -r requirements.lock
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -r LICENSE pyproject.toml src "$stage/"
mkdir -p "$stage/src/jah/resources"
for d in VERSION SOURCE_COMMIT policies profiles skills contracts routes playbooks checks integrations verification third_party requirements.lock CHANGELOG.md; do
  if test -e "$d"; then cp -r "$d" "$stage/src/jah/resources/"; fi
done
mkdir -p "$stage/src/jah/resources/examples"
cp examples/{task,qc,qc-invalid,qc-batch}.json examples/qc-views.jsonl "$stage/src/jah/resources/examples/"
find "$stage" -name __pycache__ -type d -prune -exec rm -rf -- '{}' +
"$py" -m pip wheel -q --no-build-isolation --no-deps --wheel-dir "$1" "$stage"
"$py" -m pip install -q --no-deps "$1"/*.whl
"$py" -m pip check
"$1/bin/jah" --help
"$1/bin/jah" --version
"$1/bin/jah" doctor
"$py" -m pip list --format=freeze > "$1/packages.txt"
sha256sum "$1"/*.whl
