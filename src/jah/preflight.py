"""Keyless, read-only planning. No candidate imports, signatures or release verdicts."""
from . import ROOT, VERSION
from .contracts import load, require
from .playbook import validate_plan
from .release import release_hash
from .router import route
from .runner import check_candidate
from .skills import catalog


def check(task, repo=".", candidate=None):
    routing = route(task)
    report = dict(version=VERSION, task_id=task["task_id"], task_digest=routing["task_digest"],
                  decision=routing["decision"], reasons=routing["reasons"], missing=routing["missing"],
                  executed=False, scope="preflight", independent_review_required=True)
    if routing["decision"] != "allow":
        return report
    name = routing["playbook"]
    plan = load(ROOT / "playbooks" / (name + ".yaml"))
    bound = validate_plan(plan, routing["granted"])
    require(plan["id"] == name and set(routing["skills"]) <= catalog().keys() and
            all(s["skill"] in routing["skills"] for s in plan["steps"]), "route or skill drift")
    report.update(bundle_sha256=release_hash(), playbook=name, plan_digest=bound,
                  steps=[s["id"] for s in plan["steps"]],
                  manual=[s["id"] for s in plan["steps"] if s["manual"]],
                  skills=routing["skills"], checks=routing["checks"], candidate=None)
    if candidate is not None:
        report.update(candidate=candidate, base=task["base_commit"],
                      changed=check_candidate(repo, task, candidate))
    return report
