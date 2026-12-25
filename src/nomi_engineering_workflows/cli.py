from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .adapters import AdapterError, ClaudeAdapter, CodexAdapter, DshAdapter
from .engine import PROJECT_ROOT, load_manifest, load_profile, run_review, workflow_dir
from .errors import WorkflowError
from .eval import evaluate_files
from .snapshot import git
from .instruments import InstrumentError, OcrInstrument, OpenQodexInstrument


def _workflow_names(home: Path | None = None) -> list[str]:
    root = home or Path(os.environ.get("NOMI_WORKFLOWS_HOME", PROJECT_ROOT))
    base = root / "workflows"
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir() if (p / "workflow.yaml").is_file())


def _review_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mode", choices=["auto", "staged", "working-tree", "range"], default="auto",
                            help="auto selects staged changes if present, else working-tree")
    parser.add_argument("--base", help="Base commit for --mode range")
    parser.add_argument("--head", help="Target commit for --mode range (default HEAD)")
    parser.add_argument("--structure-scope", choices=["diff", "full"], default="diff",
                            help="Report structure and naming for this diff or the entire pinned repository")
    parser.add_argument("--out", default=None, help="Output directory (default: runs/<utc timestamp>)")
    parser.add_argument("--taste", action=argparse.BooleanOptionalAction, default=True,
                            help="Load relevant Code Taste references for agent review")
    parser.add_argument("--taste-mode", choices=["auto", "lite", "full"], default="auto",
                            help="Auto starts compact and expands selected pages during verification")
    parser.add_argument("--adapter", choices=["none", "dsh", "claude", "codex"], default="none", help="Agent adapter for semantic steps")
    parser.add_argument(
        "--instrument",
        action="append",
        choices=["ocr", "openqodex"],
        default=[],
        help="Optional advisory review instrument to run; repeat for both (ocr, openqodex)",
    )
    parser.add_argument("--user-override-reason", default=None, help="Record an explicit user override instead of PASS")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nomi-engineering-workflows", description="Agent-neutral engineering workflows")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="List installed workflows")
    list_parser.set_defaults(func=_cmd_list)

    run_parser = sub.add_parser("run", help="Execute one workflow")
    run_parser.add_argument("workflow")
    run_parser.add_argument("--project", required=True, help="L3 project profile YAML")
    run_parser.add_argument("--repo", required=True, help="Target git repository path")
    _review_options(run_parser)
    run_parser.set_defaults(func=_cmd_run)

    codex_parser = sub.add_parser("codex-review", help="Run a complete Codex review in the target repository")
    codex_parser.add_argument("--project", help="Profile path relative to the current directory")
    codex_parser.add_argument("--repo", default=".", help="Target Git repository or a directory within it")
    codex_parser.add_argument("--data-dir", type=Path, help=argparse.SUPPRESS)
    _review_options(codex_parser)
    codex_parser.set_defaults(func=_cmd_codex_review, workflow="code-review", adapter="codex")

    eval_parser = sub.add_parser("eval", help="Score a predicted review against an expected benchmark case")
    eval_parser.add_argument("--expected", required=True, help="expected.json path")
    eval_parser.add_argument("--predicted", required=True, help="review.json or findings JSON path")
    eval_parser.add_argument("--json", action="store_true", dest="as_json", help="Print JSON metrics")
    eval_parser.set_defaults(func=_cmd_eval)
    return parser


def _cmd_list(args: argparse.Namespace) -> int:
    names = _workflow_names()
    if not names:
        print("No workflows found.")
        return 1
    for name in names:
        manifest = load_manifest(workflow_dir(name) / "workflow.yaml")
        print(f"{manifest['name']} {manifest['version']} - {manifest.get('description', '')}")
    return 0


def data_directory() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "Nomi"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Nomi"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "nomi"


def _cmd_codex_review(args: argparse.Namespace) -> int:
    try:
        root = Path(os.fsdecode(git(Path(args.repo).resolve(), "rev-parse", "--show-toplevel").rstrip(b"\r\n")))
        project = Path(args.project).resolve() if args.project else root / ".nomi" / "code-review.yaml"
        if not project.is_file():
            print(f"PROFILE_REQUIRED: {project}", file=sys.stderr)
            return 1
        args.repo, args.project = root, project
        if not args.out:
            key = hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()[:12]
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
            args.out = (args.data_dir or data_directory()) / "runs" / f"{root.name or 'repo'}-{key}" / stamp
    except (OSError, WorkflowError) as exc:
        print(f"nomi-engineering-workflows: {exc}", file=sys.stderr)
        return 1
    return _cmd_run(args, home=PROJECT_ROOT)


def _cmd_run(args: argparse.Namespace, *, home: Path | None = None) -> int:
    out = args.out
    if not out:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = str(PROJECT_ROOT / "runs" / f"{args.workflow}-{stamp}")
    try:
        if args.adapter == "dsh":
            adapter = DshAdapter()
        elif args.adapter == "claude":
            adapter = ClaudeAdapter()
        elif args.adapter == "codex":
            adapter = CodexAdapter()
        else:
            adapter = None
        instruments = {}
        for name in dict.fromkeys(getattr(args, "instrument", []) or []):
            if name == "ocr":
                instruments[name] = OcrInstrument()
            elif name == "openqodex":
                instruments[name] = OpenQodexInstrument()
        review, json_path, md_path = run_review(
            workflow=args.workflow,
            repo=args.repo,
            project_profile=args.project,
            out_dir=out,
            adapter=adapter,
            home=home,
            taste=args.taste,
            taste_mode=args.taste_mode,
            user_override_reason=args.user_override_reason,
            instruments=instruments,
            mode=args.mode, base=args.base, head=args.head,
            structure_scope=args.structure_scope,
        )
    except (WorkflowError, AdapterError, InstrumentError, OSError, ValueError) as exc:
        print(f"nomi-engineering-workflows: {exc}", file=sys.stderr)
        return 1
    print(f"VERDICT: {review['verdict']}")
    print(f"snapshot: {review['scope']['mode']} {review['scope']['tree']}")
    print(f"deterministic: {review['deterministic']['status']}")
    print(f"advisory: {review['advisory']['status']} ({len(review['advisory']['findings'])} findings, {len(review['advisory']['constraint_candidates'])} constraint candidates)")
    if review["scope"].get("staged_only_notice"):
        print(review["scope"]["staged_only_notice"])
    if review["advisory"].get("coverage") == "INCOMPLETE":
        print("Codex review coverage: INCOMPLETE")
    print(f"review: {json_path}")
    print(f"report: {md_path}")
    return 0 if review["verdict"] in {"PASS", "SKIPPED", "USER_OVERRIDE"} else 2


def _cmd_eval(args: argparse.Namespace) -> int:
    try:
        result = evaluate_files(Path(args.expected), Path(args.predicted))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"nomi-engineering-workflows eval: {exc}", file=sys.stderr)
        return 1
    if args.as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"case: {result['case_id']}")
        for key in ("tp", "fp", "fn", "precision", "recall", "f1"):
            print(f"{key}: {result['metrics'][key]}")
        print(f"missed: {', '.join(result['missed_expected_ids']) or 'none'}")
        print(f"false positives: {result['metrics']['fp']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
