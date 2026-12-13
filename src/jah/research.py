"""Reproduce the finite MAE of a frozen fixture, with no post-hoc exclusions."""
from .contracts import digest,require
import platform

def reproduce(plan,expected,rows):
    require(digest(plan)==expected and plan["metric"]=="mae_milli","metric or protocol changed")
    for field in ("hypothesis","citation","baseline","code","data","weights","train","inference",
                  "stop","interval","seeds","groups","limitations"):
        require(plan[field],"missing provenance "+field)
    require(plan["data"]==digest(rows) and len(rows)==plan["n"] and
            len(plan["seeds"])==len(set(plan["seeds"])) and plan["n"]>0,"cohort changed")
    require(plan["interval"]=="seed-range" and plan["stop"]=="all" and
            plan["tolerance"]>=0 and not plan["exclusions"],"unsupported analysis")
    scores=[]
    for seed in plan["seeds"]:
        errors=[]
        for row in rows:
            require(row["split"]=="validation" and plan["groups"][row["group"]]=="validation"
                    and not row.get("excluded"),"split or exclusion")
            value=row["predictions"][str(seed)]
            require(type(value) is int and type(row["target"]) is int,"invalid value")
            errors.append(abs(value-row["target"]))
        scores.append(sum(errors)*1000//len(errors))
    return dict(protocol=expected,mode="offline",scores=scores,interval=[min(scores),max(scores)],
        python=platform.python_version(),limitations=plan["limitations"],
        reproduced=all(abs(s-plan["reference"])<=plan["tolerance"] for s in scores),
        experiment_success=None)
