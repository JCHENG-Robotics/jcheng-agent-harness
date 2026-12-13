import tempfile,shutil,unittest
from pathlib import Path
from jah.adapters.codex import discover,SKILL
from jah.adapters.generic import request
from jah.contracts import ROOT,parse
from test_contracts import F

class Adapters(unittest.TestCase):
    def test_generic(self):
        data=(F/"task.json").read_bytes()
        self.assertEqual(parse(request(data))["decision"],"allow")
        with self.assertRaises(ValueError):
            request(b'{"cmd":"run"}')
    def test_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            sub=root/"sub"
            sub.mkdir()
            (root/SKILL).parent.mkdir(parents=True)
            shutil.copyfile(ROOT/"integrations/codex/templates/SKILL.md",root/SKILL)
            (root/"AGENTS.md").write_text("owned")
            self.assertEqual(discover(root,root),discover(root,sub))
            for name,text in [("AGENTS.override.md","x"),("AGENTS.md","x"*32768),(SKILL,"name: jah-task")]:
                p=sub/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(text)
                with self.assertRaises(ValueError):
                    discover(root,sub)
                p.unlink()
            (root/".jah").mkdir()
            (root/".jah/lock.json").write_text("{}")
            with self.assertRaises(ValueError):
                discover(root,sub)
