"""Policy intersects explicit host grants with the local release ceiling."""
import json
from . import ROOT

def config(file):
    return json.loads((ROOT / file).read_text())

CAPS = config("policies/capabilities.yaml")
RULES = config("policies/rules.yaml")
PROFILES = {p.stem:config(p.relative_to(ROOT))["allow"] for p in (ROOT/"profiles").glob("*.yaml")}

def allowed(profile, requested, host, restrictions=None):
    ceiling = set(PROFILES.get(profile, ())) & set(CAPS["permit"])
    denied = set(CAPS["deny"])
    if restrictions is not None:
        if not set(restrictions) <= ceiling:
            raise PermissionError("repository cannot broaden profile")
        ceiling &= set(restrictions)
    return sorted((ceiling & set(host) & set(requested)) - denied)

def authorize(requested, profile, binding, grant, principal, now, revoked, *, active, restrictions=None):
    """principal and revocations come from host, never the task."""
    if not active or not grant or not principal or not binding or revoked is None:
        raise PermissionError("missing authority")
    if (grant["issuer"] != principal or grant["scope"] != binding or
        grant["id"] in revoked or not grant["start"] <= now < grant["end"] or
        set(requested) & set(grant["deny"]) or not requested or
        set(allowed(profile,requested,grant["actions"],restrictions)) != set(requested)):
        raise PermissionError("denied or expired")
    return sorted(set(requested))
