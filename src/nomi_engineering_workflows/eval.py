from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _norm_path(value: str) -> str:
    normalized = value.replace("\\", "/").lower()
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def _text(finding: dict[str, Any]) -> str:
    return " ".join(
        str(finding.get(key, ""))
        for key in ("rule_id", "title", "suggestion")
    ) + " " + json.dumps(finding.get("evidence", ""), ensure_ascii=False)


def finding_matches(expected: dict[str, Any], predicted: dict[str, Any]) -> bool:
    expected_file = _norm_path(str(expected.get("file", "")))
    predicted_file = _norm_path(str(predicted.get("file", "")))
    if expected_file and not (predicted_file == expected_file or predicted_file.endswith("/" + expected_file) or expected_file.endswith("/" + predicted_file)):
        return False
    expected_line = expected.get("line")
    predicted_line = predicted.get("line")
    tolerance = int(expected.get("line_tolerance", 3))
    if isinstance(expected_line, int) and isinstance(predicted_line, int):
        if abs(expected_line - predicted_line) > tolerance:
            return False
    elif isinstance(expected_line, int) and expected.get("require_line", False):
        return False

    expected_rule = str(expected.get("rule_id", "")).strip().lower()
    predicted_rule = str(predicted.get("rule_id", "")).strip().lower()
    if expected_rule:
        return predicted_rule == expected_rule

    keywords = [str(k).lower() for k in expected.get("any_keywords", [])]
    if keywords:
        haystack = _text(predicted).lower()
        return any(keyword in haystack for keyword in keywords)
    return True


def _precision_recall_f1(tp: int, fp: int, fn: int) -> dict[str, float | int]:
    precision = 1.0 if tp + fp == 0 else tp / (tp + fp)
    recall = 1.0 if tp + fn == 0 else tp / (tp + fn)
    f1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate(expected: dict[str, Any], predicted: list[dict[str, Any]], metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    expected_findings = [item for item in expected.get("expected_findings", []) if isinstance(item, dict)]
    predicted_findings = [item for item in predicted if isinstance(item, dict)]
    matched_expected: set[int] = set()
    matched_predicted: set[int] = set()
    for expected_index, expected_item in enumerate(expected_findings):
        for predicted_index, predicted_item in enumerate(predicted_findings):
            if predicted_index in matched_predicted:
                continue
            if finding_matches(expected_item, predicted_item):
                matched_expected.add(expected_index)
                matched_predicted.add(predicted_index)
                break
    tp = len(matched_expected)
    fp = len(predicted_findings) - tp
    fn = len(expected_findings) - tp
    result: dict[str, Any] = {
        "case_id": expected.get("case_id", "unknown"),
        "metrics": _precision_recall_f1(tp, fp, fn),
        "matched_expected_ids": [expected_findings[i].get("id", str(i)) for i in sorted(matched_expected)],
        "missed_expected_ids": [expected_findings[i].get("id", str(i)) for i in range(len(expected_findings)) if i not in matched_expected],
        "false_positive_titles": [predicted_findings[i].get("title", "") for i in range(len(predicted_findings)) if i not in matched_predicted],
    }
    result.update(metadata or {})
    return result


def load_predicted(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict):
        if isinstance(data.get("advisory"), dict):
            findings = data["advisory"].get("findings", [])
            return [f for f in findings if isinstance(f, dict) and f.get("verification", {}).get("status") != "refuted"]
        findings = data.get("findings", [])
        if isinstance(findings, list):
            return [f for f in findings if isinstance(f, dict)]
    raise ValueError(f"Unsupported prediction file shape: {path}")


def evaluate_files(expected_path: Path, predicted_path: Path) -> dict[str, Any]:
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    predicted = load_predicted(predicted_path)
    metrics = evaluate(expected, predicted)
    if isinstance(expected, dict):
        for metadata_key in ("cost", "tokens", "duration_seconds"):
            if metadata_key in (expected.get("expected_metadata", {}) or {}):
                metrics.setdefault("expected_metadata", {})[metadata_key] = expected["expected_metadata"][metadata_key]
    return metrics
