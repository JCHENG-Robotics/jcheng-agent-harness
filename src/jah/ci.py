"""Evaluate a *previously authenticated* provider response against protected expectations."""
from .contracts import require,utc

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
