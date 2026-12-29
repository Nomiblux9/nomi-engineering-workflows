import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from nomi_engineering_workflows import __version__
from nomi_engineering_workflows.adapters import AgentResponse
from nomi_engineering_workflows.engine import run_review


CHECKER = """
import json, os
from pathlib import Path
root = Path(os.environ['NOMI_STRUCTURE_ROOT'])
violations = [
    dict(rule_id='LOWERCASE', path=p.relative_to(root).as_posix(), message='Use a lowercase filename')
    for p in root.rglob('*') if p.is_file() and p.name[0].isupper()
]
metric = root / 'src/growth.py'
if metric.is_file():
    violations.append(dict(rule_id='DEPTH', path='src/growth.py', message='Reduce depth',
                           magnitude=int(metric.read_text())))
print(json.dumps(dict(violations=violations)))
"""


class StructureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.write("src/Stock.py", "class Stock:\n    pass\n")
        self.write("src/Moved.py", "# a recognizable rename\n")
        self.write("src/growth.py", "1\n")
        self.write("docs/Okay.md", "Old document\n")
        self.write("excluded/Hidden.py", "ignored by profile\n")
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c",
                 "commit.gpgsign=false", "commit", "-qm", "base")
        self.config = {
            "name": "structure",
            "exclude_globs": ["excluded/*"],
            "structure_checks": {"names": {"command": [sys.executable, "-c", CHECKER]}},
            "gates": {"deterministic": {"command": [sys.executable, "-c", "print('ordinary gate ran')"]}},
        }

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], stderr=subprocess.PIPE)

    def write(self, relative, text):
        path = self.repo / relative
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")

    def review(self, name, **kwargs):
        profile = self.root / "profile.json"
        profile.write_text(json.dumps(self.config), encoding="utf-8")
        return run_review("code-review", self.repo, profile, self.root / name, **kwargs)

    def test_diff_and_full_compare_stable_ids_and_preserve_gate_results(self):
        self.git("mv", "src/Moved.py", "docs/Moved.py")
        self.write("src/growth.py", "2\n")
        self.write("src/New.py", "new\n")
        self.git("add", ".")
        self.write("src/Unstaged.py", "outside staged snapshot\n")
        review, _, report = self.review("diff")
        self.assertEqual(review["scope"]["mode"], "staged")
        self.assertEqual(review["structure"]["scope"], "diff")
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["deterministic"]["status"], "PASS")
        self.assertEqual(self.violations(review), {"src/growth.py": "worsened", "src/New.py": "new"})
        text = report.read_text(encoding="utf-8")
        self.assertLess(text.index("## Structure and naming"), text.index("## 2. Deterministic"))
        full, _, _ = self.review("full", structure_scope="full", mode="staged")
        self.assertEqual(self.violations(full), {
            "src/growth.py": "worsened", "src/New.py": "new", "src/Stock.py": "existing",
            "docs/Moved.py": "existing", "docs/Okay.md": "existing",
        })
        self.assertEqual(full["structure"]["excluded_paths"], ["excluded/Hidden.py"])
        self.assertEqual(full["blockers"], review["blockers"])

    def test_docs_only_blocks_before_skipped_code_gate_and_supports_override(self):
        self.write("docs/New.md", "new docs\n")
        review, _, _ = self.review("docs")
        self.assertTrue(review["scope"]["docs_only"])
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["steps"]["deterministic_verification"]["status"], "SKIPPED")
        override, _, _ = self.review("override", user_override_reason="Explicit exception")
        self.assertEqual(override["verdict"], "USER_OVERRIDE")
        self.assertEqual(override["blockers"], review["blockers"])
        self.assertEqual(override["user_override"]["reason"], "Explicit exception")

    def test_full_clean_snapshot_reports_only_existing(self):
        review, _, _ = self.review("clean", structure_scope="full")
        self.assertEqual(review["scope"]["changed_files"], [])
        self.assertTrue(self.violations(review))
        self.assertEqual(set(self.violations(review).values()), {"existing"})
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["deterministic"]["status"], "PASS")

    def test_target_checker_is_pinned_and_used_on_both_trees(self):
        script = "tools/check_names.py"
        self.write(script, CHECKER)
        self.git("add", "--", script)
        self.write(script, "raise SystemExit('not in the index')\n")
        self.config["structure_checks"]["names"]["command"] = [sys.executable, script]
        review, _, _ = self.review("checker", structure_scope="full", mode="staged")
        self.assertEqual(review["verdict"], "PASS")
        self.assertTrue(self.violations(review))
        self.assertEqual(set(self.violations(review).values()), {"existing"})

    def test_diff_check_can_cite_an_unchanged_conflict_location(self):
        self.write("src/duplicate.py", "class Stock:\n    pass\n")
        self.config["structure_checks"]["names"]["command"] = [sys.executable, "-c", """
import json, os
from pathlib import Path
root = Path(os.environ['NOMI_STRUCTURE_ROOT'])
old, new = 'src/Stock.py', 'src/duplicate.py'
violations = [{'rule_id': 'UNIQUE', 'subject': 'Stock', 'path': old, 'related_paths': [new],
               'message': 'Two modules define Stock'}] if all((root / p).is_file() for p in (old, new)) else []
print(json.dumps({'violations': violations}))
"""]
        review, _, _ = self.review("cross-file")
        self.assertEqual(review["scope"]["changed_files"], ["src/duplicate.py"])
        self.assertEqual(self.violations(review), {"src/Stock.py": "new"})
        finding, = review["structure"]["automatic"]["checks"][0]["violations"]
        self.assertEqual(finding["related_paths"], ["src/duplicate.py"])
        self.assertEqual(review["verdict"], "BLOCKED")

    def test_incomparable_baseline_blocks_but_project_gate_still_runs(self):
        self.write("src/growth.py", "2\n")
        self.config["structure_checks"]["names"]["command"] = [
            sys.executable, "-c", CHECKER.replace("print(json", "if metric.read_text().strip() == '1': raise SystemExit(4)\nprint(json"),
        ]
        review, _, _ = self.review("failed-baseline")
        check = review["structure"]["automatic"]["checks"][0]
        self.assertEqual(check["runs"]["baseline"]["returncode"], 4)
        self.assertEqual(check["runs"]["target"]["returncode"], 0)
        self.assertIn("baseline:", review["blockers"][0])
        self.assertEqual(review["verdict"], "BLOCKED")
        self.assertEqual(review["deterministic"]["status"], "PASS")

    def test_shared_agent_runs_after_gate_and_fact_check_is_advisory(self):
        self.config.pop("structure_checks")
        self.write("src/Stock.py", "class Stock:\n    pass\n# changed\n")
        calls = []

        class Agent:
            name = "codex"
            facts = [{"index": 0, "status": "unsupported", "rationale": "Only one role is documented"}]

            def invoke(self, request):
                calls.append(request.step_id)
                if request.step_id == "semantic_review":
                    if not (request.run_dir / "deterministic.stdout.log").exists():
                        raise AssertionError("Project gate has not run")
                    if "structure_review" not in request.schema["properties"]:
                        raise AssertionError("Shared call has no structure output")
                    index = (request.run_dir / "structure/index.txt").read_text(encoding="utf-8")
                    if "src/Stock.py:1 class Stock:" not in index or "excluded/Hidden.py" in index:
                        raise AssertionError("Unexpected index scope")
                    structure = {"coverage": "src layout", "findings": [{
                        "file": "src/Stock.py", "line": 1, "title": "Name omits its role",
                        "change": "changed", "related_paths": [], "impact": "Two roles use Stock",
                        "suggestion": "Name the class after its role",
                        "sources": [{"source": "index:src/Stock.py", "line": 1, "quote": "class Stock:",
                                     "fact": "The class is named Stock"}],
                    }]}
                    data = {"findings": [], "structure_review": structure}
                else:
                    data = {"verifications": [], "structure_facts": self.facts}
                return AgentResponse(data=data, raw_text=json.dumps(data),
                                     usage={"model": "fixture-model"})

        review, _, _ = self.review("agent", adapter=Agent())
        self.assertEqual(calls, ["semantic_review", "verify_findings"])
        self.assertEqual(review["structure"]["automatic"]["status"], "NOT_CONFIGURED")
        self.assertEqual(review["steps"]["structure_review"]["status"], "COMPLETED")
        self.assertEqual(review["steps"]["semantic_review"]["status"], "COMPLETED")
        self.assertEqual(review["structure"]["advisory"]["usage"]["model"], "fixture-model")
        self.assertIn("duration_seconds", review["structure"]["advisory"])
        self.assertEqual(review["structure"]["advisory"]["findings"][0]["facts"]["status"], "unsupported")
        self.assertEqual(review["advisory"]["findings"], [])
        self.assertEqual(review["verdict"], "PASS")
        self.assertEqual(review["advisory"]["coverage"], "COMPLETE")
        self.assertEqual(review["runner_version"], __version__)
        artifacts = self.root / "agent"
        self.assertEqual(json.loads((artifacts / "semantic-findings.json").read_text()), {"findings": []})
        structure_advice = json.loads((artifacts / "structure-advice.json").read_text())
        self.assertEqual(structure_advice, review["structure"]["advisory"])

        valid = Agent.facts[0]
        for label, decisions in (("missing", []), ("duplicate", [valid, valid]),
                                 ("invalid", [dict(valid, index=True)]), ("out-of-range", [dict(valid, index=2)])):
            with self.subTest(label=label):
                agent = Agent()
                agent.facts = decisions
                incomplete, _, _ = self.review(label, adapter=agent)
                verifier = incomplete["advisory"]["steps"]["verify_findings"]
                self.assertEqual(verifier["status"], "PARTIAL")
                self.assertIn("No unique valid structure verification for index 0", verifier["warnings"])
                self.assertEqual(incomplete["advisory"]["coverage"], "INCOMPLETE")
                self.assertEqual(incomplete["structure"]["advisory"]["findings"][0]["facts"]["status"], "NOT_RUN")
                self.assertEqual(incomplete["verdict"], "PASS")

        class FailedVerifier(Agent):
            def invoke(self, request):
                if request.step_id == "verify_findings":
                    raise RuntimeError("fixture verification timed out")
                return super().invoke(request)

        failed, _, _ = self.review("failed-verifier", adapter=FailedVerifier())
        self.assertEqual(failed["advisory"]["steps"]["verify_findings"]["status"], "ERROR")
        self.assertEqual(failed["advisory"]["coverage"], "INCOMPLETE")
        self.assertEqual(failed["verdict"], "PASS")

        class InvalidStructure(Agent):
            def invoke(self, request):
                import jsonschema

                response = super().invoke(request)
                response.data["structure_review"] = {"findings": []}
                # Real adapters validate the shared envelope before passing it to the runner.
                jsonschema.validate(response.data, request.schema)
                return response

        invalid, _, _ = self.review("invalid-structure", adapter=InvalidStructure())
        self.assertEqual(invalid["steps"]["semantic_review"]["status"], "COMPLETED")
        self.assertEqual(invalid["structure"]["advisory"]["status"], "ERROR")
        self.assertEqual(invalid["advisory"]["coverage"], "INCOMPLETE")
        self.assertEqual(json.loads((self.root / "invalid-structure" / "semantic-findings.json").read_text()),
                         {"findings": []})

    @staticmethod
    def violations(review):
        return {item["path"]: item["change"] for check in review["structure"]["automatic"]["checks"]
                for item in check["violations"]}
