"""Evidence-backed proposals with restricted fields and explicit human promotion."""
from .contracts import require,inside,sha,digest,now,utc,publish
from .trust import authority,protected,open_signed
import re

def check(note,root):
    require(set(note)=={"event","scope","owner","evidence","sha256","verified","expires","invalid_if","regression"},
            "unapproved fields")
    for k in ("event","scope","owner","invalid_if","regression"):
        require(re.fullmatch("[a-z0-9_.-]{1,80}",note[k]) and not
                re.search("token|secret|password|bearer",note[k]),"sensitive field")
    require(utc(note["verified"]) and utc(note["expires"]) and
            note["verified"]<=now()<note["expires"],"stale evidence")
    proof=inside(root,note["evidence"])
    require(proof.is_file() and sha(proof.read_bytes())==note["sha256"],"missing evidence")
    return digest(note)

def promote(note,root,approval,destination):
    key=check(note,root)
    host=authority()
    if not protected() or key in host["revoked"]:
        raise PermissionError("human review required")
    receipt=open_signed(approval,"owner")
    require(receipt=={"approved":key,"reviewer":host["human_owner"]},"approval mismatch")
    publish(inside(destination,key+".json"),{"proposal":note,"approval":approval})
