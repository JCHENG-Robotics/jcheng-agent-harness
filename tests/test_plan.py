from test_contracts import F,load,unittest,tempfile,Path,ROOT,validate,digest
from jah.playbook import validate_plan,advance
from jah.policy import PROFILES
from jah.router import RULES

class Plans(unittest.TestCase):
    def test_dags(self):
        for rule in RULES.values():
            plan=load(ROOT/"playbooks"/(rule["playbook"]+".yaml"))
            validate_plan(plan,PROFILES[rule["profile"]])
        for diff in [dict(needs=["reflect"]),dict(inputs=["missing"]),dict(skill="x"),dict(required_capabilities=["remote.write"])]:
            bad=load(ROOT/"playbooks/bugfix-offline.yaml")
            bad["steps"][0].update(diff)
            with self.assertRaises(ValueError):
                validate_plan(bad,PROFILES["offline"])
    def test_resume(self):
        plan=load(ROOT/"playbooks/bugfix-offline.yaml")
        task=validate("task",load(F/"task.json"))
        with tempfile.TemporaryDirectory() as d:
            def step(k,ok=True,retry=False):
                return advance(plan,PROFILES["offline"],Path(d),digest(task),k,dict(status="pass" if ok else "blocked",evidence=digest(task)),manual=True,retry=retry)
            step("audit",False)
            with self.assertRaises(ValueError):
                step("freeze")
            step("audit",retry=True)
            for row in plan["steps"][1:]:
                self.assertEqual(step(row["id"])["status"],"pass")
            with self.assertRaises(ValueError):
                step("reflect")
