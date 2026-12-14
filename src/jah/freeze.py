from datetime import datetime,timezone,timedelta
from . import ROOT,VERSION
from .contracts import validate,load,digest,sha,require,now,publish
from .policy import authorize
from .router import route
from .playbook import validate_plan
from .skills import catalog
from .trust import authority,envelope,open_signed,protected

from .release import release_hash
from .integration import binding

def material(task):
    result=route(task)
    if result["decision"]=="deny":
        raise PermissionError("route denies request")
    if result["decision"]!="allow":
        raise FileNotFoundError("needs input")
    catalog()
    plan=load(ROOT/"playbooks"/(result["playbook"]+".yaml"))
    validate_plan(plan,result["granted"])
    checks=load(ROOT/"checks/registry.yaml")
    targets=[a["check_id"] for a in task["acceptance"]]
    require(all(k in checks and not k.startswith("jah.") for k in targets),"business checks required")
    require(any(a["baseline_expected"]=="pass" for a in task["acceptance"]),"no positive control")
    if task["type"]=="bugfix":
        require(any(a["baseline_expected"]=="fail" for a in task["acceptance"]),"missing negative")
    for ref in task["frozen_standards"]:
        if authority()["standards"].get(ref["id"])!=ref["sha256"]:
            raise PermissionError("unapproved standard")
    return dict(task_digest=digest(task),policy_digest=digest(load(ROOT/"policies/rules.yaml")),
        check_registry_digest=digest(checks),lock_digest=release_hash(),route_digest=digest(result))

def check_grant(task,approval):
    host=authority()
    grant=validate("approval",approval)
    require(grant["task_digest"]==digest(task) and grant["audience"]=="verifier" and
            grant["destination"]=="local" and grant["revocation_source"]=="authority","grant binding")
    authorize(task["requested_capabilities"],task["profile"],task["repository"]+"@"+task["base_commit"],
              grant|dict(deny=[]),"owner",now(),host["revoked"],active=host["active"],restrictions=None)
    if not set(grant["actions"])<=set(host["actions"]):
        raise PermissionError("host restrictions")

def _history(record):
    """Authenticate every revision. Historical grants never confer current authority."""
    tip = data = open_signed(record, "owner")
    while True:
        task = validate("task", data["task"])
        entry = validate("freeze", data["freeze"])
        approval = validate("approval", data["approval"])
        require(entry["issuer"] == "owner" and entry["task_digest"] == digest(task)
                and approval["task_digest"] == entry["task_digest"] and approval["id"] == digest(entry),
                "broken freeze binding")
        if task["revision"] == 1:
            require("previous" not in entry and "parent" not in data, "unexpected previous freeze")
            return tip
        require("previous" in entry and "parent" in data, "missing signed previous freeze")
        parent = open_signed(data["parent"], "owner")
        require(digest(parent) == entry["previous"], "previous freeze digest mismatch")
        before = validate("task", parent["task"])
        require(before["task_id"] == task["task_id"] and before["revision"] + 1 == task["revision"]
                and parent["freeze"]["issued_at"] <= entry["issued_at"], "wrong revision chain")
        data = parent


def freeze(task,out,previous=None,repo="."):
    from pathlib import Path
    if task.get("repository")!="example/manifest-audit":
        require(not Path(out).resolve().is_relative_to(Path(repo).resolve()),"freeze inside candidate")
    fields=material(task)
    if task["revision"]!=1:
        require(previous is not None,"missing previous freeze")
        parent=load(previous)
        old=_history(parent)
        require(old["task"]["task_id"]==task["task_id"] and old["task"]["revision"]+1==task["revision"],"revision")
        fields["previous"]=digest(old)
    else:
        require(previous is None,"unexpected parent")
    entry=validate("freeze",dict(schema_version="1.0",issuer="owner",issued_at=now(),**fields))
    grant=dict(schema_version="1.0",id=digest(entry),issuer="owner",audience="verifier",
          task_digest=digest(task),scope=task["repository"]+"@"+task["base_commit"],
          actions=task["requested_capabilities"],start=now(),destination="local",revocation_source="authority",
          end=(datetime.now(timezone.utc)+timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    check_grant(task,grant)
    body=dict(task=task,freeze=entry,approval=grant,adoption=binding(repo,task))
    if previous is not None:
        require(old["freeze"]["issued_at"] <= entry["issued_at"], "previous freeze is in the future")
        body["parent"] = parent
    publish(out,envelope(body,"owner"))
    return {"freeze_digest":digest(body),"trust":"protected" if protected() else "local"}

def thaw(record):
    data=_history(record)
    entry=data["freeze"]
    for key,value in material(data["task"]).items():
        require(entry[key]==value,"frozen "+key+" changed")
    check_grant(data["task"],data["approval"])
    return data
