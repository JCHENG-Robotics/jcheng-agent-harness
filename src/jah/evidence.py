"""A signed manifest is the only commit point. Attachments never contain raw stdout."""
from pathlib import Path
import os
import platform
from datetime import datetime,timezone,timedelta
from .contracts import digest,require,load,inside,publish,sha,now,validate
from .trust import envelope,open_signed
from .freeze import thaw
from .runner import execute,interpret
from .contracts import ROOT,canonical,utc
from .adapters.activity import reference

def status(results):
    values={r["status"] for r in results}
    return "blocked" if "blocked" in values else "rejected" if "rejected" in values else "accepted"

def summarize(task,rows):
    results=[]
    for ac in task["acceptance"]:
        pair=[r for r in rows if r["id"]==ac["id"]]
        require(len(pair)==2 and {r["target"] for r in pair}=={"baseline","candidate"},"missing pair")
        state="accepted"
        for row in pair:
            require(row["check_id"]==ac["check_id"],"check binding")
            if row["result"]=="blocked" or row["code"]!=0:
                state="blocked"
                break
            if row["result"]!=ac[row["target"]+"_expected"]:
                state="rejected"
        results.append(dict(id=ac["id"],status=state,reason=ac["check_id"]+" "+state))
    return results

def produce(repo,record,candidate,out,role="verifier"):
    data=thaw(record)
    from .integration import check_binding
    check_binding(repo,data)
    task=data["task"]
    changes,rows=execute(repo,task,candidate)
    out=Path(out)
    require(not out.resolve().is_relative_to(Path(repo).resolve()),"output in candidate")
    out.mkdir(mode=0o700)
    (out/"evidence").mkdir()
    (out/"logs").mkdir()
    files={}
    def add(name,body):
        path=inside(out,name)
        publish(path,body)
        files[name]=sha(path.read_bytes())
    add("freeze.json",record)
    for i,row in enumerate(rows):
        log=f"logs/{i}.json"
        add(log,row)
        e=dict(schema_version="1.0",evidence_id=f"E-{i}",task_id=task["task_id"],task_digest=digest(task),
               freeze_digest=digest(data),candidate_commit=candidate,check_id=row["check_id"],
               target=row["target"],mode="offline",attempt=1,issuer=role,
               environment=dict(os="linux",python=platform.python_version(),network="disabled"),
               started_at=row["start"],finished_at=row["end"],result=row["result"],exit_code=row["code"],
               attachments=[dict(path=log,sha256=files[log])],limitations=["offline fixture only"])
        add(f"evidence/{i}.json",validate("evidence",e))
    manifest=dict(version="1.0",freeze_digest=digest(data),candidate=candidate,changes=changes,files=files,
          activity=reference(),issued_at=now(),expires=(datetime.now(timezone.utc)+timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    thaw(record)
    publish(out/"manifest.json",envelope(manifest,role))
    return inspect(out,role)

def inspect(bundle,role="verifier"):
    root=Path(bundle)
    require(not root.is_symlink(),"bundle link")
    manifest=open_signed(load(inside(root,"manifest.json")),role)
    require(set(manifest)=={"version","freeze_digest","candidate","changes","files","activity","issued_at","expires"}
            and utc(manifest["issued_at"]) and utc(manifest["expires"]),"manifest shape")
    require(manifest["version"]=="1.0" and manifest["issued_at"]<=now()<manifest["expires"],"expired manifest")
    actual={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink()}
    require(actual==set(manifest["files"])|{"manifest.json"},"incomplete bundle")
    for name,h in manifest["files"].items():
        p=inside(root,name)
        require(p.is_file() and p.stat().st_size<=1048576 and sha(p.read_bytes())==h,"attachment digest")
    data=thaw(load(root/"freeze.json"))
    task=data["task"]
    require(digest(data)==manifest["freeze_digest"],"freeze mismatch")
    expected={"freeze.json"}
    rows=[]
    previous=data["freeze"]["issued_at"]
    for i in range(2*len(task["acceptance"])):
        name=f"evidence/{i}.json"
        log=f"logs/{i}.json"
        expected.update([name,log])
        e=validate("evidence",load(inside(root,name)))
        row=load(inside(root,log))
        require(e["evidence_id"]==f"E-{i}" and e["finished_at"]<=manifest["issued_at"]
                and e["started_at"]>=data["freeze"]["issued_at"] and
                set(row)=={"id","target","commit","check_id","result","observation","code","start","end"},
                "evidence timing or unexpected fields")
        ac=task["acceptance"][i % len(task["acceptance"])]
        target="baseline" if i < len(task["acceptance"]) else "candidate"
        require((row["id"],row["check_id"],row["target"])==(ac["id"],ac["check_id"],target)
                and type(row["code"]) is int and previous<=row["start"],"observation order or type")
        previous=row["end"]
        require(e["candidate_commit"]==manifest["candidate"] and e["freeze_digest"]==digest(data)
            and e["task_digest"]==digest(task) and e["task_id"]==task["task_id"]
            and e["mode"]=="offline" and e["issuer"]==role and e["attempt"]==1
            and e["attachments"]==[dict(path=log,sha256=manifest["files"][log])]
            and (e["check_id"],e["target"],e["result"],e["exit_code"],e["started_at"],e["finished_at"])==
                (row["check_id"],row["target"],row["result"],row["code"],row["start"],row["end"])
            and row["commit"]==(task["base_commit"] if row["target"]=="baseline" else manifest["candidate"]),
            "cross-reference mismatch")
        case=load(ROOT/"checks/registry.yaml")[row["check_id"]]["case"]
        observed=canonical(dict(version=1,case=case,observation=row["observation"]))
        require(interpret(case,row["code"],observed)==(row["result"],row["observation"]),"inconsistent observation")
        rows.append(row)
    require(set(manifest["files"])==expected,"extra evidence")
    results=summarize(task,rows)
    return dict(candidate=manifest["candidate"],freeze_digest=digest(data),manifest_digest=digest(manifest),
                checks=status(results),results=results,changes=manifest["changes"],issued_at=manifest["issued_at"])
