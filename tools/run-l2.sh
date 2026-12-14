#!/usr/bin/env bash
# From the unpacked kit, inside an already isolated, unprivileged Linux environment.
set -euo pipefail
umask 077
if [[ $# -ne 4 ]]; then
  echo 'Usage: bash run-l2.sh REQUEST REQUEST_SHA256 REVIEWER NEW_RESULT' >&2
  exit 2
fi
unset PYTHONPATH PYTHONHOME JAH_HOME
export PATH=/usr/bin:/bin
kit=$(cd -- "$(dirname -- "$0")" && pwd -P)
[[ -f "$1" && ! -L "$1" && ! -e "$4" && ! -L "$4" ]] || {
  echo 'Need a regular request and a fresh output path.' >&2
  exit 2
}
[[ "$2" =~ ^[0-9a-f]{64}$ && "$(sha256sum < "$1" | cut -d' ' -f1)" == "$2" ]] || {
  echo 'Request digest mismatch.' >&2
  exit 2
}
python3.12 -I -B - <<'PY'
import os, socket, sys
if os.geteuid() == 0 or {name for _,name in socket.if_nameindex()} != {"lo"}:
    sys.exit("An unprivileged offline environment is required.")
PY
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
bash "$kit/install.sh" "$tmp/venv" >&2
"$tmp/venv/bin/jah" assurance l2 --request "$1" --pin "$2" --reviewer "$3" --out "$4"
