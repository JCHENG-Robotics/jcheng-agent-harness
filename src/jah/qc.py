"""Read-only QC of normalized metadata. No decoding, physical claims or approval."""
from collections import Counter, defaultdict
from pathlib import Path
import re

from .contracts import MAX, digest, parse, require


def shape_ok(shape):
    return (isinstance(shape, list) and bool(shape)
            and all(type(n) is int and n > 0 for n in shape))


def _standard(spec):
    streams = spec["streams"]
    require(isinstance(streams, dict) and streams and set(streams) <= {"rgb", "depth", "ir", "imu"}
            and all(shape_ok(s) for s in streams.values()), "invalid stream standard")
    require(type(spec["period"]) is int and spec["period"] > 0
            and type(spec["skew"]) is int and spec["skew"] >= 0
            and all(isinstance(spec[k], str) and spec[k].strip()
                    for k in ("clock", "unit", "calibration", "transform")),
            "invalid timing or geometry standard")


def _coverage(standard):
    sources = standard["sources"]
    require(isinstance(sources, dict) and sources, "invalid sources")
    if "partitions" in standard:
        require(isinstance(standard["partitions"], dict) and set(standard["partitions"]) == set(sources),
                "partition coverage")
    # A source ledger can contain an episode ID. An adapter can additionally bind
    # hashes of the payload without that ID, so a renamed copy remains detectable.
    if "content_sha256" in standard:
        content = standard["content_sha256"]
        require(isinstance(content, dict) and set(content) == set(sources)
                and all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in content.values()),
                "invalid content digest coverage")


def _identity(e, standard):
    require(all(isinstance(e[k], str) and e[k].strip() and e[k] == e[k].strip()
                for k in ("id", "group")) and type(e["start"]) is int and e["start"] >= 0
            and isinstance(e["streams"], dict), "invalid episode metadata")
    require(e["source"] in ("synthetic", "constructed", "real") and e["authorized"] is True,
            "unknown source or rights")
    require(e["split"] in ("train", "dev", "validation", "test"), "unbound collection")
    require(isinstance(e["sha256"], str) and re.fullmatch("[a-f0-9]{64}", e["sha256"])
            and e["sha256"] == standard["sources"].get(e["id"]), "source changed")
    require(e.get("source_split", e["split"]) == e["split"], "conflicting source split")
    if "partitions" in standard:
        require(standard["partitions"].get(e["id"]) == dict(group=e["group"], split=e["split"]),
                "collection group or source split changed")
    require(all(s["authorized"] is True for s in e["streams"].values()), "channel rights")


def _inspect(e, spec):
    """Separate observed violations from evidence that was never supplied."""
    failed, unknown = [], []
    complete = e.get("complete")
    if complete is False:
        failed.append("incomplete")
    elif complete is None:
        unknown.append("unverified-completion")
    elif complete is not True:
        failed.append("invalid-completion")
    review = e.get("sample_review")
    if review in ("fail", "failed", "reject", "rejected"):
        failed.append("review-failed")
    elif review != "pass":
        unknown.append("unverified-review")
    if e["unit"] != spec["unit"] or e["transform"] != spec["transform"]:
        failed.append("geometry")
    if e.get("calibration") in (None, "", "unknown", "unverified"):
        unknown.append("unverified-calibration")
    elif e["calibration"] != spec["calibration"]:
        failed.append("calibration")
    if e.get("action") not in ("accepted", "measured"):
        unknown.append("unconfirmed-action")
    if set(e["streams"]) != set(spec["streams"]):
        failed.append("stream-set")
    for channel, shape in spec["streams"].items():
        if channel not in e["streams"]:
            continue
        stream = e["streams"][channel]
        frames, times = stream["indices"], stream["timestamps"]
        require(isinstance(times, list) and isinstance(frames, list), "invalid sample arrays")
        if (type(e["length"]) is not int or e["length"] <= 0 or len(frames) != e["length"]
                or any(type(i) is not int or i != j for j, i in enumerate(frames))):
            failed.append(channel + ".index")
        if not shape_ok(stream["shape"]) or stream["shape"] != shape:
            failed.append(channel + ".resolution")
        if stream["clock"] != spec["clock"] or len(times) != len(frames) or any(
                type(t) is not int or t < 0 or (i and t <= times[i-1])
                or abs(t - e["start"] - i * spec["period"]) > spec["skew"] for i, t in enumerate(times)):
            failed.append(channel + ".clock")
    return failed, unknown


