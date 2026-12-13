import tempfile
from pathlib import Path
from support import Lab
from jah.runner import execute,sandbox,interpret,scope
from jah.contracts import ROOT,load
from jah.evidence import summarize,status

class Runner(Lab):
    def test_actual(self):
        for i in range(2):
            paths,rows=execute(self.repo,self.task,self.head)
            self.assertEqual([r["result"] for r in rows],["fail","pass","pass","pass"],rows)
            self.assertEqual(paths,["src/manifest.py"])
            print("baseline and candidate",[(r["target"],r["observation"]) for r in rows])
        bad=self.commit("def valid(rows): return False")
        self.assertEqual(status(summarize(self.task,execute(self.repo,self.task,bad)[1])),"rejected")
        with self.assertRaises(PermissionError):
            scope(self.repo,self.task|dict(allowed_paths=[]),bad)
        with self.assertRaises(ValueError):
            execute(self.repo,self.task|dict(inputs=[]),bad)
    def test_process_faults(self):
        check=load(ROOT/"checks/registry.yaml")["manifest.accept-valid"]|{"timeout":1}
        for code in ["while True: pass","raise SystemExit(7)","print('PASS')",
                     "open('/check.py','w')","open('/outside','w')","print('x'*50000)",
                     "open('/dev/video0')","open('/home/user/.ssh/key')"]:
            with self.subTest(code=code):
                probe=self.dir/"probe.py"
                probe.write_text(code)
                rc,out=sandbox(self.repo,probe,check)
                if code.startswith("open"):
                    self.assertNotEqual(rc,0)
                self.assertEqual(interpret("valid",rc,out)[0],"blocked")
                print("blocked fault",code,rc)
