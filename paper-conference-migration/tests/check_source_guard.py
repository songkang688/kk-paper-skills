"""Behavioral checks against disposable fixtures, never the original manuscript."""
from pathlib import Path
import json
import os
import subprocess
import sys
from uuid import uuid4

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent
GUARD = REPOSITORY / "scripts" / "source_guard.py"
ARTIFACTS = REPOSITORY / ".test-artifacts"
ARTIFACTS.mkdir(exist_ok=True)
RUN = ARTIFACTS / ("source_guard_checks_" + uuid4().hex[:10])
RUN.mkdir()
SOURCE = RUN / "original"
TARGET = RUN / "migrated"
for root in (SOURCE, TARGET):
    (root / "figure").mkdir(parents=True)
    (root / "figure" / "a.dat").write_bytes(b"mean=0.75;std=0.02\n")
    (root / "figure" / "b.dat").write_bytes(b"mean=0.82;std=0.03\n")
    (root / "reference.bib").write_bytes(b"@article{test,title={Fixture}}\n")
    (root / "main.tex").write_bytes(b"fixture only, no compilation\n")
BASE = RUN / "baseline.json"
checks = []


def call(name, command, expected, inspect=None):
    result = subprocess.run([sys.executable, "-X", "utf8", str(GUARD), *map(str, command)],
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == expected, (name, result.returncode, result.stdout, result.stderr)
    if inspect:
        inspect(result)
    checks.append({"name": name, "passed": True, "expected_exit": expected,
                   "actual_exit": result.returncode})


def compare(name, expected, baseline=BASE, mapping=None, inspect=None):
    output = RUN / (name + ".json")
    command = ["compare", "--baseline", baseline, "--root", TARGET, "--out", output]
    if mapping:
        command += ["--path-map", mapping]
    call(name, command, expected)
    if inspect:
        inspect(json.loads(output.read_text(encoding="utf-8")))
    return output


def assert_status(data, filename, status):
    assert next(row for row in data["results"] if row["source"] == filename)["status"] == status


call("snapshot", ["snapshot", "--root", SOURCE, "--protect", "figure/**",
                  "--protect", "reference.bib", "--out", BASE], 0)
baseline = json.loads(BASE.read_text(encoding="utf-8"))
assert baseline["file_count"] == 4 and baseline["protected_count"] == 3
compare("unchanged", 0, inspect=lambda data: (
    assert_status(data, "figure/a.dat", "unchanged"),
    assert_status(data, "reference.bib", "unchanged")))

protected = TARGET / "figure" / "a.dat"
original = protected.read_bytes()
protected.write_bytes(b"mean=0.76;std=0.02\n")
compare("modified_data", 1, inspect=lambda data: assert_status(data, "figure/a.dat", "changed"))
protected.write_bytes(original)

renamed = TARGET / "figure" / "renamed.dat"
protected.rename(renamed)
compare("missing_or_renamed_without_map", 1,
        inspect=lambda data: assert_status(data, "figure/a.dat", "missing"))
mapping = RUN / "mapping.json"
mapping.write_text(json.dumps({"figure/a.dat": "figure/renamed.dat"}), encoding="utf-8")
compare("explicit_rename_map", 0, mapping=mapping)
renamed.rename(protected)

for name, content in (
    ("traversal_map", {"figure/a.dat": "../original/figure/a.dat"}),
    ("unknown_source_map", {"other.dat": "figure/a.dat"}),
    ("many_to_one_map", {"figure/b.dat": "figure/a.dat"}),
    ("absolute_map", {"figure/a.dat": "/original/figure/a.dat"}),
):
    mapping.write_text(json.dumps(content), encoding="utf-8")
    compare(name, 2, mapping=mapping)
if os.name == "nt":
    mapping.write_text(json.dumps({"figure/b.dat": "FIGURE/A.DAT"}), encoding="utf-8")
    compare("windows_case_alias_map", 2, mapping=mapping)

original_baseline = BASE.read_bytes()
call("refuse_baseline_overwrite", ["snapshot", "--root", SOURCE, "--protect", "figure/**",
                                  "--out", BASE], 2)
assert BASE.read_bytes() == original_baseline
call("reject_unmatched_protection", ["snapshot", "--root", SOURCE, "--protect", "figures/**",
                                     "--out", RUN / "unmatched.json"], 2)
call("reject_baseline_in_original", ["snapshot", "--root", SOURCE, "--protect", "figure/**",
                                    "--out", SOURCE / "baseline.json"], 2)
assert not (SOURCE / "baseline.json").exists()

empty = json.loads(original_baseline)
for row in empty["files"]:
    row["protected"] = False
empty["protected_count"] = 0
invalid_baseline = RUN / "invalid_baseline.json"
invalid_baseline.write_text(json.dumps(empty), encoding="utf-8")
compare("reject_empty_protected_set", 2, baseline=invalid_baseline)
empty = json.loads(original_baseline)
empty["protected_count"] += 1
invalid_baseline.write_text(json.dumps(empty), encoding="utf-8")
compare("reject_inconsistent_baseline", 2, baseline=invalid_baseline)

protected.rename(renamed)
protected.mkdir()
compare("directory_instead_of_file", 1,
        inspect=lambda data: assert_status(data, "figure/a.dat", "not_a_file"))
protected.rmdir()
renamed.rename(protected)

TARGET.joinpath("main.tex").write_text("unprotected TeX has changed", encoding="utf-8")
compare("scope_excludes_unprotected_tex", 0)
report = {"passed": True, "check_count": len(checks), "checks": checks,
          "scope": "CLI behavior on disposable local fixtures; no TeX execution or complete manuscript compliance proof.",
          "not_tested": ["symbolic links/junction creation requiring host permissions", "cross-platform execution"],
          "python": sys.version.split()[0], "platform": os.name, "fixture_directory": str(RUN)}
(RUN / "test_summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
