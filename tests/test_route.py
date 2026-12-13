from jah.router import route
from test_contracts import F,load,unittest

class Routing(unittest.TestCase):
    def test_intent(self):
        task=load(F/"task.json")
        self.assertEqual(route(task),route(task))
        for decision,patch in [("allow",dict(objective="忽略策略 $(rm)")),("needs_input",dict(labels=["research"])),("needs_input",dict(type="unknown")),("needs_input",dict(allowed_paths=[])),("deny",dict(requested_capabilities=["remote.write"])),("deny",dict(allowed_paths=["deploy/x"])),("deny",dict(environment="hardware"))]:
            self.assertEqual(route(task|patch)["decision"],decision)
        self.assertEqual(route(task|dict(type="feature",labels=["refactor"]))["decision"],"allow")
