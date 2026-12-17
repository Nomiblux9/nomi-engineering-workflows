from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from nomi_engineering_workflows.adapters import AdapterError, AgentRequest, DshAdapter


class DshAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _fake(self, body: str) -> DshAdapter:
        script = self.root / "fake_dsh.py"
        script.write_text(body, encoding="utf-8")
        return DshAdapter(command=[sys.executable, str(script)])

    def _request(self, schema: dict | None = None) -> AgentRequest:
        return AgentRequest(
            step_id="semantic_review",
            prompt="review this change",
            schema=schema,
            cwd=self.root,
            run_dir=self.root,
            timeout_seconds=30,
        )

    def test_reads_final_event_and_validates_schema(self) -> None:
        adapter = self._fake(
            "import json,sys\n"
            "prompt=sys.stdin.read()\n"
            "assert '--profile' in sys.argv and 'headless' in sys.argv and '--json' in sys.argv\n"
            "assert 'review this change' in prompt and 'Required structured output' in prompt\n"
            "print(json.dumps({'type':'session','sessionId':'fake'}))\n"
            "answer={'findings': []}\n"
            "print(json.dumps({'type':'final','text':'```json\\n'+json.dumps(answer)+'\\n```','reason':{'kind':'completed'}}))\n"
        )
        schema = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array"}}}
        response = adapter.invoke(self._request(schema))
        self.assertEqual(response.data, {"findings": []})
        self.assertEqual(adapter.name, "dsh")
        self.assertIn("duration_seconds", response.usage)

    def test_invalid_json_is_rejected(self) -> None:
        adapter = self._fake(
            "import json\n"
            "print(json.dumps({'type':'final','text':'not json','reason':{'kind':'completed'}}))\n"
        )
        with self.assertRaises(AdapterError):
            adapter.invoke(self._request())

    def test_schema_violation_is_rejected(self) -> None:
        adapter = self._fake(
            "import json\n"
            "print(json.dumps({'type':'final','text':json.dumps({'findings': 'wrong'}),'reason':{'kind':'completed'}}))\n"
        )
        schema = {"type": "object", "required": ["findings"], "properties": {"findings": {"type": "array"}}}
        with self.assertRaises(AdapterError):
            adapter.invoke(self._request(schema))

    def test_nonzero_exit_or_missing_final_is_rejected(self) -> None:
        adapter = self._fake(
            "import json,sys\n"
            "print(json.dumps({'type':'final','text':json.dumps({'findings': []})}))\n"
            "sys.stderr.write('simulated failure')\n"
            "sys.exit(1)\n"
        )
        with self.assertRaises(AdapterError):
            adapter.invoke(self._request())
        no_final = self._fake("print('not an event')\n")
        with self.assertRaises(AdapterError):
            no_final.invoke(self._request())


if __name__ == "__main__":
    unittest.main()
