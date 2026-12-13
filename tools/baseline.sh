set -eu
python3 - <<'PY'
from jah.audit import inventory
import json,pathlib
r=pathlib.Path('../../jcheng-robotics')
rows=[inventory(p) for p in [r/'.github',*sorted(r.glob('jcheng-*')),r/'.worktrees/ess-base-ops'] if (p/'.git').exists()]
for row in rows:print(row['repo'],row['head'],row['dirty'])
assert len(rows)>=17 and all(i['remote_status']=='unknown' for i in rows)
assert next(i['head'] for i in rows if i['repo']=='jcheng-learning')=='5a60e135fbd58c782f7762f521c7d82b87e4fa04'
pathlib.Path('docs/baseline/inventory.json').write_text(json.dumps(rows,indent=2)+'\n')
PY
cd ../../jcheng-robotics/jcheng-learning
if bwrap --unshare-all --clearenv --setenv PATH /usr/bin --setenv OPENBLAS_NUM_THREADS 1 --setenv PYTHONPATH /app/src:/deps --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --tmpfs /tmp --dev /dev --proc /proc --ro-bind "$PWD/.venv/lib/python3.12/site-packages" /deps --ro-bind "$PWD/src" /app/src --ro-bind "$PWD/tests" /app/tests --chdir /app -- /usr/bin/python3 -Bs -m pytest -p no:cacheprovider -q tests/test_validate.py; then exit 1; fi
bwrap --unshare-all --clearenv --setenv PATH /usr/bin --setenv OPENBLAS_NUM_THREADS 1 --setenv PYTHONPATH /app/src:/deps --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --tmpfs /tmp --dev /dev --proc /proc --ro-bind "$PWD/.venv/lib/python3.12/site-packages" /deps --ro-bind "$PWD/src" /app/src --ro-bind "$PWD/tests" /app/tests --ro-bind "$PWD/uv.lock" /app/uv.lock --chdir /app -- /usr/bin/python3 -Bs -m pytest -p no:cacheprovider -q tests/test_validate.py
