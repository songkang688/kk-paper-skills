"""Executable Bash forwarding checks; PowerShell static checks are not Windows QA."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.fake = self.bin / "python3"
        self.fake.write_text("#!/bin/bash\nprintf '%s\\n' \"$@\"\n", encoding="utf-8")
        self.fake.chmod(0o755)
        self.wrapper = self.root / "md2pdf.sh"
        shutil.copy2(ROOT / "md2pdf.sh", self.wrapper)
        self.env = dict(os.environ, PATH=str(self.bin) + ":/usr/bin:/bin")

    def call(self, *args):
        return subprocess.run(["/bin/bash", str(self.wrapper), *args], env=self.env,
                              text=True, capture_output=True, check=False)

    def test_bash_syntax_and_lf(self):
        self.assertNotIn(b"\r", self.wrapper.read_bytes())
        result = subprocess.run(["/bin/bash", "-n", str(self.wrapper)], capture_output=True)
        self.assertEqual(result.returncode, 0)

    def test_check_only_forwards_without_install(self):
        result = self.call("--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(self.root / "md2pdf.py"), "--check"])

    def test_output_and_spaces_preserved(self):
        args = ["my report.md", "--output", "reports/new report.pdf", "--serif", "--keep-html"]
        result = self.call(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(self.root / "md2pdf.py"), *args])

    def test_no_arguments_returns_usage(self):
        result = self.call()
        self.assertEqual(result.returncode, 2)
        self.assertIn("--output", result.stderr)

    def test_python_failure_propagates(self):
        self.fake.write_text("#!/bin/bash\nexit 17\n", encoding="utf-8")
        self.assertEqual(self.call("--check").returncode, 17)

    def test_wrappers_do_not_install_dependencies(self):
        for filename in ("md2pdf.sh", "md2pdf.ps1"):
            source = (ROOT / filename).read_text(encoding="utf-8")
            self.assertNotIn("-m pip", source)
            self.assertNotIn("installing a markdown parser", source)
            self.assertNotIn("file.md | directory", source)

    def test_powershell_output_static_contract(self):
        source = (ROOT / "md2pdf.ps1").read_text(encoding="utf-8")
        self.assertIn("[string]$Output", source)
        self.assertIn("$argv += '--output'; $argv += $Output", source)
        self.assertIn("exit $LASTEXITCODE", source)


if __name__ == "__main__":
    unittest.main()
