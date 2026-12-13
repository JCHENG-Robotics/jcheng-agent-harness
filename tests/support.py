import os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from jah.contracts import ROOT,load,sha
from jah.trust import init
from jah.freeze import freeze
from jah.runner import git
from test_contracts import F

class Lab(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir=Path(temp.name)
        home=self.dir/"trust"
        init(home)
        env=patch.dict(os.environ,{"JAH_HOME":str(home)})
        env.start()
        self.addCleanup(env.stop)
        self.repo=self.dir/"source"
        self.repo.mkdir()
        git(self.repo,"init","-q","-b","fixture")
        (self.repo/"src").mkdir()
        self.src=self.repo/"src/manifest.py"
        base=self.commit("def valid(rows): return True")
        self.task=load(F/"task.json")|dict(base_commit=base,inputs=[
            dict(id="fixture.index",sha256=sha((ROOT/"checks/offline/check.py").read_bytes()))])
        freeze(self.task,self.dir/"f")
        self.record=load(self.dir/"f")
        self.head=self.commit("def valid(rows): return len(rows)==len(set(rows))")
        self.bundle=self.dir/"bundle"

    def commit(self,body):
        self.src.write_text(body+"\n")
        git(self.repo,"add","src/manifest.py")
        git(self.repo,"-c","user.name=fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
        return git(self.repo,"rev-parse","HEAD").decode().strip()
