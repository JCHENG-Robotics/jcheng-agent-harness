"""Strict JSON, bounded integer JCS domain, immutable records and replay."""
from datetime import datetime, timezone
from pathlib import Path
from functools import lru_cache
import hashlib
import json
import os
import re
import tempfile

from jsonschema import Draft202012Validator, FormatChecker
from . import ROOT

formats = FormatChecker()
MAX = 1024 * 1024

def require(condition, message):
    if not condition:
        raise ValueError(message)

def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

@formats.checks("utc", raises=ValueError)
def utc(value):
    return isinstance(value,str) and bool(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",value)
                and datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ"))

@formats.checks("relative")
def relative(value):
    return bool(isinstance(value,str) and value and re.fullmatch(r"[a-zA-Z0-9_./@+-]+",value)
                and not set(value.split("/")) & {"",".","..",".git"})

def inside(root, name):
    require(relative(str(name)), "unsafe relative path")
    base = Path(root).resolve(strict=True)
    path = base
    for part in Path(name).parts:
        path /= part
        require(not path.is_symlink(),"symbolic link in managed path")
    return path

def pairs(items):
    result = dict(items)
    require(len(result)==len(items),"duplicate key")
    return result

def invalid(_):
    raise ValueError("only I-JSON safe integers supported")

def normalized(obj,depth=0,count=None):
    count = [0] if count is None else count
    count[0] += 1
    require(depth<=32 and count[0]<=20000,"document complexity")
    if isinstance(obj,dict):
        return {k:normalized(obj[k],depth+1,count)
                for k in sorted(obj,key=lambda k:k.encode("utf-16-be"))}
    if isinstance(obj,list):
        return [normalized(v,depth+1,count) for v in obj]
    require(obj is None or isinstance(obj,(str,bool)) or
            type(obj) is int and abs(obj)<2**53,"noncanonical scalar")
    return obj

def canonical(obj):
    data=json.dumps(normalized(obj),ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()
    require(len(data)<=MAX,"document too large")
    return data

def parse(data):
    require(isinstance(data,(str,bytes)) and len(data)<=MAX,"input too large")
    try:
        obj=json.loads(data,object_pairs_hook=pairs,parse_float=invalid,parse_constant=invalid)
        canonical(obj)
        return obj
    except RecursionError as exc:
        raise ValueError("document depth") from exc

def load(path):
    path=Path(path)
    if not path.exists():
        raise FileNotFoundError("missing record")
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=MAX,"unsafe or oversized document")
    with path.open("rb") as f:
        return parse(f.read(MAX+1).decode("utf-8"))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(obj):
    return sha(canonical(obj))

def publish(path,obj):
    path=Path(path)
    data=canonical(obj)+b"\n"
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(tmp.name,path)
            fd=os.open(path.parent,os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            os.unlink(tmp.name)

@lru_cache
def schema(name):
    require(re.fullmatch("[a-z]+",name),"schema name")
    doc=load(ROOT/"contracts"/(name+".schema.json"))
    Draft202012Validator.check_schema(doc)
    return Draft202012Validator(doc,format_checker=formats)

def validate(name,obj):
    canonical(obj)
    error=next(schema(name).iter_errors(obj),None)
    if error:
        raise ValueError(f"{name}{error.json_path}: {error.validator}")
    if name=="task":
        for field in ("inputs","frozen_standards","acceptance"):
            rows=obj[field]
            require(len({r["id"] for r in rows})==len(rows),field+": duplicate id")
        require(len({r["check_id"] for r in rows})==len(rows),"reused check")
        require(all(i not in (".","..") for i in obj["repository"].split("/")),"repository")
    if name=="approval":
        require(obj["start"]<obj["end"],"expiry")
    if name=="evidence":
        require(obj["started_at"]<=obj["finished_at"],"time order")
    return obj

def revision(task,prior,reference):
    validate("task",task)
    if task["revision"]==1:
        require(prior is None and reference is None,"unexpected parent")
    else:
        require(prior and digest(prior)==reference and prior["task_id"]==task["task_id"]
                and prior["revision"]+1==task["revision"],"missing or wrong revision")
    return digest(task)

FLOW={"draft":"frozen","frozen":"running","running":"submitted","submitted":"verified","verified":"accepted"}

def replay(events):
    state="draft"
    last=""
    seen=set()
    attempts=[]
    for e in events:
        require(set(e)=={"version","time","key","state","candidate","previous"} and
                e["version"]=="1.0" and utc(e["time"]) and e["time"]>=last and
                e["key"] and e["key"] not in seen and e["previous"]==state,"event conflict")
        seen.add(e["key"])
        last=e["time"]
        target=e["state"]
        if state in ("blocked","rejected"):
            require(any(x["state"]=="frozen" for x in events[:len(seen)-1]),"no freeze")
            require(target=="running","new attempt required")
        else:
            require(state in FLOW and target in (FLOW[state],"blocked","rejected","cancelled"),"illegal transition")
        if target=="running":
            require(state!="draft" and e["candidate"] not in attempts and
                    re.fullmatch("[0-9a-f]{40}",e["candidate"]),"stale attempt")
            attempts.append(e["candidate"])
        elif target in ("submitted","verified","accepted"):
            require(attempts and e["candidate"]==attempts[-1],"candidate drift")
        state=target
    return state

def append(directory,event):
    path=Path(directory)
    records=sorted(path.glob("*.event"))
    history=[load(p) for p in records]
    for e in history:
        if e["key"]==event["key"]:
            require(e==event,"idempotency conflict")
            return replay(history)
    state=replay(history+[event])
    publish(path/f"{len(history):08d}.event",event)
    return state
