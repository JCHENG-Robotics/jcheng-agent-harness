"""Advisory local and independent checks. Only the original verdict decides L3."""
from copy import deepcopy
import os
from pathlib import Path
import re
import secrets
import platform
from datetime import datetime, timedelta
from .isolation import check_offline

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


def _suite(samples):
    """Fixed offline cases with explicit expectations. No scripts from the request."""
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
        samples = _samples()
        require(spec["samples"] == digest(samples), "suite inputs changed")
        return _suite(samples)
    if kind == "metadata":
        _exact(spec, "kind data standard_pin")
        data = spec["data"]
        if sharing:
            _shareable(data)
        result = batch(data, spec["standard_pin"])
        return result, "passed" if result["status"] == "metadata-pass" else "rejected"
    require(kind == "preflight", "unknown check scope")
    _exact(spec, "kind task candidate")
    if sharing and spec["task"].get("data_class") not in ("synthetic", "constructed"):
        raise PermissionError("L2 requires an explicit synthetic or constructed data class")
    result = check(spec["task"], repo, spec["candidate"])
    if sharing and result["decision"] != "allow":
        raise PermissionError("task is not approved for L2 sharing")
    return result, {"allow": "passed", "deny": "rejected", "needs_input": "blocked"}[result["decision"]]


def local(spec, repo="."):
    observations, status = _run(spec, repo)
    return dict(level="L1", scope=spec["kind"], version=VERSION, bundle=release_hash(),
                input_digest=digest(spec), observations=observations, status=status,
                formal_verdict=False, release_authorized=False)


def environment(nonce, *, reviewer=False):
    """Reject obvious co-location. These observations cannot attest to human identity."""
    if reviewer:
        check_offline()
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


def _commit():
    path = ROOT / "SOURCE_COMMIT"
    if not path.is_file():
        return None
    value = path.read_text().strip()
    require(re.fullmatch("[a-f0-9]{40}", value), "invalid packaged source commit")
    return value


def _runtime():
    return dict(python=platform.python_version(), os=platform.system(),
                architecture=platform.machine(), implementation=platform.python_implementation(),
                lock_sha256=sha((ROOT / "requirements.lock").read_bytes()))


def _validate_runtime(runtime):
    """Check the offline kit's compatibility range, not the origin of the claim."""
    _exact(runtime, "python os architecture implementation lock_sha256")
    require(runtime["os"] == "Linux" and runtime["architecture"] == "x86_64"
            and runtime["implementation"] == "CPython"
            and isinstance(runtime["python"], str)
            and re.fullmatch(r"3[.]12[.](?:0|[1-9][0-9]*)", runtime["python"])
            and runtime["lock_sha256"] == sha((ROOT / "requirements.lock").read_bytes()),
            "invalid runtime for L2 kit (Linux x86_64, CPython 3.12.x, matching lock required)")


