#!/usr/bin/env python3
"""Package an explicit kkstoryline-v2 delivery manifest using Python's stdlib.

This checks bytes, package structure and provenance declarations. It does not
evaluate research claims, document fidelity, or compile the manuscript.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import tempfile
import unicodedata
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
import zipfile


REQUIRED_ROLES = frozenset({
    "literature_pdf", "review_a_pdf", "review_b_pdf", "storyline_pdf",
    "revision_pdf", "revision_md", "final_tex", "final_docx", "final_pdf",
    "comparison_pdf",
})
OPTIONAL_ROLES = frozenset({"final_asset", "important_figure"})
IMAGE_EXTENSIONS = frozenset({".png", ".jpg", ".jpeg", ".pdf", ".eps", ".svg"})
ASSET_EXTENSIONS = IMAGE_EXTENSIONS | frozenset({
    ".tex", ".bib", ".cls", ".sty", ".bst", ".bbl", ".bbx", ".cbx",
    ".def", ".clo", ".cfg", ".fd", ".map", ".enc", ".tfm", ".pfb",
    ".ttf", ".otf", ".csv", ".dat", ".pdf_tex",
})
FORBIDDEN_DIRECTORIES = frozenset({
    "__pycache__", ".git", ".cache", "cache", "caches", "缓存", "logs",
    "node_modules", "parts", "分节稿", "分节pdf",
})
FORBIDDEN_SUFFIXES = (
    ".log", ".aux", ".out", ".toc", ".fls", ".fdb_latexmk", ".synctex.gz",
    ".pyc", ".tmp", ".temp", ".bak", ".html", ".ds_store",
)
TEXT_ASSET_EXTENSIONS = ASSET_EXTENSIONS - IMAGE_EXTENSIONS - frozenset({
    ".tfm", ".pfb", ".ttf", ".otf",
})


class ContractError(ValueError):
    """An input or output violates the delivery contract."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def relative_path(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ContractError(f"{label}: expected a nonempty relative POSIX path")
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise ContractError(f"{label}: filename is not valid UTF-8") from exc
    parts = value.split("/")
    if ("\\" in value or ":" in value or any(ord(c) < 32 or ord(c) == 127 for c in value)
            or any(p in {"", ".", ".."} for p in parts)
            or PurePosixPath(value).is_absolute()):
        raise ContractError(f"{label}: unsafe relative path: {value!r}")
    return value


