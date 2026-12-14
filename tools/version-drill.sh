#!/bin/bash
set -euo pipefail
unset PYTHONPATH PYTHONHOME
export PIP_CONFIG_FILE=/dev/null
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1
: "${1:?wheelhouse}" "${2:?old wheel}" "${3:?new wheel}"
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
python3.12 -I -m venv "$d/env"
py="$d/env/bin/python"
"$py" -m pip install -q --no-index --find-links "$1" --require-hashes -r requirements.lock
for wheel in "$2" "$3" "$2"; do
  sha256sum "$wheel"
  "$py" -m pip install --no-index --no-deps -q "$wheel"
  "$py" -m pip check
  version=$("$d/env/bin/jah" --version)
  [[ "$wheel" == *"-$version-"* ]]
  "$d/env/bin/jah" doctor
done
"$py" -m pip uninstall -y jcheng-agent-harness
test ! -f "$d/env/bin/jah"
"$py" -I -c 'import importlib.util; assert importlib.util.find_spec("jah") is None'
echo 'removed CLI and package from test venv'
