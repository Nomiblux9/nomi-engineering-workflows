"""Follow-up reproducers of claims outside the original oracle. No original code edits."""
import json
import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
case = json.loads((root.parent / "c1/manifest.json").read_text())
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    env = dict(os.environ, DOTNET_CLI_HOME=tmp, DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
    for path in case["paths"]:
        data = sp.check_output(["git", "-C", sys.argv[1], "show", case["commit"] + ":" + path])
        (work / Path(path).name).write_bytes(data)
    (work / "Probe.cs").write_bytes((root / "Probe.cs").read_bytes())
    (work / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    (work / "Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>'
        '<TargetFramework>net8.0</TargetFramework><OutputType>Exe</OutputType>'
        '<ImplicitUsings>enable</ImplicitUsings><Nullable>annotations</Nullable></PropertyGroup></Project>')
    sp.run(["dotnet", "build", "--disable-build-servers", "-v:q"], stdout=sys.stderr, cwd=tmp,
           check=True, env=env, timeout=60)
    sp.run(["dotnet", "bin/Debug/net8.0/Probe.dll"], check=True, cwd=tmp, env=env, timeout=10)
