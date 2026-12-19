"""Exercise unmodified Commons IO sources directly with JDK 17."""
import json
import subprocess as sp
import sys
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
for key in ("j1", "j2"):
    info = json.loads((base / key / "manifest.json").read_text())
    for rev in ("parent", "commit", "fix"):
        if not info.get(rev):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            archive = sp.check_output(["git", "-C", sys.argv[1], "archive", info[rev], "src/main/java"])
            sp.run(["tar", "xf", "-"], input=archive, cwd=tmp, check=True)
            sp.run(["javac", "-encoding", "UTF-8", "-d", ".", "-sourcepath", "src/main/java",
                    str(base / key / "Probe.java")], cwd=tmp, check=True, timeout=90)
            result = sp.run(["java", "-Dfile.encoding=UTF-8", "Probe"], cwd=tmp, text=True,
                            capture_output=True, timeout=10)
            if key == "j1" and rev == "commit":
                assert result.returncode and "MalformedInputException" in result.stderr, result
            else:
                assert not result.returncode, result
            print(key, rev, result.stderr.splitlines()[0] if result.returncode else "pass")
