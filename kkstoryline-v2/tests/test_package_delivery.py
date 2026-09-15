"""Isolated behavioral tests; all fixtures are synthetic and temporary."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "package_delivery.py"
SPEC = importlib.util.spec_from_file_location("package_delivery", SCRIPT)
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)


def sample_pdf() -> bytes:
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Contents 4 0 R >>",
        b"<< /Length 4 >>\nstream\nq Q\nendstream",
    ]
    data = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(data)


def sample_docx(*, broken_relationship: bool = False, broken_xml: bool = False) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '''<?xml version="1.0"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>''')
        archive.writestr("_rels/.rels", '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>''')
        archive.writestr("word/document.xml", "<broken>" if broken_xml else '''
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">
<w:body><w:p><w:bookmarkStart w:id="1" w:name="target"/><w:r><w:t>Before. </w:t></w:r>
<m:oMath><m:r><m:t>x=1</m:t></m:r></m:oMath><w:bookmarkEnd w:id="1"/>
<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> REF target </w:instrText></w:r>
<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r>
<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p><w:sectPr><w:cols w:num="2"/></w:sectPr></w:body>
</w:document>''')
        if broken_relationship:
            archive.writestr("word/_rels/document.xml.rels", '''
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="missing" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/missing.png"/>
</Relationships>''')
    return buffer.getvalue()


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="kkstoryline-package-test-")
        self.root = Path(self.temporary.name).resolve()
        self.manifest_path = self.root / "delivery_manifest.json"
        self.sequence = 0
        self.manifest = {"schema_version": 1, "archive_root": "论文修改交付", "artifacts": []}
        for role in sorted(delivery.REQUIRED_ROLES):
            suffix = ".pdf" if role.endswith("_pdf") else {
                "revision_md": ".md", "final_tex": ".tex", "final_docx": ".docx",
            }[role]
            directory = "Final" if role.startswith("final_") else "报告"
            relative = f"{directory}/{role}{suffix}"
            data = sample_pdf() if suffix == ".pdf" else (
                sample_docx() if suffix == ".docx" else
                b"\\documentclass[twocolumn]{article}\n\\begin{document}Paper.\\end{document}\n"
                if suffix == ".tex" else "# 全文逐句合订本\n\n中文和 English。\n".encode()
            )
            self.add_artifact(role, relative, data)

    def tearDown(self):
        self.temporary.cleanup()

    def add_artifact(self, role, relative, data, *, member=None, producer=None):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        self.manifest["artifacts"].append({
            "role": role, "path": relative, "archive_path": member or relative,
            "source_sha256": hashlib.sha256(data).hexdigest(),
            "producer": producer or ("native_pdf_build" if role == "final_pdf" else "fixture_builder"),
        })

    def artifact(self, role):
        return next(item for item in self.manifest["artifacts"] if item["role"] == role)

    def replace_data(self, role, data):
        item = self.artifact(role)
        (self.root / item["path"]).write_bytes(data)
        item["source_sha256"] = hashlib.sha256(data).hexdigest()

    def run_package(self, **kwargs):
        self.sequence += 1
        self.manifest_path.write_text(json.dumps(self.manifest, ensure_ascii=False), encoding="utf-8")
        return delivery.package_delivery(
            self.manifest_path, self.root, self.root / f"交付-{self.sequence}.zip", **kwargs
        )

    def assert_rejected(self, result):
        self.assertEqual(result["status"], "REJECTED", result)
        self.assertFalse(result["output_written"], result)
        self.assertFalse(result["complete"], result)
        self.assertTrue(result["errors"], result)
        self.assertTrue(Path(result["report"]).is_file())

    def test_complete_exact_members_utf8_native_pdf_unchanged_and_docx_preserved(self):
        native = self.artifact("final_pdf")
        original_pdf = (self.root / native["path"]).read_bytes()
        original_docx = (self.root / self.artifact("final_docx")["path"]).read_bytes()
        self.add_artifact("final_asset", "Final/refs.bib", b"@article{ref,title={Example}}\n")
        self.add_artifact("final_asset", "Final/local.cls", b"\\ProvidesClass{local}\n")
        self.add_artifact("final_asset", "Final/sections/method.tex", b"\\section{Method} Text.\n")
        self.add_artifact("final_asset", "Final/paper.bbl", b"\\begin{thebibliography}{1}\\end{thebibliography}\n")
        self.add_artifact("important_figure", "重要图/结构.svg", b'<svg xmlns="http://www.w3.org/2000/svg"/>')
        # Nearby files must not be picked up by directory scanning.
        (self.root / "part1_intro.pdf").write_bytes(sample_pdf())
        (self.root / "compile.log").write_text("irrelevant", encoding="utf-8")
        result = self.run_package()
        self.assertEqual(result["status"], "COMPLETE", result)
        self.assertTrue(result["complete"])
        expected = {"论文修改交付/" + i["archive_path"] for i in self.manifest["artifacts"]}
        with zipfile.ZipFile(result["output"]) as archive:
            self.assertEqual(set(archive.namelist()), expected)
            self.assertTrue(all(i.flag_bits & 0x800 for i in archive.infolist()))
            self.assertEqual(archive.read("论文修改交付/" + self.artifact("final_docx")["archive_path"]), original_docx)
            self.assertFalse(any("manifest" in n or "validation" in n or "part1" in n for n in archive.namelist()))
        self.assertEqual((self.root / native["path"]).read_bytes(), original_pdf)
        self.assertEqual(result["checks"]["extracted_sha256"], "ok")
        self.assertIn("No TeX compilation", " ".join(result["limitations"]))

    def test_missing_role_default_rejected(self):
        self.manifest["artifacts"].remove(self.artifact("final_docx"))
        result = self.run_package()
        self.assert_rejected(result)
        self.assertEqual(result["missing_required_roles"], ["final_docx"])

    def test_missing_role_partial_is_named_and_not_complete(self):
        self.manifest["artifacts"].remove(self.artifact("final_docx"))
        result = self.run_package(allow_partial=True)
        self.assertEqual(result["status"], "PARTIAL", result)
        self.assertFalse(result["complete"])
        self.assertTrue(result["output"].endswith("_不完整.zip"))
        self.assertEqual(json.loads(Path(result["report"]).read_text())["status"], "PARTIAL")

    def test_missing_source_is_partial_only_when_explicit(self):
        missing = self.artifact("final_docx")["path"]
        (self.root / missing).unlink()
        self.assert_rejected(self.run_package())
        result = self.run_package(allow_partial=True)
        self.assertEqual(result["status"], "PARTIAL", result)
        self.assertIn(missing, result["missing_sources"])
        self.assertIn("final_docx", result["missing_required_roles"])

    def test_empty_manifest_cannot_create_empty_partial_zip(self):
        self.manifest["artifacts"] = []
        self.assert_rejected(self.run_package(allow_partial=True))

    def test_source_hash_mismatch_cannot_be_bypassed_by_partial(self):
        self.artifact("final_pdf")["source_sha256"] = "0" * 64
        self.assert_rejected(self.run_package(allow_partial=True))

    def test_final_pdf_cannot_be_report_renderer_output(self):
        for producer in ("md2pdf", "report_pdf_build", "native_pdf_build_using_md2pdf"):
            with self.subTest(producer=producer):
                self.artifact("final_pdf")["producer"] = producer
                self.assert_rejected(self.run_package(allow_partial=True))

    def test_missing_source_does_not_bypass_invalid_role_or_provenance(self):
        item = self.artifact("final_pdf")
        (self.root / item["path"]).unlink()
        item["producer"] = "md2pdf"
        self.assert_rejected(self.run_package(allow_partial=True))
        item["producer"] = "native_pdf_build"
        item["archive_path"] = "Final/not_pdf.md"
        self.assert_rejected(self.run_package(allow_partial=True))

    def test_unsafe_source_and_member_paths_rejected(self):
        original = copy.deepcopy(self.artifact("revision_md"))
        for field in ("path", "archive_path"):
            for bad in ("../outside.md", "/absolute.md", "a/../b.md", "a\\b.md", "C:/a.md", "a//b.md", "a/./b.md"):
                with self.subTest(field=field, path=bad):
                    self.artifact("revision_md").update(original)
                    self.artifact("revision_md")[field] = bad
                    self.assert_rejected(self.run_package(allow_partial=True))

    def test_duplicate_required_role_or_member_or_source_rejected(self):
        initial = copy.deepcopy(self.manifest)
        duplicate = copy.deepcopy(self.artifact("review_a_pdf"))
        self.manifest["artifacts"].append(duplicate)
        self.assert_rejected(self.run_package())
        self.manifest = copy.deepcopy(initial)
        self.artifact("review_b_pdf")["archive_path"] = self.artifact("review_a_pdf")["archive_path"].upper()
        self.assert_rejected(self.run_package())
        self.manifest = copy.deepcopy(initial)
        self.artifact("review_b_pdf")["path"] = self.artifact("review_a_pdf")["path"]
        self.assert_rejected(self.run_package())

    def test_unicode_normalization_collision_rejected(self):
        self.artifact("review_a_pdf")["archive_path"] = "报告/café.pdf"
        self.artifact("review_b_pdf")["archive_path"] = "报告/cafe\u0301.pdf"
        self.assert_rejected(self.run_package())

    def test_symlink_source_and_symlink_parent_rejected(self):
        item = self.artifact("revision_md")
        original = self.root / item["path"]
        link = self.root / "linked.md"
        link.symlink_to(original)
        item["path"] = "linked.md"
        self.assert_rejected(self.run_package())
        directory_link = self.root / "linked-dir"
        directory_link.symlink_to(original.parent, target_is_directory=True)
        item["path"] = "linked-dir/" + original.name
        self.assert_rejected(self.run_package())

    def test_pdf_must_have_more_than_signature_or_nonempty_content(self):
        for data in (b"not a PDF", b"%PDF-1.4\nhello\n%%EOF\n", sample_pdf()[:-12]):
            with self.subTest(data=data[:30]):
                self.replace_data("review_a_pdf", data)
                self.assert_rejected(self.run_package())

    def test_pdf_wrong_xref_offset_rejected(self):
        data = sample_pdf().replace(b"startxref\n", b"startxref\n99999999")
        self.replace_data("comparison_pdf", data)
        self.assert_rejected(self.run_package())

    def test_pdf_fake_xref_word_is_not_a_cross_reference_table(self):
        data = b"%PDF-1.4\nxref\nstartxref\n9\n%%EOF\n"
        self.replace_data("comparison_pdf", data)
        self.assert_rejected(self.run_package())

    def test_docx_invalid_zip_xml_and_relationships_rejected(self):
        for data in (b"not a DOCX", sample_docx(broken_xml=True), sample_docx(broken_relationship=True)):
            with self.subTest(data=data[:20]):
                self.replace_data("final_docx", data)
                self.assert_rejected(self.run_package(allow_partial=True))

    def test_tex_and_markdown_basic_format_and_role_extensions(self):
        original = (self.root / self.artifact("final_tex")["path"]).read_bytes()
        self.replace_data("final_tex", b"not a TeX main document")
        self.assert_rejected(self.run_package())
        self.replace_data("final_tex", original)
        self.replace_data("revision_md", b"\xff\xfe\xff")
        self.assert_rejected(self.run_package())
        self.replace_data("revision_md", b"# Real markdown\n")
        self.artifact("final_pdf")["archive_path"] = "Final/disguised.txt"
        self.assert_rejected(self.run_package())

    def test_explicit_allowlist_still_rejects_logs_cache_and_individual_parts(self):
        initial = copy.deepcopy(self.manifest)
        for role, source, data in (
            ("final_asset", "Final/compile.log", b"log"),
            ("important_figure", "cache/figure.pdf", sample_pdf()),
            ("important_figure", "报告/part1_intro.pdf", sample_pdf()),
            ("important_figure", "报告/分节方法.pdf", sample_pdf()),
        ):
            with self.subTest(source=source):
                self.manifest = copy.deepcopy(initial)
                self.add_artifact(role, source, data)
                self.assert_rejected(self.run_package(allow_partial=True))

    def test_unknown_role_and_schema_typo_rejected(self):
        self.artifact("revision_md")["role"] = "arbitrary_md"
        self.assert_rejected(self.run_package())
        self.manifest["unexpected"] = "must not silently ignore"
        self.assert_rejected(self.run_package())

    def test_existing_zip_and_report_are_not_overwritten(self):
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        output = self.root / "existing.zip"
        output.write_bytes(b"user-owned artifact")
        result = delivery.package_delivery(self.manifest_path, self.root, output)
        self.assert_rejected(result)
        self.assertEqual(output.read_bytes(), b"user-owned artifact")
        report_before = Path(result["report"]).read_bytes()
        again = delivery.package_delivery(self.manifest_path, self.root, output)
        self.assertEqual(again["status"], "REJECTED")
        self.assertEqual(Path(result["report"]).read_bytes(), report_before)

    def test_archive_verifier_rejects_extra_members_traversal_symlinks_and_hash_changes(self):
        archive_path = self.root / "tampered.zip"
        member = "论文修改交付/example.md"
        content = b"expected"
        expected = {member: hashlib.sha256(content).hexdigest()}
        for case in ("extra", "traversal", "symlink", "hash", "duplicate"):
            with self.subTest(case=case):
                with zipfile.ZipFile(archive_path, "w") as archive:
                    archive.writestr(member, b"changed" if case == "hash" else content)
                    if case == "extra":
                        archive.writestr("论文修改交付/unwanted.md", b"extra")
                    elif case == "traversal":
                        archive.writestr("../escape.md", b"bad")
                    elif case == "symlink":
                        info = zipfile.ZipInfo("论文修改交付/link.md")
                        info.create_system = 3
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                        archive.writestr(info, "example.md")
                    elif case == "duplicate":
                        # Distinct names collide on case-insensitive filesystems.
                        archive.writestr("论文修改交付/EXAMPLE.md", content)
                with self.assertRaises(delivery.ContractError):
                    delivery.verify_archive(archive_path, expected)

    def test_archive_verifier_detects_corrupted_crc(self):
        path = self.root / "crc.zip"
        member = "论文修改交付/file.md"
        content = b"known bytes"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr(member, content)
        damaged = bytearray(path.read_bytes())
        name_length, extra_length = struct.unpack_from("<HH", damaged, 26)
        damaged[30 + name_length + extra_length] ^= 1
        path.write_bytes(damaged)
        with self.assertRaises((delivery.ContractError, zipfile.BadZipFile)):
            delivery.verify_archive(path, {member: hashlib.sha256(content).hexdigest()})

    def test_cli_help_and_partial_exit_code(self):
        help_result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("--allow-partial", help_result.stdout)
        self.manifest["artifacts"].remove(self.artifact("final_docx"))
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        result = subprocess.run([
            sys.executable, str(SCRIPT), str(self.manifest_path), "--run-root", str(self.root),
            "--allow-partial", "--output", str(self.root / "cli.zip"),
        ], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
