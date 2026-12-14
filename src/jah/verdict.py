"""An independent review requires replay evidence and a distinct protected issuer."""
from .contracts import validate,require,load,digest,now,publish
from .evidence import inspect,status
from .freeze import thaw
from .trust import protected,authority,root,envelope,open_signed,distinct_signers
from .runner import check_candidate
from . import VERSION

def review(bundle,replay,out=None,review_file=None):
    original=inspect(bundle)
    second=inspect(replay,"reviewer")
    for key in ("candidate","freeze_digest","results","changes"):
        require(original[key]==second[key],"replay disagrees")
    host=authority()
    if out is not None:
        doc=dict(schema_version="1.0",issuer=host["reviewer"],issued_at=now(),environment="separate-export",
            candidate_commit=original["candidate"],freeze_digest=original["freeze_digest"],
            manifest_digest=original["manifest_digest"],replay_digest=second["manifest_digest"],
            results=second["results"],findings=[],conclusion=second["checks"])
        publish(out,envelope(validate("review",doc),"reviewer"))
        return {"recorded":True,"protected":protected()}
    doc=validate("review",open_signed(load(review_file),"reviewer"))
    require(doc["candidate_commit"]==original["candidate"] and doc["freeze_digest"]==original["freeze_digest"]
        and doc["manifest_digest"]==original["manifest_digest"] and doc["replay_digest"]==second["manifest_digest"]
        and doc["results"]==second["results"] and doc["issuer"]==host["reviewer"] and
        max(original["issued_at"],second["issued_at"])<=doc["issued_at"]<=now(),"review mismatch")
    require(doc["conclusion"]!="accepted" or (second["checks"]=="accepted" and not
            any(f["severity"]=="blocking" for f in doc["findings"])),"review overclaims evidence")
    if host["implementer"]==doc["issuer"] or not protected():
        raise PermissionError("independent protected reviewer unavailable")
    distinct_signers(root())
    return doc

def decide(repo,record,candidate,bundle,replay,review_file):
    data=thaw(record)
    from .integration import check_binding
    check_binding(repo,data)
    evidence=inspect(bundle)
    require(evidence["candidate"]==candidate and evidence["freeze_digest"]==digest(data)
            and evidence["changes"]==check_candidate(repo,data["task"],candidate),"candidate mismatch")
    if evidence["checks"]!="accepted":
        return dict(status=evidence["checks"],candidate_commit=candidate,freeze_digest=digest(data),
                    results=evidence["results"],reason="prerequisite checks")
    doc=review(bundle,replay,review_file=review_file)
    if data["task"]["repository"]=="example/manifest-audit":
        raise PermissionError("synthetic rehearsal cannot issue protected verdict")
    thaw(record)
    conclusion=status(evidence["results"]+[{"status":doc["conclusion"]}])
    if any(f["severity"]=="blocking" for f in doc["findings"]):
        conclusion="rejected"
    return validate("verdict",dict(schema_version="1.0",candidate_commit=candidate,freeze_digest=digest(data),
             results=evidence["results"],evidence=evidence["manifest_digest"],review=digest(doc),
             status=conclusion,version=VERSION))
