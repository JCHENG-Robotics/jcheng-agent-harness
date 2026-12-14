"""Read Git objects without checkout hooks. Run only pre-registered probes."""
import os
from pathlib import Path
import re
import resource
import signal
import subprocess
import tempfile
from . import ROOT
from .contracts import inside,load,now,parse,require,sha

def git(repo,*args):
    return subprocess.run(["/usr/bin/git","--no-replace-objects","-C",str(repo),*args],
        env={"PATH":"/usr/bin","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null",
             "GIT_NO_LAZY_FETCH":"1","GIT_ALLOW_PROTOCOL":"","GIT_OPTIONAL_LOCKS":"0"},
        capture_output=True,check=True,timeout=15).stdout

def scope(repo,task,candidate):
    require(re.fullmatch("[0-9a-f]{40}",candidate),"candidate SHA")
    base=task["base_commit"]
    for rev in (base,candidate):
        try:
            git(repo, "rev-parse", "--quiet", "--verify", rev + "^{object}")
        except subprocess.CalledProcessError as exc:
            if exc.returncode == 1:
                raise ValueError("missing Git object") from exc
            raise
        require(git(repo,"cat-file","-t",rev)==b"commit\n","commit required")
    try:
        git(repo,"merge-base","--is-ancestor",base,candidate)
    except subprocess.CalledProcessError as exc:
        if exc.returncode == 1:
            raise PermissionError("candidate is not a descendant of base") from exc
        raise
    changed=git(repo,"diff-tree","-r","--no-renames","--no-commit-id","--name-only","-z",base,candidate)
    names=sorted(p.decode() for p in changed.split(b"\0") if p)
    if not set(names)<=set(task["allowed_paths"]) or (names and "workspace.write" not in task["requested_capabilities"]):
        raise PermissionError("scope changed")
    permitted = {"example/manifest-audit": "src/manifest.py",
                 "JCHENG-Robotics/jcheng-learning": "src/jcheng_learning/validate/engine.py"}
    if task["repository"] not in permitted or any(p != permitted[task["repository"]] for p in names):
        raise PermissionError("path lacks registered runner")
    if task["type"]=="bugfix":
        require(names,"empty fix")
    return names

def export(repo,revision,root,learning):
    files=["src/jcheng_learning","uv.lock","tests/test_validate.py"] if learning else ["src/manifest.py"]
    rows=git(repo,"ls-tree","-rlz",revision,"--",*files)
    require(0<len(rows)<200000,"missing or oversized source")
    size=0
    for row in rows.rstrip(b"\0").split(b"\0"):
        info,path=row.split(b"\t",1)
        mode,kind,oid,n=info.split()
        require(kind==b"blob" and mode in (b"100644",b"100755"),"unsafe git entry")
        size+=int(n)
        require(size<=8*1024*1024,"source limit")
        out=inside(root,path.decode())
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(git(repo,"cat-file","blob",oid.decode()))
    require(all((root/f).exists() for f in files),"missing source")

def limits():
    for kind,limit in [(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32768),
                       (resource.RLIMIT_CPU,16),(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_NOFILE,128)]:
        resource.setrlimit(kind,(limit,limit))

# The fixed, isolated interpreter checks the actual namespace before the probe.
_NET_CHECK = """
import os, socket, sys
if {name for _, name in socket.if_nameindex()} != {"lo"}:
    sys.exit(126)
os.write(2, b"jah-loopback-only\\n")
os.execv(sys.argv[1], sys.argv[1:])
"""


def sandbox(root,probe,check):
    argv=["/usr/bin/bwrap","--unshare-all","--die-with-parent","--clearenv",
          "--setenv","PATH","/usr/bin","--setenv","OPENBLAS_NUM_THREADS","1",
          "--setenv","PYTEST_DISABLE_PLUGIN_AUTOLOAD","1","--ro-bind","/usr","/usr",
          "--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64",
          "--ro-bind","/etc/ld.so.cache","/etc/ld.so.cache",
          "--ro-bind","/etc/alternatives","/etc/alternatives","--proc","/proc","--dev","/dev",
          "--size","67108864","--tmpfs","/tmp","--ro-bind",str(root),"/work",
          "--ro-bind",str(probe),"/check.py","--remount-ro","/","--chdir",check["cwd"],"--",
          "/usr/bin/python3","-ISB","-c",_NET_CHECK,*check["argv"]]
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        proc=subprocess.Popen(argv,env={"PATH":"/usr/bin"},stdin=subprocess.DEVNULL,stdout=out,
              stderr=err,start_new_session=True,preexec_fn=limits,cwd=root)
        try:
            code=proc.wait(timeout=check["timeout"])
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            code=124
        err.seek(0)
        if err.readline(64) != b"jah-loopback-only\n":
            raise PermissionError("probe network isolation unconfirmed")
        if code == 124:
            return 124,b""
        if out.tell()>=check["output_limit"] or os.fstat(err.fileno()).st_size>=check["output_limit"]:
            return 125,b""
        out.seek(0)
        return code,out.read()

