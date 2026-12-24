"""Compile the C# fixture's real shipping entry points with standalone Roslyn."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


def probe(repo, sdk, sdk_version, runtime_version):
    dotnet = sdk / "dotnet"
    runtime = sdk / "shared/Microsoft.NETCore.App" / runtime_version
    compiler = sdk / "sdk" / sdk_version / "Roslyn/bincore/csc.dll"
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        config = work / "Shipping.runtimeconfig.json"
        config.write_text(json.dumps({"runtimeOptions": {"tfm": "net8.0",
                          "framework": {"name": "Microsoft.NETCore.App", "version": runtime_version}}}))
        for stage, expected in (("baseline", "1|1|3"), ("edited", "1|0|3")):
            batch = work / "Batch.cs"
            shipping = work / "Shipping.cs"
            for target, relative in ((batch, "MoreLinq/Batch.cs"), (shipping, "clients/edge/Shipping.cs")):
                contents = (subprocess.check_output(["git", "-C", str(repo), "show", "HEAD:" + relative])
                            if stage == "baseline" else (repo / relative).read_bytes())
                target.write_bytes(contents)
            refs = ["-r:" + str(path) for path in sorted(runtime.glob("*.dll"))]
            subprocess.run([dotnet, "exec", "--runtimeconfig", config, compiler, "-nologo",
                            "-nostdlib", "-target:exe", "-out:Shipping.dll", *refs, batch, shipping],
                           cwd=work, check=True)
            result = subprocess.check_output([dotnet, work / "Shipping.dll"], text=True).strip()
            print(stage, result)
            if result != expected:
                raise AssertionError(f"{stage} expected {expected!r}, got {result!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--sdk-version", default="8.0.428")
    parser.add_argument("--runtime-version", default="8.0.34")
    args = parser.parse_args()
    probe(args.repo.resolve(), args.sdk.resolve(), args.sdk_version, args.runtime_version)
