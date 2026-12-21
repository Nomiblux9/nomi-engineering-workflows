"""Run both revisions in isolated build directories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

base = Path(__file__).resolve().parent
for lang in ("java", "csharp"):
    project = base / lang
    matrix = json.loads((project / "matrix.json").read_text())
    for stage in ("before", "after"):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for folder in (stage, "hidden"):
                shutil.copytree(project / folder, work, dirs_exist_ok=True)

            def run(*args):
                return subprocess.check_output(args, cwd=work, text=True, env=dict(
                    os.environ, DOTNET_CLI_HOME=tmp, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1"))

            if lang == "java":
                run("javac", "--release", "17", "-encoding", "UTF-8", *work.glob("*.java"))
                result = run("java", "Check")
            else:
                (work / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
                (work / "Probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework>
<ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable></PropertyGroup></Project>""")
                run("dotnet", "build", "--disable-build-servers", "-v:q")
                result = run("dotnet", "bin/Debug/net8.0/Probe.dll")
            print(lang, stage, result.splitlines())
            assert result.splitlines() == matrix[stage]
