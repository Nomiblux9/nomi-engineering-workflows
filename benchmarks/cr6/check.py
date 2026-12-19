"""Compile both revisions, then run each hidden probe in its own process."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from bench import BASE, LANGS, OUT, read, save, lock


def probe(lang, revision):
    fixture = BASE / lang
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        env = dict(os.environ, DOTNET_CLI_HOME=tmp, DOTNET_CLI_TELEMETRY_OPTOUT="1",
                   DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
        def call(argv):
            return subprocess.run(argv, cwd=work, env=env, capture_output=True, text=True, timeout=60)
        source = BASE / "controls" / lang if revision == "control" else fixture / revision
        for p in source.iterdir():
            if p.suffix in (".java", ".cs"):
                shutil.copy(p, work)
        if lang == "java":
            shutil.copy(fixture / "hidden/Check.java", work)
            build = call(["javac", "-encoding", "UTF-8", "--release", "17", *sorted(p.name for p in work.glob("*.java"))])
            command = ["java", "Check"]
            expected = "java.lang.AssertionError:"
        else:
            shutil.copy(fixture / "hidden/Check.cs", work)
            (work / "Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>'
                '<TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType>'
                '<Nullable>enable</Nullable></PropertyGroup></Project>')
            (work / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
            build = call(["dotnet", "build", "--disable-build-servers", "-v:q"])
            command = ["dotnet", "bin/Debug/net8.0/Probe.dll"]
            expected = "System.InvalidOperationException:"
        if build.returncode:
            raise RuntimeError(build.stdout + build.stderr)
        results = {}
        for entry in read(fixture / "hidden/oracle.json"):
            result = call([*command, entry["id"]])
            if revision != "after":
                assert result.returncode == 0, result.stderr
                results[entry["id"]] = "pass"
            else:
                assert result.returncode and expected in result.stderr and "Check." in result.stderr, result
                results[entry["id"]] = result.stderr.splitlines()[0]
        return results


if __name__ == "__main__":
    assert lock() == read(BASE / "lock.json")
    save(OUT / "checks.json", {lang: {r: probe(lang, r) for r in ("before", "after")} for lang in LANGS})
