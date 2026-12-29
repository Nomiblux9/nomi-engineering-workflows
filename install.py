"""Install Nomi and its Codex skill from a checkout or a versioned .pyz."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = Path("skills/nomi-code-review/SKILL.md")
MANAGED = b"\n<!-- nomi-managed-sha256: "
ASSETS = (Path("pyproject.toml"), Path("src/nomi_engineering_workflows"), Path("workflows"),
          Path("skills/code-taste"), SKILL)
EVALUATION_DIRS = (Path("skills/code-taste/evals"), Path("workflows/code-review/evals"))


def data_directory() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Nomi"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Nomi"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "nomi"


def payload_files(source: Path):
    for asset in ASSETS:
        path = source / asset
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            relative = file.relative_to(source)
            if any(relative.is_relative_to(directory) for directory in EVALUATION_DIRS):
                continue
            if file.is_file() and "__pycache__" not in relative.parts and file.suffix != ".pyc":
                yield relative, file.read_bytes()


def build(out: Path) -> Path:
    import tomllib

    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    out.mkdir(parents=True, exist_ok=True)
    package = out / f"nomi-install-{version}.pyz"
    with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(zipfile.ZipInfo("__main__.py"), Path(__file__).read_bytes(),
                         compress_type=zipfile.ZIP_DEFLATED)
        for relative, content in payload_files(ROOT):
            archive.writestr(zipfile.ZipInfo("payload/" + relative.as_posix()), content,
                             compress_type=zipfile.ZIP_DEFLATED)
    return package


def materialize(target: Path) -> None:
    launcher = Path(sys.argv[0]).resolve()
    if launcher.is_file() and zipfile.is_zipfile(launcher):
        with zipfile.ZipFile(launcher) as archive:
            files = ((Path(item.filename.removeprefix("payload/")), archive.read(item))
                     for item in archive.infolist() if item.filename.startswith("payload/") and not item.is_dir())
            write_payload(target, files)
    else:
        write_payload(target, payload_files(ROOT))


def write_payload(target: Path, files) -> None:
    for relative, content in files:
        destination = (target / relative).resolve()
        if not destination.is_relative_to(target):
            raise ValueError("Invalid path in the Nomi distribution")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)


def existing_skill(directory: Path) -> bytes | None:
    if directory.is_symlink():
        raise ValueError(f"Existing skill is not managed by this installer: {directory}")
    if not directory.exists():
        return None
    file = directory / "SKILL.md"
    if directory.is_dir() and set(directory.iterdir()) == {file} and file.is_file() and not file.is_symlink():
        content = file.read_bytes()
        body, marker, digest = content.rpartition(MANAGED)
        if marker and digest == hashlib.sha256(body).hexdigest().encode() + b" -->\n":
            return content
    raise ValueError(f"Existing skill was installed manually or modified: {directory}")


def activate_skill(directory: Path, previous: bytes | None, body: bytes) -> None:
    content = body + MANAGED + hashlib.sha256(body).hexdigest().encode() + b" -->\n"
    lock = directory.with_name(".nomi-code-review-install-lock")
    if lock.is_dir():
        try:
            lock.rmdir()
        except OSError as exc:
            raise ValueError(f"Stale activation lock directory is not empty: {lock}") from exc
    with lock.open("a+b") as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        with tempfile.TemporaryDirectory(prefix=".nomi-skill-", dir=directory.parent) as temp:
            staged = Path(temp) / "skill"
            staged.mkdir()
            file = staged / "SKILL.md"
            file.write_bytes(content)
            if existing_skill(directory) != previous:
                raise ValueError(f"Skill changed during installation: {directory}")
            if previous is None:
                staged.rename(directory)
            else:
                file.replace(directory / "SKILL.md")


def dependencies() -> None:
    if sys.version_info < (3, 11):
        raise ValueError("Python 3.11 or later is required")
    for command in ("git", "codex"):
        executable = shutil.which(command)
        if not executable:
            raise ValueError(f"Missing dependency on PATH: {command}")
        probe = subprocess.check_output([executable, "--version"], encoding="utf-8", timeout=15).strip()
        if command == "git":
            version = tuple(int(piece) for piece in probe.split()[2].split(".")[:2])
            if version < (2, 31):
                raise ValueError("Git 2.31 or later is required")
        print(probe, flush=True)


def install(home: Path, skills: Path) -> Path:
    dependencies()
    skills.mkdir(parents=True, exist_ok=True)
    directory = skills / "nomi-code-review"
    previous = existing_skill(directory)
    installs = home / "installs"
    installs.mkdir(parents=True, exist_ok=True)
    generation = Path(tempfile.mkdtemp(prefix="nomi-", dir=installs)).resolve()
    try:
        source = generation / "source"
        materialize(source)
        venv_dir = generation / "venv"
        venv.EnvBuilder(with_pip=True).create(venv_dir)
        python = venv_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run([str(python), "-m", "pip", "--disable-pip-version-check", "install", "-e", str(source)], check=True)
        runner = [str(python), "-I", "-m", "nomi_engineering_workflows"]
        listing = subprocess.check_output([*runner, "list"], cwd=generation, text=True)
        if "code-review " not in listing:
            raise ValueError("Installed runner did not list code-review")
        subprocess.run([*runner, "codex-review", "--help"], cwd=generation,
                       stdout=subprocess.DEVNULL, check=True)
        command = [*runner, "codex-review", "--data-dir", str(home)]
        template = (source / SKILL).read_text(encoding="utf-8")
        if template.count("__NOMI_RUNNER_ARGV__") != 1:
            raise ValueError("Invalid skill template")
        body = template.replace("__NOMI_RUNNER_ARGV__", json.dumps(command, indent=2, ensure_ascii=False))
    except (Exception, KeyboardInterrupt):
        shutil.rmtree(generation, ignore_errors=True)
        raise
    # Activation may publish the skill before its cleanup fails. The verified
    # generation must survive once activation starts.
    activate_skill(directory, previous, body.encode("utf-8"))
    return directory / "SKILL.md"


def main() -> int:
    if sys.version_info < (3, 11):
        print("Nomi installer: Python 3.11 or later is required", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=data_directory())
    parser.add_argument("--skills-dir", type=Path, default=Path.home() / ".agents" / "skills")
    parser.add_argument("--build", type=Path, metavar="DIRECTORY", help="Build the candidate .pyz from this checkout")
    args = parser.parse_args()
    try:
        if args.build is not None:
            print(build(args.build))
        else:
            print(f"Installed: {install(args.data_dir.resolve(), args.skills_dir.resolve())}")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Nomi installer: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
