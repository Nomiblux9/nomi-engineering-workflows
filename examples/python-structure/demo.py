"""Run the Python structure template in a disposable Git repository."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def write(repo: Path, relative: str, content: str) -> None:
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def review(repo: Path, output: Path, scope: str, expected_exit: int) -> dict:
    result = subprocess.run([
        sys.executable, "-m", "nomi_engineering_workflows", "run", "code-review",
        "--repo", str(repo), "--project", str(repo / "profile.yaml"),
        "--mode", "staged", "--structure-scope", scope, "--out", str(output),
    ])
    if result.returncode != expected_exit:
        raise SystemExit(f"Expected exit {expected_exit}, got {result.returncode}. See {output}")
    return json.loads((output / "review.json").read_text(encoding="utf-8"))


def main() -> None:
    template = Path(__file__).resolve().parent
    workspace = Path(tempfile.mkdtemp(prefix="nomi-python-structure-")).resolve()
    repo = workspace / "repo"
    (repo / "tools").mkdir(parents=True)
    shutil.copyfile(template / "check_python_structure.py", repo / "tools/check_python_structure.py")
    shutil.copyfile(template / "profile.yaml", repo / "profile.yaml")

    stock = "src/sample_app/LegacyRates.py"
    pricing = "src/sample_app/domain/pricing.py"
    new_name = "src/sample_app/NewRates.py"
    write(repo, stock, "RATE = 10\n")
    write(repo, pricing, "RATE = 10\n")
    write(repo, "src/sample_app/infra/rates.py", "RATE = 10\n")
    write(repo, "tests/test_pricing.py", """\
import unittest

from src.sample_app.domain.pricing import RATE


class PricingTests(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(RATE, 10)
""")
    subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run([
        "git", "-c", "user.name=Nomi Demo", "-c", "user.email=demo@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "Baseline with a legacy module name",
    ], cwd=repo, check=True)

    existing = review(repo, workspace / "existing", "full", 0)
    check, = existing["structure"]["automatic"]["checks"]
    finding, = check["violations"]
    assert existing["verdict"] == check["status"] == existing["deterministic"]["status"] == "PASS"
    assert (finding["rule_id"], finding["path"], finding["change"]) == ("PY-MODULE-NAME", stock, "existing")

    write(repo, new_name, "RATE = 10\n")
    write(repo, pricing, "# New dependencies on the infrastructure layer.\n"
          "from src.sample_app.infra.rates import RATE\nfrom ..infra.rates import RATE as relative_rate\n")
    subprocess.run(["git", "add", "--", pricing, new_name], cwd=repo, check=True)
    output = workspace / "added"
    added = review(repo, output, "diff", 2)
    check, = added["structure"]["automatic"]["checks"]
    assert added["verdict"] == check["status"] == "BLOCKED"
    assert added["deterministic"]["status"] == "PASS"
    assert {(item["rule_id"], item["path"], item.get("line"), item["change"]) for item in check["violations"]} == {
        ("PY-MODULE-NAME", new_name, None, "new"),
        ("PY-DOMAIN-INFRA-IMPORT", pricing, 2, "new"),
    }
    boundary, = (item for item in check["violations"] if item["rule_id"] == "PY-DOMAIN-INFRA-IMPORT")
    assert boundary["magnitude"] == 2
    report = (output / "report.md").read_text(encoding="utf-8")
    assert f"`{pricing}:2`" in report and f"`{new_name}`" in report
    print(f"Verified both scenarios. Review artifacts: {workspace}")


if __name__ == "__main__":
    main()
