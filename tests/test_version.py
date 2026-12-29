"""Exercise package version discovery in isolated import layouts."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / "src/nomi_engineering_workflows"


class VersionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "pyproject.toml"

    def import_version(self, import_root):
        shutil.copytree(PACKAGE, import_root / PACKAGE.name, ignore=shutil.ignore_patterns("__pycache__"))
        return subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c",
             "import sys; sys.path.insert(0, sys.argv[1]); "
             "import nomi_engineering_workflows as nomi; print(nomi.__version__)", str(import_root)],
            capture_output=True, text=True,
        )

    def test_non_editable_layout_uses_distribution_metadata(self):
        manifests = ('[tool.unrelated]\nsetting = true\n',
                     '[project]\nname = "unrelated"\nversion = "99.0.0"\n')
        for index, manifest in enumerate(manifests):
            with self.subTest(manifest=manifest):
                self.manifest.write_text(manifest, encoding="utf-8")
                # Mirror a regular pip --target install: the package and its
                # metadata sit together under the target directory.
                vendor = self.root / f"vendor-{index}"
                metadata = vendor / "nomi_engineering_workflows-0.2.1.dist-info"
                metadata.mkdir(parents=True)
                (metadata / "METADATA").write_text(
                    "Metadata-Version: 2.1\nName: nomi-engineering-workflows\nVersion: 0.2.1\n",
                    encoding="utf-8",
                )
                result = self.import_version(vendor)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "0.2.1")

    def test_source_only_import_uses_nomi_manifest(self):
        self.manifest.write_text(
            '[project]\nname = "nomi-engineering-workflows"\nversion = "0.2.9"\n', encoding="utf-8",
        )
        result = self.import_version(self.root / "src")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0.2.9")

    def test_checkout_version_wins_over_foreign_distribution(self):
        self.manifest.write_text(
            '[project]\nname = "nomi-engineering-workflows"\nversion = "0.2.9"\n', encoding="utf-8",
        )
        source = self.root / "src"
        shutil.copytree(PACKAGE, source / PACKAGE.name, ignore=shutil.ignore_patterns("__pycache__"))
        vendor = self.root / "vendor"
        metadata = vendor / "nomi_engineering_workflows-0.2.1.dist-info"
        metadata.mkdir(parents=True)
        (metadata / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: nomi-engineering-workflows\nVersion: 0.2.1\n", encoding="utf-8",
        )
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-c",
             "import sys; sys.path[:0] = sys.argv[1:]; "
             "from nomi_engineering_workflows import __version__; print(__version__)", str(source), str(vendor)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0.2.9")

    def test_source_only_import_rejects_foreign_manifest(self):
        self.manifest.write_text('[project]\nname = "unrelated"\nversion = "99.0.0"\n', encoding="utf-8")
        result = self.import_version(self.root / "src")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PackageNotFoundError", result.stderr)

    def test_editable_install_uses_the_version_in_its_checkout(self):
        self.manifest.write_text(
            '[project]\nname = "nomi-engineering-workflows"\nversion = "0.2.9"\n', encoding="utf-8",
        )
        source = self.root / "src"
        metadata = source / "nomi_engineering_workflows-0.2.1.dist-info"
        metadata.mkdir(parents=True)
        (metadata / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: nomi-engineering-workflows\nVersion: 0.2.1\n",
            encoding="utf-8",
        )
        origin = metadata / "direct_url.json"
        origin.write_text(json.dumps({"url": self.root.as_uri(), "dir_info": {"editable": True}}),
                          encoding="utf-8")
        result = self.import_version(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0.2.9")

    def test_source_egg_info_does_not_hide_the_checkout_version(self):
        self.manifest.write_text(
            '[project]\nname = "nomi-engineering-workflows"\nversion = "0.2.9"\n', encoding="utf-8",
        )
        source = self.root / "src"
        metadata = source / "nomi_engineering_workflows.egg-info"
        metadata.mkdir(parents=True)
        (metadata / "PKG-INFO").write_text(
            "Metadata-Version: 2.1\nName: nomi-engineering-workflows\nVersion: 0.2.1\n",
            encoding="utf-8",
        )
        result = self.import_version(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "0.2.9")
