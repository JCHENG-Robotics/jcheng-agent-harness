import io,json,contextlib,subprocess,sys,unittest
from jah.cli import main,COMMANDS
from test_contracts import F

class Entry(unittest.TestCase):
    def test_codes(self):
        for command in COMMANDS:
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as cm:
                main([*command.split(),"--help"])
            self.assertEqual(cm.exception.code,0)
        for code,args in [(0,["doctor"]),(0,["task","validate","--task",str(F/"task.json")]),
                          (2,["task","validate","--task",str(F/"lock.json")]),
                          (5,["route","--task","does-not-exist"]),
                          (3,["audit","--repo",".","--out","absent","--online"])]:
            out=io.StringIO()
            err=io.StringIO()
            with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                self.assertEqual(main(args),code)
            self.assertIsInstance(json.loads(out.getvalue()),dict)
            self.assertEqual(bool(err.getvalue()),code!=0)
