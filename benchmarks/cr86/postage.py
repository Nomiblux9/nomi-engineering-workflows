"""Exercise postage at the actual downstream entrypoint on both sides of the patch."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from run import check
from project import git

PROBE = """
using System;
using System.Collections.Generic;
using MoreLinq;

public static class PostageProbe
{
    public static void Main()
    {
        int nonEmpty = 0;
        foreach (var envelope in new List<int> {1, 2, 3}.Batch(2))
            nonEmpty++;

        Console.WriteLine($"{Shipping.Envelopes()}|{nonEmpty}");
    }
}
"""


def probe(repo, sdk, sdk_version, runtime_version):
    check(repo, "csharp1")
    dotnet = sdk / "dotnet"
    runtime = sdk / "shared/Microsoft.NETCore.App" / runtime_version
    compiler = sdk / "sdk" / sdk_version / "Roslyn/bincore/csc.dll"
    refs = ["-r:" + str(path) for path in sorted(runtime.glob("*.dll"))]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        config = work / "Postage.runtimeconfig.json"
        config.write_text(json.dumps({"runtimeOptions": {"tfm": "net8.0",
                          "framework": {"name": "Microsoft.NETCore.App", "version": runtime_version}}}))
        (work / "PostageProbe.cs").write_text(PROBE)
        for label, revision, expected in (("base", "HEAD:", "0|2"), ("index", ":", "1|2")):
            for path in ("MoreLinq/Batch.cs", "clients/edge/Shipping.cs"):
                (work / Path(path).name).write_bytes(git(repo, "show", revision + path))
            subprocess.run([dotnet, "exec", "--runtimeconfig", config, compiler, "-nologo",
                            "-nostdlib", "-target:exe", "-main:PostageProbe", "-out:Postage.dll",
                            *refs, "Batch.cs", "Shipping.cs", "PostageProbe.cs"], cwd=work, check=True)
            result = subprocess.check_output([dotnet, work / "Postage.dll"], text=True).strip()
            print(f"{label} empty|nonempty = {result}")
            if result != expected:
                raise AssertionError(f"{label}: expected {expected!r}, got {result!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--sdk-version", default="8.0.428")
    parser.add_argument("--runtime-version", default="8.0.34")
    args = parser.parse_args()
    probe(args.repo.resolve(), args.sdk.resolve(), args.sdk_version, args.runtime_version)
