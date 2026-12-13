"""Run a hash-pinned TLC in a disposable network namespace."""
from pathlib import Path
import hashlib,sys,subprocess,tempfile
root=Path(__file__).parent
jar=Path(sys.argv[1]).resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=="936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
for case,guard in [("normal",""),("Bound","evidence = candidate"),("Authorized","grant")]:
    spec=(root/"Harness.tla").read_text()
    if guard:
        marker="          /\\ "+guard+"\n"
        assert spec.count(marker)==1
        spec=spec.replace(marker,"")
    with tempfile.TemporaryDirectory() as d:
        Path(d,"Harness.tla").write_text(spec)
        Path(d,"Harness.cfg").write_bytes((root/"Harness.cfg").read_bytes())
        cmd=["bwrap","--clearenv","--unshare-all","--die-with-parent","--ro-bind","/usr","/usr",
          "--symlink","usr/lib","/lib","--symlink","usr/lib64","/lib64","--ro-bind","/etc/alternatives","/etc/alternatives",
          "--ro-bind","/etc/ld.so.cache","/etc/ld.so.cache","--proc","/proc","--dev","/dev","--tmpfs","/tmp",
          "--ro-bind",str(jar),"/tool.jar","--bind",d,"/case","--chdir","/case"]
        for p in Path("/etc").glob("java-*-openjdk"):
            cmd.extend(["--ro-bind",str(p),str(p)])
        proc=subprocess.run(cmd+["--","/usr/bin/java","-Xmx256m","-XX:+UseParallelGC","-cp","/tool.jar",
            "tlc2.TLC","-workers","1","-seed","42","Harness"],capture_output=True,text=True,timeout=45)
        output=proc.stdout+proc.stderr
        print(case,proc.returncode,output)
        if guard:
            assert proc.returncode!=0 and f"Invariant {case} is violated" in output
        else:
            assert proc.returncode==0 and "No error has been found" in output
