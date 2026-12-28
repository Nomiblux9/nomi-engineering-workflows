"""Check Python module names and one project-specific import boundary."""

import argparse
import ast
import json
import os
import re
import tokenize
from pathlib import Path


MODULE_NAME = re.compile(r"_*[a-z][a-z0-9]*(?:_[a-z0-9]+)*")
SPECIAL_MODULES = {"__init__", "__main__"}


def imported_modules(node: ast.Import | ast.ImportFrom, package: tuple[str, ...]) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]

    module = node.module or ""
    if node.level:
        if node.level > len(package):
            return []
        parent = package[: len(package) - node.level + 1]
        module = ".".join((*parent, module)) if module else ".".join(parent)
    return [module, *(f"{module}.{alias.name}" for alias in node.names)]


def check(root: Path, package: str) -> list[dict]:
    violations = []
    domain = ("src", package, "domain")
    forbidden = f"{package}.infra"
    for source in sorted((root / "src").rglob("*.py")):
        if source.is_symlink() or not source.is_file():
            continue
        path = source.relative_to(root)
        if source.stem not in SPECIAL_MODULES and not MODULE_NAME.fullmatch(source.stem):
            violations.append({
                "rule_id": "PY-MODULE-NAME",
                "path": path.as_posix(),
                "message": "Use a snake_case Python module filename.",
            })

        if path.parts[:-1][: len(domain)] != domain:
            continue
        with tokenize.open(source) as stream:
            tree = ast.parse(stream.read(), filename=path.as_posix())
        lines = sorted(
            node.lineno for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            and any(module == prefix or module.startswith(prefix + ".")
                    for module in imported_modules(node, path.parts[1:-1])
                    for prefix in (forbidden, f"src.{forbidden}"))
        )
        if lines:
            violations.append({
                "rule_id": "PY-DOMAIN-INFRA-IMPORT",
                "path": path.as_posix(),
                "line": lines[0],
                "magnitude": len(lines),
                "message": f"Domain must not import {forbidden} (lines {', '.join(map(str, lines))}).",
            })
    return violations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, help="Top-level package directory under src/")
    args = parser.parse_args()
    if not args.package.isidentifier():
        parser.error("--package must be a Python identifier")
    root = Path(os.environ["NOMI_STRUCTURE_ROOT"])
    if not root.is_dir():
        parser.error("NOMI_STRUCTURE_ROOT must point to the checker input directory")
    print(json.dumps({"violations": check(root, args.package)}))
