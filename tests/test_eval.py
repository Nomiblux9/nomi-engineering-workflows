from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from nomi_engineering_workflows.eval import evaluate, evaluate_files, finding_matches, load_predicted


class EvalTests(unittest.TestCase):
    def test_metrics_for_one_tp_one_fp_one_fn(self) -> None:
        expected = {
            "case_id": "case-a",
            "expected_findings": [
                {"id": "e1", "rule_id": "CR-ASYNC-001", "file": "src/a.cs", "line": 10},
                {"id": "e2", "rule_id": "CR-SEC-001", "file": "src/b.cs"},
            ],
        }
        predicted = [
            {"rule_id": "CR-ASYNC-001", "file": "src/a.cs", "line": 12, "title": "token"},
            {"rule_id": "CR-OTHER-999", "file": "src/b.cs", "line": 4, "title": "noise"},
        ]
        result = evaluate(expected, predicted)
        self.assertEqual(result["metrics"], {"tp": 1, "fp": 1, "fn": 1, "precision": 0.5, "recall": 0.5, "f1": 0.5})
        self.assertEqual(result["matched_expected_ids"], ["e1"])
        self.assertEqual(result["missed_expected_ids"], ["e2"])

    def test_negative_control_perfect_when_no_false_positive(self) -> None:
        result = evaluate({"case_id": "neg", "expected_findings": []}, [])
        self.assertEqual(result["metrics"]["precision"], 1.0)
        self.assertEqual(result["metrics"]["recall"], 1.0)
        self.assertEqual(result["metrics"]["f1"], 1.0)
        false_positive = evaluate({"case_id": "neg", "expected_findings": []}, [{"title": "style nit"}])
        self.assertEqual(false_positive["metrics"]["fp"], 1)
        self.assertEqual(false_positive["metrics"]["precision"], 0.0)

    def test_keyword_and_file_matching(self) -> None:
        expected = {"file": "src/a.cs", "any_keywords": ["todo-nonmatching", "cancellation"]}
        self.assertTrue(finding_matches(expected, {"file": "repo/src/a.cs", "title": "Missing cancellation"}))
        self.assertFalse(finding_matches(expected, {"file": "src/a.cs", "title": "unrelated"}))
        self.assertFalse(finding_matches({"file": "src/a.cs"}, {"file": "src/b.cs", "title": "cancellation"}))

    def test_line_tolerance_is_applied(self) -> None:
        expected = {"rule_id": "R1", "file": "src/a.cs", "line": 10, "line_tolerance": 1}
        self.assertFalse(finding_matches(expected, {"rule_id": "R1", "file": "src/a.cs", "line": 12}))
        self.assertTrue(finding_matches(expected, {"rule_id": "R1", "file": "src/a.cs", "line": 11}))

    def test_review_json_loader_ignores_refuted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "review.json"
            path.write_text(json.dumps({
                "advisory": {"findings": [
                    {"title": "kept", "verification": {"status": "confirmed"}},
                    {"title": "refuted", "verification": {"status": "refuted"}},
                ]}
            }), encoding="utf-8")
            findings = load_predicted(path)
            self.assertEqual([f["title"] for f in findings], ["kept"])

    def test_evaluate_files_reads_expected_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            expected = Path(tmp) / "expected.json"
            predicted = Path(tmp) / "predicted.json"
            expected.write_text(json.dumps({"case_id": "x", "expected_findings": [{"rule_id": "R", "file": "a.cs"}]}), encoding="utf-8")
            predicted.write_text(json.dumps({"findings": [{"rule_id": "R", "file": "a.cs"}]}), encoding="utf-8")
            result = evaluate_files(expected, predicted)
            self.assertEqual(result["metrics"]["tp"], 1)
            self.assertEqual(result["metrics"]["f1"], 1.0)


if __name__ == "__main__":
    unittest.main()
