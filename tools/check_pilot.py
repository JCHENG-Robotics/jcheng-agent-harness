from pathlib import Path
import sys,os
from jah.contracts import load,require
from jah.evidence import inspect
from jah.runner import git
root=Path(sys.argv[1]).resolve()
os.environ["JAH_HOME"]=str(root/"keys")
result=load(root/"result.json")
for target,role in (("bundle","verifier"),("replay","reviewer")):
    proof=inspect(root/target,role)
    require(proof["results"]==result["checks"]["results"] and proof["candidate"]==result["candidate"],"proof")
    observations=[load(root/target/f"logs/{i}.json")["observation"] for i in range(6)]
    print(target,observations)
    require(observations==["accepted","accepted","suite-pass","invalid-index","accepted","suite-pass"],"unexpected outcome")
require(all(result[k]["status"]=="blocked" for k in ("verdict","missing_attachment","wrong_candidate")),"fail open")
require(not git(root/"learning","status","--porcelain"),"rollback")
print(result)
