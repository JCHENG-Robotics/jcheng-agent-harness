#!/usr/bin/env bash
# Run in a trusted local source checkout, using a reviewed offline wheelhouse.
set -euo pipefail
: "${1:?wheelhouse}" "${2:?new output directory}"
umask 077
unset PYTHONPATH PYTHONHOME
export LC_ALL=C PIP_CONFIG_FILE=/dev/null PYTHONDONTWRITEBYTECODE=1
[[ -z "$(git status --porcelain)" ]] || { echo 'Commit changes before packaging' >&2; exit 2; }
rev=$(git rev-parse --verify HEAD)
wheels=$(realpath -e "$1")
mkdir -- "$2"
out=$(realpath -e "$2")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
git archive --prefix=jah-source/ "$rev" | gzip -n -9 > "$out/source.tar.gz"
git cat-file commit "$rev" > "$out/commit.raw"
python3.12 -IB tools/verify-source.py "$out/source.tar.gz" "$out/commit.raw" "$rev"
tar -xzf "$out/source.tar.gz" --strip-components=1 -C "$work"
cd "$work"
printf '%s\n' "$rev" > SOURCE_COMMIT
version=$(cat VERSION)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+rc[1-9][0-9]*$ ]]
name=jah-$version-linux-x86_64
dest="$out/$name"
mkdir -p "$dest/wheels"
python3.12 -IB tools/supply.py "$wheels"
python3.12 -IB - "$wheels" "$dest/wheels" <<'PY'
from pathlib import Path
import json, shutil, sys
for row in json.loads(Path("third_party/dependencies.json").read_text()):
    name = row["url"].split("/")[-1]
    shutil.copyfile(Path(sys.argv[1])/name, Path(sys.argv[2])/name)
PY
bash tools/install.sh "$work/env" "$dest/wheels"
[[ "$(env/bin/jah --version)" == "$version" ]]
cp env/jcheng_agent_harness-"$version"-py3-none-any.whl "$dest/wheels/"
mkdir "$dest/examples"
cp examples/{task,qc,qc-invalid,qc-batch}.json examples/qc-views.jsonl "$dest/examples/"
cp -r third_party LICENSE CHANGELOG.md requirements.lock VERSION "$dest/"
cp docs/assurance.md "$dest/ASSURANCE.md"
cp docs/rc.md "$dest/README.md"
cp tools/offline-install.sh "$dest/install.sh"
cp tools/run-l2.sh tools/verify-source.py "$dest/"
cp src/jah/isolation.py "$dest/isolation.py"
env/bin/python -IB - "$dest" "$rev" <<'PY'
from pathlib import Path
import hashlib, json, sys, tomllib
from email.parser import BytesParser
from zipfile import ZipFile
from jah import VERSION
from jah.release import release_hash
out = Path(sys.argv[1])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
files = sorted((out/"wheels").glob("*.whl"))
project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
wheel, = (out / "wheels").glob("jcheng_agent_harness-*.whl")
dist = f"jcheng_agent_harness-{VERSION}.dist-info"
with ZipFile(wheel) as archive:
    metadata = BytesParser().parsebytes(archive.read(f"{dist}/METADATA"))
    if (metadata["License-Expression"] != project["license"]
            or metadata["Version"] != VERSION
            or archive.read(f"{dist}/licenses/LICENSE") != (out / "LICENSE").read_bytes()
            or archive.read("jah/resources/SOURCE_COMMIT") != Path("SOURCE_COMMIT").read_bytes()):
        sys.exit("wheel license, version or source commit mismatch")
sbom = dict(format="local-package-inventory-1", project=project["name"],
            version=VERSION, source=sys.argv[2], license=project["license"],
            wheel=wheel.name, sha256=sha(wheel),
            build_and_runtime=json.loads((out / "third_party/dependencies.json").read_text()),
            external_tools=["CPython 3.12 with venv", "Bash", "Git", "OpenSSL 3", "bubblewrap"],
            limitations="Host system libraries and tools are outside this inventory.")
(out / "sbom.json").write_text(json.dumps(sbom, indent=2, sort_keys=True) + "\n")
(out/"wheels.lock").write_text("".join(
    f"wheels/{p.name} --hash=sha256:{sha(p)}\n" for p in files))
manifest = dict(version=VERSION, source_commit=sys.argv[2], bundle_sha256=release_hash(),
                platform="CPython 3.12 Linux x86_64", channel="local-rc",
                official_release="BLOCKED", signed=False, published=False,
                license=project["license"], sbom_sha256=sha(out / "sbom.json"),
                wheels={p.name:sha(p) for p in files})
(out/"manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n")
(out/"SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(out)}\n"
    for p in sorted(out.rglob("*")) if p.is_file()))
PY
cd "$out"
tar --sort=name --mtime=@1704067200 --owner=0 --group=0 --numeric-owner --mode='u=rwX,go=rX' -cf - "$name" | gzip -n -9 > "$name.tar.gz"
sha256sum "$name.tar.gz" | tee "$name.tar.gz.sha256"
sha256sum commit.raw source.tar.gz "$name.tar.gz" "$name/manifest.json" "$name/sbom.json" > SHA256SUMS
