"""Nomi Engineering Workflows: agent-neutral engineering workflows."""

import tomllib
from importlib.metadata import version
from pathlib import Path

_project_file = Path(__file__).resolve().parents[2] / "pyproject.toml"
if _project_file.is_file():
    with _project_file.open("rb") as _project:
        __version__ = tomllib.load(_project)["project"]["version"]
else:
    __version__ = version("nomi-engineering-workflows")
