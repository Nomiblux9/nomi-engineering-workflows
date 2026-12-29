import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills" / "code-taste"
SCRIPT = SKILL / "scripts" / "preflight.py"
SETTINGS = SKILL / "references" / "claude-preflight.example.json"
TARGET = "src/engine.py"
EVIDENCE = {
    "caller": ("clients/edge.py", "from engine import dispatch"),
    "test": ("tests/test_dispatch.py", "assert dispatch([]) == 0"),
    "signed": ("qa/approval/reference.py", "assert dispatch([]) == 1"),
    "manual": ("docs/integration/api.md", "Empty dispatch requests return zero."),
    "deployment": ("ops/sites/prod.ini", "dispatch=oak"),
    "mapping": ("ops/channels.csv", "oak,v1"),
}


class PreflightTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="nomi preflight ")
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.git("init", "-q")
        self.write(TARGET, "def dispatch(items): return 0")
        for path, text in EVIDENCE.values():
            self.write(path, text)
        self.git("add", ".")
        self.commit("sign initial contract")
        self.signed_commit = self.git("rev-parse", "HEAD").strip()
        self.git("rm", "-q", EVIDENCE["signed"][0])
        self.commit("archive approval")
        self.env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.repo)}
        hook_path = self.repo / SCRIPT.relative_to(SKILL.parents[1])
        self.write(hook_path.relative_to(self.repo), SCRIPT.read_text())
        self.settings = json.loads(SETTINGS.read_text())["hooks"]
        self.assertEqual(self.hook("UserPromptSubmit").returncode, 0)

    def write(self, path, text):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text + "\n", encoding="utf-8")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def commit(self, message):
        self.git("-c", "user.name=Preflight Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", message)

    def run_cli(self, *args, payload=None):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], cwd=self.repo,
                              input=json.dumps(payload), capture_output=True, text=True, env=self.env)

    def hook(self, event="PreToolUse", tool="Edit", path=TARGET, session="test-session", tool_id="tool-1", **inputs):
        entry = self.settings[event][0]
        if event in {"PreToolUse", "PostToolUse"}:
            self.assertIsNotNone(re.fullmatch(entry["matcher"], tool))
        field = "notebook_path" if tool == "NotebookEdit" else "file_path"
        payload = {"hook_event_name": event, "session_id": session, "cwd": str(self.repo),
                   "tool_name": tool, "tool_use_id": tool_id,
                   "tool_input": {field: str(self.repo / path), **inputs}}
        return subprocess.run(entry["hooks"][0]["command"], shell=True, input=json.dumps(payload),
                              cwd=self.repo, capture_output=True, text=True, env=self.env)

    def collect(self, *paths, extras=()):
        result = self.run_cli("collect", "--session", "test-session", "--symbol", "dispatch", *extras, *paths)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def decision(self, packet, status="ready"):
        reviews = {}
        for kind, (path, text) in EVIDENCE.items():
            citation = next(item for item in packet["evidence"][kind]["candidates"] if item["path"] == path)
            self.assertEqual(citation["commit"], self.signed_commit if kind == "signed" else None)
            self.assertIn(text, citation["text"])
            anchor = "oak" if kind in {"deployment", "mapping"} else "dispatch"
            reviews[kind] = {"refs": [{"id": citation["id"], "line": 1, "anchor": anchor}], "fact": text}
        return {"packet_id": packet["packet_id"], "status": status,
                "entrypoint": "dispatch", "input": "An empty production request",
                "before": "Returns zero", "after": "Returns one",
                "reason": "Use the signed empty request result for the production caller",
                "reason_ref": {"id": reviews["signed"]["refs"][0]["id"], "line": 1},
                "verify": {"action": "Call dispatch([])", "expected": "Returns one"}, "reviews": reviews}

    def submit(self, decision):
        return self.run_cli("decide", "--session", "test-session", payload=decision)

    def test_requires_current_scoped_evidence_before_edit(self):
        self.assertEqual(self.hook().returncode, 2)
        decision = self.decision(self.collect(TARGET))
        self.assertEqual(self.hook().returncode, 2)
        result = self.submit(decision)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.hook().returncode, 0)
        self.write(TARGET, "def dispatch(items): return 1")
        self.assertEqual(self.hook("PostToolUse").returncode, 0)
        self.assertEqual(self.hook(tool="Write", tool_id="tool-2").returncode, 0)
        self.assertEqual(self.hook(tool="NotebookEdit", path="other.ipynb").returncode, 2)
        self.assertEqual(self.hook(session="another-session").returncode, 2)
        self.assertEqual(self.hook("UserPromptSubmit").returncode, 0)
        self.assertEqual(self.hook().returncode, 2)

    def test_conflict_blocks_target_but_allows_independent_preflight(self):
        packet = self.collect(TARGET)
        decision = self.decision(packet, "conflict")
        self.assertEqual(self.submit(decision).returncode, 0)
        self.assertIn("recorded contract conflict", self.hook().stderr)
        self.assertEqual(self.submit(self.decision(packet)).returncode, 2)
        self.write("independent.py", "def dispatch(items): return len(items)")
        independent = self.collect("independent.py")
        self.assertIn("recorded contract conflict", self.hook().stderr)
        self.assertIn("different evidence packet", self.submit(self.decision(packet)).stderr)
        self.assertEqual(self.submit(self.decision(independent)).returncode, 0)
        self.assertEqual(self.hook(path="independent.py").returncode, 0)
        self.assertEqual(self.hook().returncode, 2)

    def test_rejects_fabricated_or_stale_citations(self):
        decision = self.decision(self.collect(TARGET))
        review = decision["reviews"]["manual"]["refs"][0]
        review["line"] = 800
        self.assertEqual(self.submit(decision).returncode, 2)
        review["line"] = 1
        self.assertEqual(self.submit(decision).returncode, 0)
        self.write(EVIDENCE["manual"][0], "Empty requests return one.")
        self.assertIn("citation is blank or stale", self.hook().stderr)

    def test_rejects_real_but_disconnected_citation(self):
        path = "docs/api/billing.md"
        self.write(path, "Invoice totals use euros.")
        packet = self.collect(TARGET, extras=("--source", f"manual={path}:1"))
        decision = self.decision(packet)
        citation = next(item for item in packet["evidence"]["manual"]["candidates"] if item["path"] == path)
        decision["reviews"]["manual"] = {"fact": "Invoices use euros",
                                          "refs": [{"id": citation["id"], "line": 1, "anchor": "Invoice"}]}
        self.assertIn("disconnected from the entrypoint", self.submit(decision).stderr)
        self.assertEqual(self.hook().returncode, 2)

    def test_requires_a_cited_reason_and_entrypoint_verification(self):
        decision = self.decision(self.collect(TARGET))
        reference = decision.pop("reason_ref")
        self.assertIn("reason_ref", self.submit(decision).stderr)
        decision["reason_ref"] = reference
        decision["verify"]["action"] = "Run some tests"
        self.assertIn("verification action must identify", self.submit(decision).stderr)

    def test_rejects_non_object_verify_payload_cleanly(self):
        decision = self.decision(self.collect(TARGET))
        for value in ([], None, "verify"):
            with self.subTest(value=value):
                decision["verify"] = value
                result = self.submit(decision)
                self.assertEqual(result.returncode, 2)
                self.assertIn("verification must be an object", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_accepts_entrypoint_in_cited_line_with_different_anchor(self):
        decision = self.decision(self.collect(TARGET))
        anchors = {"caller": "engine", "test": "assert", "signed": "assert", "manual": "Empty"}
        for kind, anchor in anchors.items():
            decision["reviews"][kind]["refs"][0]["anchor"] = anchor
        result = self.submit(decision)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.hook().returncode, 0)

    def test_category_does_not_treat_incidental_suffixes_as_tests(self):
        import runpy

        category = runpy.run_path(str(SCRIPT))["category"]
        for path in ("src/Contest.java", "src/Latest.cs", "src/Attest.java"):
            with self.subTest(path=path):
                self.assertEqual(category(path), "caller")
        for path in ("tests/test_dispatch.py", "src/FeatureTest.java", "src/FeatureTests.cs", "src/foo.spec.ts"):
            with self.subTest(path=path):
                self.assertEqual(category(path), "test")

    def test_rejects_empty_session_id_cleanly(self):
        result = self.run_cli("decide", "--session", "", payload=self.decision(self.collect(TARGET)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing or invalid preflight session ID", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_mechanical_checks_actual_content_on_every_write(self):
        packet = self.collect(TARGET)
        self.assertEqual(self.submit({"packet_id": packet["packet_id"], "status": "mechanical"}).returncode, 0)
        changed = "def dispatch(items): return 2\n"
        self.assertIn("only extra blank LF lines", self.hook(tool="Write", content=changed).stderr)
        original = (self.repo / TARGET).read_text()
        self.assertEqual(self.hook(tool="Write", content=original + "\n").returncode, 0)
        self.write(TARGET, original)
        self.assertEqual(self.hook("PostToolUse", tool="Write", content=original + "\n").returncode, 0)
        self.assertIn("only extra blank LF lines", self.hook(tool="Write", tool_id="next", content=changed).stderr)
        self.assertEqual(self.hook(tool="Edit", old_string="0", new_string="2").returncode, 2)

    def run_bash(self, command):
        hook = self.hook(tool="Bash", command=command)
        self.assertEqual(hook.returncode, 0, hook.stderr)
        rewritten = json.loads(hook.stdout)["hookSpecificOutput"]["updatedInput"]["command"]
        return subprocess.run(["/bin/bash", "-c", rewritten], cwd=self.repo, capture_output=True, text=True)

    def test_shell_can_collect_and_submit_without_interpreting_shell_fragments(self):
        script = shlex.quote(str(self.repo / SCRIPT.relative_to(SKILL.parents[1])))
        cli = f"python3 -I {script}"
        collect = self.run_bash(f"{cli} collect --session test-session --symbol dispatch {TARGET}")
        self.assertEqual(collect.returncode, 0, collect.stderr)
        decision = shlex.quote(json.dumps(self.decision(json.loads(collect.stdout))))
        result = self.run_bash(f"{cli} decide --session test-session --json {decision}")
        self.assertEqual(result.returncode, 0, result.stderr)
        malformed = self.run_bash(f"{cli} decide --session test-session --json {decision}; touch bypass")
        self.assertNotEqual(malformed.returncode, 0)
        self.assertFalse((self.repo / "bypass").exists())
        self.assertEqual(self.hook().returncode, 0)
        for tool in ("PowerShell", "mcp__terminal__run_in_terminal", "mcp__terminal__open_terminal_tab"):
            self.assertEqual(self.hook(tool=tool).returncode, 2)

    @unittest.skipUnless(sys.platform == "darwin", "macOS shell sandbox")
    def test_shell_can_verify_but_cannot_write_project_files(self):
        probe = subprocess.run(["/usr/bin/sandbox-exec", "-p", "(version 1) (allow default)", "/usr/bin/true"],
                               capture_output=True, text=True)
        if probe.returncode and "sandbox_apply: Operation not permitted" in probe.stderr:
            self.skipTest("host does not allow a nested macOS sandbox")
        self.assertEqual(probe.returncode, 0, probe.stderr)
        result = self.run_bash('test -f src/engine.py && touch "$TMPDIR/check" && test -f "$TMPDIR/check"')
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_bash("wc -c <<'EOF'\nabc\nEOF")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "4")
        original = (self.repo / TARGET).read_bytes()
        for command in ("printf changed > src/engine.py", "mkdir new-dir", "touch .git/nomi-code-taste/bypass"):
            self.assertNotEqual(self.run_bash(command).returncode, 0, command)
        self.assertEqual((self.repo / TARGET).read_bytes(), original)
        self.assertFalse((self.repo / "new-dir").exists())

    def test_failed_write_cannot_advance_target_fingerprint(self):
        self.assertEqual(self.submit(self.decision(self.collect(TARGET))).returncode, 0)
        self.assertEqual(self.hook().returncode, 0)
        self.write(TARGET, "def dispatch(items): return 2")
        self.assertIn("edit target changed", self.hook(tool_id="retry").stderr)
        self.assertEqual(self.hook("PostToolUse", tool_id="unrelated").returncode, 0)
        self.assertIn("edit target changed", self.hook(tool_id="retry").stderr)

    def test_collect_waits_for_session_lock(self):
        import runpy

        preflight = runpy.run_path(str(SCRIPT))
        state = preflight["state_path"](self.repo, "test-session")
        command = [sys.executable, "-I", str(SCRIPT), "collect", "--session", "test-session", TARGET]
        child = None
        try:
            with preflight["session_lock"](state):
                child = subprocess.Popen(command, cwd=self.repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                with self.assertRaises(subprocess.TimeoutExpired):
                    child.communicate(timeout=0.5)
            output, error = child.communicate(timeout=15)
            self.assertEqual(child.returncode, 0, error.decode())
            self.assertIn(TARGET, json.loads(output)["targets"])
        finally:
            if child is not None:
                if child.poll() is None:
                    child.kill()
                child.communicate()

    def test_approval_cannot_cover_an_unrelated_target(self):
        self.write("billing.py", "def invoice(): return 5")
        result = self.submit(self.decision(self.collect(TARGET, "billing.py")))
        self.assertIn("entrypoint evidence for target: billing.py", result.stderr)

    def test_citation_compares_entire_line(self):
        path, text = EVIDENCE["manual"]
        decision = self.decision(self.collect(TARGET))
        self.write(path, text + " " * 400 + "v1")
        packet = self.collect(TARGET, extras=("--source", f"manual={path}:1"))
        decision["packet_id"] = packet["packet_id"]
        self.assertEqual(packet["evidence"]["manual"]["candidates"][0]["path"], path)
        decision["reviews"]["manual"]["refs"][0]["id"] = "manual-1"
        self.assertEqual(self.submit(decision).returncode, 0)
        self.write(path, text + " " * 400 + "v2")
        self.assertIn("citation is blank or stale", self.hook().stderr)

    def test_rejects_target_modified_before_first_edit(self):
        decision = self.decision(self.collect(TARGET))
        self.assertEqual(self.submit(decision).returncode, 0)
        self.write(TARGET, "def dispatch(items): return 2")
        self.assertIn("edit target changed", self.hook().stderr)

    def test_retrieves_explicit_citations_beyond_the_first_excerpt(self):
        path = "handbook.txt"
        self.write(path, "Header\n" * 30 + "The actual rule")
        packet = self.collect(TARGET, extras=("--source", f"manual={path}:31"))
        citation = packet["evidence"]["manual"]["candidates"][0]
        self.assertEqual(citation["text"][31 - citation["line"]], "The actual rule")


if __name__ == "__main__":
    unittest.main()
