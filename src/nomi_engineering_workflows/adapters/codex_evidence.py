"""A stdio MCP server exposing bounded reads from a single pinned review."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from ..errors import WorkflowError
from ..snapshot import git

LIMIT = 120
LINE_LIMIT = 1000
TOOLS = {
    "files": ("List pinned paths, optionally under a directory prefix.", {"prefix": "string", "start": "integer"}),
    "read_file": ("Read pinned source lines with line numbers.", {"path": "string", "start": "integer"}),
    "diff": ("Read the staged diff, optionally for a path.", {"path": "string", "start": "integer"}),
    "history": ("Read ancestor commits, optionally for a path.", {"path": "string", "start": "integer"}),
    "read_revision": ("Read a file from a full ancestor commit ID or from base.",
                      {"revision": "string", "path": "string", "start": "integer"}),
    "read_artifact": ("Read a structure index or project gate log by run-relative path.",
                      {"path": "string", "start": "integer"}),
}
REQUIRED = {"read_file": ["path"], "read_revision": ["revision", "path"], "read_artifact": ["path"]}
ARTIFACT = re.compile(r"(?:structure/index\.txt|(?:gates/[0-9]+/)?[\w-]+\.(?:stdout|stderr)\.log)")


def relative_path(value: str) -> str:
    if not isinstance(value, str) or "\\" in value or ":" in value or any(
        part in ("", ".", "..", ".git") for part in value.split("/")
    ):
        raise ValueError("Expected a repository-relative path")
    return value


def safe_read(root: Path, path: str) -> bytes:
    file = (root / relative_path(path)).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError("Path is outside the available evidence or does not exist")
    return file.read_bytes()


def page(raw: bytes, start: int, column: int = 1) -> str:
    if type(start) is not int or start < 1:
        raise ValueError("start must be a positive line number")
    if type(column) is not int or column < 1:
        raise ValueError("column must be a positive character position")
    lines = raw.decode("utf-8-sig", errors="replace").splitlines()
    if column > 1 and (start > len(lines) or column > len(lines[start - 1])):
        raise ValueError("column is outside the requested line")
    end = min(start - 1 + LIMIT, len(lines))
    body = []
    for i in range(start - 1, end):
        text = lines[i][column - 1:column - 1 + LINE_LIMIT]
        location = f"{i + 1}" if column == 1 else f"{i + 1} (column {column})"
        body.append(f"{location}: {text}")
        if column - 1 + LINE_LIMIT < len(lines[i]):
            body.append(f"Next page: start={i + 1}, column={column + LINE_LIMIT}")
            return "\n".join(body)
        column = 1
    if end < len(lines):
        body.append(f"Next page: start={end + 1}")
    return "\n".join(body)


def read_evidence(root: Path, out: Path, name: str, args: dict) -> str:
    path = args.get("path", "")
    start = args.get("start", 1)
    column = args.get("column", 1)
    if name == "read_artifact":
        if not ARTIFACT.fullmatch(path):
            raise ValueError("Only the review index and project gate logs are available")
        return page(safe_read(out, path), start, column)
    if name == "files":
        prefix = args.get("prefix", "").rstrip("/")
        if prefix:
            relative_path(prefix)
        paths = git(root, "ls-files", "-z").split(b"\0")
        raw = b"\n".join(p for p in paths if p and (not prefix or p.decode(errors="replace").startswith(prefix + "/")))
        return page(raw, start, column)
    if path:
        relative_path(path)
    selector = ["--", ":(literal)" + path] if path else []
    if name == "diff":
        raw = git(root, "diff", "--no-ext-diff", "--no-textconv", "--cached", *selector)
    elif name == "history":
        raw = git(root, "log", "--max-count=100", "--format=%H %s", *selector)
    elif name == "read_file":
        raw = git(root, "cat-file", "blob", ":" + relative_path(path))
    elif name == "read_revision":
        revision = args["revision"]
        if revision == "base":
            revision = "HEAD"
        elif not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision) or git(
            root, "merge-base", revision, "HEAD"
        ).decode().strip() != revision:
            raise ValueError("Expected a full ancestor commit ID")
        raw = git(root, "cat-file", "blob", revision + ":" + relative_path(path))
    else:
        raise ValueError("Unknown evidence tool")
    return page(raw, start, column)


def dispatch(root: Path, out: Path, message: dict) -> dict | None:
    if "id" not in message:
        return None
    response = {"jsonrpc": "2.0", "id": message["id"]}
    method = message.get("method")
    if method == "initialize":
        result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}},
                  "serverInfo": {"name": "nomi-evidence", "version": "1"}}
    elif method == "tools/list":
        result = {"tools": [
            {"name": name, "description": description, "inputSchema": {
                "type": "object", "properties": {
                    **{key: {"type": kind} for key, kind in properties.items()},
                    "column": {"type": "integer", "minimum": 1,
                               "description": "One-based character position from the Next page cursor."},
                },
                "required": REQUIRED.get(name, []), "additionalProperties": False,
            }}
            for name, (description, properties) in TOOLS.items()
        ]}
    elif method == "tools/call":
        params = message["params"]
        try:
            result = {"content": [{"type": "text", "text": read_evidence(
                root, out, params["name"], params.get("arguments", {}),
            )}]}
        except (KeyError, OSError, TypeError, ValueError, WorkflowError) as exc:
            result = {"isError": True, "content": [{"type": "text", "text": str(exc)[:500]}]}
    elif method == "ping":
        result = {}
    else:
        return {**response, "error": {"code": -32601, "message": "Method not found"}}
    return {**response, "result": result}


def main() -> None:
    root, out = (Path(item).resolve() for item in sys.argv[1:])
    for line in sys.stdin.buffer:
        try:
            response = dispatch(root, out, json.loads(line))
            if response is not None:
                print(json.dumps(response), flush=True)
        except (KeyError, TypeError, ValueError):
            print(json.dumps({"jsonrpc": "2.0", "id": None,
                              "error": {"code": -32600, "message": "Invalid request"}}), flush=True)


if __name__ == "__main__":
    main()
