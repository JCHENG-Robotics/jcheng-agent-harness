"""Ed25519 envelopes. Local keys support rehearsals only."""
import os
from pathlib import Path
import subprocess
import tempfile
from .contracts import digest,require,inside,load,publish,now,utc

ROLES=("owner","verifier","reviewer","release")

def root():
    home=Path(os.environ.get("JAH_HOME","/etc/jah")).resolve(strict=True)
    require(home.is_dir(),"trust root")
    return home

def distinct_signers(home):
    """Compare Ed25519 SubjectPublicKeyInfo, independent of PEM formatting."""
    keys=set()
    for role in ROLES:
        pub=inside(home,role+".pub")
        require(pub.is_file() and pub.stat().st_size<=512,"invalid public key file")
        der=ssl("pkey","-pubin","-in",pub,"-outform","DER")
        require(len(der)==44 and der[:12]==bytes.fromhex("302a300506032b6570032100"),"Ed25519 required")
        keys.add(der)
    require(len(keys)==len(ROLES),"shared signer")

def protected():
    home=root()
    return (home==Path("/etc/jah") and os.getuid()!=0 and
            not any(os.access(home/(r+".key"),os.R_OK) for r in ROLES) and
            all(not p.is_symlink() and p.stat().st_uid==0 and not p.stat().st_mode & 0o022
                and not os.access(p,os.W_OK)
                for p in [home.parent,home,*[home/(r+".pub") for r in ROLES],home/"authority.json"]))

def ssl(*args):
    return subprocess.run(["/usr/bin/openssl",*map(str,args)],env={"PATH":"/usr/bin"},
                          capture_output=True,timeout=5,check=True).stdout

def init(path):
    path=Path(path)
    path.mkdir(mode=0o700)
    for role in ROLES:
        key=path/(role+".key")
        ssl("genpkey","-algorithm","ED25519","-out",key)
        ssl("pkey","-in",key,"-pubout","-out",path/(role+".pub"))
    publish(path/"authority.json",dict(active=True,revoked=[],actions=["repo.read","offline.check","workspace.write"],
            standards={},reviewer="local-rehearsal",implementer="local-rehearsal"))
    return {"trust":"local-rehearsal"}

def authority():
    record=load(inside(root(),"authority.json"))
    if record["active"] is not True:
        raise PermissionError("inactive authority")
    return record

def envelope(body,role,signature=None):
    require(role in ROLES,"unknown role")
    pub=inside(root(),role+".pub")
    with tempfile.TemporaryDirectory() as d:
        message=Path(d,"message")
        message.write_text(digest({"role":role,"body":body}))
        args=["pkeyutl","-rawin","-in",message]
        if signature is None:
            raw=ssl(*args,"-sign","-inkey",inside(root(),role+".key"))
            return dict(body=body,role=role,signature=raw.hex())
        file=Path(d,"signature")
        require(len(signature)==128,"signature length")
        file.write_bytes(bytes.fromhex(signature))
        try:
            ssl(*args,"-verify","-pubin","-inkey",pub,"-sigfile",file)
        except subprocess.CalledProcessError as exc:
            raise PermissionError("invalid signature") from exc
        return body

def open_signed(record,role):
    require(set(record)=={"role","body","signature"} and record["role"]==role,"issuer")
    return envelope(record["body"],role,record["signature"])
