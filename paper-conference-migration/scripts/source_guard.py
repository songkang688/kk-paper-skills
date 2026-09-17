#!/usr/bin/env python3
"""Snapshot original files and verify explicitly protected assets after migration.

Standard library only. No TeX execution, archive extraction, data repair, or
semantic claims. Reports never overwrite existing files. A successful compare
proves byte equality only for the selected source-to-destination mapping.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fnmatch
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys


def relative_name(value: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError(f"Expected a portable POSIX relative file path: {value!r}")
    parts = value.split("/")
    if value.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"Unsafe relative path: {value!r}")
    return str(PurePosixPath(value))


def linked(path: Path) -> bool:
    if path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)()):
        return True
    # Detect Windows junctions/reparse points even on Python before 3.12.
    try:
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
    except FileNotFoundError:
        return False
    return bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def root_directory(value: str) -> Path:
    raw = Path(value)
    if linked(raw):
        raise ValueError("Use a real directory, not a symlink or junction, as root")
    root = raw.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    return root


def inside_file(root: Path, name: str) -> Path:
    name = relative_name(name)
    candidate = root
    for part in PurePosixPath(name).parts:
        candidate = candidate / part
        if linked(candidate):
            raise ValueError(f"Symlink/junction is not allowed: {name}")
    if not candidate.resolve().is_relative_to(root):
        raise ValueError(f"Path escapes root: {name}")
    return candidate


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(root: Path) -> list[dict]:
    result = []
    for parent, directories, names in os.walk(root, followlinks=False):
        for name in directories:
            if linked(Path(parent) / name):
                raise ValueError("Snapshot refuses linked directories")
        for name in names:
            path = Path(parent) / name
            rel = relative_name(path.relative_to(root).as_posix())
            path = inside_file(root, rel)
            if not path.is_file():
                raise ValueError(f"Not a regular file: {rel}")
            result.append({"path": rel, "bytes": path.stat().st_size,
                           "sha256": sha256(path)})
    return sorted(result, key=lambda row: row["path"])


def write_report(path: str, report: dict) -> None:
    output = Path(path)
    if output.exists() or linked(output):
        raise ValueError(f"Refusing to overwrite report: {output}")
    # Parents must already exist; this helper cannot create arbitrary trees.
    if not output.parent.is_dir():
        raise ValueError("Create the report directory before running the helper")
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def snapshot(args: argparse.Namespace) -> int:
    root = root_directory(args.root)
    if Path(args.out).resolve().is_relative_to(root):
        raise ValueError("Baseline output must be outside the immutable original root")
    files = inventory(root)
    if not files:
        raise ValueError("Source directory is empty")
    for pattern in args.protect:
        if pattern.startswith("/") or "\\" in pattern or ":" in pattern or ".." in pattern.split("/"):
            raise ValueError(f"Unsafe protection pattern: {pattern}")
        if not any(fnmatch.fnmatchcase(row["path"], pattern) for row in files):
            raise ValueError(f"Protection pattern matches no files: {pattern}")
    for row in files:
        row["protected"] = any(fnmatch.fnmatchcase(row["path"], pattern) for pattern in args.protect)
    count = sum(row["protected"] for row in files)
    assert count > 0
    report = {"schema": 1, "kind": "source_baseline",
              "created_utc": datetime.now(timezone.utc).isoformat(),
              "root_name": root.name, "patterns": args.protect,
              "file_count": len(files), "protected_count": count, "files": files,
              "scope": "File inventory and byte hashes; not TeX semantics or experiment verification."}
    write_report(args.out, report)
    print(json.dumps({"status": "baseline_created", "files": len(files),
                      "protected": count}, ensure_ascii=False))
    return 0


def compare(args: argparse.Namespace) -> int:
    root = root_directory(args.root)
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8-sig"))
    if baseline.get("schema") != 1 or baseline.get("kind") != "source_baseline":
        raise ValueError("Not a supported source baseline")
    rows = baseline.get("files")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Baseline has no files")
    seen = set()
    for row in rows:
        name = relative_name(row["path"])
        if name in seen:
            raise ValueError(f"Duplicate baseline path: {name}")
        seen.add(name)
        if type(row.get("protected")) is not bool:
            raise ValueError("Baseline must specify a boolean protected flag for every file")
        digest = row.get("sha256", "")
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("Invalid SHA-256 in baseline")
        if type(row.get("bytes")) is not int or row["bytes"] < 0:
            raise ValueError("Invalid byte count in baseline")
    selected = [row for row in rows if row["protected"]]
    if not selected or len(selected) != baseline.get("protected_count") or len(rows) != baseline.get("file_count"):
        raise ValueError("Baseline counts are inconsistent or no protected files selected")
    mapping = {}
    if args.path_map:
        mapping = json.loads(Path(args.path_map).read_text(encoding="utf-8-sig"))
        if not isinstance(mapping, dict):
            raise ValueError("Path mapping must be a JSON object")
        protected = {row["path"] for row in selected}
        for old, new in mapping.items():
            relative_name(old)
            relative_name(new)
            if old not in protected:
                raise ValueError(f"Mapping references an unprotected/unknown source: {old}")
    destinations = [mapping.get(row["path"], row["path"]) for row in selected]
    if len({os.path.normcase(name) for name in destinations}) != len(destinations):
        raise ValueError("Many-to-one mappings can hide omitted assets and are not allowed")
    results = []
    for row, destination in zip(selected, destinations):
        path = inside_file(root, destination)
        entry = {"source": row["path"], "destination": destination,
                 "expected_sha256": row["sha256"]}
        if not path.exists():
            entry["status"] = "missing"
        elif not path.is_file():
            entry["status"] = "not_a_file"
        else:
            actual = sha256(path)
            entry["actual_sha256"] = actual
            entry["status"] = "unchanged" if actual == row["sha256"] and path.stat().st_size == row["bytes"] else "changed"
        results.append(entry)
    passed = all(row["status"] == "unchanged" for row in results)
    report = {"schema": 1, "kind": "protected_file_comparison", "passed": passed,
              "baseline_sha256": sha256(Path(args.baseline)),
              "created_utc": datetime.now(timezone.utc).isoformat(),
              "protected_count": len(selected), "results": results,
              "scope": "Only selected retained files. Does not verify active TeX content, derived figures, layout, or research validity."}
    write_report(args.out, report)
    print(json.dumps({"status": "passed" if passed else "failed", "protected": len(selected),
                      "issues": [row for row in results if row["status"] != "unchanged"]}, ensure_ascii=False))
    return 0 if passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    take = commands.add_parser("snapshot", help="Inventory originals and select byte-protected files")
    take.add_argument("--root", required=True)
    take.add_argument("--protect", action="append", required=True, help="POSIX relative fnmatch glob; repeatable and case-sensitive")
    take.add_argument("--out", required=True)
    take.set_defaults(run=snapshot)
    check = commands.add_parser("compare", help="Check retained protected originals in the migrated project")
    check.add_argument("--baseline", required=True)
    check.add_argument("--root", required=True)
    check.add_argument("--path-map")
    check.add_argument("--out", required=True)
    check.set_defaults(run=compare)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"source_guard: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
