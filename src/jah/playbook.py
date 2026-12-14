"""Validate a data-only plan and resume from immutable checkpoints."""
from .contracts import ROOT,digest,require,load,publish
from .skills import catalog

def validate_plan(plan,caps):
    skills=catalog()
    checks=load(ROOT/"checks/registry.yaml")
    done={}
    for step in plan["steps"]:
        k=step["id"]
        require(k not in done and set(step["needs"])<=done.keys(),"duplicate, cycle or out of order")
        available={"task"}
        for name in step["needs"]:
            available.update(done[name])
        require(step["inputs"] and set(step["inputs"])<=available,"missing input")
        require(step["skill"] in skills and step["checks"] and set(step["checks"])<=checks.keys(),"unregistered")
        require(set(step["required_capabilities"])<=set(caps),"capability")
        require(step["on_block"]=="record-and-stop" and step["rollback"] and step["outputs"],"stop rule")
        done[k]=step["outputs"]
    require(list(done) and "freeze" in done and "verdict" in done,"incomplete plan")
    return digest(plan)

def advance(plan,caps,directory,task_digest,step_id,receipt,*,manual=False,retry=False):
    bound=validate_plan(plan,caps)
    history=[]
    failed=False
    for index,file in enumerate(sorted(directory.glob("*.step"))):
        item=load(file)
        require(file.name==f"{index:04d}.step" and item["plan"]==bound and
                item["binding"]==task_digest and item["parent"]==digest(history),"invalid resume")
        position=sum(h["status"]=="pass" for h in history)
        require(position<len(plan["steps"]),"extra checkpoint")
        step=plan["steps"][position]
        require(set(item)=={"plan","binding","parent","step","receipt","status"} and
                item["step"]==step["id"] and item["status"] in ("pass","blocked","fail")
                and (not failed or step["idempotent"]),"invalid checkpoint transition")
        require(isinstance(item["receipt"],str) and len(item["receipt"])==64
                and all(c in "0123456789abcdef" for c in item["receipt"]),"invalid receipt digest")
        history.append(item)
        failed=item["status"]!="pass"
    position=sum(h["status"]=="pass" for h in history)
    require(position<len(plan["steps"]),"already finished")
    step=plan["steps"][position]
    require(step["id"]==step_id and (not step["manual"] or manual),"stage or manual boundary")
    require(failed==retry and (not retry or step["idempotent"]),"unsafe retry")
    require(receipt.get("status") in ("pass","blocked","fail") and receipt.get("evidence"),"missing receipt")
    record=dict(plan=bound,binding=task_digest,parent=digest(history),step=step_id,
                receipt=digest(receipt),status=receipt["status"])
    publish(directory/f"{len(history):04d}.step",record)
    return record
