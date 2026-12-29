from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

spec = importlib.util.spec_from_file_location("nomi_installer", Path(__file__).resolve().parents[1] / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.skills = self.root / "skills"
        self.skills.mkdir()
        self.skill = self.skills / "nomi-code-review"

    def test_archive_and_checkout_install_exclude_evaluation_fixtures(self):
        checkout = self.root / "installed-source"
        installer.materialize(checkout)
        package = installer.build(self.root / "candidate")
        with ZipFile(package) as archive:
            files = {name.removeprefix("payload/") for name in archive.namelist()
                     if name.startswith("payload/")}
        self.assertEqual(files, {path.relative_to(checkout).as_posix()
                                 for path in checkout.rglob("*") if path.is_file()})
        for directory in ("skills/code-taste/evals", "workflows/code-review/evals"):
            self.assertTrue((installer.ROOT / directory).is_dir())
            self.assertFalse((checkout / directory).exists())
        self.assertIn("skills/code-taste/SKILL.md", files)
        self.assertIn("workflows/code-review/workflow.yaml", files)

    def test_managed_upgrade_activates_only_unmodified_previous_skill(self):
        installer.activate_skill(self.skill, None, b"version one")
        first = installer.existing_skill(self.skill)
        installer.activate_skill(self.skill, first, b"version two")
        second = installer.existing_skill(self.skill)
        self.assertIn(b"version two", second)
        with self.assertRaisesRegex(ValueError, "changed during installation"):
            installer.activate_skill(self.skill, first, b"stale update")
        self.assertEqual(installer.existing_skill(self.skill), second)

    def test_modified_skill_is_preserved(self):
        installer.activate_skill(self.skill, None, b"installed")
        file = self.skill / "SKILL.md"
        file.write_bytes(file.read_bytes() + b"user changes")
        with self.assertRaisesRegex(ValueError, "manually or modified"):
            installer.existing_skill(self.skill)
        self.assertTrue(file.read_bytes().endswith(b"user changes"))

    def test_failed_install_preserves_active_skill(self):
        installer.activate_skill(self.skill, None, b"previous version")
        previous = installer.existing_skill(self.skill)
        with patch.object(installer, "dependencies"), patch.object(
            installer, "materialize", side_effect=OSError("fixture failure"),
        ):
            with self.assertRaisesRegex(OSError, "fixture failure"):
                installer.install(self.root / "data", self.skills)
        self.assertEqual(installer.existing_skill(self.skill), previous)
        self.assertEqual(list((self.root / "data/installs").iterdir()), [])

    def test_missing_dependency_is_named(self):
        with patch.object(installer.shutil, "which", return_value=None):
            with self.assertRaisesRegex(ValueError, "Missing dependency on PATH: git"):
                installer.dependencies()

    def test_stale_activation_lock_directory_does_not_block_activation(self):
        lock = self.skills / ".nomi-code-review-install-lock"
        lock.mkdir()
        installer.activate_skill(self.skill, None, b"version one")
        self.assertEqual(installer.existing_skill(self.skill).partition(installer.MANAGED)[0], b"version one")
        first = installer.existing_skill(self.skill)
        installer.activate_skill(self.skill, first, b"version two")
        self.assertIn(b"version two", installer.existing_skill(self.skill))
        self.assertTrue(lock.is_file())

    def test_failure_after_activation_preserves_published_runner(self):
        def materialize(source):
            template = source / installer.SKILL
            template.parent.mkdir(parents=True)
            template.write_text("__NOMI_RUNNER_ARGV__", encoding="utf-8")

        def create_venv(directory):
            python = directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            python.parent.mkdir(parents=True)
            python.touch()

        original_activate = installer.activate_skill

        def activate_then_fail(directory, previous, body):
            original_activate(directory, previous, body)
            raise OSError("failed after activation")

        home = self.root / "data"
        with (patch.object(installer, "dependencies"),
              patch.object(installer, "materialize", side_effect=materialize),
              patch.object(installer.venv.EnvBuilder, "create", side_effect=create_venv),
              patch.object(installer.subprocess, "run"),
              patch.object(installer.subprocess, "check_output", return_value="code-review 1.3.0"),
              patch.object(installer, "activate_skill", side_effect=activate_then_fail)):
            with self.assertRaisesRegex(OSError, "failed after activation"):
                installer.install(home, self.skills)

        content = installer.existing_skill(self.skill)
        runner = Path(json.loads(content.partition(installer.MANAGED)[0])[0])
        self.assertTrue(runner.is_file())
        self.assertTrue(runner.is_relative_to(home / "installs"))
