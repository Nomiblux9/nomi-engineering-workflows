from __future__ import annotations

import unittest

from nomi_engineering_workflows.cli import build_parser


class CliTests(unittest.TestCase):
    def test_run_accepts_repeatable_advisory_instruments(self) -> None:
        args = build_parser().parse_args([
            "run", "code-review",
            "--project", "profile.yaml",
            "--repo", "repo",
            "--instrument", "ocr",
            "--instrument", "openqodex",
        ])
        self.assertEqual(args.adapter, "none")
        self.assertEqual(args.instrument, ["ocr", "openqodex"])

    def test_run_defaults_to_no_advisory_instruments(self) -> None:
        args = build_parser().parse_args([
            "run", "code-review",
            "--project", "profile.yaml",
            "--repo", "repo",
        ])
        self.assertEqual(args.instrument, [])
        self.assertEqual(args.mode, "auto")
        self.assertTrue(args.taste)
        self.assertEqual(args.taste_mode, "auto")
        for mode in ("lite", "full"):
            parsed = build_parser().parse_args([
                "run", "code-review", "--project", "profile.yaml", "--repo", ".", "--taste-mode", mode])
            self.assertEqual(parsed.taste_mode, mode)
        self.assertFalse(build_parser().parse_args([
            "run", "code-review", "--project", "profile.yaml", "--repo", ".", "--no-taste"
        ]).taste)

    def test_review_range_arguments(self):
        args = build_parser().parse_args([
            "run", "code-review", "--repo", ".", "--project", "fixture.yml",
            "--mode", "range", "--base", "main", "--head", "topic",
        ])
        self.assertEqual((args.mode, args.base, args.head), ("range", "main", "topic"))

    def test_run_accepts_claude_adapter_and_both_instruments(self) -> None:
        args = build_parser().parse_args([
            "run", "code-review",
            "--project", "profile.yaml",
            "--repo", "repo",
            "--adapter", "claude",
            "--instrument", "ocr",
            "--instrument", "openqodex",
        ])
        self.assertEqual(args.adapter, "claude")
        self.assertEqual(args.instrument, ["ocr", "openqodex"])


if __name__ == "__main__":
    unittest.main()