def interpret(case,code,data):
    if code:
        return "blocked","process-error"
    try:
        obj=parse(data)
        require(type(obj) is dict and set(obj)=={"version","case","observation"} and
                type(obj["version"]) is int and obj["version"]==1 and obj["case"]==case,"probe format")
        obs=obj["observation"]
        if case=="pytest":
            require(obs in ("suite-pass","suite-fail"),"pytest observation")
            return ("pass" if obs=="suite-pass" else "fail"),obs
        require(obs in ("accepted","invalid-index"),"unexpected diagnostic")
        return ("pass" if (obs=="accepted")== (case=="valid") else "fail"),obs
    except (ValueError,TypeError):
        return "blocked","invalid-output"

def check_candidate(repo,task,candidate,*,baseline_only=False):
    registry=load(ROOT/"checks/registry.yaml")
    probe=ROOT/"checks/offline/check.py"
    require({row["id"] for row in task["inputs"]}=={"fixture.index"} and
            task["inputs"][0]["sha256"]==sha(probe.read_bytes()),"unbound fixture")
    learning=task["repository"]=="JCHENG-Robotics/jcheng-learning"
    if learning:
        require(task["base_commit"]=="5a60e135fbd58c782f7762f521c7d82b87e4fa04","unreviewed baseline")
        require({r["check_id"] for r in task["acceptance"]}==
                {"learning.reject-bool","learning.accept-valid","learning.regression"},"incomplete learning checks")
    else:
        require(task["repository"]=="example/manifest-audit","unregistered repository")
    require(not baseline_only or candidate==task["base_commit"],"baseline mismatch")
    changes=scope(repo,task,candidate)
    if learning and not baseline_only:
        require(git(repo,"rev-list","--parents","-n","1",candidate).decode().split()==
                [candidate,task["base_commit"]],"expected direct single-parent repair")
        require({r["check_id"]:r["baseline_expected"] for r in task["acceptance"]}==
                {"learning.reject-bool":"fail","learning.accept-valid":"pass","learning.regression":"pass"},
                "learning expectations changed")
        name="src/jcheng_learning/validate/engine.py"
        require(changes==[name],"unexpected learning change")
        require(git(repo,"ls-tree",candidate,"--",name).startswith(b"100644 blob "),"unexpected mode")
        old=git(repo,"show",task["base_commit"]+":"+name)
        new=git(repo,"show",candidate+":"+name)
        allowed=old.replace(b'if frame.get("frame_index") != expected:',
                    b'if type(frame.get("frame_index")) is not int or frame.get("frame_index") != expected:')
        require(new==allowed,"unreviewed implementation outside approved one-line repair")
    for ac in task["acceptance"]:
        key=ac["check_id"]
        require(key.startswith("learning." if learning else "manifest.") and key in registry,"check mismatch")
        check=registry[key]
        require(sha(probe.read_bytes())==check["fixture_sha256"] and
                set(check["targets"])=={"baseline","candidate"},"fixture drift")
    return changes

def execute(repo,task,candidate,*,baseline_only=False):
    changes=check_candidate(repo,task,candidate,baseline_only=baseline_only)
    registry=load(ROOT/"checks/registry.yaml")
    probe=ROOT/"checks/offline/check.py"
    learning=task["repository"]=="JCHENG-Robotics/jcheng-learning"
    rows=[]
    targets=[("baseline",task["base_commit"])]
    if not baseline_only:
        targets.append(("candidate",candidate))
    for target,commit in targets:
        with tempfile.TemporaryDirectory() as d:
            export(repo,commit,Path(d),learning)
            for ac in task["acceptance"]:
                check=registry[ac["check_id"]]
                require(ac["check_id"].startswith("learning." if learning else "manifest."),"check mismatch")
                require(sha(probe.read_bytes())==check["fixture_sha256"] and target in check["targets"],"fixture drift")
                start=now()
                code,data=sandbox(Path(d),probe,check)
                result,obs=interpret(check["case"],code,data)
                rows.append(dict(id=ac["id"],target=target,commit=commit,check_id=ac["check_id"],
                    result=result,observation=obs,code=code,start=start,end=now()))
    return changes,rows
