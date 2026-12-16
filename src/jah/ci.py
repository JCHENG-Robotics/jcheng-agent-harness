"""Check an externally attested CI result against the protected provider configuration."""
import hashlib
import re
from pathlib import Path

from . import VERSION
from .contracts import digest, load, now, require, utc
from .trust import authority, distinct_signers, open_signed, protected, root


def verify(candidate, claim_path, bundle):
    """Run from the trusted verifier installation, without executing the candidate."""
    if not protected():
        raise PermissionError("protected CI authority required")
    distinct_signers(root())
    host = authority()
    expected = host.get("ci")
    if not isinstance(expected, dict) or not expected:
        raise PermissionError("missing protected CI binding")
    if not re.fullmatch("[0-9a-f]{40}", candidate) or expected.get("head") != candidate:
        raise PermissionError("stale CI candidate")
    claim = open_signed(load(claim_path), "verifier")
    if digest(claim) in host["revoked"]:
        raise PermissionError("revoked CI result")
    require(claim.get("kind") == "jah-ci-v1", "wrong CI record type")
    require(claim.get("version") == VERSION == expected.get("version"), "CI version mismatch")
    run_id = expected.get("run_id")
    require(type(run_id) is int and run_id > 0 and type(claim.get("run_id")) is int
            and claim["run_id"] == run_id, "CI run mismatch")
    for field in ("workflow_digest", "freeze", "bundle"):
        require(re.fullmatch("[0-9a-f]{64}", expected[field]), "invalid CI digest")
    artifact = Path(bundle)
    require(artifact.is_file() and not artifact.is_symlink(), "expected a regular archive")
    with artifact.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    require(actual == expected["bundle"], "CI archive mismatch")
    result = evaluate(claim, expected, now())
    return result | dict(candidate=candidate, run_id=run_id, bundle=actual)


def evaluate(claim,expected,at):
    require(utc(at) and utc(claim["expires"]) and utc(claim["issued"]),"invalid time")
    for field in ("repository","head","workflow_digest","app_id","freeze","attempt","protected_ref","bundle"):
        kind=int if field in ("attempt","app_id") else str
        if (type(expected.get(field)) is not kind or not expected[field] or
                (kind is int and expected[field]<1) or type(claim.get(field)) is not kind or
                claim[field]!=expected[field]):
            raise PermissionError("wrong "+field)
    if (claim["event"]!="trusted-verification" or claim["conclusion"]!="success" or
        not claim["issued"]<=at<claim["expires"] or claim["cancelled"] is not False or
        claim["independent_verdict"]!="accepted"):
        raise PermissionError("untrusted or incomplete result")
    return {"binding":"matched","release_authorized":False}
