import concurrent.futures, tempfile, unittest
from pathlib import Path
from jah.contracts import *

F=Path(__file__).parent/"fixtures"
class Contracts(unittest.TestCase):
    def test_examples(self):
        for f in (ROOT/"contracts").glob("*.schema.json"):
            schema(f.name.split(".")[0])
        for kind in ("task","lock","evidence"):
            d=load(F/(kind+".json"))
            validate(kind,d)
            for change in (dict(schema_version="2"),dict(extra=1)):
                with self.assertRaises(ValueError):
                    validate(kind,d|change)
        self.assertEqual(load(F/"step.json")["needs"],["freeze"])
        self.assertEqual(load(F/"route-rule.json")["rules"][0]["match"]["task_type"],"bugfix")
        d=load(F/"task.json")
        self.assertEqual(revision(d|dict(revision=2),d,digest(d)),digest(d|dict(revision=2)))
        with self.assertRaises(ValueError):
            revision(d|dict(revision=3),d,digest(d))
        with self.assertRaises(ValueError):
            validate("evidence",load(F/"evidence.json")|dict(started_at="2026-02-30T01:00:00Z"))
    def test_hostile(self):
        for bad in ['{"a":1,"a":2}',"NaN","1e900","!!tag data","["*40+"]"*40,"9"*20," "*1048577]:
            with self.assertRaises(ValueError):
                parse(bad)
        self.assertEqual(canonical({"z":1,"a":2}),b'{"a":2,"z":1}')
        with tempfile.TemporaryDirectory() as d:
            Path(d,"link").symlink_to("/")
            for p in ("../x","/x","a//b","link/out",".git/config"):
                with self.assertRaises(ValueError):
                    inside(d,p)
    def test_race(self):
        with tempfile.TemporaryDirectory() as d:
            def write(i):
                try:
                    publish(Path(d,"record"),{"id":i})
                    return 1
                except FileExistsError:
                    return 0
            with concurrent.futures.ThreadPoolExecutor(6) as pool:
                self.assertEqual(sum(pool.map(write,range(12))),1)
            self.assertIn(load(Path(d,"record"))["id"],range(12))
            Path(d,"partial").write_text("{")
            with self.assertRaises(ValueError):
                load(Path(d,"partial"))
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            state="draft"
            for i,target in enumerate(["frozen","running","rejected","running","submitted","verified","accepted"]):
                e=dict(version="1.0",key=str(i),state=target,previous=state,time=now(),candidate=("a" if i<3 else "b")*40)
                if i==3:
                    with self.assertRaises(ValueError):
                        append(d,e|dict(candidate="a"*40))
                if i==4:
                    with self.assertRaises(ValueError):
                        append(d,e|dict(state="accepted"))
                state=append(d,e)
                self.assertEqual(append(d,e),target)
            self.assertEqual(state,"accepted")
