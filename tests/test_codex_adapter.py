from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from nomi_engineering_workflows.adapters import AdapterError
from nomi_engineering_workflows.adapters.codex import _response
from nomi_engineering_workflows.adapters.codex_evidence import dispatch


class CodexAdapterTests(unittest.TestCase):
    def test_completed_turn_validates_final_answer_and_records_metadata(self):
        events = [
            {"type": "thread.started", "model": "fixture-model"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "progress"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": '{"findings": []}'}},
            {"type": "turn.completed", "usage": {"input_tokens": 12}},
        ]
        process = subprocess.CompletedProcess([], 0, "\n".join(map(json.dumps, events)), "")
        response = _response(process, {"type": "object", "required": ["findings"]}, "codex-cli fixture")
        self.assertEqual(response.data, {"findings": []})
        self.assertEqual(response.usage, {
            "cli_version": "codex-cli fixture", "model": "fixture-model", "reported": {"input_tokens": 12},
        })
        with self.assertRaisesRegex(AdapterError, "schema"):
            _response(process, {"required": ["verifications"]}, "codex-cli fixture")

    def test_interrupted_turn_never_uses_partial_answer(self):
        events = [
            {"type": "item.completed", "item": {"type": "agent_message", "text": '{"findings": []}'}},
            {"type": "turn.failed", "error": {"message": "quota exhausted"}},
        ]
        process = subprocess.CompletedProcess([], 1, "\n".join(map(json.dumps, events)), "")
        with self.assertRaisesRegex(AdapterError, "quota exhausted"):
            _response(process, None, "codex-cli fixture")

    def test_evidence_server_only_reads_pinned_or_generated_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo = root / "repo"
            repo.mkdir()
            (root / "deterministic.stdout.log").write_text("gate passed\n")
            (root / "private.txt").write_text("not review evidence\n")
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / "sample.py").write_text("value = 1\n")
            subprocess.run(["git", "-C", str(repo), "add", "sample.py"], check=True)
            (repo / "sample.py").write_text("value = 2\n")

            def call(name, path):
                return dispatch(repo, root, {"id": 1, "method": "tools/call",
                                             "params": {"name": name, "arguments": {"path": path}}})["result"]

            self.assertEqual(call("read_file", "sample.py")["content"][0]["text"], "1: value = 1")
            self.assertEqual(call("read_artifact", "deterministic.stdout.log")["content"][0]["text"], "1: gate passed")
            for path in ("private.txt", "../deterministic.stdout.log", ".git/config"):
                self.assertTrue(call("read_artifact", path)["isError"])
            self.assertTrue(call("exec", "sample.py")["isError"])

    def test_evidence_cursor_recovers_long_source_and_diff_lines(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            long_line = "a" * 1000 + "界" * 1000 + "tail"
            (repo / "sample.py").write_text(long_line + "\nnext\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "sample.py"], check=True)

            def call(name, cursor):
                result = dispatch(repo, repo, {"id": 1, "method": "tools/call", "params": {
                    "name": name, "arguments": {"path": "sample.py", **cursor},
                }})["result"]
                self.assertFalse(result.get("isError"), result)
                return result["content"][0]["text"]

            for name, start, expected in (("read_file", 1, long_line), ("diff", 7, "+" + long_line)):
                with self.subTest(tool=name):
                    first = call(name, {"start": start})
                    self.assertEqual(first, f"{start}: {expected[:1000]}\nNext page: start={start}, column=1001")
                    second = call(name, {"start": start, "column": 1001})
                    self.assertEqual(second,
                                     f"{start} (column 1001): {expected[1000:2000]}\n"
                                     f"Next page: start={start}, column=2001")
                    last = call(name, {"start": start, "column": 2001})
                    following = "next" if name == "read_file" else "+next"
                    self.assertEqual(last, f"{start} (column 2001): {expected[2000:]}\n{start + 1}: {following}")
