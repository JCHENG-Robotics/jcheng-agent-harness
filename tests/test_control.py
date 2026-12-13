import unittest
from jah.control import monitor

class Control(unittest.TestCase):
    def test_faults(self):
        plan=dict(mode="simulation",period=10,max_age=5,jitter=2)
        base=dict(seq=1,sample=10,now=15,cycle=10,command=1,clock="monotonic",mode="offline",
                stop=False,interlock=True,within_limit=True,watchdog=True,connected=True,ack=True,restart=False,
                stages=["requested","sent","received"])
        good=base|dict(seq=2,now=25,command=2,sample=20)
        self.assertEqual(monitor([base,good],plan)["trace"][-1]["state"],"observed")
        for fault in [dict(seq=3),dict(now=12),dict(sample=19),dict(cycle=13),dict(ack=False),
                      dict(stop=True),dict(command=1),dict(interlock=False),dict(connected=False),
                      dict(restart=True),dict(watchdog=False),dict(within_limit=False),dict(clock="mixed")]:
            rows=monitor([base,good|fault,good|dict(seq=3,command=3,now=35,sample=30)],plan)["trace"]
            self.assertEqual([r["state"] for r in rows[1:]],["inhibited"]*2)
            print(fault,rows[1]["reasons"])
        with self.assertRaises(ValueError):
            monitor([base],plan|dict(mode="hardware"))
        with self.assertRaises(ValueError):
            monitor([base|dict(stages=["observed"])],plan)
