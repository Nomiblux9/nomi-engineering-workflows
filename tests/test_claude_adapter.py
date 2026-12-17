from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from nomi_engineering_workflows.adapters import AdapterError, AgentRequest, ClaudeAdapter


class ClaudeAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _fake(self, body: str) -> ClaudeAdapter:
        script = self.root / "fake_claude.py"
        script.write_text(body, encoding="utf-8")
        return ClaudeAdapter(command=[sys.executable, str(script)])

    def _request(self, schema: dict | None = None) -> AgentRequest:
        return AgentRequest(
            step_id="semantic_review",
            prompt="review this change",
            schema=schema,
            cwd=self.root,
            run_dir=self.root,
            timeout_seconds=30,
        )

    def test_runs_claude_print_mode_read_only_and_parses_result_envelope(self) -> None:
        adapter = self._fake(
            "import json,sys\n"
            "args=sys.argv[1:]\n"
            "assert args[0]=='-p'\n"
            "assert args[args.index('--output-format')+1]=='json'\n"
            "assert '--no-session-persistence' in args\n"
            "assert args[args.index('--permission-mode')+1]=='dontAsk'\n"
            "assert args[args.index('--permission-prompts')+1]=='none'\n"
            "assert 'Read' in args[args.index('--tools')+1] and 'Bash' in args[args.index('--tools')+1]\n"
            "allowed=args[args.index('--allowedTools')+1]\n"
            "assert 'Read' in allowed and 'Bash(git diff:*)' in allowed\n"
            "assert 'Edit' not in allowed and 'Write' not in allowed\n"
            "prompt=sys.stdin.read()\n"
            "assert 'review this change' in prompt and 'Required structured output' in prompt\n"
            "answer={'findings': []}\n"
            "print(json.dumps({'type':'result','subtype':'success','is_error':False,'result':'```json\\n'+json.dumps(answer)+'\\n```','duration_ms':12,'num_turns':1,'total_cost_usd':0.001,'usage':{'input_tokens':10,'output_tokens':5}}))\n"
        )
        schema = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array"}}}
        response = adapter.invoke(self._request(schema))
        self.assertEqual(response.data, {"findings": []})
        self.assertEqual(adapter.name, "claude")
        self.assertIn("duration_seconds", response.usage)
        self.assertEqual(response.usage["reported"]["total_cost_usd"], 0.001)
        self.assertEqual(response.usage["reported"]["num_turns"], 1)

    def test_accepts_prevalidated_structured_output_field(self) -> None:
        adapter = self._fake(
            "import json\n"
            "print(json.dumps({'type':'result','subtype':'success','is_error':False,'result':'ignored','structured_output':{'findings':[{'title':'from structured output'}]}}))\n"
        )
        schema = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array"}}}
        response = adapter.invoke(self._request(schema))
        self.assertEqual(response.data["findings"][0]["title"], "from structured output")
        self.assertIn("from structured output", response.raw_text)

    def test_invalid_json_is_rejected(self) -> None:
        adapter = self._fake(
            "import json\n"
            "print(json.dumps({'type':'result','is_error':False,'result':'not json'}))\n"
        )
        with self.assertRaises(AdapterError):
            adapter.invoke(self._request())

    def test_schema_violation_is_rejected(self) -> None:
        adapter = self._fake(
            "import json\n"
            "print(json.dumps({'type':'result','is_error':False,'result':json.dumps({'findings':'wrong'})}))\n"
        )
        schema = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array"}}}
        with self.assertRaises(AdapterError):
            adapter.invoke(self._request(schema))

    def test_error_envelope_and_nonzero_exit_are_rejected(self) -> None:
        error_adapter = self._fake(
            "import json,sys\n"
            "print(json.dumps({'type':'result','subtype':'error_during_execution','is_error':True,'result':'Not logged in · Please run /login'}))\n"
            "sys.exit(1)\n"
        )
        with self.assertRaises(AdapterError) as raised:
            error_adapter.invoke(self._request())
        self.assertIn("Not logged in", str(raised.exception))
        self.assertIn("exit 1", str(raised.exception))

        missing_envelope = self._fake("print('plain text instead of a JSON envelope')\n")
        with self.assertRaises(AdapterError) as missing:
            missing_envelope.invoke(self._request())
        self.assertIn("JSON result envelope", str(missing.exception))


if __name__ == "__main__":
    unittest.main()
