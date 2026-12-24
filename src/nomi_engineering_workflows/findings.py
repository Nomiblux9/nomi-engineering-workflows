"""Keep the verifier's input order stable and every merged claim traceable."""
from __future__ import annotations

import posixpath
from pathlib import Path

SEVERITIES = ("low", "medium", "high", "critical")


def _entrypoint(item: dict) -> str:
    symbol = item.get("entrypoint")
    return symbol.strip() if isinstance(symbol, str) else ""


def prepare(finding: dict, source: str, taste: dict, checkout: Path) -> dict:
    item = dict(finding)
    if item["severity"] not in SEVERITIES or type(item["line"]) is not int or not isinstance(item["title"], str):
        raise ValueError("Invalid advisory finding")
    if not isinstance(item.get("rule_id"), str):
        item.pop("rule_id", None)
    for key in ("contract", "candidate_indices", "rule_ids", "observations", "duplicate_of"):
        item.pop(key, None)
    reported_sources = item.get("sources")
    if reported_sources is not None:
        if not isinstance(reported_sources, list):
            item.pop("sources", None)
        else:
            item["sources"] = [source for source in reported_sources if isinstance(source, dict)]
    item["source_tool"] = source
    check = item.get("verification", {}).get("test")
    if isinstance(check, str):
        item["suggested_check"] = check
    item["verification"] = {"method": "agent-review", "status": "unverified"}
    path = posixpath.normpath(item["file"].replace("\\", "/"))
    item["file"] = path.removeprefix(checkout.as_posix() + "/")
    claimed = item.pop("taste_ids", [])
    if isinstance(claimed, list):
        applicable = taste.get("by_file", {}).get(item["file"], [])
        accepted = [key for key in applicable if key in claimed]
        if accepted:
            item["taste_ids"] = accepted
    return item


def _combine(primary: dict, other: dict) -> None:
    for key in ("sources", "rule_ids", "taste_ids"):
        for value in other.get(key, []):
            if value not in primary.setdefault(key, []):
                primary[key].append(value)
    if not primary.get("rule_id") and primary["rule_ids"]:
        primary["rule_id"] = primary["rule_ids"][0]
    primary["severity"] = max(primary["severity"], other["severity"], key=SEVERITIES.index)
    primary["observations"].extend(other["observations"])


def group_candidates(items: list[dict]) -> list[dict]:
    groups = {}
    for index, item in enumerate(items):
        title = " ".join(item["title"].casefold().split()).rstrip(".。")
        key = (item["file"], item["line"], title, _entrypoint(item), bool(item.get("conflict")))
        if (item["line"] <= 0 or item["file"] in ("<unknown>", ".")
                or title in ("", "ocr finding", "openqodex finding")):
            key = index
        observation = {k: v for k, v in item.items() if k != "verification"}
        group = dict(item, sources=[item["source_tool"]], observations=[observation],
                     rule_ids=[item["rule_id"]] if item.get("rule_id") else [])
        if key in groups:
            _combine(groups[key], group)
        else:
            groups[key] = group
    return list(groups.values())


def merge_duplicates(items: list[dict], warnings: list[str]) -> list[dict]:
    """Only fold independently checked claims into an earlier, consistent root."""
    removed = set()
    for i, item in enumerate(items):
        item["candidate_indices"] = [i]
        target = item.pop("duplicate_of", None)
        if target is None:
            continue
        status = item["verification"]["status"]
        if (type(target) is not int or not 0 <= target < i or target in removed
                or status == "unverified" or items[target]["verification"]["status"] != status
                or _entrypoint(item) != _entrypoint(items[target])):
            warnings.append(f"invalid or conflicting duplicate_of for finding_index: {i}")
            continue
        items[target]["candidate_indices"].append(i)
        _combine(items[target], item)
        removed.add(i)
    return [item for i, item in enumerate(items) if i not in removed]
