"""One machine-readable result per invocation."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from . import VERSION,ROOT
from .contracts import load,publish,validate
from .audit import inventory
from .router import route
from .freeze import release_hash,freeze
from .trust import init
from .evidence import produce,inspect
from .verdict import decide,review
from .integration import plan,apply,rollback,check_lock
from .skills import catalog,prepare
from .adapters.activity import reference

ASSURANCE = {
    "l1": "Run developer checks locally without signing",
    "prepare": "Freeze L2 inputs and print the request SHA-256",
    "l2": "Recompute a pinned request in an independent offline workspace",
    "compare": "Recompute and compare returned L2 observations",
    "l3": "Use the original protected verdict and signed evidence",
}
COMMANDS={
 "assurance l1":"suite! task? candidate? input? standard-pin? repo? out?",
 "assurance prepare":"suite! task? candidate? input? standard-pin? repo? author expected-reviewer? out",
 "assurance l2":"request pin reviewer out repo?",
 "assurance compare":"request pin result result-pin repo?",
 "assurance l3":"freeze candidate bundle review replay repo?",
 "ci verify":"candidate claim bundle",
 "check":"task repo? candidate? out?", "qc":"input pin? records? out?",
 "domain":"kind input repo?",
 "doctor":"repo?", "audit":"repo out online!", "init-local":"out",
 "task validate":"task","route":"task","task freeze":"task out previous? repo?",
 "verify":"freeze candidate out repo?", "evidence validate":"bundle",
 "review replay":"freeze candidate out repo?", "review record":"bundle replay out",
 "review validate":"review bundle replay?", "verdict":"freeze candidate bundle review replay? repo?",
 "integrate plan":"repo bundle out?", "integrate apply":"repo bundle plan receipt?",
 "integrate rollback":"repo receipt","skill":"name task"}

def parser():
    root=argparse.ArgumentParser(prog="jah")
    root.add_argument("--version",action="version",version=VERSION)
    groups={"":root.add_subparsers(required=True)}
    for cmd,fields in COMMANDS.items():
        prefix,_,name=cmd.rpartition(" ")
        if prefix not in groups:
            help_text = "L1 developer, L2 independent replay, L3 protected verdict" if prefix=="assurance" else None
            groups[prefix]=groups[""].add_parser(prefix,help=help_text).add_subparsers(required=True)
        hints={"qc":"Audit episode metadata without training or media access",
               "check":"Preflight a task and optionally compare a Git candidate"}
        hint=ASSURANCE[name] if prefix=="assurance" else hints.get(cmd)
        sub=groups[prefix].add_parser(name,help=hint,description=hint,allow_abbrev=prefix!="assurance")
        sub.set_defaults(cmd=cmd)
        for field in fields.split():
            if cmd == "qc" and field == "records?":
                sub.add_argument("--records", help="JSONL view records for a complete --input batch manifest")
            elif field.endswith("!"):
                sub.add_argument("--"+field[:-1],action="store_true")
            else:
                sub.add_argument("--"+field.rstrip("?"),required=not field.endswith("?"),
                     default="." if field=="repo?" else None)
        sub.add_argument("--format",choices=["text","json"],default="json")
    return root

def dispatch(a):
    cmd=a.cmd
    if cmd == "ci verify":
        from .ci import verify
        return verify(a.candidate, a.claim, a.bundle)
    if cmd.startswith("assurance "):
        from . import assurance
        if cmd in ("assurance l1", "assurance prepare"):
            spec = assurance.subject(suite=a.suite, task=a.task, candidate=a.candidate,
                                     input=a.input, standard_pin=a.standard_pin)
            if cmd == "assurance prepare":
                return assurance.prepare(spec, a.author, a.out, a.repo, expected_reviewer=a.expected_reviewer)
            result = assurance.local(spec, a.repo)
            if a.out:
                publish(a.out, result)
            return result
        if cmd == "assurance l2":
            return assurance.replay(a.request, a.pin, a.reviewer, a.out, a.repo)
        if cmd == "assurance compare":
            return assurance.compare(a.request, a.pin, a.result, a.result_pin, a.repo)
        if cmd == "assurance l3":
            return assurance.formal(a.repo, a.freeze, a.candidate, a.bundle, a.replay, a.review)
        raise ValueError("unsupported assurance level")
    if cmd in ("check", "qc"):
        if cmd=="check":
            from .preflight import check
            result=check(load(a.task),a.repo,a.candidate)
        else:
            from .qc import batch, read_views, view_batch
            request = load(a.input)
            result = (view_batch(request, read_views(a.records), a.pin)
                      if a.records is not None else batch(request, a.pin))
        if a.out:
            publish(a.out,result)
        return result
    if cmd=="domain":
        from .domains import run
        return run(a.kind,load(a.input),a.repo)
    if cmd=="init-local":
        return init(a.out)
    if cmd=="doctor":
        from .integration import binding
        binding(a.repo)
        lock=Path(a.repo)/".jah/lock.json"
        return {"version":VERSION,"repo":str(Path(a.repo).resolve(strict=True)),
             "lock":check_lock(load(lock)) if lock.exists() else "unmanaged",
             "bundle_sha256":release_hash(),"skills":len(catalog()),"activity":reference(),
             "sandbox":Path("/usr/bin/bwrap").is_file(),"python":sys.version.split()[0]}
    if cmd=="audit":
        if a.online:
            raise PermissionError("offline profile")
        result=inventory(a.repo)
        publish(a.out,result)
        return result
    if cmd=="task validate":
        return {"valid":True,"task_id":validate("task",load(a.task))["task_id"]}
    if cmd=="route":
        return route(load(a.task))
    if cmd=="skill":
        return prepare(a.name,load(a.task))
    if cmd=="task freeze":
        return freeze(load(a.task),a.out,a.previous,a.repo)
    if cmd in ("verify","review replay"):
        return produce(a.repo,load(a.freeze),a.candidate,a.out,"verifier" if cmd=="verify" else "reviewer")
    if cmd=="evidence validate":
        return inspect(a.bundle)
    if cmd=="review record":
        return review(a.bundle,a.replay,out=a.out)
    if cmd=="review validate":
        return review(a.bundle,a.replay or a.bundle+".replay",review_file=a.review)
    if cmd=="verdict":
        return decide(a.repo,load(a.freeze),a.candidate,a.bundle,a.replay or a.bundle+".replay",a.review)
    if cmd=="integrate plan":
        result=plan(a.repo,a.bundle)
        if a.out:
            publish(a.out,result)
            return {"changes":list(result["patch"])}
        return result
    if cmd=="integrate apply":
        return apply(a.repo,a.bundle,load(a.plan),a.receipt or a.plan+".receipt")
    if cmd=="integrate rollback":
        return rollback(a.repo,a.receipt)
    raise ValueError("unknown command")

def render(result, style):
    if style == "text" and "scope" in result and result.get("level") in ("L1", "L2"):
        lines = [f"{result['level']} · {result['scope']} · {result['status']} · 仅供工程检查"]
        if "identity" in result:
            lines.append("复验者身份由操作者声明，未做身份认证。")
        for key in ("request_pin", "result_pin", "consistency"):
            if key in result:
                lines.append(f"{key}  {result[key]}")
        if "observations" in result:
            detail=result["observations"]
            if "cases" in detail:
                lines.extend(f"{r['case']}  {'OK' if r['matches'] else 'FAILED'}" for r in detail["cases"])
            else:
                lines.append(render(detail, style))
        return "\n".join(lines)
    if style == "text" and result.get("scope") == "offline-metadata":
        from .qc import brief
        return brief(result)
    if style == "text" and result.get("scope") == "preflight":
        state = {"allow":"可按计划继续", "needs_input":"需补充信息", "deny":"已拒绝"}[result["decision"]]
        lines = [f"任务预检  {state}。未执行候选代码，仍需独立复验。"]
        if result["decision"] == "allow":
            lines.append("流程  " + " → ".join(result["steps"]))
            if result.get("changed"):
                lines.append("变更  " + ", ".join(result["changed"]))
        else:
            lines.append("原因  " + ", ".join(result["reasons"] + result["missing"]))
        return "\n".join(lines)
    return json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2 if style=="text" else None)

def main(argv=None):
    try:
        a=parser().parse_args(argv)
    except SystemExit as error:
        if error.code!=2:
            raise
        print(json.dumps({"status":"blocked","reason":"invalid arguments"}))
        return 2
    try:
        result=dispatch(a)
        state=result.get("decision") or result.get("status") or result.get("checks")
        if a.cmd == "assurance l1" and result["scope"] == "preflight":
            state=result["observations"]["decision"]
        code={"deny":3,"rejected":4,"blocked":5,"needs_input":5}.get(state,0) if isinstance(state,str) else 0
    except (ValueError,KeyError,TypeError,AttributeError,IndexError,PermissionError,OSError,subprocess.SubprocessError) as exc:
        code=(3 if isinstance(exc,PermissionError) else 5 if isinstance(exc,FileNotFoundError) else
              6 if isinstance(exc,(OSError,subprocess.SubprocessError)) else 2)
        reason=str(exc) if type(exc) in (ValueError,PermissionError) else type(exc).__name__
        result={"status":"blocked","reason":reason}
        print(reason,file=sys.stderr)
        if a.cmd.startswith("assurance "):
            action=a.cmd.split()[1]
            result["level"]=action.upper() if action in ("l1","l3") else "L2"
            result["formal_verdict"]=False
            result["release_authorized"]=False
        if a.cmd in ("verdict", "assurance l3"):
            code=5
    print(render(result,a.format))
    return code
