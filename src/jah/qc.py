"""Read-only, per-episode audit of normalized metadata. No training authorization."""
from collections import Counter,defaultdict
import re
from .contracts import require,digest

def shape_ok(shape):
    return (isinstance(shape,list) and bool(shape)
            and all(type(n) is int and n>0 for n in shape))

def audit(episodes,standard,expected):
    require(episodes and digest(standard)==expected,"missing data or standard drift")
    require(isinstance(episodes,list) and isinstance(standard["streams"],dict) and
            bool(standard["streams"]) and set(standard["streams"]) <= {"rgb","depth","ir","imu"}
            and all(shape_ok(v) for v in standard["streams"].values()),"invalid stream standard")
    require(type(standard["period"]) is int and standard["period"]>0 and
            type(standard["skew"]) is int and standard["skew"]>=0 and
            all(isinstance(standard[k],str) and standard[k].strip()
                for k in ("clock","unit","calibration","transform")),"invalid timing or geometry standard")
    require(len({e["id"] for e in episodes})==len(episodes),"duplicate episode")
    splits=defaultdict(set)
    duplicates=Counter(e["sha256"] for e in episodes)
    for e in episodes:
        require(all(isinstance(e[k],str) and e[k].strip() for k in ("id","group"))
                and type(e["start"]) is int and e["start"]>=0 and
                isinstance(e["streams"],dict),"invalid episode metadata")
        require(e["source"] in ("synthetic","constructed","real") and e["authorized"] is True,
                "unknown source or rights")
        require(e["split"] in ("dev","validation","test") and e["group"],"unbound collection")
        require(re.fullmatch("[a-f0-9]{64}",e["sha256"]) and
                e["sha256"]==standard["sources"][e["id"]],"source changed")
        splits[e["group"]].add(e["split"])
    results=[]
    for e in episodes:
        reasons=[]
        if len(splits[e["group"]])!=1:
            reasons.append("group-leakage")
        if duplicates[e["sha256"]]>1:
            reasons.append("duplicate-content")
        if e["complete"] is not True or e["sample_review"]!="pass":
            reasons.append("completion-or-review")
        if e["unit"]!=standard["unit"] or e["transform"]!=standard["transform"]:
            reasons.append("geometry")
        if not e.get("calibration") or e["calibration"]!=standard["calibration"]:
            reasons.append("calibration")
        action=e.get("action","unknown")
        if action not in ("accepted","measured"):
            reasons.append("unconfirmed-action")
            action="unknown"
        if set(e["streams"])!=set(standard["streams"]):
            reasons.append("stream-set")
        for channel,shape in standard["streams"].items():
            if channel not in e["streams"]:
                continue
            require(channel in ("rgb","depth","ir","imu"),"unknown sensor")
            stream=e["streams"][channel]
            require(stream["authorized"] is True,"channel rights")
            frames=stream["indices"]
            times=stream["timestamps"]
            require(isinstance(times,list) and isinstance(frames,list),"invalid sample arrays")
            if (type(e["length"]) is not int or e["length"]<=0 or len(frames)!=e["length"] or
                any(type(i) is not int or i!=j for j,i in enumerate(frames))):
                reasons.append(channel+".index")
            if not shape_ok(stream["shape"]) or stream["shape"]!=shape:
                reasons.append(channel+".resolution")
            if stream["clock"]!=standard["clock"] or len(times)!=len(frames) or any(
                type(t) is not int or t<0 or (i and t<=times[i-1]) or
                abs(t-e["start"]-i*standard["period"])>standard["skew"] for i,t in enumerate(times)):
                reasons.append(channel+".clock")
        results.append(dict(id=e["id"],source=e["source"],sha256=e["sha256"],length=e["length"],
                      group=e["group"],split=e["split"],action=action,reasons=reasons,
                      status="quarantine" if reasons else "metadata-pass",
                      eligible_for_training_review=not reasons and e["split"]=="dev"))
    queue=[r["id"] for r in results if r["reasons"]]
    return dict(episodes=results,quarantine=queue,manual_review=queue,standard=expected,
                manifest=digest(episodes),derived=digest([expected,results]),media_verified=False)


def batch(request, pin=None):
    """An all-episodes metadata check with a non-zero exit for quarantined rows."""
    standard = request["standard"]
    expected = request["digest"]
    if pin is not None:
        require(pin == expected, "independent standard pin mismatch")
    episodes = request["episodes"]
    result = audit(episodes, standard, expected)
    require({row["id"] for row in episodes} == set(standard["sources"]), "incomplete batch")
    return dict(result, status="rejected" if result["quarantine"] else "metadata-pass",
                scope="offline-metadata", external_pin=pin is not None,
                total=len(episodes), quarantined=len(result["quarantine"]),
                training_authorized=False)
