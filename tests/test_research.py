import unittest
from jah.research import reproduce,digest

class Research(unittest.TestCase):
    def test_frozen(self):
        rows=[dict(group="v",split="validation",target=2,predictions={"5":1,"6":3})]
        p=dict(metric="mae_milli",hypothesis="fixture has unit error",citation="internal fixture",
               baseline="constant",code="fixture-v1",data=digest(rows),weights="fixed predictions",
               train="none",inference="table lookup",stop="all",interval="seed-range",seeds=[5,6],
               groups={"v":"validation"},exclusions=[],n=1,reference=1000,tolerance=0,
               limitations="constructed, no model training")
        result=reproduce(p,digest(p),rows)
        print(result)
        self.assertTrue(result["reproduced"])
        self.assertEqual(reproduce(p,digest(p),rows),result)
        with self.assertRaises(ValueError):
            reproduce(p|dict(metric="accuracy"),digest(p),rows)
        for change in [dict(weights=""),dict(groups={"v":"test"}),dict(exclusions=[0])]:
            other=p|change
            with self.assertRaises(ValueError):
                reproduce(other,digest(other),rows)
