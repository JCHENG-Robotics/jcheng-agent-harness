"""Inert, digest-locked procedures. No eval, shell or tool discovery."""
from .contracts import ROOT,load,inside,sha,require,validate

def catalog(root=ROOT):
    locked=load(ROOT/"skills/index.json")
    require({p.name for p in (root/"skills").iterdir()}==set(locked)|{"index.json"},"unregistered skill")
    for name,spec in locked.items():
        path=inside(root,f"skills/{name}/SKILL.md")
        ref=inside(root,f"skills/{name}/references/procedure.md")
        require(sha(path.read_bytes())==spec["body"] and sha(ref.read_bytes())==spec["reference"],"skill drift")
        text=path.read_text()
        require(text.startswith(f"---\nname: {name}\ndescription: ") and
                all(s in text for s in ["references/procedure.md","## Input","## Plan","## Boundary","## Exit"]),"metadata")
    return locked

def select(trigger):
    return [k for k,v in catalog().items() if trigger in ("$"+k,v["trigger"])]

def prepare(name,task):
    spec=catalog()[name]
    validate("task",task)
    checks=load(ROOT/"checks/registry.yaml")
    require(all(k in checks for k in spec["checks"]),"undefined check")
    return {"skill":name,"task_id":task["task_id"],"checks":spec["checks"],
            "procedure":(ROOT/"skills"/name/"SKILL.md").read_text().split("## Plan\n")[1].split("\n")[0]}
