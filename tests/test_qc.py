import unittest,copy
from jah.qc import audit
from jah.contracts import digest

class Quality(unittest.TestCase):
    def test_channels(self):
        spec=dict(unit="rad",transform="cam-arm@1",calibration="handeye@1",clock="mono",period=10,
            skew=1,streams=dict(rgb=[640,480],depth=[640,480],ir=[640,480],imu=[6]),sources={"a":"a"*64,"b":"b"*64})
        first=dict(id="a",source="constructed",authorized=True,sha256="a"*64,group="g",split="dev",length=2,
            unit="rad",transform="cam-arm@1",calibration="handeye@1",complete=True,sample_review="pass",
            action="measured",start=0,streams={k:dict(authorized=True,indices=[0,1],timestamps=[0,11],
                clock="mono",shape=v) for k,v in spec["streams"].items()})
        def run(*rows):
            return audit(list(rows),spec,digest(spec))["quarantine"]
        self.assertFalse(run(first))
        for change in [dict(action="requested"),dict(calibration=None),dict(calibration="v2"),
                       dict(complete=False),dict(transform="unknown")]:
            self.assertEqual(run(first|change),["a"])
        for stream in first["streams"]:
            for change in [dict(indices=[False,1]),dict(indices=[0,0]),dict(indices=[0]),
                           dict(clock="ros"),dict(timestamps=[0,12]),dict(shape=[0])]:
                bad=copy.deepcopy(first)
                bad["streams"][stream].update(change)
                self.assertEqual(run(bad),["a"])
        self.assertEqual(run(first,first|dict(id="b",sha256="b"*64,split="test")),["a","b"])
        for change in [dict(sha256="e"*64),dict(authorized=False),dict(source="unknown")]:
            with self.assertRaises(ValueError):
                run(first|change)
