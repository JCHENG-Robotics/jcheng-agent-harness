from support import Lab
from jah.teaching import explain
class Reading(Lab):
    def test_symbol(self):
        d=explain(self.repo,self.head,"src/manifest.py",["valid"])
        self.assertIn("set",d["observed"][0]["calls"])
        for ref in ["HEAD","bad"]:
            with self.assertRaises(ValueError):
                explain(self.repo,ref,"src/manifest.py",["valid"])
        with self.assertRaises(ValueError):
            explain(self.repo,self.head,"src/manifest.py",["absent"])
