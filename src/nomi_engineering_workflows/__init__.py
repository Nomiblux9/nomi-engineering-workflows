"""Nomi Engineering Workflows: agent-neutral engineering workflows."""

import json
import tomllib
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

_DISTRIBUTION_NAME = "nomi-engineering-workflows"


def _is_editable_checkout(installed, root: Path) -> bool:
    try:
        origin = json.loads(installed.read_text("direct_url.json") or "{}")
        if origin.get("dir_info", {}).get("editable") is not True:
            return False
        url = urlsplit(origin["url"])
        if url.scheme != "file":
            return False
        path = f"//{url.netloc}{url.path}" if url.netloc else url.path
        return Path(url2pathname(path)).resolve() == root
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return False


def _resolve_version() -> str:
    source = Path(__file__).resolve().parent.parent
    root = source.parent
    try:
        installed = distribution(_DISTRIBUTION_NAME)
    except PackageNotFoundError:
        installed = None
    else:
        colocated = Path(installed.locate_file("")).resolve() == source
        source_metadata = source.name == "src" and colocated and installed.read_text("PKG-INFO") is not None
        if colocated and not source_metadata and not _is_editable_checkout(installed, root):
            return installed.version
        if not colocated and not _is_editable_checkout(installed, root):
            installed = None

    manifest = root / "pyproject.toml"
    if manifest.is_file():
        with manifest.open("rb") as stream:
            project = tomllib.load(stream).get("project", {})
        if project.get("name") == _DISTRIBUTION_NAME:
            return project["version"]
    if installed is not None:
        return installed.version
    raise PackageNotFoundError(_DISTRIBUTION_NAME)


__version__ = _resolve_version()
