"""Advisory local and independent checks. Only the original verdict decides L3."""
from copy import deepcopy
import os
from pathlib import Path
import re
import secrets
import socket

from . import ROOT, VERSION
from .contracts import MAX, canonical, digest, load, now, parse, publish, require, sha, utc
from .preflight import check
from .qc import batch
from .release import release_hash
from .verdict import decide


def _exact(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "unexpected record fields")


def _label(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value),
            "use a short reviewer or author identifier")
    return value.casefold()


def _pin(body):
    return sha(canonical(body) + b"\n")


def _read(path, pin):
    path = Path(path)
    require(path.is_file() and not path.is_symlink(), "a regular request or result is required")
    with path.open("rb") as stream:
        raw = stream.read(MAX + 1)
    obj = parse(raw)
    require(sha(raw) == pin and raw == canonical(obj) + b"\n",
            "record differs from pinned bytes")
    return obj


def _samples():
    return {key: load(ROOT / "examples" / (key + ".json")) for key in ("task", "qc", "qc-invalid")}


def _suite():
    """Fixed offline cases with explicit expectations. No scripts from the request."""
    samples = _samples()
    task, qc = samples["task"], samples["qc"]
    duplicate = deepcopy(qc)
    duplicate["episodes"][0]["streams"]["rgb"]["indices"] = [0, 0, 2]
    skew = deepcopy(qc)
    skew["episodes"][0]["streams"]["rgb"]["timestamps"] = [0, 10, 29]
    rows = []

    def case(name, expected, actual):
        rows.append(dict(case=name, expected=expected, observed=actual,
                         matches=canonical(expected) == canonical(actual)))

    for name, update, expected in [
        ("plan", {}, "allow"), ("hardware", {"environment": "hardware"}, "deny"),
        ("unclassified", {"type": "unknown"}, "needs_input"),
    ]:
        plan = check(task | update)
        case(name, [expected, False, True],
             [plan["decision"], plan["executed"], plan["independent_review_required"]])
    for name, data, reasons in [
        ("valid", qc, []), ("boolean-index", samples["qc-invalid"], ["rgb.index"]),
        ("duplicate-index", duplicate, ["rgb.index"]), ("clock-skew", skew, ["rgb.clock"]),
    ]:
        result = batch(data, qc["digest"])
        case(name, ["rejected" if reasons else "metadata-pass", reasons, False, False],
             [result["status"], result["episodes"][0]["reasons"],
              result["training_authorized"], result["media_verified"]])
    try:
        batch(qc, "0" * 64)
    except ValueError as error:
        case("standard-drift", "independent standard pin mismatch", str(error))
    else:
        case("standard-drift", "refused", "allowed")
    return dict(cases=rows), "passed" if all(r["matches"] for r in rows) else "rejected"


def subject(*, suite=False, task=None, candidate=None, input=None, standard_pin=None):
    require(sum([bool(suite), task is not None, input is not None]) == 1,
            "choose one of --suite, --task or --input")
    require(candidate is None or task is not None, "--candidate requires --task")
    require(standard_pin is None or input is not None, "--standard-pin requires --input")
    if suite:
        return dict(kind="suite", samples=digest(_samples()))
    if task is not None:
        return dict(kind="preflight", task=load(task), candidate=candidate)
    return dict(kind="metadata", data=load(input), standard_pin=standard_pin)


def _shareable(data):
    # Never copy arbitrary extra metadata into a portable review request.
    _exact(data, "standard digest episodes")
    _exact(data["standard"], "unit transform calibration clock period skew streams sources")
    for episode in data["episodes"]:
        if episode["source"] not in ("constructed", "synthetic"):
            raise PermissionError("real data outside L2 sharing scope")
        _exact(episode, "id source authorized sha256 group split length unit transform calibration "
                        "complete sample_review action start streams")
        for channel in episode["streams"].values():
            _exact(channel, "authorized indices timestamps clock shape")


def _run(spec, repo, *, sharing=False):
    kind = spec["kind"]
    if kind == "suite":
        _exact(spec, "kind samples")
        require(spec["samples"] == digest(_samples()), "suite inputs changed")
        return _suite()
    if kind == "metadata":
        _exact(spec, "kind data standard_pin")
        data = spec["data"]
        if sharing:
            _shareable(data)
        result = batch(data, spec["standard_pin"])
        return result, "passed" if result["status"] == "metadata-pass" else "rejected"
    require(kind == "preflight", "unknown check scope")
    _exact(spec, "kind task candidate")
    if sharing and spec["task"].get("data_class") == "real":
        raise PermissionError("real data outside L2 sharing scope")
    result = check(spec["task"], repo, spec["candidate"])
    return result, {"allow": "passed", "deny": "rejected", "needs_input": "blocked"}[result["decision"]]


