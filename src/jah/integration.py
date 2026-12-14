"""Manage four fixed paths. Recompute any proposed plan before applying it."""
import difflib
import os
from pathlib import Path
import tempfile
from .contracts import ROOT,digest,load,sha,require,validate,inside,publish,now
from .release import release_hash
from .trust import envelope,open_signed
from . import VERSION
from .policy import PROFILES

SKILL=".agents/skills/jah-task/SKILL.md"
PATHS=("AGENTS.md",SKILL,".jah/lock.json",".jah/profile.yaml")

def check_lock(signed):
    body=open_signed(signed,"release")
    lock=validate("lock",body["lock"])
    from .contracts import utc
    import sys
    require(sys.version_info[:2]>=tuple(map(int,lock["compatibility"]["python_min"].split("."))),
            "unsupported Python for release")
    require(utc(body["expires"]) and body["expires"]>now() and lock["release"]==VERSION and
            lock["bundle_sha256"]==release_hash(),"expired or mismatched release")
    require(body.get("profile","read-only") in PROFILES,"unregistered profile")
    return lock

def current(repo):
    results={}
    for name in PATHS:
        p=inside(repo,name)
        if p.exists():
            require(p.is_file() and p.stat().st_size<=32768 and p.stat().st_nlink==1,"unsafe managed file")
            results[name]=p.read_bytes().decode()
        else:
            results[name]=None
    return results

def plan(repo,bundle):
    from .contracts import canonical
    lock=load(inside(bundle,"lock.json"))
    check_lock(lock)
    require(not inside(repo,"AGENTS.override.md").exists(),"instruction override")
    before=current(repo)
    template=ROOT/"integrations/codex/templates"
    entry=(template/"AGENTS.md").read_text()
    text=before["AGENTS.md"] or ""
    if "<!-- jah:" in text and not text.endswith(entry):
        raise PermissionError("managed entry conflict")
    after={"AGENTS.md":text if text.endswith(entry) else text+("\n" if text else "")+entry,
           SKILL:(template/"SKILL.md").read_text(),".jah/lock.json":canonical(lock).decode()+"\n",
           ".jah/profile.yaml":canonical({"profile":lock["body"].get("profile","read-only")}).decode()+'\n'}
    require(len(after["AGENTS.md"].encode())<=32768,"instruction overflow")
    for name in PATHS[1:]:
        if before[name] is not None and before[name]!=after[name]:
            raise PermissionError("user content conflict")
    patch={p:"".join(difflib.unified_diff((before[p] or "").splitlines(True),
            after[p].splitlines(True),fromfile=p,tofile=p)) for p in PATHS if before[p]!=after[p]}
    return dict(root=sha(str(Path(repo).resolve()).encode()),before=before,after=after,patch=patch)

def write(repo,before,after):
    if current(repo)!=before:
        raise PermissionError("user edit conflict")
    require(set(after)==set(PATHS),"managed scope")
    for name in PATHS:
        if before[name]==after[name]:
            continue
        path=inside(repo,name)
        if after[name] is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            tmp.write(after[name].encode())
        try:
            if path.exists():
                os.chmod(tmp.name,path.stat().st_mode & 0o777)
                os.replace(tmp.name,path)
            else:
                os.link(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)

def apply(repo,bundle,request,receipt):
    p=plan(repo,bundle)
    require(request==p,"plan drift")
    if not p["patch"]:
        return {"changed":[]}
    publish(receipt,envelope(p,"owner"))
    write(repo,p["before"],p["after"])
    return {"changed":list(p["patch"]),"managed_digest":digest(p["after"])}

def rollback(repo,receipt):
    p=open_signed(load(receipt),"owner")
    require(p["root"]==sha(str(Path(repo).resolve()).encode()),"wrong target")
    actual=current(repo)
    if any(actual[k] not in (p["before"][k],p["after"][k]) for k in PATHS):
        raise PermissionError("conflict after integration")
    write(repo,actual,p["before"])
    return {"restored":list(p["patch"])}

def binding(repo,task=None):
    lock=inside(repo,".jah/lock.json")
    profile=inside(repo,".jah/profile.yaml")
    if not lock.exists():
        if profile.exists() or (task and task["repository"]!="example/manifest-audit"):
            raise PermissionError("signed adoption required")
        return None
    from .contracts import canonical
    signed=load(lock)
    check_lock(signed)
    name=signed["body"].get("profile","read-only")
    if load(profile)!={"profile":name}:
        raise PermissionError("unsigned profile")
    if task and (name!=task["profile"] or not set(task["requested_capabilities"])<=set(PROFILES[name])):
        raise PermissionError("repository profile")
    entry=(ROOT/"integrations/codex/templates/AGENTS.md").read_text()
    files=current(repo)
    require(not inside(repo,"AGENTS.override.md").exists() and
            (files["AGENTS.md"] or "").endswith(entry) and files[SKILL]==
            (ROOT/"integrations/codex/templates/SKILL.md").read_text(),"managed drift")
    return digest(files)

def check_binding(repo,data):
    if binding(repo,data["task"])!=data.get("adoption"):
        raise PermissionError("changed adoption")
