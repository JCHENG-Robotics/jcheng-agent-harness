"""Evaluate a *previously authenticated* provider response against protected expectations."""
from .contracts import require,utc

def evaluate(claim,expected,at):
    require(utc(at) and utc(claim["expires"]) and utc(claim["issued"]),"invalid time")
    for field in ("repository","head","workflow_digest","app_id","freeze","attempt","protected_ref","bundle"):
        if not expected.get(field) or claim.get(field)!=expected[field]:
            raise PermissionError("wrong "+field)
    if (claim["event"]!="trusted-verification" or claim["conclusion"]!="success" or
        not claim["issued"]<=at<claim["expires"] or claim["cancelled"] is not False or
        claim["independent_verdict"]!="accepted"):
        raise PermissionError("untrusted or incomplete result")
    return {"binding":"matched","release_authorized":False}