def local(spec, repo="."):
    observations, status = _run(spec, repo)
    return dict(level="L1", scope=spec["kind"], version=VERSION, bundle=release_hash(),
                input_digest=digest(spec), observations=observations, status=status,
                formal_verdict=False, release_authorized=False)


def environment(nonce, *, reviewer=False):
    """Reject obvious co-location. These observations cannot attest to human identity."""
    if reviewer:
        caps = next((line.split()[1] for line in Path("/proc/self/status").read_text().splitlines()
                     if line.startswith("CapEff:")), None)
        if (os.geteuid() == 0 or caps is None or int(caps, 16)
                or {name for _, name in socket.if_nameindex()} != {"lo"}):
            raise PermissionError("L2 requires an unprivileged offline environment (loopback only)")
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    tree = ROOT.stat()
    return dict(workspace=digest([nonce, boot, tree.st_dev, tree.st_ino]),
                network=digest([nonce, boot, os.readlink("/proc/self/ns/net")]))


def _separate(author, peer):
    for env in (author, peer):
        _exact(env, "workspace network")
        for value in env.values():
            require(re.fullmatch("[0-9a-f]{64}", value), "invalid environment marker")
    if any(author[k] == peer[k] for k in author):
        raise PermissionError("use a separate installation and network namespace")


def prepare(spec, author, out, repo="."):
    """Create a detached request without sharing the developer's check results."""
    _label(author)
    _run(spec, repo, sharing=True)
    nonce = secrets.token_hex(16)
    req = dict(kind="jah-l2-request-v1", id=nonce, level="L2", author=author,
               version=VERSION, bundle=release_hash(), origin=environment(nonce), subject=spec)
    require(len(canonical(req)) < MAX, "oversized request")
    publish(out, req)
    return dict(level="L2", status="prepared", request_pin=_pin(req), scope=spec["kind"],
                formal_verdict=False, release_authorized=False)


def _request(path, pin):
    req = _read(path, pin)
    _exact(req, "kind id level author version bundle origin subject")
    require(req["level"] == "L2" and req["kind"] == "jah-l2-request-v1"
            and re.fullmatch("[0-9a-f]{32}", req["id"]), "not an L2 request")
    _label(req["author"])
    require(req["version"] == VERSION and req["bundle"] == release_hash(), "JAH build mismatch")
    return req


def _observation(req, reviewer, peer, started, ended, data, status):
    if _label(req["author"]) == _label(reviewer):
        raise PermissionError("reviewer must differ from author")
    _separate(req["origin"], peer)
    require(utc(started) and utc(ended) and started <= ended, "invalid replay interval")
    return dict(kind="jah-l2-observation-v1", level="L2", version=VERSION, bundle=req["bundle"],
                request_pin=_pin(req), reviewer=reviewer, identity="declared", environment=peer,
                started=started, ended=ended, scope=req["subject"]["kind"], status=status,
                observations=data, formal_verdict=False, release_authorized=False)


def replay(request, pin, reviewer, out, repo="."):
    req = _request(request, pin)
    if _label(reviewer) == _label(req["author"]):
        raise PermissionError("reviewer must differ from author")
    peer = environment(req["id"], reviewer=True)
    _separate(req["origin"], peer)
    start = now()
    data, status = _run(req["subject"], repo, sharing=True)
    require(peer == environment(req["id"], reviewer=True) and req["bundle"] == release_hash(),
            "review environment changed")
    result = _observation(req, reviewer, peer, start, now(), data, status)
    require(len(canonical(result)) < MAX, "oversized observation")
    publish(out, result)
    return dict(level="L2", status=status, result_pin=_pin(result), identity="declared",
                scope=result["scope"], formal_verdict=False, release_authorized=False)


def compare(request, pin, result, result_pin, repo="."):
    """Check both external digests and recompute every observable; never issue a verdict."""
    req = _request(request, pin)
    record = _read(result, result_pin)
    data, status = _run(req["subject"], repo, sharing=True)
    expected = _observation(req, record["reviewer"], record["environment"],
                            record["started"], record["ended"], data, status)
    require(canonical(expected) == canonical(record), "inconsistent L2 observation")
    return dict(level="L2", scope=record["scope"], reviewer=record["reviewer"], status=status,
                identity="declared", consistency="matched", request_pin=pin, result_pin=result_pin,
                formal_verdict=False, release_authorized=False)


def formal(repo, freeze, candidate, bundle, replay_path, review):
    native = decide(repo, load(freeze), candidate, bundle, replay_path, review)
    return dict(level="L3", scope="verdict", status=native["status"], verdict=native,
                formal_verdict=native["status"] == "accepted", release_authorized=False)
