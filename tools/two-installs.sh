set -eu
base=$(mktemp -d "$1/clean.XXXXXXXX")
for i in a b; do
 bash tools/install.sh "$base/$i" "$2"
 env -u PYTHONPATH "$base/$i/bin/python" -B -m unittest discover -s tests -v
done
cmp "$base/a/packages.txt" "$base/b/packages.txt"
cmp "$base/a/"*.whl "$base/b/"*.whl
cat "$base/a/packages.txt"
echo "identical installs and wheels in $base"
