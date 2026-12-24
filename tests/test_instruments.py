from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from nomi_engineering_workflows.instruments import (
    InstrumentError,
    InstrumentRequest,
    OcrInstrument,
    OpenQodexInstrument,
)


class InstrumentTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / ".scratch").mkdir()
        (self.repo / ".scratch" / "context.md").write_text("# Goal\nKeep cancellation wired.\n", encoding="utf-8")
        self.run_dir = self.root / "run"
        self.request = InstrumentRequest(
            step_id="ocr_review",
            repo=self.repo,
            run_dir=self.run_dir,
            scope={
                "changed_files": ["src/app.py"],
                "exclusion_patterns": ["**/bin/**", "**/obj/**"],
                "context_file": ".scratch/context.md",
                "context_text": "# Goal\nKeep cancellation wired.",
            },
            timeout_seconds=30,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _script(self, name: str, body: str) -> list[str]:
        script = self.root / name
        script.write_text(body, encoding="utf-8")
        return [sys.executable, str(script)]

    def test_invalid_env_command_raises_instrument_error(self) -> None:
        with mock.patch.dict(os.environ, {"NOMI_WORKFLOWS_OCR_COMMAND": "[not json"}):
            with self.assertRaises(InstrumentError):
                OcrInstrument()
        with mock.patch.dict(os.environ, {"NOMI_WORKFLOWS_OPENQODEX_COMMAND": "[]"}):
            with self.assertRaises(InstrumentError):
                OpenQodexInstrument()

    def test_ocr_runs_workspace_review_and_normalizes_comments(self) -> None:
        command = self._script(
            "fake_ocr.py",
            "\n".join([
                "import json, pathlib, sys",
                "args = sys.argv[1:]",
                "assert args[0] == 'review'",
                "assert args[args.index('--audience') + 1] == 'agent'",
                "assert args[args.index('--format') + 1] == 'json'",
                "assert args[args.index('--repo') + 1] == " + repr(str(self.repo.resolve())),
                "assert '**/bin/**' in args[args.index('--exclude') + 1]",
                "assert args[args.index('--background-file') + 1].endswith('context.md')",
                "out = pathlib.Path(args[args.index('--output') + 1])",
                "payload = {",
                "  'status': 'success',",
                "  'llm': {'provider': 'anthropic', 'model': 'test-model'},",
                "  'summary': {'files_reviewed': 1, 'comments': 2, 'total_tokens': 123, 'elapsed': '2s'},",
                "  'comments': [",
                "    {'path': 'src/app.py', 'content': 'Token is not forwarded.\\nUse the overload.',",
                "     'start_line': 42, 'end_line': 44, 'existing_code': 'await SendAsync();',",
                "     'suggestion_code': 'await SendAsync(cancellationToken);', 'severity': 'high', 'category': 'bug'},",
                "    {'path': 'src/other.py', 'content': '# Possible null dereference\\nDetails',",
                "     'start_line': 0, 'end_line': 0},",
                "  ],",
                "}",
                "out.write_text(json.dumps(payload), encoding='utf-8')",
                "print('fake ocr stdout')",
            ]),
        )
        instrument = OcrInstrument(command=command)
        response = instrument.review(self.request)

        metadata = response.metadata
        self.assertEqual(metadata["status"], "COMPLETED")
        self.assertEqual(metadata["outcome"], "success")
        self.assertEqual(metadata["returncode"], 0)
        self.assertEqual(metadata["findings_count"], 2)
        self.assertEqual(metadata["llm"]["model"], "test-model")
        self.assertEqual(metadata["summary"]["total_tokens"], 123)
        self.assertTrue(Path(metadata["raw_output"]).is_file())
        self.assertIn("fake ocr stdout", Path(metadata["stdout_log"]).read_text(encoding="utf-8"))

        first, second = response.findings
        self.assertEqual(first["source_tool"], "ocr")
        self.assertEqual(first["file"], "src/app.py")
        self.assertEqual(first["line"], 42)
        self.assertEqual(first["severity"], "high")
        self.assertEqual(first["category"], "bug")
        self.assertEqual(first["rule_id"], "OCR")
        self.assertEqual(first["title"], "Token is not forwarded.")
        self.assertEqual(first["evidence"]["existing_code"], "await SendAsync();")
        self.assertEqual(first["suggestion"], "await SendAsync(cancellationToken);")
        self.assertEqual(first["verification"]["status"], "unverified")
        self.assertEqual(second["line"], 0)
        self.assertEqual(second["severity"], "medium")
        self.assertEqual(second["category"], "other")
        self.assertEqual(second["title"], "Possible null dereference")
        self.assertIn("Details", second["suggestion"])

    def test_ocr_warnings_mark_instrument_partial(self) -> None:
        command = self._script(
            "fake_ocr_warn.py",
            "\n".join([
                "import json, pathlib, sys",
                "args = sys.argv[1:]",
                "out = pathlib.Path(args[args.index('--output') + 1])",
                "out.write_text(json.dumps({'status': 'completed_with_warnings', 'warnings': ['src/b.cs: timeout'], 'comments': []}), encoding='utf-8')",
            ]),
        )
        response = OcrInstrument(command=command).review(self.request)
        self.assertEqual(response.findings, [])
        self.assertEqual(response.metadata["status"], "PARTIAL")
        self.assertEqual(response.metadata["warnings"], ["src/b.cs: timeout"])

    def test_ocr_failure_envelope_is_rejected(self) -> None:
        command = self._script(
            "fake_ocr_fail.py",
            "\n".join([
                "import json, pathlib, sys",
                "args = sys.argv[1:]",
                "out = pathlib.Path(args[args.index('--output') + 1])",
                "payload = {'status': 'failed', 'message': 'Review failed: provider error', 'comments': None,",
                "           'manifest': {'terminal_state': 'failed', 'coverage': {'failed': [{'path': 'sample.py', 'classification': 'provider'}]}}}",
                "out.write_text(json.dumps(payload), encoding='utf-8')",
                "print('Error: review failed: provider error', file=sys.stderr)",
                "sys.exit(1)",
            ]),
        )
        with self.assertRaises(InstrumentError) as raised:
            OcrInstrument(command=command).review(self.request)
        self.assertIn("exit 1", str(raised.exception))
        self.assertIn("provider error", str(raised.exception))
        self.assertEqual(raised.exception.metadata["returncode"], 1)
        self.assertEqual(raised.exception.metadata["outcome"], "failed")
        self.assertEqual(raised.exception.metadata["failed_items"][0]["classification"], "provider")

    def test_openqodex_accepts_threshold_exit_code_and_normalizes_report(self) -> None:
        report = {
            "version": 1,
            "kind": "review",
            "verdict": "passed",
            "summary": "Reviewed the change.",
            "findings": [
                {
                    "origin": "agent",
                    "severity": "major",
                    "category": "logic",
                    "confidence": 1,
                    "file_path": "src/app.py",
                    "line_number": 17,
                    "line_end": 18,
                    "title": "Planted major issue",
                    "description": "This changed line introduces an unsafe operation.",
                    "suggested_change": None,
                    "source": None,
                    "problem": "Unsafe operation.",
                    "consequence": "This path can fail.",
                    "fix": "Correct the flagged operation.",
                    "notes": [],
                },
                {
                    "origin": "scanner",
                    "severity": "critical",
                    "category": "security",
                    "confidence": 0.9,
                    "file_path": "src/auth.py",
                    "line_number": 9,
                    "line_end": 9,
                    "title": "Hardcoded credential",
                    "description": "A credential is in source.",
                    "suggested_change": "secret = os.environ['TOKEN']",
                    "source": "gitleaks:generic-api-key",
                    "problem": "Secret committed.",
                    "consequence": "Credential leak.",
                    "fix": "",
                    "notes": [],
                },
            ],
            "possible": [],
            "low_confidence": [],
            "outside_change": [],
            "not_reviewed": [],
            "dropped": [],
            "observations": [],
            "completion": {
                "status": "complete",
                "reviewer": {
                    "driver": "claude",
                    "version": "2.1.0",
                    "effort": "medium",
                    "rounds": 3,
                    "usage": {"turns": 3, "input_tokens": 100, "output_tokens": 20, "cost_usd": 0.01},
                },
            },
        }
        command = self._script(
            "fake_openqodex.py",
            "\n".join([
                "import json, pathlib, sys",
                "args = sys.argv[1:]",
                "assert args[0] == 'review'",
                "assert '--uncommitted' in args and '--no-install' in args",
                "assert args[args.index('--cwd') + 1] == " + repr(str(self.repo.resolve())),
                "report_dir = pathlib.Path(args[args.index('--report-dir') + 1])",
                "report_dir.mkdir(parents=True, exist_ok=True)",
                "(report_dir / 'report.json').write_text(" + repr(json.dumps(report, ensure_ascii=False)) + ", encoding='utf-8')",
                "(report_dir / 'report.md').write_text('# report', encoding='utf-8')",
                "print('fake receipt')",
                "print('threshold finding', file=sys.stderr)",
                "sys.exit(1)",
            ]),
        )
        response = OpenQodexInstrument(command=command).review(self.request)
        metadata = response.metadata
        self.assertEqual(metadata["status"], "COMPLETED")
        self.assertEqual(metadata["returncode"], 1)
        self.assertEqual(metadata["verdict"], "passed")
        self.assertEqual(metadata["reviewer"]["driver"], "claude")
        self.assertEqual(metadata["usage"]["cost_usd"], 0.01)
        self.assertEqual(metadata["counts"]["possible"], 0)
        self.assertTrue(Path(metadata["raw_output"]).is_file())
        self.assertTrue(Path(metadata["report_markdown"]).is_file())
        self.assertEqual(metadata["report_summary"], "Reviewed the change.")

        first, second = response.findings
        self.assertEqual(first["source_tool"], "openqodex")
        self.assertEqual(first["file"], "src/app.py")
        self.assertEqual(first["line"], 17)
        self.assertEqual(first["severity"], "high")
        self.assertEqual(first["category"], "bug")
        self.assertEqual(first["rule_id"], "OPENQODEX")
        self.assertEqual(first["title"], "Planted major issue")
        self.assertEqual(first["suggestion"], "Correct the flagged operation.")
        self.assertEqual(first["evidence"]["problem"], "Unsafe operation.")
        self.assertEqual(first["evidence"]["line_end"], 18)
        self.assertEqual(first["verification"]["status"], "unverified")
        self.assertEqual(first["raw_severity"], "major")
        self.assertEqual(second["severity"], "critical")
        self.assertEqual(second["category"], "security")
        self.assertEqual(second["rule_id"], "gitleaks:generic-api-key")
        self.assertEqual(second["suggestion"], "secret = os.environ['TOKEN']")
        self.assertEqual(second["verification"]["method"], "static-analysis")

    def test_openqodex_incomplete_or_failed_process_is_rejected(self) -> None:
        command = self._script(
            "fake_openqodex_fail.py",
            "import sys\nprint('openqodex failed: simulated platform failure', file=sys.stderr)\nsys.exit(2)\n",
        )
        with self.assertRaises(InstrumentError) as raised:
            OpenQodexInstrument(command=command).review(self.request)
        self.assertIn("exit 2", str(raised.exception))
        self.assertEqual(raised.exception.metadata["returncode"], 2)
        self.assertTrue(Path(raised.exception.metadata["stderr_log"]).is_file())

        no_report = self._script("fake_openqodex_missing.py", "print('finished without report')\n")
        with self.assertRaises(InstrumentError) as missing:
            OpenQodexInstrument(command=no_report).review(self.request)
        self.assertIn("did not write its JSON report", str(missing.exception))


if __name__ == "__main__":
    unittest.main()
