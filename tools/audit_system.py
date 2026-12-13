"""Check the static Python import graph and all distributed rule references."""
import ast
from graphlib import TopologicalSorter
from pathlib import Path
import tomllib
from jah import VERSION,ROOT
from jah.contracts import load,require,schema
from jah.release import release_hash
from jah.skills import catalog
from jah.policy import PROFILES
from jah.playbook import validate_plan
from jah.router import RULES

base=Path("src/jah")
graph={}
for path in sorted(base.rglob("*.py")):
    name=path.relative_to(base).with_suffix("").as_posix().replace("/",".")
    graph[name]=set()
    for n in ast.walk(ast.parse(path.read_bytes())):
        if isinstance(n,ast.ImportFrom) and n.level and n.module:
            graph[name].add(n.module)
        if isinstance(n,(ast.Import,ast.ImportFrom)) and not getattr(n,"level",0):
            names=[n.module] if isinstance(n,ast.ImportFrom) else [i.name for i in n.names]
            require(all(k.split(".")[0] not in ("paperclip","noodle","rclpy","openai") for k in names),"runtime import")
print("static local imports",list(TopologicalSorter(graph).static_order()))
require(tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]==
        VERSION==Path("VERSION").read_text().strip(),"version drift")
for path in (ROOT/"contracts").glob("*.schema.json"):
    schema(path.name.split(".")[0])
skills=catalog()
seen=set()
for k,r in RULES.items():
    p=load(ROOT/"playbooks"/(r["playbook"]+".yaml"))
    require(set(r["skills"])<=skills.keys(),"skill")
    require({s["skill"] for s in p["steps"]}<=set(r["skills"]),"playbook uses missing route skill")
    seen.update(r["skills"])
    print(k,validate_plan(p,PROFILES[r["profile"]]))
require(seen==set(skills),"unreachable procedure")
print("reachable",len(seen),"resource digest",release_hash())
