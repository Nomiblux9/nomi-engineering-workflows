"""Pin one Git tree without changing the source checkout, refs or index."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .errors import WorkflowError


def isolated_env() -> dict[str, str]:
    # A hook can export an alternate index. Only the initial capture should use it.
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_PREFIX"):
        env.pop(key, None)
    return env


def git(repo: Path, *args: str, env: dict[str, str] | None = None, allow_missing: bool = False,
        stdin: bytes = b"") -> bytes:
    proc = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True,
                          env=isolated_env() if env is None else env)
    if allow_missing and proc.returncode == 1:
        return b""
    if proc.returncode:
        raise WorkflowError(f"git {' '.join(args)} failed: {proc.stderr.decode(errors='replace').strip()}")
    return proc.stdout


def _commit(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def capture(repo: Path, target: Path, mode: str, base: str | None, head: str | None) -> dict:
    if mode not in {"auto", "staged", "working-tree", "range"}:
        raise WorkflowError(f"Unknown review mode: {mode}")
    if mode == "range" and not base:
        raise WorkflowError("--mode range requires --base")
    if mode != "range" and (base or head):
        raise WorkflowError("--base and --head require --mode range")

    root = Path(os.fsdecode(git(repo, "rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve()
    fmt = git(root, "rev-parse", "--show-object-format").decode().strip()
    target.mkdir()
    git(target, "init", "-q", "--object-format=" + fmt)
    private = target / ".git"
    objects = git(root, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    (private / "objects/info/alternates").write_bytes(objects)
    unstaged_present = False
    if mode == "range":
        baseline = _commit(root, base)
        revision = _commit(root, head or "HEAD")
        git(target, "read-tree", revision)
    else:
        # An unborn repository has no baseline; diff --cached compares to the empty tree.
        baseline = git(root, "rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True).decode().strip() or None
        revision = baseline
        env = isolated_env()
        if os.environ.get("GIT_INDEX_FILE"):
            env["GIT_INDEX_FILE"] = str(Path(os.environ["GIT_INDEX_FILE"]).resolve())
        # Preserve index flags (especially intent-to-add), never write the source index.
        source_index = Path(os.fsdecode(git(root, "rev-parse", "--path-format=absolute",
                                            "--git-path", "index", env=env).rstrip(b"\r\n")))
        index = private / "capture-index"
        if source_index.exists():
            # Keep Git's racy-clean cutoff. A fresh timestamp can hide a same-size
            # edit made in the same clock tick as the original index entry.
            stamp = source_index.stat().st_mtime_ns
            shutil.copyfile(source_index, index)
            os.utime(index, ns=(stamp, stamp))
        env.update(GIT_INDEX_FILE=str(index), GIT_OBJECT_DIRECTORY=str(private / "objects"))
        options = ("-c", "core.splitIndex=false", "-c", f"core.hooksPath={private / 'no-hooks'}")
        if mode == "auto":
            staged = git(root, *options, "write-tree", env=env).strip()
            previous = (git(target, "rev-parse", baseline + "^{tree}") if baseline
                        else git(target, "mktree")).strip()
            mode = "staged" if staged != previous else "working-tree"
        if mode == "working-tree":
            git(root, *options, "add", "-A", "--", ".", env=env)
        if mode == "staged":
            unstaged_present = bool(git(root, "diff", "--no-ext-diff", "--name-only", "-z", env=env)
                                    or git(root, "ls-files", "--others", "--exclude-standard", "-z", env=env))
        tree = git(root, *options, "write-tree", env=env).decode().strip()
        git(target, "read-tree", tree)
        index.unlink(missing_ok=True)
    if baseline:
        (private / "HEAD").write_text(baseline + "\n", encoding="ascii")
    tree = git(target, "write-tree").decode().strip()
    # Raw diff without rename folding retains both paths and file types.
    raw = git(target, "diff", "--cached", "--no-renames", "--raw", "-z").split(b"\0")
    files = []
    regular = True
    for header, name in zip(raw[::2], raw[1::2]):
        old, new = header[1:].split()[:2]
        regular &= {old, new} <= {b"000000", b"100644"}
        files.append(os.fsdecode(name))
    entries = git(target, "ls-files", "--stage", "-z").split(b"\0")
    if any(entry.startswith(b"160000 ") for entry in entries):
        raise WorkflowError("Cannot materialize submodule contents in the review snapshot")
    git(target, "checkout-index", "--all", "--force")
    for entry in entries:
        if entry.startswith(b"120000 "):
            path = target / os.fsdecode(entry.split(b"\t", 1)[1])
            try:
                resolved = path.resolve()
            except (OSError, RuntimeError) as exc:
                raise WorkflowError(f"Invalid symlink: {path.relative_to(target)}") from exc
            if not resolved.is_relative_to(target):
                raise WorkflowError(f"Symlink escapes review snapshot: {path.relative_to(target)}")
    result = {"repository": str(root), "mode": mode, "head": revision or "UNBORN",
            "base": baseline, "tree": tree, "regular_files_only": regular, "changed_files": files}
    if files and unstaged_present:
        result["staged_only_notice"] = "Staged changes only. The checkout also contains unstaged or untracked changes."
    return result
