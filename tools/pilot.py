"""G1 pilot exercise only. Never changes the input checkout or publishes a candidate."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime,timedelta,timezone
from jah import ROOT,VERSION
from jah.contracts import load,digest,publish,sha,require
from jah.trust import envelope
from jah.freeze import release_hash
from jah.playbook import advance
from jah.runner import git,execute
from jah.audit import inventory

base="5a60e135fbd58c782f7762f521c7d82b87e4fa04"
engine="src/jcheng_learning/validate/engine.py"
source=Path(sys.argv[1]).resolve(strict=True)
out=Path(sys.argv[2]).resolve()
require(not out.is_relative_to(source) and not out.exists(),"fresh output outside business repo")
out.mkdir(mode=0o700)
os.environ["JAH_HOME"]=str(out/"keys")
repo=out/"learning"
prior=inventory(source)
require(prior["head"]==base,"unreviewed input revision")
subprocess.run(["git","clone","--quiet","--no-local","--no-checkout","--single-branch",
    "--no-tags",str(source),str(repo)],check=True,env={"PATH":"/usr/bin","GIT_CONFIG_GLOBAL":"/dev/null",
    "GIT_CONFIG_NOSYSTEM":"1","GIT_ALLOW_PROTOCOL":"file"})
git(repo,"remote","remove","origin")
git(repo,"switch","-c","fix/offline-index-20261213",base)
require(not git(repo,"status","--porcelain"),"dirty clone")

def cli(*args,code=0):
    result=subprocess.run([sys.executable,"-B","-m","jah",*map(str,args)],capture_output=True,text=True)
    if result.returncode!=code:
        raise RuntimeError((str(args[0]),result.returncode,result.stdout[:250],result.stderr[-400:]))
    obj=json.loads(result.stdout)
    print(args[0],result.returncode,obj.get("status",obj.get("decision",obj.get("checks","ok"))))
    return obj

cli("init-local","--out",out/"keys")
release=out/"release"
release.mkdir()
jah_sha=git(Path.cwd(),"rev-parse","HEAD").decode().strip()
lock=dict(schema_version="1.0",release=VERSION,source_commit=jah_sha,bundle_sha256=release_hash(),
          contracts_major=1,compatibility=dict(python_min="3.12",adapter="codex-v1"))
publish(release/"lock.json",envelope(dict(lock=lock,profile="data-qc",expires=(datetime.now(timezone.utc)+timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")),"release"))
cli("integrate","plan","--repo",repo,"--bundle",release,"--out",out/"plan")
receipt=out/"install.json"
cli("integrate","apply","--repo",repo,"--bundle",release,"--plan",out/"plan","--receipt",receipt)
try:
    doctor=cli("doctor","--repo",repo)
    require(doctor["lock"]==lock,"integration drift")
    audit=cli("audit","--repo",repo,"--out",out/"audit.json")
    task=load(Path("tests/fixtures/task.json"))
    task.update(task_id="T-LEARNING-INDEX-001",type="data-qc",profile="data-qc",
        repository="JCHENG-Robotics/jcheng-learning",base_commit=base,allowed_paths=[engine],
        objective="Reject a Boolean frame_index at frame zero and preserve valid episodes.",
        inputs=[dict(id="fixture.index",sha256=sha((ROOT/"checks/offline/check.py").read_bytes()))],
        data_class="synthetic",environment="offline",change_type="bugfix",
        acceptance=[dict(id=f"AC-{i+1}",check_id=k,baseline_expected="fail" if i==0 else "pass",
                   candidate_expected="pass",mode="offline") for i,k in enumerate(
                   ("learning.reject-bool","learning.accept-valid","learning.regression"))])
    t=out/"task.json"
    publish(t,task)
    cli("task","validate","--task",t)
    route=cli("route","--task",t)
    publish(out/"route.json",route)
    skills=[cli("skill","--name",k,"--task",t) for k in route["skills"]]
    publish(out/"skills.json",skills)
    workflow=cli("domain","--kind","playbook","--input",t)["plan"]
    steps=out/"steps"
    steps.mkdir()
    def step(name,record,stage="pass"):
        advance(workflow,route["granted"],steps,digest(task),name,
                dict(status=stage,evidence=digest(record)),manual=True)
    step("audit",audit)
    frozen=out/"freeze.json"
    stamp=cli("task","freeze","--repo",repo,"--task",t,"--out",frozen)
    step("freeze",stamp)
    rows=execute(repo,task,base,baseline_only=True)[1]
    print("before edit",rows)
    require([r["result"] for r in rows]==["fail","pass","pass"],"original problem not reproduced")
    publish(out/"before.json",rows)
    step("reproduce-base",rows)
    p=repo/engine
    old=p.read_bytes()
    new=old.replace(b'if frame.get("frame_index") != expected:',
                    b'if type(frame.get("frame_index")) is not int or frame.get("frame_index") != expected:')
    require(old!=new,"patch conflict")
    p.write_bytes(new)
    print(git(repo,"diff","--",engine).decode())
    git(repo,"diff","--check")
    git(repo,"add","--",engine)
    print(git(repo,"status","--short").decode(),git(repo,"diff","--cached","--stat").decode())
    git(repo,"-c","user.name=JAH local pilot","-c","user.email=offline@example.invalid",
        "commit","-qm","fix(qc): reject boolean and floating-point frame indices")
    candidate=git(repo,"rev-parse","HEAD").decode().strip()
    step("edit",candidate)
    bundle=out/"bundle"
    replay=out/"replay"
    proof=cli("verify","--repo",repo,"--freeze",frozen,"--candidate",candidate,"--out",bundle)
    require(proof==cli("evidence","validate","--bundle",bundle),"bundle readback")
    step("verify-candidate",proof)
    cli("review","replay","--repo",repo,"--freeze",frozen,"--candidate",candidate,"--out",replay)
    review=out/"review.json"
    cli("review","record","--bundle",bundle,"--replay",replay,"--out",review)
    cli("review","validate","--bundle",bundle,"--replay",replay,"--review",review,code=3)
    step("independent-review",load(review),"blocked")
    args=["--repo",repo,"--freeze",frozen,"--review",review,"--replay",replay]
    verdict=cli("verdict",*args,"--bundle",bundle,"--candidate",candidate,code=5)
    wrong=cli("verdict",*args,"--bundle",bundle,"--candidate",base,code=5)
    bad=out/"fault"
    shutil.copytree(bundle,bad)
    (bad/"logs/0.json").unlink()
    missing=cli("verdict",*args,"--bundle",bad,"--candidate",candidate,code=5)
    result=dict(jah_commit=jah_sha,base=base,candidate=candidate,freeze=stamp,checks=proof,
        verdict=verdict,wrong_candidate=wrong,missing_attachment=missing,independent_review="BLOCKED",
        scope="real repository, synthetic offline data",activity=doctor["activity"])
finally:
    rollback=cli("integrate","rollback","--repo",repo,"--receipt",receipt)
    require(not git(repo,"status","--porcelain"),"rollback left tracked changes")
    after=inventory(source)
    require(all(prior[k]==after[k] for k in ("head","dirty","capabilities")),"source drift")
result["rollback"]=rollback
publish(out/"result.json",result)
print(json.dumps(result,indent=2))
