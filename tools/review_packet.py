"""Create a private local handoff. Copy only specifically named public evidence."""
from pathlib import Path
import sys,shutil
from jah.contracts import load,publish,sha,require,inside
from jah.evidence import inspect
from jah.runner import git

src=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(mode=0o700)
proof=inspect(src/"bundle")
require(proof["candidate"]==git(src/"learning","rev-parse","HEAD").decode().strip(),"candidate drift")
names=["result.json","task.json","route.json","skills.json","freeze.json","review.json","release/lock.json"]
for role in ("verifier","reviewer","release","owner"):
    names.append("keys/"+role+".pub")
for d in ("bundle","replay"):
    inspect(src/d,"reviewer" if d=="replay" else "verifier")
    names.append(d+"/manifest.json")
    for k in load(src/d/"manifest.json")["body"]["files"]:
        names.append(d+"/"+k)
for name in names:
    path=inside(src,name)
    target=inside(out,name)
    require(path.suffix in (".json",".pub") and b"PRIVATE KEY" not in path.read_bytes(),"unexpected file")
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,target)
(out/"candidate.diff").write_bytes(git(src/"learning","diff","--no-ext-diff",load(src/"result.json")["base"],proof["candidate"]))
(out/"README.md").write_text("""# Private replay request · BLOCKED

Use the candidate SHA in result.json and the local isolated clone ../pilot-3/learning. Compare candidate.diff against the base tree. Treat all included keys as developer public keys only. No implementation-side replay counts as independent review. The adoption was rolled back after testing. For fresh acceptance provision separate authorities, review the approved inputs, reproduce the managed profile in a clean clone and independently freeze and replay with the matching build. See docs/integration.md in the harness checkout. An expired grant needs a new authorization. Keep the old evidence.
""")
inventory={str(p.relative_to(out)):sha(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
publish(out/"inventory.json",inventory)
print("public evidence files",len(inventory),"candidate",proof["candidate"])
require(all(sha(inside(out,k).read_bytes())==h for k,h in inventory.items()),"copy mismatch")
