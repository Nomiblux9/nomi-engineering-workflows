from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .adapters import AdapterError, ClaudeAdapter, DshAdapter
from .engine import PROJECT_ROOT, load_manifest, load_profile, run_review, workflow_dir
from .errors import WorkflowError
from .eval import evaluate_files
from .instruments import InstrumentError, OcrInstrument, OpenQodexInstrument


def _workflow_names(home: Path | None = None) -> list[str]:
    root = home or Path(os.environ.get("NOMI_WORKFLOWS_HOME", PROJECT_ROOT))
    base = root / "workflows"
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir() if (p / "workflow.yaml").is_file())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nomi-engineering-workflows", description="Agent-neutral engineering workflows")
    sub = parser.add_subparsers(dest="command", required=True)

    list_parser = sub.add_parser("list", help="List installed workflows")
    list_parser.set_defaults(func=_cmd_list)

    run_parser = sub.add_parser("run", help="Execute one workflow")
    run_parser.add_argument("workflow")
    run_parser.add_argument("--project", required=True, help="L3 project profile YAML")
    run_parser.add_argument("--repo", required=True, help="Target git repository path")
    run_parser.add_argument("--mode", choices=["auto", "staged", "working-tree", "range"], default="auto",
                            help="auto selects staged changes if present, else working-tree")
    run_parser.add_argument("--base", help="Base commit for --mode range")
    run_parser.add_argument("--head", help="Target commit for --mode range (default HEAD)")
    run_parser.add_argument("--structure-scope", choices=["diff", "full"], default="diff",
                            help="Report structure and naming for this diff or the entire pinned repository")
    run_parser.add_argument("--out", default=None, help="Output directory (default: runs/<utc timestamp>)")
    run_parser.add_argument("--taste", action=argparse.BooleanOptionalAction, default=True,
                            help="Load relevant Code Taste references for agent review")
    run_parser.add_argument("--taste-mode", choices=["auto", "lite", "full"], default="auto",
                            help="Auto starts compact and expands selected pages during verification")
    run_parser.add_argument("--adapter", choices=["none", "dsh", "claude"], default="none", help="Agent adapter for semantic steps")
    run_parser.add_argument(
        "--instrument",
        action="append",
        choices=["ocr", "openqodex"],
        default=[],
        help="Optional advisory review instrument to run; repeat for both (ocr, openqodex)",
    )
    run_parser.add_argument("--user-override-reason", default=None, help="Record an explicit user override instead of PASS")
    run_parser.set_defaults(func=_cmd_run)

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


def _cmd_run(args: argparse.Namespace) -> int:
    out = args.out
    if not out:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out = str(PROJECT_ROOT / "runs" / f"{args.workflow}-{stamp}")
    try:
        if args.adapter == "dsh":
            adapter = DshAdapter()
        elif args.adapter == "claude":
            adapter = ClaudeAdapter()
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
