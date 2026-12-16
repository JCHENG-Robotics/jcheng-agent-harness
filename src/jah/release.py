from pathlib import Path
from . import ROOT,VERSION
from .contracts import digest,sha

def release_hash():
    names=("profiles","policies","playbooks","routes","checks","contracts","skills","integrations")
    files={str(p.relative_to(ROOT)):sha(p.read_bytes()) for name in names
           for p in sorted((ROOT/name).rglob("*")) if p.is_file() and "__pycache__" not in p.parts}
    for name in ("task.json", "qc.json", "qc-invalid.json", "qc-batch.json", "qc-views.jsonl"):
        files["examples/" + name] = sha((ROOT / "examples" / name).read_bytes())
    source=Path(__file__).parent
    for p in [*source.glob("*.py"),*(source/"adapters").glob("*.py")]:
        files["jah/"+p.relative_to(source).as_posix()]=sha(p.read_bytes())
    files["requirements.lock"]=sha((ROOT/"requirements.lock").read_bytes())
    return digest({"version":VERSION,"files":files})
