"""Produce a local review kit. Use an existing private developer key outside the kit."""
import json
import shutil
import sys
from pathlib import Path
from jah.contracts import digest,load,publish,require,sha
from jah.trust import envelope,open_signed,root
from jah.runner import git
from jah.release import release_hash
from jah import VERSION

source=Path(sys.argv[1]).resolve()
env=Path(sys.argv[2]).resolve()
out=Path(sys.argv[3]).resolve()
commit=git(source,"rev-parse","HEAD").decode().strip()
require(not git(source,"status","--porcelain"),"dirty build checkout")
require(commit=="8ed0e92b18cada4e452cb39597085ba7c523baf5","different audited candidate")
wheel,=env.glob("jcheng_agent_harness-*.whl")
require(sha(wheel.read_bytes())=="9dec30e6b328b1b1464d18c9641251ea2d233d9076d2c1f98a627e0b0dbd04a7","wheel digest")
require(not out.exists() and not root().is_relative_to(out),"fresh private output required")
out.mkdir(mode=0o700)
shutil.copyfile(wheel,out/wheel.name)
for file in ("requirements.lock","CHANGELOG.md","docs/release/readiness.md","docs/install.md",
             "docs/verification.md","third_party/NOTICE.md","third_party/sources.lock.json"):
    shutil.copyfile(file,out/Path(file).name)
shutil.copytree("third_party/licenses",out/"licenses")
deps=load("third_party/dependencies.json")
sbom={"project":"jcheng-agent-harness","version":VERSION,"source":commit,
      "format":"local-package-inventory-1","build_and_runtime":deps,
      "external_tools":["CPython 3.12.3","git","openssl","bubblewrap","Ubuntu system test libraries"],
      "limitations":"System packages and transitive system libraries are not bundled."}
publish(out/"sbom.json",sbom)
shutil.copyfile(root()/"release.pub",out/"developer.pub")
files={str(p.relative_to(out)):sha(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
body=dict(candidate=commit,bundle=release_hash(),files=files,status="BLOCKED",
          trust="developer-rehearsal",version=VERSION)
publish(out/"manifest.json",envelope(body,"release"))
require(open_signed(load(out/"manifest.json"),"release")==body,"signature verification")
for name,h in files.items():
    require(sha((out/name).read_bytes())==h,"file drift")
print("signature verified, local developer only",digest(body),len(files),"files",commit)
