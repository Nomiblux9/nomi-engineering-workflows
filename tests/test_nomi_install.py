from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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
