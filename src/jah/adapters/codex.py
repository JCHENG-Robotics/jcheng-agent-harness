"""Local detection of instruction collisions, independent of Codex prompt effects."""
from pathlib import Path
from ..contracts import require,inside,ROOT,sha
from ..integration import SKILL,check_lock
from ..contracts import load

def discover(root,cwd):
    root=Path(root).resolve(strict=True)
    cwd=Path(cwd).resolve(strict=True)
    rel=cwd.relative_to(root)
    files=[]
    skills=[]
    total=0
    current=root
    for part in ("",*rel.parts):
        current=current/part
        override=inside(current,"AGENTS.override.md")
        require(not override.exists(),"override needs owner review")
        path=inside(current,"AGENTS.md")
        if path.is_file():
            total+=path.stat().st_size
            require(total<=32768,"instruction limit")
            files.append(str(path.relative_to(root)))
        directory=inside(current,".agents/skills")
        for p in directory.glob("*/SKILL.md"):
            p=inside(root,p.relative_to(root).as_posix())
            if any(line.strip() in ("name: jah-task","name: 'jah-task'",'name: "jah-task"')
                   for line in p.read_text().splitlines()):
                skills.append(p.relative_to(root).as_posix())
    require(skills==[SKILL] and inside(root,SKILL).read_bytes()==
            (ROOT/"integrations/codex/templates/SKILL.md").read_bytes(),"skill missing or shadowed")
    lock=inside(root,".jah/lock.json")
    if lock.exists():
        check_lock(load(lock))
    return dict(files=files,bytes=total,skills=skills,managed=lock.exists())
