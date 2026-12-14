"""Check the exact offline dependencies and the existing workflow restrictions."""
from pathlib import Path
import hashlib
import json
import re
import sys
import zipfile

def require(ok, message):
    if not ok:
        raise SystemExit(message)

rows = json.loads(Path("third_party/dependencies.json").read_text())
lock = Path("requirements.lock").read_text().splitlines()
expected = [f"{r['package']}=={r['version']} --hash=sha256:{r['sha256']}" for r in rows]
require(rows and sorted(expected) == sorted(lock) and len(set(expected)) == len(rows),
        "dependency inventory and lock differ")
for row in rows:
    wheel = Path(sys.argv[1]) / row["url"].split("/")[-1]
    require(wheel.is_file() and not wheel.is_symlink() and wheel.suffix == ".whl",
            f"missing wheel or unexpected type: {wheel.name}")
    h = hashlib.sha256(wheel.read_bytes()).hexdigest()
    require(h == row["sha256"], f"wrong wheel hash: {wheel.name}")
    with zipfile.ZipFile(wheel) as z:
        require(row["license_files"], f"missing license: {wheel.name}")
        for name in row["license_files"]:
            copy = Path("third_party/licenses") / row["package"] / name
            require(copy.read_bytes() == z.read(name), f"license mismatch: {name}")
    print(wheel.name, h)

for f in Path(".github/workflows").glob("*.yml"):
    text = f.read_text()
    require(not any(k in text for k in ("self-hosted","pull_request_target","secrets.","write-all"))
            and "persist-credentials: false" in text
            and all(re.fullmatch(r"[^@]+@[a-f0-9]{40}", a) for a in re.findall("uses: (.*)", text)),
            f"workflow policy mismatch: {f}")
    print(f, "advisory only")
