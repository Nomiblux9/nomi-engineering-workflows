"""Verify the separate fallback-charset compatibility observation."""
import json
import subprocess as sp
import sys
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
case = json.loads((base.parent / "j1/manifest.json").read_text())
for rev, expected in [("parent", "41"), ("commit", "4100"), ("fix", "4100")]:
    with tempfile.TemporaryDirectory() as tmp:
        data = sp.check_output(["git", "-C", sys.argv[1], "archive", case[rev], "src/main/java"])
        sp.run(["tar", "xf", "-"], input=data, cwd=tmp, check=True)
        sp.run(["javac", "-d", ".", "-sourcepath", "src/main/java", str(base / "Reset.java")], cwd=tmp,
               check=True, timeout=90)
        actual = sp.check_output(["java", "-Dfile.encoding=UTF-8", "Reset"], cwd=tmp, text=True, timeout=10).strip()
        assert actual == expected
        print(rev, actual)
