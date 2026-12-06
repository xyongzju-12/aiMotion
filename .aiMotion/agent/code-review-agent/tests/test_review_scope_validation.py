"""Frozen exclusion policy validation and explicit empty-scope reporting."""

from __future__ import annotations

import copy
import importlib
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
validator = importlib.import_module("validate_review_findings")
scope = importlib.import_module("review_scope")
assessment_helpers = importlib.import_module("test_review_assessments")


def scope_fact():
    return {"schema_version": "1.0", "before_sha": "a" * 40, "after_sha": "b" * 40,
            "ignore_file": "review-ignore.txt", "ignore_file_sha256": None,
            "ignore_entries": ["Tools", ".github"], "ignored_changed_paths": ["Tools/helper.py"],
            "reviewed_changed_paths": ["src/control.c"], "status": "READY"}


@pytest.mark.parametrize("source", ["Tools/helper.py", "after/Tools/helper.py:14", "./Tools/helper.py", ".github/workflow.yml",
                                   "diff.patch#Tools/helper.py:14", "diff.patch#.github/workflow.yml:3",
                                   "AFTER/Tools/helper.py:14", "Before/.github/workflow.yml:3",
                                   "after:Tools/helper.py:14", "BEFORE:/Tools/helper.py:14"])
def test_ignored_code_references_are_rejected(source):
    with pytest.raises(validator.FindingsError, match="ignored code path"):
        validator.reject_ignored_code_reference(source, ["Tools", ".github"], "assessment")


@pytest.mark.parametrize("source", ["src/Tools/helper.py", "Toolset/helper.py", "src/control.c:5"])
def test_root_literal_exclusions_do_not_match_nested_or_prefix_names(source):
    validator.reject_ignored_code_reference(source, ["Tools", ".github"], "assessment")


def test_impacted_unchanged_cannot_reintroduce_excluded_code(tmp_path):
    after = tmp_path / "after"
    (after / "Tools").mkdir(parents=True)
    (after / "Tools" / "helper.py").write_text("pass\n", encoding="utf-8")
    value = {"location": {"file": "Tools/helper.py", "scope": "IMPACTED_UNCHANGED", "impact_chain": ["Caller changed."]}}
    with pytest.raises(validator.FindingsError, match="ignored code path"):
        validator.validate_location(value, {"src/control.c"}, tmp_path / "finding.json",
                                    {"before_snapshot": str(after), "after_snapshot": str(after)}, ["Tools"])


def test_assessment_code_locator_is_filtered_but_project_rule_source_is_allowed(tmp_path):
    (tmp_path / "diff.patch").write_text("scoped diff", encoding="utf-8")
    evidence = [{"source": "diff.patch#Tools/helper.py:5", "authority": "CODE", "detail": "Code claim."}]
    with pytest.raises(validator.FindingsError, match="ignored code path"):
        validator.validate_assessment_evidence(evidence, "A-CODE", "PASS", tmp_path,
                                               {"status": "READY", "jira_keys": []}, ["Tools"])
    (tmp_path / ".aiMotion").mkdir()
    (tmp_path / ".aiMotion" / "rules.md").write_text("STD-1", encoding="utf-8")
    evidence = [{"source": ".aiMotion/rules.md", "authority": "PROJECT_RULE", "detail": "Read-only rule source."}]
    validator.validate_assessment_evidence(evidence, "C02", "PASS", tmp_path,
                                           {"status": "READY", "jira_keys": []}, [".aiMotion"])


def test_policy_content_or_inventory_changes_invalidate_frozen_scope(tmp_path, monkeypatch):
    root = tmp_path / "source-review"
    root.mkdir()
    (root / "review-ignore.txt").write_text("Tools\n.github\n", encoding="utf-8")
    package = root / "review-evidence"
    (package / "facts").mkdir(parents=True)
    fact = scope_fact()
    fact["ignore_file_sha256"] = scope.ignore_file_sha256(root)
    fact_path = package / "facts" / "review-scope.json"
    fact_path.write_text(json.dumps(fact), encoding="utf-8")
    files = [{"old_path": value, "new_path": value} for value in ("src/control.c", "Tools/helper.py")]
    monkeypatch.setattr(validator.evidence, "build_changed_files", lambda repo, before, after, entries=None:
                        (files if entries is None else files[:1], "", ""))
    manifest = {"repository_path": str(tmp_path / "source"), "review_root": str(root),
                "before_sha": fact["before_sha"], "after_sha": fact["after_sha"], "review_scope_status": "READY"}
    assert validator.validate_review_scope(package, manifest) == fact
    # Even a comment edit changes the frozen policy bytes and must require regeneration.
    (root / "review-ignore.txt").write_text("# changed\nTools\n.github\n", encoding="utf-8")
    with pytest.raises(validator.FindingsError, match="Frozen review scope"):
        validator.validate_review_scope(package, manifest)
    (root / "review-ignore.txt").write_text("Tools\n.github\n", encoding="utf-8")
    fact["ignored_changed_paths"] = []
    fact_path.write_text(json.dumps(fact), encoding="utf-8")
    with pytest.raises(validator.FindingsError, match="Frozen review scope"):
        validator.validate_review_scope(package, manifest)


def test_all_excluded_comparison_never_becomes_technical_pass_and_keeps_hard_gates():
    fact = scope_fact()
    fact.update(status="NO_REVIEWABLE_CHANGES", reviewed_changed_paths=[])
    empty_map = {"status": "READY", "groups": []}
    report = validator.synthesize(assessment_helpers.manifest(), assessment_helpers.JIRA, [], [], [], empty_map,
                                 review_scope_fact=fact, ignored_only_jira_keys=["TEST-1"])
    assert report["overall_outcome"] == "CONDITIONAL"
    assert report["technical_outcome"] == "CONDITIONAL"
    assert report["assessments"] == []
    assert report["jira_assessments"][0]["status"] == "NOT_APPLICABLE"
    text = validator.render_technical_review(report)
    assert "NO_REVIEWABLE_CHANGES" in text and "Tools/helper.py" in text
    blocked = {"status": "BLOCKED", "jira_keys": [], "detail": "Jira was not collected."}
    report = validator.synthesize(assessment_helpers.manifest(), blocked, [], [], [], {"status": "BLOCKED", "groups": []},
                                 review_scope_fact=fact)
    assert report["overall_outcome"] == "BLOCKED"


def test_ignored_only_jira_is_not_assessed_unless_it_has_in_scope_mapping():
    fact = scope_fact()
    specialist = assessment_helpers.lane("requirements")
    specialist["file"] = "findings/requirements.json"
    report = validator.synthesize(assessment_helpers.manifest(), assessment_helpers.JIRA,
                                 [specialist], [], [], assessment_helpers.MAP,
                                 review_scope_fact=fact, ignored_only_jira_keys=["TEST-1"])
    assert report["jira_assessments"][0]["status"] == "PASS"
    assert report["ignored_only_jira_keys"] == []


def test_no_code_scope_cannot_claim_c01_c02_pass(tmp_path):
    result = assessment_helpers.lane("standards")
    plan = {"review_assessment_contract": "1.0", "_validated_review_scope": {
        "status": "NO_REVIEWABLE_CHANGES", "ignore_entries": ["Tools"]}}
    with pytest.raises(validator.FindingsError, match="C01/C02 must be NOT_APPLICABLE"):
        assessment_helpers.validate(tmp_path, result, mapping={"status": "READY", "groups": []}, plan=plan)
