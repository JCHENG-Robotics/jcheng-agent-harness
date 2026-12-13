from jah.teaching import explain
from jah.runner import execute
from jah.contracts import load,ROOT,sha
import json
repo="../../jcheng-robotics/jcheng-learning"
rev="5a60e135fbd58c782f7762f521c7d82b87e4fa04"
print(json.dumps(explain(repo,rev,"src/jcheng_learning/validate/engine.py",
    ["validate_dataset","Validator.run","Validator._check_episode"]),indent=2))
task=load("tests/fixtures/task.json")
task.update(type="data-qc",base_commit=rev,repository="JCHENG-Robotics/jcheng-learning",
    inputs=[dict(id="fixture.index",sha256=sha((ROOT/"checks/offline/check.py").read_bytes()))])
task["acceptance"][0]["check_id"]="learning.reject-bool"
task["acceptance"][1]["check_id"]="learning.accept-valid"
task["acceptance"].append(dict(id="AC-03",check_id="learning.regression",baseline_expected="pass",candidate_expected="pass",mode="offline"))
rows=execute(repo,task,rev)[1]
print(rows)
assert [r["result"] for r in rows]==["fail","pass","pass"]*2
