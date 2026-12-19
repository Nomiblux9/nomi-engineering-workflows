"""Run with Python 3, local MoreLINQ Git history and .NET 8 SDK.
One source waits for cancellation, the other yields immediately. Stop after
one item and check whether the yielding source's finally block runs.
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
    <Nullable>annotations</Nullable>
    <UseSharedCompilation>false</UseSharedCompilation>
  </PropertyGroup>
</Project>
"""

cases = {"commit": "ArgumentException disposed=False", "fix": "OK disposed=True"}
probe = """
using MoreLinq.Experimental.Async;
using System.Runtime.CompilerServices;

bool disposed = false;
async IAsyncEnumerable<int> Blocked([EnumeratorCancellation] CancellationToken token = default)
{
    await Task.Delay(Timeout.Infinite, token);
    yield break;
}

async IAsyncEnumerable<int> Ready()
{
    await Task.CompletedTask;
    try { yield return 7; }
    finally { disposed = true; }
}

var it = new[] { Blocked(), Ready() }.Merge(2).GetAsyncEnumerator();
if (!await it.MoveNextAsync() || it.Current != 7) throw new Exception();
var result = "OK";
try { await it.DisposeAsync(); }
catch (ArgumentException ex) when (ex.StackTrace?.Contains("WhenAny") == true)
{
    result = ex.GetType().Name;
}
Console.WriteLine($"{result} disposed={disposed}");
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
