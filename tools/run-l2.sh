#!/usr/bin/env bash
# From the unpacked kit, inside an already isolated, unprivileged Linux environment.
set -euo pipefail
umask 077
if [[ $# -ne 4 && $# -ne 5 ]]; then
  echo 'Usage: bash run-l2.sh REQUEST REQUEST_SHA256 REVIEWER NEW_RESULT [REPO]' >&2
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
(cd "$kit" && sha256sum --quiet --strict -c SHA256SUMS)
if ! command -v python3.12 >/dev/null; then
  echo '{"status":"blocked","reason":"CPython 3.12 required"}' >&2
  exit 5
fi
python3.12 -IB "$kit/isolation.py"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
bash "$kit/install.sh" "$tmp/venv" >&2
"$tmp/venv/bin/jah" assurance l2 --request "$1" --pin "$2" --reviewer "$3" --out "$4" --repo "${5:-.}"