def portable_key(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def reject_noise(path: str) -> None:
    parts = PurePosixPath(path).parts
    if any(p.casefold() in FORBIDDEN_DIRECTORIES for p in parts):
        raise ContractError(f"excluded cache/log/section directory: {path}")
    name = parts[-1].casefold()
    if name.endswith(FORBIDDEN_SUFFIXES):
        raise ContractError(f"excluded cache or log file: {path}")
    if PurePosixPath(path).suffix.lower() in {".pdf", ".md"} and re.match(
        r"^(?:part[ _-]?\d+|分节|分部分|第[一二三四五六七八九十\d]+部分)", name
    ):
        raise ContractError(f"individual revision parts are not delivery artifacts: {path}")


def source_file(root: Path, relative: str) -> Path:
    current = root
    for part in PurePosixPath(relative).parts:
        current = current / part
        if current.is_symlink():
            raise ContractError(f"symlink source or parent is forbidden: {relative}")
    if not current.resolve().is_relative_to(root):
        raise ContractError(f"source escapes run_root: {relative}")
    return current


def check_pdf(data: bytes) -> str:
    if not re.match(rb"%PDF-(?:1\.[0-9]|2\.0)(?:\r|\n|\s)", data):
        raise ContractError("PDF header is missing or invalid")
    match = re.search(rb"startxref\s+(\d+)\s+%%EOF\s*\Z", data)
    if not match:
        raise ContractError("PDF is missing its final startxref/EOF structure")
    offset = int(match.group(1))
    if offset >= match.start():
        raise ContractError("PDF cross-reference offset is outside the document")
    target = data[offset:]
    classic = bool(re.match(rb"xref\s+\d+\s+\d+\s+\d{10}\s+\d{5}\s+[fn]\s", target))
    if classic and not re.search(rb"\btrailer\s*<<[\s\S]*?/Size\s+\d+", target):
        raise ContractError("PDF classic xref is missing its trailer/Size structure")
    stream = bool(re.match(rb"\d+\s+\d+\s+obj\b", target)) and bool(
        re.search(rb"/Type\s*/XRef\b", target.split(b"stream", 1)[0])
    )
    if not classic and not stream:
        raise ContractError("PDF startxref does not point to an xref table or stream")
    return "PDF header, final EOF and cross-reference location checked; pages not rendered"


def check_docx(data: bytes) -> str:
    import io

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as package:
            names: set[str] = set()
            keys: set[str] = set()
            for info in package.infolist():
                name = info.filename.rstrip("/") if info.is_dir() else info.filename
                relative_path(name, "DOCX member")
                key = portable_key(name)
                if key in keys or stat.S_ISLNK(info.external_attr >> 16):
                    raise ContractError("DOCX has duplicate members or symlinks")
                names.add(info.filename)
                keys.add(key)
            required = {"[Content_Types].xml", "_rels/.rels", "word/document.xml"}
            if not required.issubset(names):
                raise ContractError("DOCX is missing required OPC/Word parts")
            if package.testzip() is not None:
                raise ContractError("DOCX CRC check failed")
            roots = {}
            for name in names:
                if name.endswith((".xml", ".rels")):
                    roots[name] = ET.fromstring(package.read(name))
            word_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            doc = roots["word/document.xml"]
            if doc.tag != word_ns + "document" or doc.find(word_ns + "body") is None:
                raise ContractError("DOCX has no valid Word document/body")
            if not any(
                el.attrib.get("PartName") == "/word/document.xml"
                and el.attrib.get("ContentType", "").endswith("wordprocessingml.document.main+xml")
                for el in roots["[Content_Types].xml"]
            ):
                raise ContractError("DOCX main document content type is missing")
            if not any(
                el.attrib.get("Type", "").endswith("/officeDocument")
                and el.attrib.get("Target", "").lstrip("/") == "word/document.xml"
                and el.attrib.get("TargetMode") != "External"
                for el in roots["_rels/.rels"]
            ):
                raise ContractError("DOCX root relationship does not identify its document")
            for name, rels in roots.items():
                if not name.endswith(".rels"):
                    continue
                base = "" if name == "_rels/.rels" else str(PurePosixPath(name).parent.parent)
                for rel in rels:
                    if rel.attrib.get("TargetMode") == "External":
                        continue
                    raw = unquote(urlsplit(rel.attrib.get("Target", "")).path)
                    if not raw:
                        raise ContractError(f"DOCX has an empty internal relationship: {name}")
                    target = posixpath.normpath(raw.lstrip("/") if raw.startswith("/")
                                               else posixpath.join(base, raw))
                    if target.startswith("../") or target not in names:
                        raise ContractError(f"DOCX internal relationship is broken: {name}: {raw}")
    except (zipfile.BadZipFile, ET.ParseError, RuntimeError, OSError) as exc:
        raise ContractError(f"DOCX package/XML is invalid: {exc}") from exc
    return "DOCX CRC, XML, main document and internal relationship targets checked"


def check_role_path(role: str, path: str, producer: str) -> str:
    """Check declarations before looking for files, including partial deliveries."""
    suffix = PurePosixPath(path).suffix.lower()
    expected = ".pdf" if role.endswith("_pdf") else {
        "revision_md": ".md", "final_tex": ".tex", "final_docx": ".docx",
    }.get(role)
    if expected and suffix != expected:
        raise ContractError(f"{role} requires {expected}, got {path}")
    if role == "final_asset" and suffix not in ASSET_EXTENSIONS:
        raise ContractError(f"unsupported Final dependency extension: {path}")
    if role == "important_figure" and suffix not in IMAGE_EXTENSIONS:
        raise ContractError(f"unsupported important figure extension: {path}")
    if role == "final_pdf" and producer != "native_pdf_build":
        raise ContractError("final_pdf producer must be native_pdf_build; md2pdf is not accepted")
    return suffix


def check_artifact(role: str, path: str, data: bytes, producer: str) -> str:
    suffix = check_role_path(role, path, producer)
    if not data:
        raise ContractError(f"empty artifact: {path}")
    if suffix == ".pdf":
        return check_pdf(data)
    if suffix == ".docx":
        return check_docx(data)
    if suffix == ".md":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeError as exc:
            raise ContractError(f"Markdown must be UTF-8: {path}") from exc
        if not text.strip() or "\x00" in text:
            raise ContractError(f"invalid or blank Markdown: {path}")
        return "nonblank UTF-8 Markdown checked; sentence coverage not evaluated"
    if suffix in TEXT_ASSET_EXTENSIONS:
        if b"\x00" in data or not data.strip():
            raise ContractError(f"text dependency contains NUL or is blank: {path}")
        if role == "final_tex" and not re.search(rb"\\(?:documentclass|input|include|begin)\b", data):
            raise ContractError("final_tex does not look like a TeX entry point")
        return "nonblank text checked; TeX compilation/dependency closure not evaluated"
    if suffix == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ContractError(f"PNG signature is invalid: {path}")
    if suffix in {".jpg", ".jpeg"} and not (data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")):
        raise ContractError(f"JPEG signature is invalid: {path}")
    if suffix == ".svg":
        try:
            if ET.fromstring(data).tag.rsplit("}", 1)[-1] != "svg":
                raise ContractError(f"SVG root is invalid: {path}")
        except ET.ParseError as exc:
            raise ContractError(f"SVG XML is invalid: {path}") from exc
    if suffix == ".eps" and not data.startswith(b"%!PS-Adobe"):
        raise ContractError(f"EPS signature is invalid: {path}")
    return "nonempty binary/signature checked where supported; rendering not evaluated"


def verify_archive(archive: Path, expected: dict[str, str]) -> dict:
    """Independently reopen, extract and hash; never use extractall on unchecked names."""
    with tempfile.TemporaryDirectory(prefix="kkstoryline-unpack-") as directory:
        unpacked = Path(directory)
        with zipfile.ZipFile(archive) as package:
            infos = package.infolist()
            actual: set[str] = set()
            portable: set[str] = set()
            for info in infos:
                name = relative_path(info.filename, "ZIP member")
                key = portable_key(name)
                if info.is_dir() or name in actual or key in portable:
                    raise ContractError("ZIP has directory entries or duplicate member names")
                if stat.S_ISLNK(info.external_attr >> 16):
                    raise ContractError("ZIP contains a symlink")
                if not name.isascii() and not (info.flag_bits & 0x800):
                    raise ContractError("non-ASCII ZIP member is missing its UTF-8 flag")
                actual.add(name)
                portable.add(key)
            if actual != set(expected):
                raise ContractError("ZIP member set differs from the explicit allowlist")
            if package.testzip() is not None:
                raise ContractError("ZIP CRC check failed")
            for info in infos:
                data = package.read(info.filename)
                if sha256(data) != expected[info.filename]:
                    raise ContractError(f"ZIP member hash mismatch: {info.filename}")
                target = unpacked.joinpath(*PurePosixPath(info.filename).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as handle:
                    handle.write(data)
            extracted = {p.relative_to(unpacked).as_posix(): sha256(p.read_bytes())
                         for p in unpacked.rglob("*") if p.is_file()}
            if extracted != expected:
                raise ContractError("extracted member set or SHA256 differs from the allowlist")
    return {"crc": "ok", "member_set": "ok", "utf8_names": "ok", "extracted_sha256": "ok"}


def _prepare(manifest_path: Path, root: Path, report: dict) -> tuple[str, list[dict]]:
    raw = manifest_path.read_bytes()
    report["manifest_sha256"] = sha256(raw)
    manifest = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ContractError("manifest must be an object with schema_version: 1")
    if set(manifest) - {"schema_version", "archive_root", "artifacts"}:
        raise ContractError("manifest has unsupported top-level fields")
    archive_root = relative_path(manifest.get("archive_root", "论文修改交付"), "archive_root")
    if "/" in archive_root:
        raise ContractError("archive_root must be exactly one directory name")
    reject_noise(archive_root)
    items = manifest.get("artifacts")
    if not isinstance(items, list):
        raise ContractError("manifest artifacts must be an array")
    prepared = []
    declared: set[str] = set()
    sources: set[str] = set()
    members: set[str] = set()
    for item in items:
        if not isinstance(item, dict) or set(item) != {
            "role", "path", "archive_path", "source_sha256", "producer",
        }:
            raise ContractError("each artifact requires exactly role/path/archive_path/source_sha256/producer")
        role = item["role"]
        if not isinstance(role, str) or role not in REQUIRED_ROLES | OPTIONAL_ROLES:
            raise ContractError(f"unknown artifact role: {role!r}")
        if role in REQUIRED_ROLES and role in declared:
            raise ContractError(f"required role must occur exactly once: {role}")
        declared.add(role)
        source = relative_path(item["path"], "source path")
        member = relative_path(item["archive_path"], "archive_path")
        reject_noise(source)
        reject_noise(member)
        if portable_key(source) in sources or portable_key(member) in members:
            raise ContractError("duplicate source or archive path, including Unicode/case equivalents")
        sources.add(portable_key(source))
        members.add(portable_key(member))
        expected_hash = item["source_sha256"]
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected_hash):
            raise ContractError(f"source_sha256 must be 64 hexadecimal characters: {source}")
        producer = item["producer"]
        if not isinstance(producer, str) or not producer.strip():
            raise ContractError(f"producer must be a nonempty declaration: {source}")
        check_role_path(role, source, producer)
        check_role_path(role, member, producer)
        source_path = source_file(root, source)
        if not source_path.exists():
            report["missing_sources"].append(source)
            continue
        if not source_path.is_file():
            raise ContractError(f"artifact source is not a regular file: {source}")
        data = source_path.read_bytes()
        actual_hash = sha256(data)
        if actual_hash != expected_hash.lower():
            raise ContractError(f"source SHA256 mismatch: {source}")
        check = check_artifact(role, source, data, producer)
        prepared.append({"role": role, "source": source,
                         "member": f"{archive_root}/{member}", "sha256": actual_hash,
                         "producer": producer, "check": check, "data": data})
    report["missing_required_roles"] = sorted(REQUIRED_ROLES - {p["role"] for p in prepared})
    return archive_root, prepared


def package_delivery(manifest_path: Path, run_root: Path, output: Path,
                     *, allow_partial: bool = False, report_path: Path | None = None) -> dict:
    """Return COMPLETE/PARTIAL/REJECTED and write a local JSON report; never overwrite."""
    output = Path(output).absolute()
    requested_output = output
    result: dict = {
        "status": "REJECTED", "complete": False, "output_written": False,
        "missing_required_roles": [], "missing_sources": [], "errors": [], "artifacts": [],
        "limitations": [
            "No semantic review, sentence-card synchronization or formatting-fidelity validation.",
            "No TeX compilation, dependency-closure proof, PDF page rendering or scientific score validation.",
            "Producer values are declarations; native build provenance requires separate evidence.",
        ],
    }
    temporary: Path | None = None
    try:
        root = Path(run_root).resolve(strict=True)
        if not root.is_dir():
            raise ContractError("run_root must be a directory")
        if output.suffix.lower() != ".zip":
            raise ContractError("output must have a .zip extension")
        archive_root, artifacts = _prepare(Path(manifest_path), root, result)
        incomplete = bool(result["missing_required_roles"] or result["missing_sources"])
        if incomplete and not allow_partial:
            raise ContractError("delivery is incomplete; use --allow-partial only for explicitly partial delivery")
        if not artifacts:
            raise ContractError("refusing an empty delivery ZIP, even with --allow-partial")
        if incomplete and not output.stem.endswith("_不完整"):
            output = output.with_name(output.stem + "_不完整.zip")
        final_report = Path(report_path).absolute() if report_path else output.with_suffix(".validation.json")
        if output.exists() or output.is_symlink():
            raise ContractError(f"refusing to overwrite an existing ZIP: {output}")
        if final_report.exists() or final_report.is_symlink():
            raise ContractError(f"refusing to overwrite an existing report: {final_report}")
        if not output.parent.is_dir() or not final_report.parent.is_dir():
            raise ContractError("output and report parent directories must already exist")
        expected = {artifact["member"]: artifact["sha256"] for artifact in artifacts}
        fd, name = tempfile.mkstemp(prefix="kkstoryline-delivery-", suffix=".zip", dir=output.parent)
        os.close(fd)
        temporary = Path(name)
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as package:
            for artifact in artifacts:
                info = zipfile.ZipInfo(artifact["member"], date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                package.writestr(info, artifact["data"])
        result["checks"] = verify_archive(temporary, expected)
        result["archive_sha256"] = sha256(temporary.read_bytes())
        # Linking a validated temporary file publishes without an overwrite race.
        os.link(temporary, output)
        result.update(status="PARTIAL" if incomplete else "COMPLETE", complete=not incomplete,
                      output_written=True, output=str(output), archive_root=archive_root)
        result["artifacts"] = [{k: v for k, v in p.items() if k != "data"} for p in artifacts]
    except (ContractError, OSError, UnicodeError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        result["errors"].append(str(exc))
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    local_report = Path(report_path).absolute() if report_path else output.with_suffix(".validation.json")
    result["requested_output"] = str(requested_output)
    result["report"] = str(local_report)
    try:
        with local_report.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except OSError as exc:
        result["errors"].append(f"local report was not written: {exc}")
        result["status"] = "REJECTED"
        result["complete"] = False
        # Preserve an already published artifact for inspection; do not erase user data.
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="UTF-8 JSON manifest (schema_version 1)")
    parser.add_argument("--run-root", type=Path, required=True, help="base directory for every source path")
    parser.add_argument("--output", type=Path, help="new ZIP path; default: RUN_ROOT/论文修改交付.zip")
    parser.add_argument("--report", type=Path, help="new local JSON report; never added to the ZIP")
    parser.add_argument("--allow-partial", action="store_true",
                        help="allow missing artifacts; name ZIP *_不完整.zip and report PARTIAL")
    args = parser.parse_args()
    result = package_delivery(args.manifest, args.run_root,
                              args.output or args.run_root / "论文修改交付.zip",
                              allow_partial=args.allow_partial, report_path=args.report)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"COMPLETE": 0, "PARTIAL": 2, "REJECTED": 1}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