def _expiry(issued):
    try:
        return (datetime.fromisoformat(issued) + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except OverflowError as error:
        raise ValueError("invalid L2 issue time") from error


def prepare(spec, author, out, repo=".", *, expected_reviewer=None):
    """Create a detached request without sharing the developer's check results."""
    _label(author)
    if expected_reviewer is not None:
        require(_label(expected_reviewer) != _label(author), "reviewer must differ from author")
    _run(spec, repo, sharing=True)
    issued = now()
    nonce = secrets.token_hex(16)
    req = dict(kind="jah-l2-request-v2", id=nonce, level="L2", author=author,
               issued=issued, expires=_expiry(issued), expected_reviewer=expected_reviewer,
               source_commit=_commit(),
               version=VERSION, bundle=release_hash(), origin=environment(nonce), subject=spec)
    require(len(canonical(req)) < MAX, "oversized request")
    publish(out, req)
    return dict(level="L2", status="prepared", request_pin=_pin(req), scope=spec["kind"],
                formal_verdict=False, release_authorized=False)


def _request(path, pin):
    req = _read(path, pin)
    _exact(req, "kind id level author version bundle origin subject issued expires expected_reviewer source_commit")
    require(req["level"] == "L2" and req["kind"] == "jah-l2-request-v2"
            and re.fullmatch("[0-9a-f]{32}", req["id"]), "not an L2 request")
    _label(req["author"])
    if req["expected_reviewer"] is not None:
        _label(req["expected_reviewer"])
    require(utc(req["issued"]) and utc(req["expires"]) and
            req["expires"] == _expiry(req["issued"]), "invalid L2 request interval")
    require(req["version"] == VERSION and req["bundle"] == release_hash(), "JAH build mismatch")
    require(req["source_commit"] == _commit(),
            "L2 source commit mismatch. Use bin/jah installed from the original offline kit")
    return req


def _reviewer(req, reviewer):
    if _label(req["author"]) == _label(reviewer):
        raise PermissionError("reviewer must differ from author")
    if req["expected_reviewer"] is not None and _label(req["expected_reviewer"]) != _label(reviewer):
        raise PermissionError("reviewer does not match request")


def _observation(req, reviewer, peer, runtime, started, ended, data, status):
    _reviewer(req, reviewer)
    _separate(req["origin"], peer)
    _validate_runtime(runtime)
    require(utc(started) and utc(ended) and req["issued"] <= started <= ended < req["expires"]
            and ended <= now(), "invalid replay interval")
    return dict(kind="jah-l2-observation-v2", level="L2", version=VERSION, bundle=req["bundle"],
                request_pin=_pin(req), reviewer=reviewer, identity="declared", environment=peer,
                source_commit=req["source_commit"],
                runtime=runtime, identity_attested=False, environment_attested=False,
                started=started, ended=ended, scope=req["subject"]["kind"], status=status,
                observations=data, formal_verdict=False, release_authorized=False)


def replay(request, pin, reviewer, out, repo="."):
    req = _request(request, pin)
    _reviewer(req, reviewer)
    require(req["issued"] <= now() < req["expires"], "L2 request not current")
    peer = environment(req["id"], reviewer=True)
    _separate(req["origin"], peer)
    runtime = _runtime()
    _validate_runtime(runtime)
    start = now()
    data, status = _run(req["subject"], repo, sharing=True)
    require(peer == environment(req["id"], reviewer=True) and req["bundle"] == release_hash(),
            "review environment changed")
    result = _observation(req, reviewer, peer, runtime, start, now(), data, status)
    require(len(canonical(result)) < MAX, "oversized observation")
    publish(out, result)
    return dict(level="L2", status=status, result_pin=_pin(result), identity="declared",
                scope=result["scope"], identity_attested=False, environment_attested=False,
                runtime_attested=False, formal_verdict=False, release_authorized=False)


def compare(request, pin, result, result_pin, repo="."):
    """Check both external digests and recompute every observable; never issue a verdict."""
    req = _request(request, pin)
    record = _read(result, result_pin)
    require(type(record) is dict and record.get("kind") == "jah-l2-observation-v2"
            and record.get("level") == "L2" and record.get("version") == VERSION,
            "L2 result format or version mismatch; use the original JAH version")
    require(record.get("request_pin") == pin, "L2 result belongs to another request")
    require({"reviewer", "environment", "runtime", "started", "ended"} <= record.keys(),
            "missing L2 observation fields")
    _validate_runtime(record["runtime"])
    data, status = _run(req["subject"], repo, sharing=True)
    expected = _observation(req, record["reviewer"], record["environment"],
                            record["runtime"], record["started"], record["ended"], data, status)
    require(canonical(expected) == canonical(record), "inconsistent L2 observation")
    return dict(level="L2", scope=record["scope"], reviewer=record["reviewer"], status=status,
                identity_attested=False, environment_attested=False, runtime_attested=False,
                runtime=record["runtime"],
                identity="declared", consistency="matched", request_pin=pin, result_pin=result_pin,
                formal_verdict=False, release_authorized=False)


def formal(repo, freeze, candidate, bundle, replay_path, review):
    native = decide(repo, load(freeze), candidate, bundle, replay_path, review)
    return dict(level="L3", scope="verdict", status=native["status"], verdict=native,
                formal_verdict=native["status"] == "accepted", release_authorized=False)
