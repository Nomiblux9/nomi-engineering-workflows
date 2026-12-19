import os
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parent
for case in ("j3", "c3"):
    for rev in ("before", "after"):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            env = dict(os.environ, DOTNET_CLI_HOME=tmp, DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
            shutil.copytree(base / case / rev, work, dirs_exist_ok=True)
            shutil.copytree(base / case / "hidden", work, dirs_exist_ok=True)
            if case == "j3":
                cmd = ["javac", "--release", "17", "-d", ".", *map(str, work.rglob("*.java"))]
                runner = ["java", "Check"]
            else:
                (work / "Test.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType><Nullable>enable</Nullable></PropertyGroup></Project>')
                (work / "NuGet.Config").write_text('<configuration><packageSources><clear/></packageSources></configuration>')
                cmd = ["dotnet", "build", "--disable-build-servers", "-v:q"]
                runner = ["dotnet", "bin/Debug/net8.0/Test.dll"]
            sp.run(cmd, cwd=tmp, env=env, check=True, timeout=90)
            for suffix in ("a", "b"):
                key = case.upper() + suffix
                p = sp.run([*runner, key], cwd=tmp, env=env, capture_output=True, text=True, timeout=12)
                if rev == "before":
                    assert p.returncode == 0, p.stderr
                else:
                    assert p.returncode and key in p.stderr, p.stderr
                print(key, rev, p.stderr.splitlines()[0] if p.stderr else "pass")
