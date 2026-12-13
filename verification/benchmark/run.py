from jah.benchmark import sample,compare
from jah.contracts import digest,load,ROOT
import json,random,time
p=load(ROOT/"verification/benchmark/plan.json")
rng=random.Random(p["seed"])
fixture=[rng.randrange(10000) for _ in range(256)]
def unit():
    return digest(fixture)
def slow():
    time.sleep(.001)
    return unit()
print(json.dumps(dict(plan=p,digest=digest(p),input=digest(fixture))))
runs=[sample(p,fn) for fn in (unit,unit,slow)]
print(json.dumps(runs))
outcomes=[compare(p,runs[0],test) for test in runs[1:]]
print(outcomes)
assert outcomes==["within","regression"]
