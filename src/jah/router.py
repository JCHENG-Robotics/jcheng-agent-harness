from .contracts import ROOT,load,validate,digest
from .policy import allowed,CAPS

RULES={r["type"]:r for r in load(ROOT/"routes/rules.yaml")}

def route(task):
    validate("task",task)
    requested=task["requested_capabilities"]
    grants=allowed(task["profile"],requested,CAPS["permit"])
    denied=sorted(set(requested)-set(grants))
    types=sorted(set([task["type"]]+task.get("labels",[])))
    rules=[RULES[t] for t in types if t in RULES]
    paths=task["allowed_paths"]
    reasons=[]
    missing=[]
    sensitive={"hardware","firmware","deploy","production","standards",".github","credentials","secrets",".ssh",".gnupg",".aws",".kube","drivers","protocols",".jah","hooks"}
    if any(set(p.lower().split("/")) & sensitive or any(
            part.startswith(".env.") or part in ("id_rsa","id_ed25519",".netrc",".npmrc","credentials.json","secrets.json")
            or part.endswith((".pem",".key",".p12",".pfx",".env","protocol.json"))
            for part in p.lower().split("/")) for p in paths):
        reasons.append("sensitive path")
    if task.get("environment","offline")!="offline" or task.get("data_class")=="real":
        reasons.append("unapproved environment or data")
    if any(ac["mode"]!="offline" for ac in task["acceptance"]):
        reasons.append("unsupported verification mode")
    if denied:
        reasons.append("outside profile")
    if len(types)!=len(rules) or len({r["playbook"] for r in rules})!=1:
        missing.append("split-or-classify")
    if any(r["profile"]!=task["profile"] for r in rules):
        missing.append("profile")
    if not {"repo.read","offline.check"}<=set(grants):
        missing.append("capability")
    if "workspace.write" in grants and not paths:
        missing.append("allowed_paths")
    if any(t in ("bugfix","feature","refactor") for t in types) and "workspace.write" not in grants:
        missing.append("workspace.write")
    checks=sorted({a["check_id"] for a in task["acceptance"]})
    catalog=load(ROOT/"checks/registry.yaml")
    if set(checks)-catalog.keys():
        missing.append("registered-check")
    if task["type"]=="research" and not task["frozen_standards"]:
        missing.append("protocol")
    decision="deny" if reasons else "needs_input" if missing else "allow"
    ok=decision=="allow"
    return validate("route",dict(schema_version="1.0",task_digest=digest(task),type=task["type"],
        matched=[r["id"] for r in rules],risk="restricted" if not ok else "offline",
        playbook=rules[0]["playbook"] if ok else "none",
        skills=sorted({s for r in rules for s in r["skills"]}) if ok else [],
        checks=sorted({"jah.scope","jah.contract",*checks}) if ok else [],
        reasons=reasons or (["incomplete"] if missing else ["profile intersection"]),
        missing=missing,decision=decision,granted=grants if ok else [],denied=denied))
