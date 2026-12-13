#!/bin/bash
set -euo pipefail
unset PYTHONPATH
root="$PWD"
candidate=8ed0e92b18cada4e452cb39597085ba7c523baf5
d=$(mktemp -d ../.local/rebuild.XXXXXXXX)
git clone --quiet --no-local --no-checkout . "$d/source"
git -C "$d/source" remote remove origin
git -C "$d/source" switch -c local-rebuild "$candidate"
test -z "$(git -C "$d/source" status --porcelain)"
cd "$d/source"
bash tools/install.sh "$root/$d/install" "$root/../.local/wheels"
cmp "$root/$d/install/"*.whl "$root/../.local/env3/"*.whl
cmp "$root/$d/install/packages.txt" "$root/../.local/env3/packages.txt"
echo "Rebuilt identical wheel and package versions"
"$root/$d/install/bin/python" -B -m unittest discover -s tests -v
cd "$root"
"$d/install/bin/python" -B tools/audit_system.py
"$d/install/bin/python" -B tools/check_pilot.py ../.local/pilot-3
python3 tools/supply.py ../.local/wheels
python3 tools/upstream.py ../.local/upstream
python3 verification/formal/check.py ../.local/tla2tools.jar
PYTHONPATH=src python3 verification/benchmark/run.py
