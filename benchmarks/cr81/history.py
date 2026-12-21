"""Extract exactly one production diff per project. Never modify the upstream checkouts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

BASE = Path(__file__).resolve().parent
CASES = json.loads((BASE / "cases.json").read_text())
DEFAULT = {"java":"/private/tmp/cr61-io","csharp":"/private/tmp/cr61-morelinq"}


def materialize(lang,target):
    data = CASES[lang]
    def git(*args):
        return subprocess.check_output(["git",*args],cwd=os.getenv("CR81_"+lang.upper(),DEFAULT[lang]))
    assert git("rev-parse",data["commit"]+"^").decode().strip() == data["parent"]
    for phase,rev in [("before","parent"),("after","commit")]:
        folder = target / phase
        shutil.copytree(BASE / lang,folder)
        for path,version in [("source",rev),("test",data["history"])]:
            (folder / Path(data[path]).name).write_bytes(git("show",data[version]+":"+data[path]))


def check(lang):
    data = CASES[lang]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        materialize(lang,work)
        for phase,expected in zip(("before","after"),data["expected"]):
            folder = work / phase
            def run(*args):
                return subprocess.check_output(args,cwd=folder,text=True,env=dict(os.environ,
                    DOTNET_CLI_HOME=tmp,DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_NOLOGO="1"))
            if lang == "java":
                (folder / "IOUtils.java").write_text("""package org.apache.commons.io;
import java.io.*;
public class IOUtils {
 public static void close(Closeable c) throws IOException { if(c!=null)c.close(); }
 public static void checkFromIndexSize(byte[] b,int off,int len){
   java.util.Objects.checkFromIndexSize(off,len,b.length);
 }
}""")
                run("javac","--release","17","-encoding","UTF-8","-d",".","IOUtils.java",
                    "DemuxOutputStream.java","Terminal.java","Acceptance.java")
                output = run("java","Terminal")
            else:
                (folder / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
                (folder / "Probe.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework>
</PropertyGroup><ItemGroup><Compile Remove="BatchTest.cs" /></ItemGroup></Project>""")
                run("dotnet","build","--disable-build-servers","-v:q")
                output = run("dotnet","bin/Debug/net8.0/Probe.dll")
            print(lang,phase,output.strip())
            assert output.strip() == expected


if __name__ == "__main__":
    for lang in CASES:
        check(lang)
