"""Pure monitor of constructed telemetry. No actuation interface."""
from .contracts import require
from . import VERSION

FLAGS={"stop","interlock","within_limit","watchdog","connected","ack","restart"}
NUMBERS={"seq","sample","now","cycle","command"}
def monitor(frames,plan):
    require(plan["mode"]=="simulation" and frames,"simulation traces only")
    for name in ("max_age","period","jitter"):
        require(type(plan[name]) is int and plan[name]>0,"timing assumption")
    trace=[]
    previous=None
    latch=False
    for f in frames:
        require(set(f)==FLAGS|NUMBERS|{"clock","mode","stages"} and
                all(type(f[k]) is bool for k in FLAGS) and
                all(type(f[k]) is int and f[k]>=0 for k in NUMBERS),"trace format")
        stages=["requested","sent","received","accepted","observed"]
        require(f["stages"]==stages[:len(f["stages"])],"impossible lifecycle")
        reasons=[]
        if f["stop"]:
            reasons.append("stop-priority")
        if not all(f[k] for k in FLAGS-{"restart","stop"}) or f["restart"]:
            reasons.append("interlock-or-loss")
        if f["clock"]!="monotonic" or not 0<=f["now"]-f["sample"]<=plan["max_age"]:
            reasons.append("feedback")
        if abs(f["cycle"]-plan["period"])>plan["jitter"] or f["mode"]!="offline":
            reasons.append("period-or-mode")
        if previous and (f["now"]<=previous["now"] or f["seq"]!=previous["seq"]+1 or
                         f["command"]<=previous["command"]):
            reasons.append("sequence")
        latch=latch or bool(reasons)
        trace.append(dict(state="inhibited" if latch else "observed",reasons=reasons,
                         stages=f["stages"],physical_confirmation=False))
        previous=f
    return dict(mode="simulation",version=VERSION,assumptions=plan,trace=trace,hardware_verified=False)
