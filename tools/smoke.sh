set -eu
d=$(mktemp -d ../.local/cli.XXXXXXXX)
bash tools/install.sh "$d/env" ../.local/wheels
unset PYTHONPATH
"$d/env/bin/jah" task validate --task tests/fixtures/task.json
"$d/env/bin/jah" route --task tests/fixtures/task.json
"$d/env/bin/python" -B -m unittest discover -s tests -v
