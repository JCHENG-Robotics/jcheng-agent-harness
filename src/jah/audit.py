"""Local observations. No implicit fetch, no untracked contents."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import subprocess

def inventory(path):
    root = Path(path).resolve(strict=True)
    def git(*args):
        return subprocess.run(["git","--no-optional-locks","-c","core.fsmonitor=false","-C",
            str(root),*args], capture_output=True, timeout=20)
    top = git("rev-parse","--show-toplevel")
    if top.returncode or Path(top.stdout.decode().strip()) != root:
        raise ValueError("not a repository root")
    head = git("rev-parse","--verify","HEAD")
    status = git("status","--porcelain=v1")
    status.check_returncode()
    probes = {}
    for pattern in ("AGENTS*.md",".agents/skills/*/SKILL.md",".github/workflows/*.y*ml","capability.yaml","interface_manifest.json","CODEOWNERS",".github/CODEOWNERS","runs/*/*/*PROTOCOL*"):
        for p in root.glob(pattern):
            if p.is_file() and p.resolve().is_relative_to(root) and p.stat().st_size < 2**20:
                probes[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return dict(repo=root.name, source="local git",observed_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        head=head.stdout.decode().strip() or None,dirty=bool(status.stdout),remote_status="unknown",
        owner="unknown",capabilities=probes,limitations=["read-only metadata, no remote or execution claim"])
