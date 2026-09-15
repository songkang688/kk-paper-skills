#!/usr/bin/env python3
"""Read-only structural checks for a kkstoryline-v2 final/run manifest.

This validates recorded evidence and file identity, not scientific truth or prose.
Only Python's standard library is required. See references/review-and-comparison.md.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

DIMENSIONS = ("task_clarity", "novelty", "soundness", "depth", "experiments",
              "metrics", "reproducibility", "writing")
STAGE_ORDER = (1, 2, 0, 3, 4, 5, 6, 7)
REVISION = {"PASS_IN_SCOPE", "PARTIAL", "NOT_READY"}
EVIDENCE = {"UNASSESSED", "INCOMPLETE", "REVIEWED_WITH_LIMITATIONS", "REVIEWED"}
CLOSED = {"VERIFIED_CLOSED", "DISMISSED", "DUPLICATE"}
TRANSITIONS = {
    "OPEN": {"ASSIGNED", "DISMISSED", "DUPLICATE", "NEEDS_AUTHOR_INPUT"},
    "ASSIGNED": {"FIXED_PENDING_REVIEW", "NEEDS_AUTHOR_INPUT"},
    "FIXED_PENDING_REVIEW": {"VERIFIED_CLOSED", "REOPENED", "NEEDS_AUTHOR_INPUT"},
    "REOPENED": {"ASSIGNED", "NEEDS_AUTHOR_INPUT", "DISMISSED", "DUPLICATE"},
    "NEEDS_AUTHOR_INPUT": {"ASSIGNED", "REOPENED"},
    "VERIFIED_CLOSED": {"REOPENED"}, "DISMISSED": {"REOPENED"}, "DUPLICATE": {"REOPENED"},
}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def stage_input_fingerprint(manifest, stage_id, upstream, *, source_sha256=None):
    """Pure canonical snapshot, shared by producers and the read-only validator.

    Inline literature/coverage are review inputs even when no artifact bytes change.
    This detects record drift; it does not certify that records match manuscript text.
    source_sha256 lets validation supply the observed file hash without mutation.
    """
    inline_fields = {0: ("literature",), 5: ("coverage",)}.get(stage_id, ())
    return digest({"source_sha256": manifest["source"]["sha256"] if source_sha256 is None else source_sha256,
                   "scope": manifest["scope"], "stage_id": stage_id, "upstream": upstream,
                   "inline_records": {key: manifest[key] for key in inline_fields}})


def stage_output_fingerprint(input_fingerprint, status, outputs, skip_reason, stale=False):
    return digest({"input_fingerprint": input_fingerprint, "status": status,
                   "outputs": outputs, "skip_reason": skip_reason, "stale": stale})


class Invalid(Exception):
    pass


class Validator:
    def __init__(self, base):
        self.base = Path(base).resolve()
        self.errors = []
        self.stale_stages = []
        self.literature_summary = None

    def check(self, condition, message):
        if not condition:
            self.errors.append(message)

    def fields(self, obj, required, where):
        if not isinstance(obj, dict):
            raise Invalid(f"{where}: expected object")
        missing = set(required.split()) - set(obj)
        if missing:
            raise Invalid(f"{where}: missing fields {', '.join(sorted(missing))}")

    def text(self, value, where):
        self.check(isinstance(value, str) and bool(value.strip()), f"{where}: nonempty string required")

    def array(self, value, where, nonempty=False):
        if not isinstance(value, list):
            raise Invalid(f"{where}: expected array")
        self.check(not nonempty or bool(value), f"{where}: must not be empty")
        return value

    def ids(self, value, where, nonempty=False):
        values = self.array(value, where, nonempty)
        for item in values:
            self.text(item, where)
        if any(not isinstance(item, str) for item in values):
            raise Invalid(f"{where}: IDs must be strings")
        self.check(len(values) == len(set(values)), f"{where}: duplicate IDs")
        return values

    def sha(self, value, where):
        self.check(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None,
                   f"{where}: lowercase SHA-256 required")

    def artifact(self, item, where):
        self.fields(item, "path sha256", where)
        self.text(item["path"], where + ".path")
        self.sha(item["sha256"], where + ".sha256")
        if not isinstance(item["path"], str):
            raise Invalid(f"{where}: invalid path")
        path = (self.base / item["path"]).resolve()
        if Path(item["path"]).is_absolute() or not path.is_relative_to(self.base):
            raise Invalid(f"{where}: artifact must stay inside run directory")
        if not path.is_file():
            self.check(False, f"{where}: missing file {item['path']}")
            return "MISSING"
        raw = path.read_bytes()
        observed = hashlib.sha256(raw).hexdigest()
        self.check(bool(raw), f"{where}: empty file")
        self.check(observed == item["sha256"], f"{where}: SHA-256 mismatch")
        return observed

    def run(self, m):
        self.fields(m, "schema_version run_id source final scope literature story_contract format_baseline format_check coverage rounds terminal_history terminal_review issues comparison stages status", "manifest")
        self.check(type(m["schema_version"]) is int and m["schema_version"] == 1, "schema_version: expected integer 1")
        self.text(m["run_id"], "run_id")
        for key in ("source", "final"):
            self.fields(m[key], "version_id path sha256", key)
            self.text(m[key]["version_id"], key + ".version_id")
        self.check(m["source"]["version_id"] != m["final"]["version_id"], "source/final: version IDs must differ")
        source_actual = self.artifact(m["source"], "source")
        self.artifact(m["final"], "final")
        s = m["scope"]
        self.fields(s, "author_ids parent_id excluded_dimensions user_constraints", "scope")
        authors = self.ids(s["author_ids"], "scope.author_ids", True)
        self.text(s["parent_id"], "scope.parent_id")
        self.text(s["user_constraints"], "scope.user_constraints")
        excluded = self.ids(s["excluded_dimensions"], "scope.excluded_dimensions")
        self.check(set(excluded) <= set(DIMENSIONS), "scope: unknown excluded dimension")
        self.fields(m["status"], "revision evidence delivery", "status")
        self.check(m["status"]["revision"] in REVISION, "status.revision: invalid; unqualified PASS is forbidden")
        self.check(m["status"]["evidence"] in EVIDENCE, "status.evidence: invalid; structural validation cannot grant scientific PASS")
        self.check(m["status"]["delivery"] in {"COMPLETE", "PARTIAL", "STALE"}, "status.delivery: invalid")
        self.literature(m["literature"])
        self.contract_and_format(m, authors)
        self.coverage(m["coverage"], m)
        self.reviews(m, authors, excluded)
        self.comparison(m, authors, excluded)
        self.stages(m, source_actual)

    def literature(self, data):
        self.fields(data, "records stats target_full_count target_override_reason shortfall_reason", "literature")
        self.fields(data["stats"], "unique_total full partial abstract inaccessible", "literature.stats")
        self.check(all(type(value) is int and value >= 0 for value in data["stats"].values()), "literature.stats: nonnegative integer counts required")
        target = data["target_full_count"]
        self.check(type(target) is int and target >= 1, "literature.target_full_count: positive integer required; default target is 10")
        if target != 10:
            self.text(data["target_override_reason"], "literature.target_override_reason: explain explicit user target override")
        else:
            self.check(data["target_override_reason"] is None, "literature.target_override_reason: null for default target 10")
        records = self.array(data["records"], "literature.records")
        identities, titles, counts = set(), set(), {"full": 0, "partial": 0, "abstract": 0, "inaccessible": 0}
        for i, row in enumerate(records):
            p = f"literature.records[{i}]"
            self.fields(row, "identity title year read_level download_status full_text_available sections_available sections_read evidence", p)
            self.text(row["identity"], p + ".identity")
            self.text(row["title"], p + ".title")
            identity = re.sub(r"^https?://(?:dx\.)?doi\.org/", "doi:", row["identity"].strip().lower())
            identity = re.sub(r"(arxiv:\d{4}\.\d+)v\d+$", r"\1", identity)
            title = (re.sub(r"\W+", "", row["title"].lower()), row["year"])
            self.check(identity not in identities and title not in titles, p + ": duplicate publication")
            identities.add(identity)
            titles.add(title)
            self.check(type(row["year"]) is int and 1800 <= row["year"] <= 3000, p + ": invalid year")
            available = set(self.ids(row["sections_available"], p + ".sections_available"))
            read = set(self.ids(row["sections_read"], p + ".sections_read"))
            self.check(read <= available, p + ": read sections exceed available sections")
            self.check(type(row["full_text_available"]) is bool, p + ": full_text_available must be boolean")
            self.check(row["download_status"] in {"downloaded", "not_downloaded", "not_attempted", "failed"}, p + ": invalid download_status; downloading is not reading")
            level = row["read_level"]
            self.check(level in counts, p + ": invalid read_level")
            if level == "full":
                self.check(row["full_text_available"] is True and read == available and bool(read - {"abstract"}), p + ": full requires all full-text sections")
            elif level == "partial":
                self.check(bool(read - {"abstract"}) and (read != available or row["full_text_available"] is False), p + ": partial must reflect incomplete full-text access/reading")
            elif level == "abstract":
                self.check(read == {"abstract"}, p + ": abstract means abstract only")
            elif level == "inaccessible":
                self.check(not read and not available and row["full_text_available"] is False, p + ": inaccessible means metadata only, no content read")
            if level in counts:
                counts[level] += 1
            self.artifact(row["evidence"], p + ".evidence")
        self.check(data["stats"] == dict(unique_total=len(records), **counts), "literature.stats: counts must match deduplicated reading records")
        if type(target) is int and target >= 1:
            shortfall = max(0, target - counts["full"])
            if shortfall:
                self.text(data["shortfall_reason"], "literature.shortfall_reason: required when full-reading target is unmet")
            else:
                self.check(data["shortfall_reason"] is None, "literature.shortfall_reason: null when target is met")
            self.literature_summary = {"target_full_count": target, "actual_full_count": counts["full"],
                                       "shortfall": shortfall, "target_met": not shortfall,
                                       "shortfall_reason": data["shortfall_reason"], **counts}

    def contract_and_format(self, m, authors):
        contract, baseline, check = m["story_contract"], m["format_baseline"], m["format_check"]
        self.fields(contract, "path sha256 version_id source_sha256", "story_contract")
        self.text(contract["version_id"], "story_contract.version_id")
        self.check(contract["source_sha256"] == m["source"]["sha256"], "story_contract: stale source hash")
        self.fields(baseline, "path sha256 source_sha256", "format_baseline")
        self.check(baseline["source_sha256"] == m["source"]["sha256"], "format_baseline: stale source hash")
        self.fields(check, "path sha256 baseline_sha256 final_sha256 result reviewer_id", "format_check")
        self.check(check["baseline_sha256"] == baseline["sha256"] and check["final_sha256"] == m["final"]["sha256"], "format_check: stale baseline/final hash")
        self.text(check["reviewer_id"], "format_check.reviewer_id")
        self.check(check["reviewer_id"] not in authors, "format_check: independent non-author check required")
        self.check(check["result"] in {"PASS", "PARTIAL", "FAIL"}, "format_check: invalid result")
        for key in ("story_contract", "format_baseline", "format_check"):
            self.artifact(m[key], key)
        if m["status"]["revision"] == "PASS_IN_SCOPE" or m["status"]["delivery"] == "COMPLETE":
            self.check(check["result"] == "PASS", "format_check: incomplete/failed format preservation cannot claim PASS/COMPLETE")

    def coverage(self, c, m):
        self.fields(c, "source_sha256 final_sha256 original_sentence_ids final_unit_ids cards added_cards routes inventory_evidence acceptance_map", "coverage")
        for key in ("source", "final"):
            self.check(c[key + "_sha256"] == m[key]["sha256"], f"coverage: stale {key} inventory")
        original = self.ids(c["original_sentence_ids"], "coverage.original_sentence_ids", True)
        final = self.ids(c["final_unit_ids"], "coverage.final_unit_ids", True)
        self.artifact(c["inventory_evidence"], "coverage.inventory_evidence")
        self.artifact(c["acceptance_map"], "coverage.acceptance_map")
        acceptance_path = self.base / c["acceptance_map"]["path"]
        acceptance = json.loads(acceptance_path.read_text(encoding="utf-8"))
        self.fields(acceptance, "source_sha256 final_sha256 story_contract_sha256 story_contract_version accepted_route_ids approved_by", "coverage.acceptance_map content")
        self.text(acceptance["approved_by"], "coverage.acceptance_map.approved_by")
        self.check(acceptance["source_sha256"] == m["source"]["sha256"] and acceptance["final_sha256"] == m["final"]["sha256"], "coverage.acceptance_map: stale source/final hash")
        self.check(acceptance["story_contract_sha256"] == m["story_contract"]["sha256"] and acceptance["story_contract_version"] == m["story_contract"]["version_id"], "coverage.acceptance_map: stale story contract/version")
        accepted_routes = self.ids(acceptance["accepted_route_ids"], "coverage.acceptance_map.accepted_route_ids")
        routes, source_dest, final_dest = {}, [], []
        for i, row in enumerate(self.array(c["routes"], "coverage.routes", True)):
            p = f"coverage.routes[{i}]"
            self.fields(row, "id action source_ids final_ids reason evidence_refs", p)
            self.text(row["id"], p + ".id")
            self.check(row["id"] not in routes, p + ": duplicate route ID")
            routes[row["id"]] = row
            src = self.ids(row["source_ids"], p + ".source_ids")
            dst = self.ids(row["final_ids"], p + ".final_ids")
            self.text(row["reason"], p + ".reason")
            refs = self.ids(row["evidence_refs"], p + ".evidence_refs")
            action = row["action"]
            valid_shape = {
                "keep": len(src) == len(dst) == 1, "rewrite": len(src) == len(dst) == 1,
                "move": len(src) == len(dst) == 1, "split": len(src) == 1 and len(dst) > 1,
                "merge": len(src) > 1 and len(dst) == 1, "delete": bool(src) and not dst,
                "add": not src and bool(dst) and bool(refs),
            }
            self.check(valid_shape.get(action, False), p + ": invalid route action/cardinality or missing addition evidence")
            source_dest.extend(src)
            final_dest.extend(dst)
        self.check(sorted(source_dest) == sorted(original), "coverage: each original sentence needs exactly one route")
        self.check(sorted(final_dest) == sorted(final), "coverage: each final unit needs exactly one route (no omission/duplicate)")
        self.check(sorted(accepted_routes) == sorted(routes), "coverage.acceptance_map: each applied route must be explicitly accepted")
        card_ids = []
        for i, card in enumerate(self.array(c["cards"], "coverage.cards", True)):
            p = f"coverage.cards[{i}]"
            self.fields(card, "source_id route_id before after before_zh after_zh why", p)
            for field in ("source_id", "route_id", "before", "after", "before_zh", "after_zh", "why"):
                self.text(card[field], p + "." + field)
            route = routes.get(card["route_id"], {})
            self.check(card["source_id"] in route.get("source_ids", []), p + ": card does not match its route")
            card_ids.append(card["source_id"])
        self.check(sorted(card_ids) == sorted(original), "coverage: exactly one five-field card per original sentence required")
        added_ids, added_evidence = [], {}
        for i, card in enumerate(self.array(c["added_cards"], "coverage.added_cards")):
            p = f"coverage.added_cards[{i}]"
            self.fields(card, "final_id route_id after after_zh why accepted approved_by evidence", p)
            for key in ("final_id", "route_id", "after", "after_zh", "why", "approved_by"):
                self.text(card[key], p + "." + key)
            self.check(card["accepted"] is True, p + ": unaccepted addition cannot enter final")
            self.check(card["approved_by"] == acceptance["approved_by"], p + ": approver must match accepted mapping")
            route = routes.get(card["route_id"], {})
            self.check(route.get("action") == "add" and card["final_id"] in route.get("final_ids", []), p + ": addition does not match an add route")
            evidence_ids = set()
            for j, evidence in enumerate(self.array(card["evidence"], p + ".evidence", True)):
                self.fields(evidence, "id path sha256", p + f".evidence[{j}]")
                self.text(evidence["id"], p + ".evidence.id")
                self.check(evidence["id"] not in evidence_ids, p + ": duplicate evidence ID")
                evidence_ids.add(evidence["id"])
                self.artifact(evidence, p + f".evidence[{j}]")
            added_evidence.setdefault(card["route_id"], set()).update(evidence_ids)
            added_ids.append(card["final_id"])
        expected_adds = [fid for route in routes.values() if route["action"] == "add" for fid in route["final_ids"]]
        self.check(sorted(added_ids) == sorted(expected_adds), "coverage: every added final unit requires exactly one complete added card")
        for route_id, route in routes.items():
            if route["action"] == "add":
                self.check(added_evidence.get(route_id, set()) == set(route["evidence_refs"]), "coverage: add route evidence IDs must resolve to actual added-card artifacts")

    def reviews(self, m, authors, excluded):
        rounds = self.array(m["rounds"], "rounds")
        self.check(2 <= len(rounds) <= 3, "rounds: require two or three rounds")
        reviewers, round_map = set(), {}
        for i, row in enumerate(rounds, 1):
            p = f"rounds[{i}]"
            self.fields(row, "number candidate reviewed_candidate_sha256 reviewer_ids report parent_check issue_ids verified_issue_ids", p)
            self.check(type(row["number"]) is int and row["number"] == i, p + ": integer numbers must be consecutive from 1")
            self.artifact(row["candidate"], p + ".candidate")
            self.check(row["reviewed_candidate_sha256"] == row["candidate"]["sha256"], p + ": review candidate hash mismatch")
            ids = self.ids(row["reviewer_ids"], p + ".reviewer_ids", True)
            self.check(len(ids) >= 2 and not set(ids) & set(authors), p + ": need two independent non-author reviewers")
            reviewers.update(ids)
            for key in ("report", "parent_check"):
                self.artifact(row[key], p + "." + key)
            for key in ("issue_ids", "verified_issue_ids"):
                self.ids(row[key], p + "." + key)
            round_map[i] = row
        terminal = m["terminal_review"]
        terminals = self.array(m["terminal_history"], "terminal_history") + [terminal]
        phases = {number: {"order": 2 * number, "sha256": row["candidate"]["sha256"],
                           "reviewers": set(row["reviewer_ids"])} for number, row in round_map.items()}
        terminal_ids, terminal_actors, previous_after = set(), set(), 1
        for index, review in enumerate(terminals):
            p = "terminal_review" if index == len(terminals) - 1 else f"terminal_history[{index}]"
            self.fields(review, "review_id reviewer_id fresh_context after_round reviewed_candidate_sha256 checked_issue_ids report verdict evidence_status", p)
            self.text(review["review_id"], p + ".review_id")
            self.text(review["reviewer_id"], p + ".reviewer_id")
            self.check(review["review_id"] not in terminal_ids, p + ": duplicate terminal review ID")
            self.check(review["reviewer_id"] not in set(authors) | reviewers | terminal_actors, p + ": must use a fresh non-author, non-round reviewer")
            self.check(review["fresh_context"] is True, p + ": fresh isolated context required")
            number = review["after_round"]
            valid_after = type(number) is int and number in round_map and number >= 2
            self.check(valid_after and number > previous_after, p + ": terminal snapshots must follow rounds 2 then 3 without overwriting history")
            if valid_after:
                # An archived terminal is tied to its immutable round candidate;
                # the current terminal is additionally checked against final below.
                self.check(review["reviewed_candidate_sha256"] == round_map[number]["candidate"]["sha256"], p + ": stale terminal candidate hash")
                phases["terminal:" + review["review_id"]] = {"order": 2 * number + 1,
                    "sha256": review["reviewed_candidate_sha256"], "reviewers": {review["reviewer_id"]}}
                previous_after = number
            terminal_ids.add(review["review_id"])
            terminal_actors.add(review["reviewer_id"])
            self.ids(review["checked_issue_ids"], p + ".checked_issue_ids")
            self.check(review["verdict"] in REVISION and review["evidence_status"] in EVIDENCE, p + ": invalid verdict/evidence status")
            self.artifact(review["report"], p + ".report")
        self.check(terminal["after_round"] == len(rounds), "terminal_review: stale/invalid round count")
        self.check(terminal["reviewed_candidate_sha256"] == m["final"]["sha256"], "terminal_review: must review final file hash")
        self.check(terminal["verdict"] == m["status"]["revision"], "terminal_review: revision verdict mismatch")
        self.check(terminal["evidence_status"] == m["status"]["evidence"], "terminal_review: evidence status mismatch")
        checked = self.ids(terminal["checked_issue_ids"], "terminal_review.checked_issue_ids")
        issue_ids, issues = [], self.array(m["issues"], "issues")
        for i, issue in enumerate(issues):
            p = f"issues[{i}]"
            self.fields(issue, "id severity dimension owner opened_round status history duplicate_of", p)
            self.text(issue["id"], p + ".id")
            self.check(issue["id"] not in issue_ids, p + ": duplicate issue ID")
            issue_ids.append(issue["id"])
            self.check(issue["severity"] in {"blocking", "major", "minor", "suggestion"}, p + ": invalid severity")
            self.check(issue["dimension"] in set(DIMENSIONS) | {"delivery", "citations", "coverage"}, p + ": invalid dimension")
            self.check(issue["owner"] in authors, p + ": owner must be an author")
            self.check(type(issue["opened_round"]) in {int, str} and issue["opened_round"] in phases, p + ": opened_round must identify a round or terminal:<review_id>")
            history = self.array(issue["history"], p + ".history", True)
            previous, previous_order = None, 0
            for j, event in enumerate(history):
                q = p + f".history[{j}]"
                self.fields(event, "state actor round candidate_sha256 evidence reason", q)
                self.text(event["actor"], q + ".actor")
                self.text(event["reason"], q + ".reason")
                state, number = event["state"], event["round"]
                self.check((previous is None and state == "OPEN") or state in TRANSITIONS.get(previous, set()), q + ": invalid lifecycle transition")
                phase = phases.get(number) if type(number) in {int, str} else None
                self.check(phase is not None and phase["order"] >= previous_order, q + ": invalid/decreasing review phase")
                if phase is not None:
                    self.check(event["candidate_sha256"] == phase["sha256"], q + ": stale event candidate")
                    previous_order = phase["order"]
                if isinstance(number, str):
                    self.check(state != "FIXED_PENDING_REVIEW", q + ": terminal findings must be repaired in an actual revision round")
                if state in CLOSED:
                    eligible = phase["reviewers"] if phase is not None else set()
                    self.check(event["actor"] in eligible and event["actor"] not in authors, q + ": author cannot close own issue; independent reviewer required")
                    self.check(event["evidence"] is not None, q + ": closure needs evidence")
                if event["evidence"] is not None:
                    self.artifact(event["evidence"], q + ".evidence")
                previous = state
            if history:
                self.check(history[0]["round"] == issue["opened_round"], p + ": opened_round mismatch")
                self.check(issue["status"] == history[-1]["state"], p + ": status does not match last history event")
            if issue["status"] == "DUPLICATE":
                self.check(issue["duplicate_of"] is not None and issue["duplicate_of"] != issue["id"], p + ": duplicate needs another issue ID")
            else:
                self.check(issue["duplicate_of"] is None, p + ": duplicate_of must be null")
            if m["status"]["revision"] == "PASS_IN_SCOPE" and issue["dimension"] not in excluded:
                self.check(issue["severity"] not in {"blocking", "major"} or issue["status"] in CLOSED, p + ": unresolved major/blocking issue forbids PASS_IN_SCOPE")
        for issue in issues:
            if issue["status"] == "DUPLICATE":
                target = next((row for row in issues if row["id"] == issue["duplicate_of"]), None)
                self.check(target is not None and target["status"] != "DUPLICATE", "issues: duplicate target missing or chained/circular")
                if target and m["status"]["revision"] == "PASS_IN_SCOPE" and issue["dimension"] not in excluded:
                    self.check(issue["severity"] not in {"blocking", "major"} or target["status"] in CLOSED, "issues: duplicate of unresolved blocker cannot pass")
        self.check(sorted(checked) == sorted(issue_ids), "terminal_review: must check every recorded issue")
        for number, row in round_map.items():
            expected = [i["id"] for i in issues if phases.get(i["opened_round"], {"order": 999})["order"] <= 2 * number]
            verified = [i["id"] for i in issues if any(e["round"] == number and e["state"] in CLOSED for e in i["history"])]
            self.check(sorted(row["issue_ids"]) == sorted(expected), f"rounds[{number}]: issue ledger incomplete")
            self.check(sorted(row["verified_issue_ids"]) == sorted(verified), f"rounds[{number}]: closure verification ledger mismatch")
        for review in terminals:
            point = 2 * review["after_round"] + 1
            known = [i for i in issues if phases.get(i["opened_round"], {"order": 999})["order"] <= point]
            self.check(sorted(review["checked_issue_ids"]) == sorted(i["id"] for i in known), "terminal_history: snapshot issue ledger incomplete")
            if review["verdict"] == "PASS_IN_SCOPE":
                for issue in known:
                    events = [e for e in issue["history"] if phases.get(e["round"], {"order": 999})["order"] <= point]
                    if issue["severity"] in {"major", "blocking"} and issue["dimension"] not in excluded:
                        self.check(bool(events) and events[-1]["state"] in CLOSED, "terminal_history: unresolved major/blocking at that snapshot cannot PASS_IN_SCOPE")
        if m["status"]["revision"] == "PASS_IN_SCOPE":
            self.check(bool(rounds) and rounds[-1]["candidate"]["sha256"] == m["final"]["sha256"], "reviews: final changed after last round")
            self.check(m["status"]["evidence"] != "UNASSESSED", "status: PASS_IN_SCOPE requires an explicit evidence assessment")
            self.check(m["status"]["evidence"] != "INCOMPLETE" or bool(excluded), "status: incomplete evidence without an excluded scope forbids PASS_IN_SCOPE")

    def comparison(self, m, authors, excluded):
        c = m["comparison"]
        self.fields(c, "skill reviewer_id source_sha256 final_sha256 original_evidence final_evidence dimensions report score_data score_figure score_pdf figure_data_sha256", "comparison")
        self.check(c["skill"] == "paper-version-compare", "comparison: paper-version-compare invocation required")
        self.text(c["reviewer_id"], "comparison.reviewer_id")
        self.check(c["reviewer_id"] not in authors, "comparison: author cannot grade their own revision")
        for key in ("source", "final"):
            self.check(c[key + "_sha256"] == m[key]["sha256"], f"comparison: stale {key} hash")
        for key in ("original_evidence", "final_evidence", "report", "score_data", "score_figure", "score_pdf"):
            self.artifact(c[key], "comparison." + key)
        self.check(c["figure_data_sha256"] == c["score_data"]["sha256"], "comparison: figure bound to stale score data")
        unchanged = c["original_evidence"]["sha256"] == c["final_evidence"]["sha256"]
        names = []
        for i, row in enumerate(self.array(c["dimensions"], "comparison.dimensions", True)):
            p = f"comparison.dimensions[{i}]"
            self.fields(row, "name before after change_kind change_reason evidence_refs correction_review", p)
            names.append(row["name"])
            self.text(row["change_reason"], p + ".change_reason")
            refs = self.ids(row["evidence_refs"], p + ".evidence_refs")
            a, b = row["before"], row["after"]
            for val in (a, b):
                self.check(val is None or (type(val) in {int, float} and math.isfinite(val) and 0 <= val <= 10), p + ": score must be 0..10 or null")
            self.check((a is None) == (b is None), p + ": compare only jointly assessable dimensions")
            if row["name"] in excluded:
                self.check(a is None and b is None, p + ": excluded dimension must be N/A")
            if a is None or b is None:
                self.check(row["change_kind"] == "not_assessed", p + ": N/A requires not_assessed")
            else:
                self.check(bool(refs), p + ": scored dimension needs evidence references")
                if type(a) in {int, float} and type(b) in {int, float}:
                    if a == b:
                        self.check(row["change_kind"] == "unchanged", p + ": equal scores require unchanged")
                    elif b < a:
                        self.check(row["change_kind"] == "regression", p + ": score decrease requires regression")
                    else:
                        self.check(row["change_kind"] in {"writing", "new_evidence", "assessment_correction"}, p + ": increased score needs attribution")
                        if row["name"] not in {"writing", "task_clarity"}:
                            self.check(row["change_kind"] != "writing", p + ": prose alone cannot raise scientific dimensions")
                        if unchanged and row["name"] in {"novelty", "experiments"}:
                            self.check(row["change_kind"] == "assessment_correction" and row["correction_review"] is not None, p + ": unchanged evidence cannot silently raise novelty/experiments")
                        if row["change_kind"] == "new_evidence":
                            self.check(not unchanged, p + ": new_evidence requires changed evidence ledger")
            if row["change_kind"] == "assessment_correction":
                self.check(row["correction_review"] is not None, p + ": correction requires independent review artifact")
            if row["correction_review"] is not None:
                self.artifact(row["correction_review"], p + ".correction_review")
        self.check(sorted(names) == sorted(DIMENSIONS), "comparison: exactly the fixed eight dimensions required")
        score_path = (self.base / c["score_data"]["path"]).resolve()
        if score_path.is_file():
            data = json.loads(score_path.read_text(encoding="utf-8"))
            self.check(data == {"source_sha256": c["source_sha256"], "final_sha256": c["final_sha256"], "dimensions": c["dimensions"]}, "comparison: score_data content differs from manifest")

    def stages(self, m, source_actual):
        rows = self.array(m["stages"], "stages")
        self.check(len(rows) == len(STAGE_ORDER), "stages: exactly the eight stages in order 1,2,0,3,4,5,6,7 required")
        upstream, stale_seen = {}, False
        for position, row in enumerate(rows):
            stage_id = STAGE_ORDER[position] if position < len(STAGE_ORDER) else -1
            p = f"stages[{stage_id}]"
            self.fields(row, "id status input_fingerprint outputs skip_reason", p)
            self.check(type(row["id"]) is int and row["id"] == stage_id, p + ": execution order must be 1,2,0,3,4,5,6,7")
            self.check(row["status"] in {"DONE", "SKIPPED", "PENDING", "STALE"}, p + ": invalid status")
            expected = stage_input_fingerprint(m, stage_id, upstream, source_sha256=source_actual)
            observed, bad = [], row["input_fingerprint"] != expected or stale_seen
            self.sha(row["input_fingerprint"], p + ".input_fingerprint")
            for j, item in enumerate(self.array(row["outputs"], p + ".outputs")):
                actual = self.artifact(item, p + f".outputs[{j}]")
                bad = bad or actual != item["sha256"]
                output = {"path": item["path"], "sha256": actual}
                if "version_id" in item:
                    self.text(item["version_id"], p + f".outputs[{j}].version_id")
                    output["version_id"] = item["version_id"]
                observed.append(output)
            if row["status"] == "DONE":
                self.check(bool(observed), p + ": DONE requires outputs")
                self.check(row["skip_reason"] is None, p + ": DONE skip_reason must be null")
                required_outputs = []
                if stage_id == 0:
                    required_outputs = [entry["evidence"] for entry in m["literature"]["records"]]
                elif stage_id == 1:
                    required_outputs = [m["format_baseline"]]
                elif stage_id == 4:
                    required_outputs = [m["story_contract"]]
                    contract = m["story_contract"]
                    version_matches = any(o["path"] == contract["path"] and o.get("version_id") == contract["version_id"] for o in observed)
                    self.check(version_matches, p + ": story contract version must be bound in stage outputs")
                    bad = bad or not version_matches
                elif stage_id == 5:
                    required_outputs = [m["coverage"]["acceptance_map"]]
                elif stage_id == 6:
                    required_outputs = [m["coverage"]["inventory_evidence"], m["format_check"], m["terminal_review"]["report"]]
                    required_outputs += [r[k] for r in m["rounds"] for k in ("report", "parent_check")]
                    required_outputs += [r["report"] for r in m["terminal_history"]]
                elif stage_id == 7:
                    required_outputs = [m["final"]] + [m["comparison"][k] for k in ("report", "score_data", "score_figure", "score_pdf")]
                output_keys = {(o["path"], o["sha256"]) for o in observed}
                outputs_match = all((o["path"], o["sha256"]) in output_keys for o in required_outputs)
                self.check(outputs_match, p + ": required review/comparison artifacts absent from stage outputs")
                bad = bad or not outputs_match
            elif row["status"] == "SKIPPED":
                self.check(stage_id == 0, p + ": only literature stage may be skipped by explicit scope")
                self.text(row["skip_reason"], p + ".skip_reason")
                self.check(not observed, p + ": skipped stage must not claim outputs")
                self.check(not m["literature"]["records"], p + ": skipped literature stage cannot claim reading records")
            if bad or row["status"] == "STALE":
                self.stale_stages.append(stage_id)
                self.check(False, p + ": STALE; dependency/content changed, revalidate downstream artifacts")
                stale_seen = True
            upstream[str(stage_id)] = stage_output_fingerprint(expected, row["status"], observed, row["skip_reason"], stale_seen)
        if m["status"]["revision"] == "PASS_IN_SCOPE" or m["status"]["delivery"] == "COMPLETE":
            self.check(not self.stale_stages and all(r["status"] in {"DONE", "SKIPPED"} for r in rows), "status: PASS/COMPLETE requires current completed stages")


def validate(manifest, base):
    validator = Validator(base)
    try:
        validator.run(manifest)
    except (Invalid, KeyError, TypeError, ValueError, OSError, AttributeError, IndexError) as exc:
        validator.errors.append(str(exc) or type(exc).__name__)
    return {"valid": not validator.errors, "errors": validator.errors,
            "stale_stages": validator.stale_stages,
            "literature_summary": validator.literature_summary,
            "limits": "Structural evidence checks only; not a scientific, semantic, or submission-readiness certification."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = validate(data, args.manifest.resolve().parent)
    except (OSError, ValueError) as exc:
        result = {"valid": False, "errors": [str(exc)], "stale_stages": []}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
