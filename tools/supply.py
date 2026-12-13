"""Local supply integrity and workflow lint."""
import json,hashlib,pathlib,sys,re
root=pathlib.Path
for row in json.loads(root("third_party/dependencies.json").read_text()):
    p=root(sys.argv[1])/row["url"].split("/")[-1]
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert h==row["sha256"] and h in root("requirements.lock").read_text()
    assert all((root("third_party/licenses")/row["package"]/f).is_file() for f in row["license_files"])
    print(p.name,h)
for f in root(".github/workflows").glob("*.yml"):
    text=f.read_text()
    assert not any(k in text for k in ("self-hosted","pull_request_target","secrets.","write-all"))
    assert "persist-credentials: false" in text
    assert all(re.fullmatch(r"[^@]+@[a-f0-9]{40}",a) for a in re.findall("uses: (.*)",text))
    print(f,"advisory only")
