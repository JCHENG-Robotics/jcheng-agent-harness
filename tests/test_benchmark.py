import unittest
from jah.benchmark import sample,compare
from jah.contracts import load,ROOT
class Perf(unittest.TestCase):
    def test_limits(self):
        plan=load(ROOT/"verification/benchmark/plan.json")
        base=sample(plan,lambda:1)
        base.update(samples=[100]*41,median=100)
        self.assertEqual(compare(plan,base,base|dict(samples=[145]*41,median=145)),"within")
        for change in [dict(samples=[]),dict(environment={}),dict(plan="bad"),dict(samples=[1,100,200,300]*10+[100],median=100)]:
            with self.assertRaises(ValueError):
                compare(plan,base,base|change)
