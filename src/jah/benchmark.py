"""Internal CPU microbenchmark. All samples retained, nanoseconds."""
import os
import platform
import statistics
import time
from .contracts import digest,require

def environment():
    return dict(cpu=platform.machine(),kernel=platform.release(),python=platform.python_version(),
       affinity=sorted(os.sched_getaffinity(0)),gpu="unused",driver="unused",
       timer=time.get_clock_info("perf_counter").implementation)

def sample(plan,fn):
    for _ in range(plan["warmup"]):
        fn()
    values=[]
    for _ in range(plan["repeats"]):
        start=time.perf_counter_ns()
        for _ in range(plan["batch"]):
            fn()
        values.append(time.perf_counter_ns()-start)
    order=sorted(values)
    return dict(plan=digest(plan),environment=environment(),load_milli=[int(x*1000) for x in os.getloadavg()],
          samples=values,median=int(statistics.median(values)),p95=order[int(.95*(len(order)-1))],
          central90=[order[int(.05*len(order))],order[int(.95*len(order))]],excluded=[])

def compare(plan,base,test):
    require(plan["direction"]=="lower" and plan["repeats"]>=15 and plan["batch"]>0,"invalid plan")
    for run in (base,test):
        require(run["environment"]==base["environment"] and run["plan"]==digest(plan) and
                len(run["samples"])==plan["repeats"] and not run["excluded"] and
                all(type(x) is int and x>0 for x in run["samples"]),"unmatched run")
        center=int(statistics.median(run["samples"]))
        require(center==run["median"],"invalid median")
        dev=statistics.median(abs(x-center) for x in run["samples"])
        require(dev*100<=center*plan["max_mad_percent"],"noisy run")
    return "regression" if test["median"]*100>base["median"]*(100+plan["tolerance_percent"]) else "within"
