from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from nomi_engineering_workflows.adapters import AdapterError, ClaudeAdapter, DshAdapter
from nomi_engineering_workflows.command import CommandError, command_from_env
from nomi_engineering_workflows.instruments import InstrumentError, OcrInstrument, OpenQodexInstrument


class CommandTests(unittest.TestCase):
    variable = "NOMI_TEST_COMMAND"

    def test_shared_parser(self) -> None:
        cases = (
            (None, ["default"]),
            ("", ["default"]),
            (" \t ", ["default"]),
            ('["launcher", "argument with spaces"]', ["launcher", "argument with spaces"]),
            ("launcher --profile headless", ["launcher", "--profile", "headless"]),
            ("[broken", CommandError),
            ("[]", CommandError),
            ('["launcher", 1]', CommandError),
            ('"unclosed', CommandError),
        )
        for override, expected in cases:
            env = {} if override is None else {self.variable: override}
            with self.subTest(override=override), patch.dict(os.environ, env, clear=True):
                with patch("nomi_engineering_workflows.command.shutil.which", return_value=None):
                    if expected is CommandError:
                        with self.assertRaisesRegex(CommandError, self.variable):
                            command_from_env(self.variable, "default")
                    else:
                        self.assertEqual(command_from_env(self.variable, "default"), expected)

    def test_explicit_command_takes_precedence_and_resolves_executable(self) -> None:
        with patch.dict(os.environ, {self.variable: "[broken"}):
            with patch("nomi_engineering_workflows.command.shutil.which", return_value="launcher.CMD") as which:
                command = ["launcher", "--quiet"]
                self.assertEqual(command_from_env(self.variable, "default", command=command),
                                 ["launcher.CMD", "--quiet"])
                which.assert_called_once_with("launcher")
                self.assertEqual(command, ["launcher", "--quiet"])
            with patch("nomi_engineering_workflows.command.shutil.which", return_value=None):
                literal = "/path with spaces/launcher"
                self.assertEqual(command_from_env(self.variable, "default", command=literal), [literal])
                for invalid in ("", [], ["launcher", ""]):
                    with self.subTest(command=invalid), self.assertRaises(CommandError):
                        command_from_env(self.variable, "default", command=invalid)

    def test_entry_points_resolve_overrides_and_translate_configuration_errors(self) -> None:
        tools = (
            ("DSH", "dsh", DshAdapter, AdapterError),
            ("CLAUDE", "claude", ClaudeAdapter, AdapterError),
            ("OCR", "ocr", OcrInstrument, InstrumentError),
            ("OPENQODEX", "openqodex", OpenQodexInstrument, InstrumentError),
        )
        overrides = (
            (None, None),
            ("", None),
            (" \t ", None),
            ('["custom", "argument with spaces"]', ["custom", "argument with spaces"]),
            ("custom --profile headless", ["custom", "--profile", "headless"]),
            ("[broken", None),
            ("[]", None),
            ('"unclosed', None),
        )
        for name, default, construct, error in tools:
            variable = f"NOMI_WORKFLOWS_{name}_COMMAND"
            for override, argv in overrides:
                env = {} if override is None else {variable: override}
                bad = override in ("[broken", "[]", '"unclosed') or (name == "DSH" and override in ("", " \t "))
                with self.subTest(tool=name, override=override), patch.dict(os.environ, env, clear=True):
                    with patch("nomi_engineering_workflows.command.shutil.which", return_value=None):
                        if bad:
                            with self.assertRaisesRegex(error, variable):
                                construct()
                        else:
                            self.assertEqual(construct().command, argv or [default])
