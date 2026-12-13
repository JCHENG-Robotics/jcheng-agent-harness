"""Recheck a local preview in the explicitly selected rehearsal trust domain."""
from pathlib import Path
import sys,json
from jah.contracts import load,digest,inside,sha,require
from jah.trust import open_signed
from jah.release import release_hash

directory=Path(sys.argv[1])
body=open_signed(load(directory/"manifest.json"),"release")
require(body["bundle"]==release_hash() and body["status"]=="BLOCKED","unexpected release or status")
require(set(body["files"])|{"manifest.json"}==
        {str(p.relative_to(directory)) for p in directory.rglob("*") if p.is_file() or p.is_symlink()},"file list")
for name,h in body["files"].items():
    require(sha(inside(directory,name).read_bytes())==h,"digest mismatch")
print("development signature and all files verified",digest(body))
print("release",body["status"])
log=Path(sys.argv[2]).read_text()
for marker in ["Rebuilt identical wheel and package versions","Ran 36 tests","\nOK\n","18 distinct states found",
               "Invariant Bound is violated","Invariant Authorized is violated","['within', 'regression']",
               "pinned files 25","reachable 15","independent protected reviewer unavailable"]:
    require(marker in log,"missing "+marker)
    print(marker)
