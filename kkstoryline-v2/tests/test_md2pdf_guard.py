"""Regression tests for the copied renderer's V2 guard, not a typesetting audit."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("v2_md2pdf", Path(__file__).parents[1] / "md2pdf.py")
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class RendererGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "review.md"
        self.source.write_text("# 审稿\n\n原五段卡继续使用。", encoding="utf-8")
        self.output = self.root / "reports" / "review.pdf"

    def call(self, source=None, output=None):
        return MOD.convert(source or self.source, "test", "none", False, False,
                           output or self.output)

    def test_existing_native_pdf_is_unchanged(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"NATIVE-PDF-DO-NOT-CHANGE")
        with patch.object(MOD, "html_to_pdf") as renderer:
            self.assertFalse(self.call())
            renderer.assert_not_called()
        self.assertEqual(self.output.read_bytes(), b"NATIVE-PDF-DO-NOT-CHANGE")

    def test_protected_final_source_and_destination(self):
        final = self.root / "04_final"
        final.mkdir()
        src = final / "revision.md"
        src.write_text("report", encoding="utf-8")
        with patch.object(MOD, "html_to_pdf") as renderer:
            self.assertFalse(self.call(source=src))
            self.assertFalse(self.call(output=final / "candidate.pdf"))
            renderer.assert_not_called()

    def test_final_basename_outside_final_directory(self):
        self.assertFalse(self.call(output=self.root / "final_paper.pdf"))

    def test_valid_new_report_keeps_original_components(self):
        def render(kind, exe, src, out):
            self.assertIn("<base href=", src.read_text(encoding="utf-8"))
            out.write_bytes(b"%PDF-1.4\nTEST-FIXTURE\n%%EOF\n")
        with patch.object(MOD, "render_markdown", return_value="<h1>审稿</h1>"), \
                patch.object(MOD, "html_to_pdf", side_effect=render):
            self.assertTrue(self.call())
        self.assertTrue(self.output.read_bytes().startswith(b"%PDF"))
        card = MOD.preprocess_cards("::: card S1\n**改前** Example.\n**改后** Example.\n:::")
        self.assertIn("scard", card)
        self.assertIn("改前", card)

    def test_failed_renderer_creates_no_final(self):
        with patch.object(MOD, "render_markdown", return_value="<p>x</p>"), \
                patch.object(MOD, "html_to_pdf", side_effect=OSError("fixture failure")):
            self.assertFalse(self.call())
        self.assertFalse(self.output.exists())

    def test_fake_pdf_is_rejected(self):
        def render(kind, exe, src, out):
            out.write_bytes(b"<html>payment required</html>")
        with patch.object(MOD, "render_markdown", return_value="<p>x</p>"), \
                patch.object(MOD, "html_to_pdf", side_effect=render):
            self.assertFalse(self.call())
        self.assertFalse(self.output.exists())

    def test_symlink_is_rejected(self):
        link = self.root / "link.md"
        link.symlink_to(self.source)
        self.assertFalse(self.call(source=link))


if __name__ == "__main__":
    unittest.main()
