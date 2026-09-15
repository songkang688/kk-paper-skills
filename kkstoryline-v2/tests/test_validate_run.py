"""Behavioral tests; all fixtures and outputs live in an isolated temporary run."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_run.py"
SPEC = importlib.util.spec_from_file_location("validate_run", SCRIPT)
vr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(vr)


def fixture(base):
    """A small structurally valid run; these are test records, not a real review."""
    def artifact(name, content):
        raw = content.encode() if isinstance(content, str) else content
        (base / name).write_bytes(raw)
        return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

    source = dict(version_id="original-1", **artifact("original.md", "An initial sentence."))
    final = dict(version_id="revision-2", **artifact("final.md", "A revised sentence."))
    note = artifact("review.md", "Test-only review record with source and candidate checks.")
    evidence = artifact("evidence.json", '{"observations": ["existing result"]}')
    scope = {"author_ids": ["author-method"], "parent_id": "coordinator",
             "excluded_dimensions": [], "user_constraints": "Revise full manuscript and retain factual boundaries."}
    contract = dict(artifact("story_contract.json", json.dumps({"version_id": "contract-1", "source_sha256": source["sha256"],
                                                               "summary": "Frozen story contract version one."})),
                    version_id="contract-1", source_sha256=source["sha256"])
    baseline = dict(artifact("format_baseline.md", "Original format inventory and protected objects."), source_sha256=source["sha256"])
    format_check = dict(artifact("format_check.md", "Independent final format preservation check."),
                        baseline_sha256=baseline["sha256"], final_sha256=final["sha256"], result="PASS", reviewer_id="format-reviewer")
    acceptance = artifact("acceptance.json", json.dumps({"source_sha256": source["sha256"], "final_sha256": final["sha256"],
        "story_contract_sha256": contract["sha256"], "story_contract_version": contract["version_id"],
        "accepted_route_ids": ["r1"], "approved_by": "coordinator"}))
    dimensions = [{"name": name, "before": 6.0, "after": 6.0,
                   "change_kind": "unchanged", "change_reason": "Existing evidence is unchanged.",
                   "evidence_refs": ["review.md#existing-result"], "correction_review": None}
                  for name in vr.DIMENSIONS]
    dimensions[-1].update(after=7.0, change_kind="writing", change_reason="Shorter, clearer phrasing.")
    comparison = {"skill": "paper-version-compare", "reviewer_id": "scorer",
                  "source_sha256": source["sha256"], "final_sha256": final["sha256"],
                  "original_evidence": evidence, "final_evidence": evidence,
                  "dimensions": dimensions, "report": note,
                  "score_data": artifact("scores.json", json.dumps({"source_sha256": source["sha256"], "final_sha256": final["sha256"], "dimensions": dimensions})),
                  "score_figure": artifact("scores.png", b"test figure bytes"),
                  "score_pdf": artifact("scores.pdf", b"%PDF-test-only")}
    comparison["figure_data_sha256"] = comparison["score_data"]["sha256"]
    m = {"schema_version": 1, "run_id": "fixture-only", "source": source, "final": final,
         "scope": scope,
         "story_contract": contract, "format_baseline": baseline, "format_check": format_check,
         "literature": {"records": [{"identity": "doi:10.1234/test", "title": "A Test Article", "year": 2025,
                                      "read_level": "full", "download_status": "not_downloaded", "full_text_available": True,
                                      "sections_available": ["abstract", "method", "results"],
                                      "sections_read": ["abstract", "method", "results"], "evidence": note}],
                        "stats": {"unique_total": 1, "full": 1, "partial": 0, "abstract": 0, "inaccessible": 0},
                        "target_full_count": 10, "target_override_reason": None,
                        "shortfall_reason": "Isolated test fixture supplies one article; nine remain unavailable."},
         "coverage": {"source_sha256": source["sha256"], "final_sha256": final["sha256"],
                      "original_sentence_ids": ["s1"], "final_unit_ids": ["f1"], "inventory_evidence": note,
                      "acceptance_map": acceptance, "added_cards": [],
                      "cards": [{"source_id": "s1", "route_id": "r1", "before": "An initial sentence.",
                                 "after": "A revised sentence.", "before_zh": "原句。", "after_zh": "改句。", "why": "明确表述。"}],
                      "routes": [{"id": "r1", "action": "rewrite", "source_ids": ["s1"], "final_ids": ["f1"],
                                  "reason": "Clearer wording.", "evidence_refs": []}]},
         "rounds": [{"number": number, "candidate": final, "reviewed_candidate_sha256": final["sha256"],
                     "reviewer_ids": ["method-reviewer", "story-reviewer"], "report": note,
                     "parent_check": note, "issue_ids": [], "verified_issue_ids": []} for number in (1, 2)],
         "terminal_history": [],
         "terminal_review": {"review_id": "T1", "reviewer_id": "terminal-reviewer", "fresh_context": True, "after_round": 2,
                             "reviewed_candidate_sha256": final["sha256"], "checked_issue_ids": [], "report": note,
                             "verdict": "PASS_IN_SCOPE", "evidence_status": "REVIEWED_WITH_LIMITATIONS"},
         "issues": [], "comparison": comparison, "stages": [],
         "status": {"revision": "PASS_IN_SCOPE", "evidence": "REVIEWED_WITH_LIMITATIONS", "delivery": "COMPLETE"}}
    reseal_stages(m)
    return m


def reseal_stages(m):
    upstream, rows = {}, []
    for number in vr.STAGE_ORDER:
        inputs = vr.stage_input_fingerprint(m, number, upstream)
        outputs = [m["terminal_review"]["report"]]
        if number == 1:
            outputs = [m["format_baseline"]]
        elif number == 4:
            outputs = [m["story_contract"]]
        elif number == 5:
            outputs = [m["coverage"]["acceptance_map"]]
        elif number == 6:
            outputs += [m["format_check"], m["coverage"]["inventory_evidence"]]
            outputs += [row[key] for row in m["rounds"] for key in ("report", "parent_check")]
            outputs += [row["report"] for row in m["terminal_history"]]
        if number == 7:
            outputs = [m["final"]] + [m["comparison"][key] for key in ("report", "score_data", "score_figure", "score_pdf")]
        outputs = [{"path": item["path"], "sha256": item["sha256"],
                    **({"version_id": item["version_id"]} if number == 4 else {})} for item in outputs]
        row = {"id": number, "status": "DONE", "input_fingerprint": inputs, "outputs": outputs, "skip_reason": None}
        rows.append(row)
        upstream[str(number)] = vr.stage_output_fingerprint(inputs, "DONE", outputs, None)
    m["stages"] = rows


def sync_scores(base, m):
    c = m["comparison"]
    raw = json.dumps({"source_sha256": c["source_sha256"], "final_sha256": c["final_sha256"], "dimensions": c["dimensions"]}).encode()
    (base / c["score_data"]["path"]).write_bytes(raw)
    c["score_data"]["sha256"] = hashlib.sha256(raw).hexdigest()
    c["figure_data_sha256"] = c["score_data"]["sha256"]
    sync_acceptance(base, m)
    reseal_stages(m)


def sync_acceptance(base, m):
    data = {"source_sha256": m["source"]["sha256"], "final_sha256": m["final"]["sha256"],
            "story_contract_sha256": m["story_contract"]["sha256"], "story_contract_version": m["story_contract"]["version_id"],
            "accepted_route_ids": [row["id"] for row in m["coverage"]["routes"]], "approved_by": "coordinator"}
    raw = json.dumps(data).encode()
    (base / m["coverage"]["acceptance_map"]["path"]).write_bytes(raw)
    m["coverage"]["acceptance_map"]["sha256"] = hashlib.sha256(raw).hexdigest()


def add_issue(m, closed=True):
    sha = m["final"]["sha256"]
    events = [{"state": state, "actor": actor, "round": number, "candidate_sha256": sha,
               "evidence": m["terminal_review"]["report"] if state == "VERIFIED_CLOSED" else None,
               "reason": "Test-specific reproducible issue action."}
              for state, actor, number in [("OPEN", "method-reviewer", 1), ("ASSIGNED", "coordinator", 1),
                                           ("FIXED_PENDING_REVIEW", "author-method", 2)]
              + ([("VERIFIED_CLOSED", "method-reviewer", 2)] if closed else [])]
    m["issues"] = [{"id": "I-001", "severity": "major", "dimension": "soundness", "owner": "author-method",
                    "opened_round": 1, "status": events[-1]["state"], "history": events, "duplicate_of": None}]
    for row in m["rounds"]:
        row["issue_ids"] = ["I-001"]
    m["rounds"][1]["verified_issue_ids"] = ["I-001"] if closed else []
    m["terminal_review"]["checked_issue_ids"] = ["I-001"]


class ValidateRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="kkstoryline-v2-validator-")
        self.base = Path(self.tmp.name)
        self.m = fixture(self.base)

    def tearDown(self):
        self.tmp.cleanup()

    def assert_invalid(self, phrase):
        result = vr.validate(self.m, self.base)
        self.assertFalse(result["valid"], result)
        self.assertIn(phrase, "\n".join(result["errors"]))

    def test_valid_and_independently_closed_issue(self):
        self.assertTrue(vr.validate(self.m, self.base)["valid"])
        add_issue(self.m)
        self.assertTrue(vr.validate(self.m, self.base)["valid"])

    def test_missing_required_fields_never_pass(self):
        for key in list(self.m):
            with self.subTest(field=key):
                bad = copy.deepcopy(self.m)
                del bad[key]
                self.assertFalse(vr.validate(bad, self.base)["valid"])
        del self.m["coverage"]["cards"][0]["before_zh"]
        self.assert_invalid("missing fields before_zh")

    def test_literature_deduplicates_doi_aliases(self):
        row = copy.deepcopy(self.m["literature"]["records"][0])
        row.update(identity="https://doi.org/10.1234/TEST", title="Alias title")
        self.m["literature"]["records"].append(row)
        self.assert_invalid("duplicate publication")

    def test_abstract_not_counted_as_full(self):
        self.m["literature"]["records"][0]["sections_read"] = ["abstract"]
        self.assert_invalid("full requires all full-text sections")

    def test_false_statistics_rejected(self):
        self.m["literature"]["stats"]["full"] = 100
        self.assert_invalid("counts must match")

    def test_inaccessible_and_download_status_are_independent(self):
        lit = self.m["literature"]
        row = lit["records"][0]
        row.update(read_level="inaccessible", download_status="downloaded", full_text_available=False,
                   sections_available=[], sections_read=[])
        lit["stats"].update(full=0, inaccessible=1)
        reseal_stages(self.m)
        result = vr.validate(self.m, self.base)
        self.assertTrue(result["valid"], result)
        self.assertEqual(result["literature_summary"]["actual_full_count"], 0)
        self.assertFalse(result["literature_summary"]["target_met"])
        row["read_level"] = "full"
        self.assert_invalid("full requires all full-text sections")

    def test_unmet_ten_paper_target_is_explicit(self):
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["literature_summary"]["target_full_count"], 10)
        self.assertEqual(result["literature_summary"]["shortfall"], 9)
        self.m["literature"]["shortfall_reason"] = None
        self.assert_invalid("required when full-reading target is unmet")

    def test_lowering_literature_target_needs_explicit_reason(self):
        self.m["literature"].update(target_full_count=1, shortfall_reason=None)
        self.assert_invalid("explicit user target override")

    def test_sentence_and_final_unit_omission_or_duplicate(self):
        for field, value in (("original_sentence_ids", ["s1", "s2"]), ("final_unit_ids", ["f1", "f2"])):
            with self.subTest(field=field):
                original = self.m["coverage"][field]
                self.m["coverage"][field] = value
                self.assert_invalid("exactly one")
                self.m["coverage"][field] = original
        self.m["coverage"]["routes"].append(copy.deepcopy(self.m["coverage"]["routes"][0]))
        self.assert_invalid("no omission/duplicate")

    def test_merge_route_preserves_each_source_once(self):
        c = self.m["coverage"]
        c["original_sentence_ids"].append("s2")
        c["cards"].append(dict(c["cards"][0], source_id="s2"))
        c["routes"][0].update(action="merge", source_ids=["s1", "s2"])
        reseal_stages(self.m)
        self.assertTrue(vr.validate(self.m, self.base)["valid"])

    def add_route(self, complete_card=True):
        c = self.m["coverage"]
        c["final_unit_ids"].append("f-added")
        c["routes"].append({"id": "r-added", "action": "add", "source_ids": [], "final_ids": ["f-added"],
                             "reason": "Add a supported limitation.", "evidence_refs": ["E-added"]})
        if complete_card:
            c["added_cards"].append({"final_id": "f-added", "route_id": "r-added", "after": "The method has a stated limitation.",
                                      "after_zh": "方法存在所述局限。", "why": "补充原材料支持的局限。", "accepted": True,
                                      "approved_by": "coordinator", "evidence": [dict(self.m["terminal_review"]["report"], id="E-added")]})
        sync_acceptance(self.base, self.m)
        reseal_stages(self.m)

    def test_added_final_sentence_requires_a_complete_accepted_card(self):
        self.add_route(complete_card=False)
        self.assert_invalid("every added final unit requires exactly one complete added card")

    def test_valid_added_card_and_missing_text_translation_or_reason(self):
        self.add_route()
        self.assertTrue(vr.validate(self.m, self.base)["valid"])
        for key in ("after", "after_zh", "why"):
            saved = self.m["coverage"]["added_cards"][0][key]
            self.m["coverage"]["added_cards"][0][key] = ""
            self.assert_invalid("nonempty string required")
            self.m["coverage"]["added_cards"][0][key] = saved

    def test_added_card_requires_resolved_evidence_and_acceptance(self):
        self.add_route()
        card = self.m["coverage"]["added_cards"][0]
        evidence = card["evidence"]
        card["evidence"] = []
        self.assert_invalid("evidence: must not be empty")
        card["evidence"] = evidence
        card["accepted"] = False
        self.assert_invalid("unaccepted addition cannot enter final")
        card["accepted"] = True
        card["evidence"][0]["id"] = "wrong-evidence-id"
        self.assert_invalid("evidence IDs must resolve")

    def test_story_contract_is_required_and_stage_four_cannot_use_arbitrary_report(self):
        del self.m["story_contract"]
        self.assert_invalid("missing fields story_contract")
        self.m = fixture(self.base)
        next(row for row in self.m["stages"] if row["id"] == 4)["outputs"] = [self.m["terminal_review"]["report"]]
        self.assert_invalid("story contract version must be bound")

    def test_contract_content_or_version_change_stales_downstream(self):
        (self.base / "story_contract.json").write_text('{"summary": "Changed contract"}', encoding="utf-8")
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["stale_stages"], [4, 5, 6, 7])
        self.m = fixture(self.base)
        self.m["story_contract"]["version_id"] = "contract-2"
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["stale_stages"], [4, 5, 6, 7])

    def test_format_baseline_and_final_check_are_required_and_bound(self):
        del self.m["format_baseline"]
        self.assert_invalid("missing fields format_baseline")
        self.m = fixture(self.base)
        self.m["format_check"]["baseline_sha256"] = "0" * 64
        self.assert_invalid("stale baseline/final hash")
        self.m["format_check"]["baseline_sha256"] = self.m["format_baseline"]["sha256"]
        self.m["format_check"]["result"] = "PARTIAL"
        self.assert_invalid("format preservation cannot claim PASS/COMPLETE")

    def test_format_change_and_missing_accepted_mapping_invalidate_stages(self):
        (self.base / "format_baseline.md").write_text("Changed baseline", encoding="utf-8")
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["stale_stages"], list(vr.STAGE_ORDER))
        self.m = fixture(self.base)
        next(row for row in self.m["stages"] if row["id"] == 5)["outputs"] = [self.m["terminal_review"]["report"]]
        self.assert_invalid("required review/comparison artifacts absent")

    def test_author_cannot_close_issue(self):
        add_issue(self.m)
        self.m["issues"][0]["history"][-1]["actor"] = "author-method"
        self.assert_invalid("author cannot close own issue")

    def test_unresolved_issue_not_hidden_by_three_rounds(self):
        add_issue(self.m, closed=False)
        self.m["rounds"].append(dict(self.m["rounds"][1], number=3))
        self.m["terminal_review"]["after_round"] = 3
        self.assert_invalid("unresolved major/blocking")

    def test_honest_partial_is_valid(self):
        add_issue(self.m, closed=False)
        self.m["status"].update(revision="NOT_READY", evidence="INCOMPLETE")
        self.m["terminal_review"].update(verdict="NOT_READY", evidence_status="INCOMPLETE")
        self.assertTrue(vr.validate(self.m, self.base)["valid"])

    def test_excluded_experiment_issue_can_remain_open_without_hiding_method_issue(self):
        add_issue(self.m, closed=False)
        self.m["issues"][0].update(dimension="experiments", status="NEEDS_AUTHOR_INPUT")
        self.m["issues"][0]["history"].append({"state": "NEEDS_AUTHOR_INPUT", "actor": "method-reviewer", "round": 2,
                                               "candidate_sha256": self.m["final"]["sha256"], "evidence": None,
                                               "reason": "Author must supply real experimental measurements."})
        self.m["scope"]["excluded_dimensions"] = ["experiments"]
        self.m["comparison"]["dimensions"][4].update(before=None, after=None, change_kind="not_assessed")
        sync_scores(self.base, self.m)
        self.assertTrue(vr.validate(self.m, self.base)["valid"])
        self.m["issues"][0]["dimension"] = "soundness"
        self.assert_invalid("unresolved major/blocking")
        self.m["issues"][0]["history"].append({"state": "VERIFIED_CLOSED", "actor": "method-reviewer", "round": 2,
                                               "candidate_sha256": self.m["final"]["sha256"],
                                               "evidence": self.m["terminal_review"]["report"], "reason": "Claimed closure without author input."})
        self.m["issues"][0]["status"] = "VERIFIED_CLOSED"
        self.m["rounds"][1]["verified_issue_ids"] = ["I-001"]
        self.assert_invalid("invalid lifecycle transition")

    def terminal_finding(self):
        self.m["issues"] = [{"id": "I-terminal", "severity": "major", "dimension": "soundness",
                             "owner": "author-method", "opened_round": "terminal:T1", "status": "OPEN", "duplicate_of": None,
                             "history": [{"state": "OPEN", "actor": "terminal-reviewer", "round": "terminal:T1",
                                          "candidate_sha256": self.m["final"]["sha256"], "evidence": self.m["terminal_review"]["report"],
                                          "reason": "Independent terminal review found a previously missed contradiction."}]}]
        self.m["terminal_review"].update(checked_issue_ids=["I-terminal"], verdict="NOT_READY", evidence_status="INCOMPLETE")
        self.m["status"].update(revision="NOT_READY", evidence="INCOMPLETE")

    def test_terminal_new_major_is_honestly_recorded_after_round_two_or_three(self):
        self.terminal_finding()
        self.assertTrue(vr.validate(self.m, self.base)["valid"])
        self.m["rounds"].append(dict(self.m["rounds"][1], number=3))
        self.m["terminal_review"]["after_round"] = 3
        self.assertTrue(vr.validate(self.m, self.base)["valid"])
        self.m["status"]["revision"] = self.m["terminal_review"]["verdict"] = "PASS_IN_SCOPE"
        self.assert_invalid("unresolved major/blocking")

    def test_terminal_finding_round_three_repair_and_new_final_review(self):
        self.terminal_finding()
        self.m["terminal_history"] = [copy.deepcopy(self.m["terminal_review"])]
        raw = b"Third-round revised manuscript with the contradiction repaired."
        (self.base / "final3.md").write_bytes(raw)
        final = {"version_id": "revision-3", "path": "final3.md", "sha256": hashlib.sha256(raw).hexdigest()}
        self.m["final"] = final
        self.m["format_check"]["final_sha256"] = final["sha256"]
        self.m["coverage"]["final_sha256"] = final["sha256"]
        self.m["comparison"]["final_sha256"] = final["sha256"]
        self.m["rounds"].append(dict(self.m["rounds"][1], number=3, candidate=final,
                                      reviewed_candidate_sha256=final["sha256"], issue_ids=["I-terminal"], verified_issue_ids=["I-terminal"]))
        self.m["terminal_review"] = dict(self.m["terminal_review"], review_id="T2", reviewer_id="second-terminal-reviewer",
                                          after_round=3, reviewed_candidate_sha256=final["sha256"],
                                          verdict="PASS_IN_SCOPE", evidence_status="REVIEWED_WITH_LIMITATIONS")
        self.m["status"].update(revision="PASS_IN_SCOPE", evidence="REVIEWED_WITH_LIMITATIONS")
        issue = self.m["issues"][0]
        for state, actor in (("ASSIGNED", "coordinator"), ("FIXED_PENDING_REVIEW", "author-method"), ("VERIFIED_CLOSED", "method-reviewer")):
            issue["history"].append({"state": state, "actor": actor, "round": 3, "candidate_sha256": final["sha256"],
                                     "evidence": self.m["terminal_review"]["report"] if state == "VERIFIED_CLOSED" else None,
                                     "reason": "Third-round repair and independent recheck."})
        issue["status"] = "VERIFIED_CLOSED"
        sync_scores(self.base, self.m)
        result = vr.validate(self.m, self.base)
        self.assertTrue(result["valid"], result)
        self.m["terminal_history"][0]["verdict"] = "PASS_IN_SCOPE"
        self.assert_invalid("at that snapshot cannot PASS_IN_SCOPE")

    def test_bad_round_count_and_terminal_identity(self):
        self.m["terminal_review"]["reviewer_id"] = "method-reviewer"
        self.assert_invalid("fresh non-author")
        self.m["rounds"] = self.m["rounds"][:1]
        self.assert_invalid("two or three rounds")

    def test_stale_terminal_hash(self):
        self.m["terminal_review"]["reviewed_candidate_sha256"] = self.m["source"]["sha256"]
        self.assert_invalid("must review final file hash")

    def test_scientific_pass_label_rejected(self):
        self.m["status"]["evidence"] = "PASS"
        self.assert_invalid("cannot grant scientific PASS")

    def test_unsubstantiated_scientific_score_gain(self):
        self.m["comparison"]["dimensions"][1].update(after=8.0, change_kind="new_evidence", change_reason="Better story.")
        sync_scores(self.base, self.m)
        self.assert_invalid("cannot silently raise novelty/experiments")

    def test_explicit_assessment_correction_is_allowed(self):
        self.m["comparison"]["dimensions"][1].update(after=7.0, change_kind="assessment_correction",
                                                       change_reason="Original rating overlooked the already stated mechanism.",
                                                       correction_review=self.m["terminal_review"]["report"])
        sync_scores(self.base, self.m)
        self.assertTrue(vr.validate(self.m, self.base)["valid"])

    def test_excluded_experiments_require_na(self):
        self.m["scope"]["excluded_dimensions"] = ["experiments"]
        reseal_stages(self.m)
        self.assert_invalid("excluded dimension must be N/A")
        self.m["comparison"]["dimensions"][4].update(before=None, after=None, change_kind="not_assessed")
        sync_scores(self.base, self.m)
        self.assertTrue(vr.validate(self.m, self.base)["valid"])

    def test_source_change_marks_all_stages_stale(self):
        (self.base / "original.md").write_text("Changed original", encoding="utf-8")
        result = vr.validate(self.m, self.base)
        self.assertFalse(result["valid"])
        self.assertEqual(result["stale_stages"], list(vr.STAGE_ORDER))

    def test_upstream_signature_change_stales_descendants(self):
        self.m["stages"][3]["input_fingerprint"] = "0" * 64
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["stale_stages"], list(range(3, 8)))

    def test_stage_order_preserves_step_numbers_and_actual_dependencies(self):
        self.assertEqual([row["id"] for row in self.m["stages"]], [1, 2, 0, 3, 4, 5, 6, 7])
        self.m["stages"][2]["input_fingerprint"] = "0" * 64
        result = vr.validate(self.m, self.base)
        self.assertEqual(result["stale_stages"], [0, 3, 4, 5, 6, 7])
        self.m["stages"].sort(key=lambda row: row["id"])
        self.assert_invalid("execution order must be 1,2,0,3,4,5,6,7")

    def test_inline_sentence_change_stales_revision_and_existing_reviews(self):
        original = copy.deepcopy(self.m)
        vr.stage_input_fingerprint(self.m, 5, {})
        self.assertEqual(self.m, original, "The public snapshot helper must not mutate input records.")
        self.m["coverage"]["cards"][0]["after"] = "A sentence absent from the frozen final manuscript."
        self.assertEqual(self.m["stages"], original["stages"])
        self.assertEqual(self.m["final"], original["final"])
        result = vr.validate(self.m, self.base)
        self.assertFalse(result["valid"], result)
        self.assertEqual(result["stale_stages"], [5, 6, 7])

    def test_inline_reading_reclassification_stales_literature_and_downstream(self):
        original_stages = copy.deepcopy(self.m["stages"])
        literature = self.m["literature"]
        literature["records"][0].update(read_level="abstract", sections_read=["abstract"])
        literature["stats"].update(full=0, abstract=1)
        literature["shortfall_reason"] = "Only an abstract was read; all ten full readings remain outstanding."
        self.assertEqual(self.m["stages"], original_stages)
        result = vr.validate(self.m, self.base)
        self.assertFalse(result["valid"], result)
        self.assertEqual(result["literature_summary"]["actual_full_count"], 0)
        self.assertEqual(result["stale_stages"], [0, 3, 4, 5, 6, 7])

    def test_external_artifact_and_score_data_mismatch(self):
        self.m["coverage"]["inventory_evidence"]["path"] = "../outside.md"
        self.assert_invalid("inside run directory")

    def test_score_file_content_and_stage_deliverables_checked(self):
        self.m["comparison"]["dimensions"][-1]["after"] = 9.0
        self.assert_invalid("score_data content differs")
        self.m["stages"][7]["outputs"] = [self.m["terminal_review"]["report"]]
        self.assert_invalid("required review/comparison artifacts absent")

    def test_malformed_scalar_fails_without_traceback(self):
        self.m["literature"]["records"][0]["identity"] = None
        self.assertFalse(vr.validate(self.m, self.base)["valid"])

    def test_boolean_is_not_an_integer_count(self):
        self.m["literature"]["stats"]["full"] = True
        self.assert_invalid("nonnegative integer counts")

    def test_cli_is_read_only_and_returns_nonzero_for_invalid(self):
        path = self.base / "run_manifest.json"
        path.write_text(json.dumps(self.m), encoding="utf-8")
        before = path.read_bytes()
        result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(path.read_bytes(), before)
        del self.m["terminal_review"]
        path.write_text(json.dumps(self.m), encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(json.loads(result.stdout)["valid"])


if __name__ == "__main__":
    unittest.main()