def _row(e):
    action = e.get("action")
    return dict(id=e["id"], source=e["source"], sha256=e["sha256"], length=e["length"],
                group=e["group"], split=e["split"], failures=[], unverified=[],
                action=action if action in ("accepted", "measured") else "unknown")


def _finish(rows, standard, expected, manifest, *, visual, complete_batch):
    """Count each episode once, including every member of a conflicting set."""
    hashes = Counter(r["sha256"] for r in rows)
    content = standard.get("content_sha256")
    payloads = Counter()
    if content:
        for r in rows:
            r["content_sha256"] = content[r["id"]]
            payloads[r["content_sha256"]] += 1
    groups = defaultdict(set)
    splits = Counter(r["split"] for r in rows)
    for r in rows:
        groups[r["group"]].add(r["split"])
    failed, unknown = Counter(), Counter()
    queue = []
    for r in rows:
        if len(groups[r["group"]]) > 1:
            r["failures"].append("group-leakage")
        if hashes[r["sha256"]] > 1 or payloads[r.get("content_sha256")] > 1:
            r["failures"].append("duplicate-content")
        failed.update(r["failures"])
        unknown.update(r["unverified"])
        r["reasons"] = r["failures"] + r["unverified"]
        r["status"] = "quarantine" if r["reasons"] else "metadata-pass"
        r["quality"] = "FAILED" if r["failures"] else "UNVERIFIED" if r["unverified"] else "VERIFIED"
        # Preserve the legacy fixture hint without granting eligibility to real inputs.
        r["eligible_for_training_review"] = (complete_batch and not r["reasons"]
                                              and r["source"] != "real" and r["split"] == "dev")
        if r["reasons"]:
            queue.append(r["id"])

    def check(reason, applicable):
        if failed[reason]:
            return "FAILED"
        if not complete_batch:
            return "UNVERIFIED"
        return "VERIFIED" if applicable else "NOT_APPLICABLE"

    summary = dict(splits=dict(splits), groups=len(groups), complete_batch=complete_batch,
                   verified=len(rows) - len(queue), failed=sum(bool(r["failures"]) for r in rows),
                   unverified=sum(bool(r["unverified"]) for r in rows),
                   both=sum(bool(r["failures"] and r["unverified"]) for r in rows),
                   failure_reasons=dict(failed), unverified_reasons=dict(unknown),
                   duplicate_basis=["sha256", "content_sha256"] if content else ["sha256"],
                   duplicate_content=check("duplicate-content", len(rows) > 1),
                   group_leakage=check("group-leakage", len(splits) > 1),
                   media="UNVERIFIED" if visual else "NOT_APPLICABLE",
                   disposition="QUARANTINED" if queue else "METADATA_ONLY")
    return dict(kind="jah-metadata-qc-v2", episodes=rows, quarantine=queue, manual_review=queue,
                standard=expected, manifest=manifest, derived=digest([expected, rows]), summary=summary,
                media_verified=False, training_authorized=False, formal_verdict=False, release_authorized=False)


def audit(episodes, standard, expected):
    require(isinstance(episodes, list) and episodes and digest(standard) == expected,
            "missing data or standard drift")
    require("views" not in standard, "view manifest requires --records")
    _standard(standard)
    _coverage(standard)
    rows, seen = [], set()
    for e in episodes:
        _identity(e, standard)
        require(e["id"] not in seen, "duplicate episode")
        seen.add(e["id"])
        row = _row(e)
        row["failures"], row["unverified"] = _inspect(e, standard)
        rows.append(row)
    return _finish(rows, standard, expected, digest(episodes), visual=bool(set(standard["streams"]) - {"imu"}),
                   complete_batch=seen == set(standard["sources"]))


def _report(result, request, pin):
    require(result["summary"]["complete_batch"], "incomplete batch")
    context = request.get("context")
    require(context is None or (isinstance(context, str) and re.fullmatch(r"[\w.-]{1,64}", context)),
            "invalid observation context")
    return dict(result, status="rejected" if result["quarantine"] else "metadata-pass",
                scope="offline-metadata", external_pin=pin is not None, context=context,
                total=len(result["episodes"]), quarantined=len(result["quarantine"]))


def batch(request, pin=None):
    """Check every ID in a single normalized metadata document."""
    require("episodes" in request, "expected episodes or a view manifest with --records")
    if pin is not None:
        require(pin == request["digest"], "independent standard pin mismatch")
    return _report(audit(request["episodes"], request["standard"], request["digest"]), request, pin)


