"""Data-only interfaces for domain review. No arbitrary command dispatch."""
from .contracts import load,require,ROOT
from .qc import audit
from .research import reproduce
from .control import monitor
from .benchmark import compare
from .teaching import explain
from .knowledge import check
from .adapters.codex import discover
from .playbook import validate_plan
from .router import route

def run(kind,request,repo):
    if kind=="qc":
        return audit(request["episodes"],request["standard"],request["digest"])
    if kind=="research":
        return reproduce(request["plan"],request["digest"],request["rows"])
    if kind=="control":
        return monitor(request["frames"],request["plan"])
    if kind=="benchmark":
        return {"result":compare(request["plan"],request["baseline"],request["candidate"])}
    if kind=="how":
        return explain(repo,request["commit"],request["path"],request["symbols"])
    if kind=="knowledge":
        return {"proposal_digest":check(request,repo),"approved":False}
    if kind=="discovery":
        return discover(repo,request["cwd"])
    require(kind=="playbook","unknown domain")
    routing=route(request)
    require(routing["decision"]=="allow","route blocked")
    plan=load(ROOT/"playbooks"/(routing["playbook"]+".yaml"))
    return {"digest":validate_plan(plan,routing["granted"]),"plan":plan}
