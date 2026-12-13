"""Runs inside the candidate namespace. All results remain untrusted."""
import json
from pathlib import Path
import sys

case=sys.argv[1]
sys.path.insert(0,"/work/src")

if Path("src/manifest.py").is_file():
    from manifest import valid
    observation=valid([0,0] if case=="duplicate" else [0,1])
    assert type(observation) is bool
    result="accepted" if observation else "invalid-index"
elif case=="pytest":
    import pytest
    import contextlib
    import io
    class Count:
        def __init__(self):
            self.passed=0
        def pytest_runtest_logreport(self,report):
            if report.when=="call" and report.passed:
                self.passed+=1
    count=Count()
    with contextlib.redirect_stdout(io.StringIO()):
        code=pytest.main(["-q","-p","no:cacheprovider","tests/test_validate.py"],plugins=[count])
    result="suite-pass" if code==0 and count.passed==20 else "suite-fail"
else:
    from jcheng_learning.synthetic import generate
    from jcheng_learning.validate import validate_dataset
    from jcheng_learning.io.hashing import write_sha256sums
    root,_=generate(root=Path("/tmp"),profile_id="armpi_ultra",episodes=1,frames=4,
                    fps=10,seed=2,image_size=(16,12))
    path=root/"episodes/ep_0000/frames.jsonl"
    frames=[json.loads(line) for line in path.read_text().splitlines()]
    if case=="boolean":
        frames[0]["frame_index"]=False
    if case=="duplicate":
        frames[1]["frame_index"]=0
    if case!="valid":
        path.write_text("".join(json.dumps(row,sort_keys=True)+"\n" for row in frames))
        write_sha256sums(root)
    report=validate_dataset(root).to_dict()
    failures={c["id"] for c in report["checks"] if c["status"]=="fail"}
    result="accepted" if report["summary"]["result"]=="pass" and not failures else (
        "invalid-index" if failures=={"DQ-T03"} and report["summary"]["result"]=="fail" else "other")
print(json.dumps(dict(version=1,case=case,observation=result)))