def view_batch(request, records, pin=None):
    """Stream bounded view records, retaining only diagnostics and hashes between rows."""
    require(set(request) <= {"standard", "digest", "context"}, "unexpected manifest fields")
    standard, expected = request["standard"], request["digest"]
    if pin is not None:
        require(pin == expected, "independent standard pin mismatch")
    require(digest(standard) == expected, "standard drift")
    require(set(standard) - {"content_sha256"} == {"sources", "partitions", "views"}, "invalid view standard")
    _coverage(standard)
    sources, views = standard["sources"], standard["views"]
    require(isinstance(views, dict) and views, "invalid batch coverage")
    for name, spec in views.items():
        require(re.fullmatch(r"[\w.-]{1,64}", name)
                and not ({"sources", "partitions", "content_sha256"} & set(spec)),
                "invalid view definition")
        _standard(spec)

    rows, bindings, hashes = {}, {}, {}
    for record in records:
        require(set(record) == {"view", "episode"} and record["view"] in views, "unexpected view")
        name, e = record["view"], record["episode"]
        _identity(e, standard)
        key = e["id"]
        # Bind the whole episode, not a camera-specific image digest.
        binding = digest([e["source"], e["start"], e["length"], e.get("action"),
                          e.get("complete"), e.get("sample_review")])
        if key not in rows:
            rows[key], bindings[key], hashes[key] = _row(e) | {"view_issues": {}}, binding, {}
        require(bindings[key] == binding, "conflicting episode metadata")
        require(name not in hashes[key], "duplicate episode view")
        hashes[key][name] = digest(e)
        failures, unknown = _inspect(e, views[name])
        if failures or unknown:
            rows[key]["view_issues"][name] = failures + unknown
        rows[key]["failures"].extend(failures)
        rows[key]["unverified"].extend(unknown)

    require(set(rows) == set(sources), "incomplete batch")
    for key, row in rows.items():
        require(set(hashes[key]) == set(views), "incomplete episode views")
        for field in ("failures", "unverified"):
            row[field] = sorted(set(row[field]))
    result = _finish([rows[k] for k in sorted(rows)], standard, expected, digest(hashes), complete_batch=True,
                     visual=any(set(s["streams"]) - {"imu"} for s in views.values()))
    result["summary"]["views"] = sorted(views)
    result["summary"]["view_records"] = len(rows) * len(views)
    return _report(result, request, pin)


def read_views(path):
    """Read one strict JSON record per line, without lifting the document limit."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError("missing view records")
    require(path.is_file() and not path.is_symlink(), "unsafe view records")
    with path.open("rb") as stream:
        while line := stream.readline(MAX + 1):
            require(len(line) <= MAX, "oversized view record")
            yield parse(line.decode("utf-8"))


def brief(result):
    """Compact human summary. --out retains the complete JSON queue."""
    summary = result["summary"]
    splits = "、".join(f"{k} {n}" for k, n in sorted(summary["splits"].items()))
    lines = [f"只读元数据检查  {result['total']} 回合 · {splits} · {summary['groups']} 个采集组"]
    if result["context"]:
        lines.append(f"观察环境  {result['context']}")
    if "view_records" in summary:
        lines.append(f"已核对 {summary['view_records']} 条视图记录，按回合计数。")
    lines.append(f"明确错误 {summary['failed']}，证据待确认 {summary['unverified']}，"
                 f"两者兼有 {summary['both']}，隔离 {result['quarantined']}。")
    reasons = {"unverified-review": "逐回合审核", "unverified-completion": "完成记录",
               "unverified-calibration": "标定记录", "unconfirmed-action": "动作确认",
               "incomplete": "回合不完整", "review-failed": "审核未通过", "calibration": "标定 ID 不符",
               "group-leakage": "采集组跨分区", "duplicate-content": "重复摘要"}
    for label, key in (("错误", "failure_reasons"), ("待确认", "unverified_reasons")):
        counts = summary[key]
        if counts:
            lines.append(label + "  " + "、".join(f"{reasons.get(k, k)} × {n}" for k, n in sorted(counts.items())))
    labels = {"VERIFIED": "未发现", "FAILED": "已发现", "UNVERIFIED": "范围不全", "NOT_APPLICABLE": "不适用"}
    lines.append(f"回合摘要重复 {labels[summary['duplicate_content']]} · 跨分区组泄漏 {labels[summary['group_leakage']]}")
    if len(summary["splits"]) == 1:
        lines.append("本批仅有一个分区，无法评估跨分区泄漏。")
    if not result["external_pin"]:
        lines.append("未提供外部标准摘要，仅核对输入内部一致性。")
    lines.append("未核验媒体或物理时钟，未授权训练、正式验收或发布。")
    return "\n".join(lines)
