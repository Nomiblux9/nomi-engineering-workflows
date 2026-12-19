"""Run with Python 3, local MoreLINQ Git history and .NET 8 SDK.
Enumerate the same sequence twice with pure delegates and value-type state.
Check two other operators in the same refactoring as controls.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

case = json.loads(Path(__file__).with_name("manifest.json").read_text())
repo = Path(sys.argv[1]).resolve()
project = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <UseSharedCompilation>false</UseSharedCompilation>
  </PropertyGroup>
</Project>
"""

cases = {"parent": "[0,1,2] [0,1,2]", "commit": "[0,1,2] []", "fix": "[0,1,2] [0,1,2]"}
probe = """
using MoreLinq;

var generated = MoreEnumerable.Generate(0, i => i + 1).Take(3);
var pairs = generated.Pairwise((a, b) => a + b);
for (int i = 0; i < 2; i++)
    if (!pairs.SequenceEqual(new[] { 1, 3 })) throw new Exception();

var query = MoreEnumerable.Unfold(0, i => i, i => i < 3, i => i + 1, i => i);
Console.WriteLine($"[{string.Join(",", query)}] [{string.Join(",", query)}]");
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "Probe.csproj").write_text(project)
    (root / "NuGet.Config").write_text(
        "<configuration><packageSources><clear/></packageSources></configuration>"
    )
    (root / "Program.cs").write_text(probe)
    env = dict(os.environ, DOTNET_CLI_HOME=tmp, DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1")
    for version, expected in cases.items():
        for path in case["paths"]:
            source = subprocess.check_output(["git", "-C", repo, "show",
                                              f"{case[version]}:{path}"])
            (root / Path(path).name).write_bytes(source)
        subprocess.run(["dotnet", "build", "--nologo", "-v:q", "-t:Rebuild"],
                       cwd=root, env=env, check=True, timeout=90)
        actual = subprocess.check_output(
            ["dotnet", "bin/Debug/net8.0/Probe.dll"], cwd=root, env=env,
            text=True, timeout=15
        ).strip()
        print(version, actual, flush=True)
        if actual != expected:
            raise SystemExit(f"Expected {expected!r}, got {actual!r}")
