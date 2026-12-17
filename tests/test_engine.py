from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import yaml

from nomi_engineering_workflows.cli import main
from nomi_engineering_workflows.adapters import AdapterError, AgentRequest, AgentResponse
from nomi_engineering_workflows.engine import WorkflowError, load_manifest, merge_verification, run_review, workflow_dir
from nomi_engineering_workflows.instruments import InstrumentError, InstrumentRequest, InstrumentResponse


class FakeAdapter:
    name = "fake"

    def __init__(self, *, fail: bool = False, confirmed: bool = True):
        self.fail = fail
        self.confirmed = confirmed
        self.calls: list[str] = []

    def invoke(self, request: AgentRequest) -> AgentResponse:
        self.calls.append(request.step_id)
        if self.fail:
            raise AdapterError("simulated adapter outage")
        if request.step_id == "semantic_review":
            data = {
                "findings": [
                    {
                        "rule_id": "CR-ASYNC-001",
                        "severity": "high",
                        "category": "bug",
                        "file": "src/app.py",
                        "line": 2,
                        "title": "Token is not forwarded",
                        "evidence": {"caller": "RunAsync", "callee": "SendAsync"},
                        "verification": {"method": "agent-review", "status": "unverified"},
                        "suggestion": "Pass cancellationToken to SendAsync.",
                    }
                ],
                "constraint_candidates": [
                    {
                        "title": "Enforce explicit cancellation flow",
                        "evidence": "review sample",
                        "recommended_layer": "analyzer",
                        "priority": "P1",
                        "description": "Promote the repeated mistake to a Roslyn rule.",
                    }
                ],
            }
        elif request.step_id == "verify_findings":
            data = {
                "verifications": [
                    {
                        "finding_index": 0,
                        "status": "confirmed" if self.confirmed else "refuted",
                        "method": "code-trace",
                        "rationale": "simulated verification",
                    }
                ]
            }
        else:
            raise AssertionError(f"unexpected step {request.step_id}")
        return AgentResponse(data=data, raw_text=json.dumps(data), usage={"duration_seconds": 0.01})


def external_finding(tool: str, title: str) -> dict:
    return {
        "rule_id": f"{tool}-rule",
        "severity": "high",
        "category": "bug",
        "file": "src/app.py",
        "line": 2,
        "title": title,
        "evidence": {"observation": "simulated instrument finding"},
        "verification": {"method": "agent-review", "status": "unverified"},
        "suggestion": "Review this advisory finding.",
        "source_tool": tool,
    }


class FakeInstrument:
    def __init__(
        self,
        name: str,
        findings: list[dict] | None = None,
        *,
        status: str = "COMPLETED",
        error: str | None = None,
        extra_metadata: dict | None = None,
    ):
        self.name = name
        self.findings = findings or []
        self.status = status
        self.error = error
        self.extra_metadata = extra_metadata or {}
        self.requests: list[InstrumentRequest] = []

    def review(self, request: InstrumentRequest) -> InstrumentResponse:
        self.requests.append(request)
        if self.error is not None:
            raise InstrumentError(self.error, metadata={"returncode": 7})
        return InstrumentResponse(
            findings=self.findings,
            metadata={"status": self.status, "outcome": "simulated", "warnings": [], **self.extra_metadata},
        )


class EngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.out = self.root / "run"
        self.profile = self.root / "profile.yaml"
        self._git("init", "-b", "main")
        self._git("config", "user.email", "eval@example.invalid")
        self._git("config", "user.name", "Workflow Test")
        self._git("config", "commit.gpgsign", "false")
        (self.repo / "src").mkdir()
        (self.repo / "docs").mkdir()
        (self.repo / "src" / "app.py").write_text("value = 1\n", encoding="utf-8")
        (self.repo / "docs" / "guide.md").write_text("old docs\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
        self._git("add", ".")
        self._git("commit", "-m", "initial")
        self._write_profile([sys.executable, "-c", "print('gate ok')"])
        self._write_context()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, text=True)

    def _write_profile(self, command: list[str]) -> None:
        profile = {
            "name": "fixture",
            "context_file": ".scratch/context.md",
            "exclusions_file": ".scratch/exclusions.txt",
            "gates": {
                "deterministic": {
                    "command": command,
                    "source": ".",
                    "cwd": ".",
                    "disposable_copy": True,
                    "timeout_seconds": 30,
                }
            },
        }
        self.profile.write_text(yaml.safe_dump(profile, sort_keys=False), encoding="utf-8")

    def _write_context(self) -> None:
        scratch = self.repo / ".scratch"
        scratch.mkdir(exist_ok=True)
        (scratch / "context.md").write_text("# Goal\nProtect cancellation flow.\n", encoding="utf-8")
        (scratch / "exclusions.txt").write_text("ignored.tmp\n", encoding="utf-8")

    def _dirty(self) -> None:
        (self.repo / "src" / "app.py").write_text("value = 2\n", encoding="utf-8")
        (self.repo / "ignored.tmp").write_text("unrelated\n", encoding="utf-8")

    def test_manifest_and_profile_are_valid(self) -> None:
        manifest = load_manifest(workflow_dir("code-review") / "workflow.yaml")
        self.assertEqual(manifest["name"], "code-review")
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertEqual([step["id"] for step in manifest["steps"]], [
            "collect_context", "deterministic_verification", "semantic_review",
            "verify_findings", "ocr_review", "openqodex_review", "filter_findings", "generate_report",
        ])

    def test_advisory_findings_do_not_override_deterministic_pass(self) -> None:
        self._dirty()
        adapter = FakeAdapter()
        review, json_path, md_path = run_review("code-review", self.repo, self.profile, self.out, adapter=adapter)
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["deterministic"]["status"], "PASS")
        self.assertEqual(review["scope"]["changed_files"], ["src/app.py"])
        self.assertEqual(review["scope"]["excluded_files"], ["ignored.tmp"])
        self.assertEqual(review["scope"]["context_status"], "provided")
        self.assertEqual(review["advisory"]["status"], "COMPLETED")
        self.assertEqual(adapter.calls, ["semantic_review", "verify_findings"])
        finding = review["advisory"]["findings"][0]
        self.assertEqual(finding["verification"]["status"], "confirmed")
        self.assertEqual(len(review["advisory"]["constraint_candidates"]), 1)
        self.assertTrue(json_path.is_file() and md_path.is_file())
        saved = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["verdict"], "PASS")
        report = md_path.read_text(encoding="utf-8")
        self.assertIn("VERDICT: PASS", report)
        self.assertIn("pstack-style orchestration", report)

    def test_deterministic_failure_blocks_even_when_advisory_passes(self) -> None:
        self._dirty()
        self._write_profile([sys.executable, "-c", "import sys; print('gate failed'); sys.exit(3)"])
        review, _, _ = run_review("code-review", self.repo, self.profile, self.out, adapter=FakeAdapter())
        self.assertEqual(review["deterministic"]["status"], "BLOCKED")
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertTrue(review["blockers"])

    def test_adapter_failure_is_recorded_but_does_not_hide_pass(self) -> None:
        self._dirty()
        review, _, _ = run_review("code-review", self.repo, self.profile, self.out, adapter=FakeAdapter(fail=True))
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["status"], "NOT_RUN")
        self.assertEqual(review["advisory"]["steps"]["semantic_review"]["status"], "ERROR")
        self.assertIn("simulated adapter outage", review["advisory"]["steps"]["semantic_review"]["error"])

    def test_no_adapter_records_not_run(self) -> None:
        self._dirty()
        review, _, _ = run_review("code-review", self.repo, self.profile, self.out, adapter=None)
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["status"], "NOT_RUN")
        self.assertEqual(review["advisory"]["steps"]["semantic_review"]["status"], "NOT_RUN")

    def test_docs_only_skips_gates_and_agent(self) -> None:
        (self.repo / "docs" / "guide.md").write_text("new docs\n", encoding="utf-8")
        adapter = FakeAdapter()
        ocr = FakeInstrument("ocr", [external_finding("ocr", "should not run")])
        openqodex = FakeInstrument("openqodex", [external_finding("openqodex", "should not run")])
        review, _, _ = run_review(
            "code-review", self.repo, self.profile, self.out, adapter=adapter,
            instruments={"ocr": ocr, "openqodex": openqodex},
        )
        self.assertEqual(review["verdict"], "SKIPPED")
        self.assertEqual(review["deterministic"]["status"], "NOT_RUN")
        self.assertEqual(adapter.calls, [])
        self.assertEqual(ocr.requests, [])
        self.assertEqual(openqodex.requests, [])
        self.assertEqual(review["steps"]["ocr_review"]["status"], "SKIPPED")
        self.assertEqual(review["steps"]["openqodex_review"]["status"], "SKIPPED")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["status"], "SKIPPED")
        self.assertEqual(review["advisory"]["findings"], [])
        self.assertEqual(review["scope"]["changed_files"], ["docs/guide.md"])

    def test_optional_instruments_are_merged_as_advisory_findings(self) -> None:
        self._dirty()
        ocr = FakeInstrument("ocr", [external_finding("ocr", "Token mismatch reported by OCR")])
        openqodex = FakeInstrument("openqodex", [external_finding("openqodex", "Boundary concern reported by OpenQodeX")])
        review, _, md_path = run_review(
            "code-review", self.repo, self.profile, self.out, adapter=None,
            instruments={"ocr": ocr, "openqodex": openqodex},
        )
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["deterministic"]["status"], "PASS")
        self.assertEqual(review["advisory"]["status"], "COMPLETED")
        self.assertEqual([finding["source_tool"] for finding in review["advisory"]["findings"]], ["ocr", "openqodex"])
        self.assertEqual(len(ocr.requests), 1)
        self.assertEqual(len(openqodex.requests), 1)
        self.assertEqual(ocr.requests[0].scope["changed_files"], ["src/app.py"])
        self.assertNotEqual(openqodex.requests[0].repo, self.repo.resolve())
        self.assertFalse(openqodex.requests[0].repo.exists())
        self.assertEqual(review["scope"]["repository"], str(self.repo.resolve()))
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["status"], "COMPLETED")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["findings_count"], 1)
        self.assertEqual(review["steps"]["ocr_review"]["status"], "COMPLETED")
        self.assertEqual(review["steps"]["openqodex_review"]["status"], "COMPLETED")
        report = md_path.read_text(encoding="utf-8")
        self.assertIn("## 3. Advisory findings and instruments", report)
        self.assertIn("`ocr` — **COMPLETED**", report)
        self.assertIn("`openqodex` — **COMPLETED**", report)
        self.assertIn("| 0 | ocr | high | unverified |", report)
        self.assertIn("Token mismatch reported by OCR", report)
        self.assertIn("Boundary concern reported by OpenQodeX", report)

    def test_instrument_failure_does_not_hide_deterministic_pass(self) -> None:
        self._dirty()
        ocr = FakeInstrument("ocr", error="simulated OCR outage")
        review, _, _ = run_review(
            "code-review", self.repo, self.profile, self.out, adapter=None,
            instruments={"ocr": ocr},
        )
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["status"], "NOT_RUN")
        self.assertEqual(review["advisory"]["findings"], [])
        self.assertEqual(review["steps"]["ocr_review"]["status"], "ERROR")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["status"], "ERROR")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["returncode"], 7)
        self.assertIn("simulated OCR outage", review["advisory"]["instruments"]["ocr"]["error"])
        self.assertEqual(review["steps"]["openqodex_review"]["status"], "NOT_RUN")

    def test_partial_or_failed_instrument_degrades_only_advisory_status(self) -> None:
        self._dirty()
        partial = FakeInstrument(
            "ocr", [external_finding("ocr", "Partial OCR finding")], status="PARTIAL",
            extra_metadata={"warnings": ["one file failed"]},
        )
        review, _, md_path = run_review(
            "code-review", self.repo, self.profile, self.out, adapter=None,
            instruments={"ocr": partial},
        )
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["status"], "PARTIAL")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["status"], "PARTIAL")
        self.assertEqual(review["advisory"]["findings"][0]["source_tool"], "ocr")
        report = md_path.read_text(encoding="utf-8")
        self.assertIn("`ocr` — **PARTIAL**; 1 finding(s)", report)
        self.assertIn("1 warning(s)", report)

        ocr = FakeInstrument("ocr", [external_finding("ocr", "Usable OCR finding")])
        bad = FakeInstrument("openqodex", error="simulated OpenQodeX outage")
        review, _, _ = run_review(
            "code-review", self.repo, self.profile, self.out, adapter=None,
            instruments={"ocr": ocr, "openqodex": bad},
        )
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["status"], "PARTIAL")
        self.assertEqual(review["advisory"]["instruments"]["ocr"]["status"], "COMPLETED")
        self.assertEqual(review["advisory"]["instruments"]["openqodex"]["status"], "ERROR")

    def test_missing_context_reports_spec_not_reviewed(self) -> None:
        self._dirty()
        (self.repo / ".scratch" / "context.md").unlink()
        review, _, _ = run_review("code-review", self.repo, self.profile, self.out, adapter=None)
        self.assertEqual(review["scope"]["context_status"], "not_reviewed")
        self.assertEqual(review["verdict"], "PASS")


    def review(self, **kwargs):
        return run_review("code-review", self.repo, self.profile, self.out, **kwargs)[0]

    def test_staged_reversal_uses_index_for_every_consumer(self):
        app = self.repo / "src/app.py"
        app.write_text("value = 0")
        self._git("add", "src/app.py")
        app.write_text("value = 1\n")
        (self.repo / "other.py").write_text("unstaged")
        self._write_profile([sys.executable, "-c",
                             "from pathlib import Path; assert '0' not in Path('src/app.py').read_text()"])
        seen = []
        def observe(root):
            seen.append(((root / "src/app.py").read_text(), (root / "other.py").exists(),
                         subprocess.check_output(["git", "-C", str(root), "diff", "--name-only", "HEAD"]).strip()))
        class Agent(FakeAdapter):
            def invoke(self, request):
                observe(request.cwd)
                app.write_text("new edit")
                return super().invoke(request)
        class Tool(FakeInstrument):
            def review(self, request):
                observe(request.repo)
                return super().review(request)
        result = self.review(adapter=Agent(), instruments={"ocr": Tool("ocr")})
        self.assertEqual(result["verdict"], "BLOCKED")
        self.assertEqual(result["scope"]["mode"], "staged")
        self.assertEqual(result["scope"]["changed_files"], ["src/app.py"])
        self.assertEqual(seen, [("value = 0", False, b"src/app.py")] * 3)
        self.assertEqual(app.read_text(), "new edit")
        self.assertEqual(subprocess.check_output(["git", "-C", str(self.repo), "show", ":src/app.py"]), b"value = 0")
        other = self.review(mode="working-tree")
        self.assertEqual(other["verdict"], "PASS")
        self.assertIn("other.py", other["scope"]["changed_files"])
        self.assertNotEqual(result["scope"]["tree"], other["scope"]["tree"])

    def test_range_ignores_dirty_index_and_untracked(self):
        self._dirty()
        self._git("commit", "-am", "target")
        self._git("rm", "src/app.py")
        (self.repo / "alien").touch()
        self._write_profile([sys.executable, "-c",
            "from pathlib import Path; assert Path('src/app.py').read_text().strip()=='value = 2' and not Path('alien').exists()"])
        result = self.review(mode="range", base="HEAD~1", head="HEAD")
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["scope"]["changed_files"], ["src/app.py"])

    def test_rename_code_to_docs_cannot_skip(self):
        self._git("mv", "src/app.py", "docs/app.md")
        result = self.review()
        self.assertEqual(result["scope"]["changed_files"], ["docs/app.md", "src/app.py"])
        self.assertEqual(result["deterministic"]["status"], "PASS")

    def test_docs_policy_is_path_based_and_configurable(self):
        for name in ("requirements.txt", "src/view.html", "src/logo.svg", "src/prompt.md"):
            with self.subTest(name=name):
                path = self.repo / name
                path.touch()
                self.assertEqual(self.review()["verdict"], "PASS")
                path.unlink()
        (self.repo / "README.md").touch()
        self.assertEqual(self.review()["verdict"], "SKIPPED")
        profile = yaml.safe_load(self.profile.read_text())
        profile["docs_only_globs"] = []
        self.profile.write_text(yaml.safe_dump(profile))
        self.assertEqual(self.review()["verdict"], "PASS")

    def test_excluded_code_cannot_turn_mixed_change_into_docs_only(self):
        self._dirty()
        (self.repo / ".scratch/exclusions.txt").write_text("src/app.py\nignored.tmp")
        (self.repo / "docs/guide.md").write_text("new")
        self.assertEqual(self.review()["verdict"], "PASS")

    def test_all_gate_results_survive_later_success_and_log_reuse(self):
        self._dirty()
        home = self.root / "home"
        wf = home / "workflows/code-review"
        shutil.copytree(workflow_dir("code-review"), wf)
        manifest = load_manifest(wf / "workflow.yaml")
        self._write_profile([sys.executable, "-c", "print('failed'); raise SystemExit(7)"])
        profile = yaml.safe_load(self.profile.read_text())
        profile["gates"]["second"] = {"command": [sys.executable, "-c", "print('ok')"]}
        self.profile.write_text(yaml.safe_dump(profile))
        manifest["steps"][2:2] = [
            {"id": "retry", "type": "project_gate", "gate": "deterministic"},
            {"id": "extra", "type": "project_gate", "gate": "second"}]
        (wf / "workflow.yaml").write_text(yaml.safe_dump(manifest))
        result = self.review(home=home)
        self.assertEqual(result["verdict"], "BLOCKED")
        self.assertEqual(len(result["blockers"]), 2)
        gates = result["deterministic"]["gates"]
        self.assertEqual([g["returncode"] for g in gates], [7, 7, 0])
        self.assertEqual(len({g["stdout_log"] for g in gates}), 3)
        self.assertIn("extra", (self.out / "report.md").read_text())
        self.assertEqual(self.review(home=home, user_override_reason="manual")["deterministic"]["status"], "BLOCKED")

    def test_verifier_cannot_inherit_candidate_status(self):
        verdict = {"finding_index": 0, "status": "confirmed", "method": "code-trace", "rationale": "checked"}
        class Agent(FakeAdapter):
            def invoke(self, request):
                result = super().invoke(request)
                if request.step_id == "semantic_review":
                    result.data["findings"][0]["verification"]["status"] = "refuted"
                elif entries is None:
                    raise AdapterError("offline")
                else:
                    result.data["verifications"] = entries
                return result
        self._dirty()
        for entries in (None, [], [verdict, verdict], [dict(verdict, finding_index=1)]):
            with self.subTest(entries=entries):
                result = self.review(adapter=Agent())
                self.assertEqual(result["verdict"], "PASS")
                self.assertEqual(result["advisory"]["status"], "PARTIAL")
                self.assertEqual(result["advisory"]["findings"][0]["verification"]["status"], "unverified")
        entries = [verdict, dict(verdict, finding_index=3)]
        advisory = self.review(adapter=Agent())["advisory"]
        self.assertEqual(advisory["status"], "PARTIAL")
        self.assertEqual(advisory["findings"][0]["verification"]["status"], "confirmed")
        self.assertIn("3", str(advisory["steps"]["verify_findings"]["warnings"]))


    def test_initial_review_and_intent_to_add_do_not_modify_index(self):
        self.repo = self.root / "initial"
        self.repo.mkdir()
        self._git("init", "-b", "main")
        path = self.repo / "entry.py"
        path.write_text("work")
        self._git("add", "-N", "entry.py")
        index = self.repo / ".git/index"
        initial = index.read_bytes()
        self._write_profile([sys.executable, "-c", "assert open('entry.py').read() == 'work'"])
        result = self.review()
        self.assertEqual(result["scope"]["mode"], "working-tree")
        self.assertIsNone(result["scope"]["base"])
        self.assertEqual(result["scope"]["changed_files"], ["entry.py"])
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(initial, index.read_bytes())
        self._git("add", "entry.py")
        path.write_text("later")
        staged = self.review()
        self.assertEqual(staged["scope"]["mode"], "staged")
        self.assertEqual(staged["scope"]["tree"], result["scope"]["tree"])
        self.assertEqual(staged["verdict"], "PASS")

    def test_only_staged_deletion_is_not_replaced_by_untracked_copy(self):
        self._git("rm", "--cached", "src/app.py")
        self._write_profile([sys.executable, "-c", "from pathlib import Path; assert not Path('src/app.py').exists()"])
        result = self.review()
        self.assertEqual(result["scope"]["mode"], "staged")
        self.assertEqual(result["scope"]["changed_files"], ["src/app.py"])
        self.assertEqual(result["verdict"], "PASS")

    def test_working_tree_copies_separate_tools_and_ignored_metadata(self):
        self._dirty()
        seen = []
        class Mutator(FakeAdapter):
            def invoke(self, request):
                src = request.cwd / "src/app.py"
                seen.append(src.read_text())
                src.write_text("tool side effect")
                return super().invoke(request)

        class Observer(FakeInstrument):
            def review(self, request):
                seen.append((request.repo / "src/app.py").read_text())
                seen.append((request.repo / ".scratch/context.md").read_text().strip())
                return super().review(request)

        result = self.review(adapter=Mutator(), instruments={"ocr": Observer("ocr")})
        self.assertEqual(result["advisory"]["status"], "COMPLETED")
        self.assertEqual(seen[:3], ["value = 2\n"] * 3)
        self.assertIn("Protect cancellation flow", seen[3])
        self.assertEqual((self.repo / "src/app.py").read_text(), "value = 2\n")

    def test_missing_and_empty_gate_cannot_pass(self):
        self._dirty()
        for gates in ({}, {"deterministic": {"command": []}}):
            self.profile.write_text(yaml.safe_dump({"name": "test", "gates": gates}))
            result = self.review()
            self.assertEqual(result["verdict"], "BLOCKED")
            self.assertIn("deterministic", result["blockers"][0])

    def test_docs_allowlist_and_non_regular_entries(self):
        self.profile.write_text(self.profile.read_text() + "docs_only_globs: ['manual/*.txt']\n")
        (self.repo / "manual").mkdir()
        p = self.repo / "manual/note.txt"
        p.write_text("doc")
        self.assertEqual(self.review()["verdict"], "SKIPPED")
        self._git("add", "manual")
        self._git("update-index", "--chmod=+x", "manual/note.txt")
        self.assertEqual(self.review()["verdict"], "PASS")

    def test_range_requires_a_base_and_never_guesses_from_local_edits(self):
        with self.assertRaises(WorkflowError):
            self.review(mode="range")
        with self.assertRaises(WorkflowError):
            self.review(mode="staged", head="HEAD")
        with self.assertRaises(WorkflowError):
            self.review(mode="range", base="nonexistent")

    def test_partial_verification_preserves_only_unique_independent_evidence(self):
        candidate = {"verification": {"status": "confirmed", "method": "execution",
                                       "verification_evidence": "self-reported"}}
        valid = {"finding_index": 1, "method": "code-trace", "status": "refuted", "rationale": "actual path"}
        for bad in (True, -1, 5, "0"):
            warnings = []
            merged = merge_verification({"findings": [candidate, candidate.copy()]},
                {"verifications": [valid, dict(valid, finding_index=bad)]}, warnings=warnings)
            self.assertEqual(merged[0]["verification"], {"method": "agent-review", "status": "unverified"})
            self.assertEqual(merged[1]["verification"]["status"], "refuted")
            self.assertNotIn("verification_evidence", merged[1]["verification"])
            self.assertEqual(len(warnings), 2)


    def test_gate_order_all_pass_and_missing_baseline(self):
        self._dirty()
        home = self.root / "home"
        wf = home / "workflows/code-review"
        shutil.copytree(workflow_dir("code-review"), wf)
        manifest = load_manifest(wf / "workflow.yaml")
        profile = yaml.safe_load(self.profile.read_text())
        profile["gates"]["extra"] = {"command": [sys.executable, "-c", "raise SystemExit(9)"]}
        self.profile.write_text(yaml.safe_dump(profile))
        manifest["steps"].insert(2, {"id": "additional", "type": "project_gate", "gate": "extra"})
        (wf / "workflow.yaml").write_text(yaml.safe_dump(manifest))
        review = self.review(home=home)
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["deterministic"]["returncode"], 9)
        profile["gates"]["extra"]["command"][-1] = "print('ok')"
        self.profile.write_text(yaml.safe_dump(profile))
        self.assertEqual(self.review(home=home)["verdict"], "PASS")
        del manifest["steps"][1]
        (wf / "workflow.yaml").write_text(yaml.safe_dump(manifest))
        review = self.review(home=home)
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["deterministic"]["status"], "BLOCKED")
        del manifest["steps"][1]
        (wf / "workflow.yaml").write_text(yaml.safe_dump(manifest))
        review = self.review(home=home)
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["deterministic"]["status"], "NOT_RUN")

    def test_cli_exit_codes_and_pinned_tree(self):
        self._dirty()
        self._git("add", "src/app.py")
        (self.repo / "src/app.py").write_text("value = 1\n")
        self._write_profile([sys.executable, "-c", "assert '2' not in open('src/app.py').read()"])
        args = ["run", "code-review", "--project", str(self.profile), "--repo", str(self.repo),
                "--out", str(self.out)]
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(args + ["--mode", "staged"]), 2)
            review = json.loads((self.out / "review.json").read_text())
            self.assertEqual(review["scope"]["tree"], subprocess.check_output(
                ["git", "-C", str(self.repo), "write-tree"], text=True).strip())
            self.assertIn("snapshot: staged", output.getvalue())
            self.assertEqual(main(args + ["--mode", "working-tree"]), 0)
            self.assertIn("snapshot: working-tree", output.getvalue())

    def test_semantic_cannot_prime_verifier_or_artifact(self):
        self._dirty()
        prompts = []
        class Agent(FakeAdapter):
            def invoke(self, request):
                response = super().invoke(request)
                if request.step_id == "semantic_review":
                    response.data["findings"][0]["verification"] = {
                        "status": "confirmed", "method": "execution", "rationale": "unsupported claim"}
                else:
                    prompts.append(request.prompt)
                return response
        result = self.review(adapter=Agent(confirmed=False))
        self.assertNotIn("unsupported claim", prompts[0])
        candidate = json.loads((self.out / "semantic-findings.json").read_text())["findings"][0]
        self.assertEqual(candidate["verification"]["status"], "unverified")
        self.assertEqual(result["advisory"]["findings"][0]["verification"]["status"], "refuted")


    def test_hook_index_is_captured_but_not_exported_to_gate(self):
        self._dirty()
        alternate = self.root / "hook.index"
        shutil.copyfile(self.repo / ".git/index", alternate)
        self._write_profile([sys.executable, "-c",
            "import os; assert 'GIT_INDEX_FILE' not in os.environ; assert '2' in open('src/app.py').read()"])
        with patch.dict(os.environ, {"GIT_INDEX_FILE": str(alternate)}):
            self._git("add", "src/app.py")
            (self.repo / "src/app.py").write_text("later edit")
            index_bytes = alternate.read_bytes()
            result = self.review()
            self.assertEqual(result["scope"]["mode"], "staged")
            self.assertEqual(result["verdict"], "PASS")
            self.assertEqual(alternate.read_bytes(), index_bytes)
        self._git("diff", "--cached", "--exit-code")

    def test_legacy_report_still_renders(self):
        from nomi_engineering_workflows.engine import generate_report
        wf = workflow_dir("code-review")
        example = json.loads((wf / "examples/example-review.json").read_text())
        _, report = generate_report(example, self.out, wf)
        self.assertIn("example-project-gate", report.read_text())


if __name__ == "__main__":
    unittest.main()
