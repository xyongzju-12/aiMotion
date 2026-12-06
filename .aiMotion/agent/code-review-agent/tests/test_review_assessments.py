"""Behavioral checks for review depth, evidence gaps, role verdicts and final output."""

from __future__ import annotations

import copy
import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
validator = importlib.import_module("validate_review_findings")
BEFORE, AFTER = "a" * 40, "b" * 40
PLAN = {"review_assessment_contract": "1.0"}
JIRA = {"status": "READY", "jira_keys": ["TEST-1"], "detail": "Collected all issue material."}
MAP = {"status": "READY", "groups": [{"functional_group": {"id": "FG-ONE"},
        "jira_links": [{"key": "TEST-1"}], "mapping_status": "MAPPED"}]}
TEST_LOG = b"Passing result for the tested configuration.\n"


def citation(authority="CODE"):
    return [{"source": "diff.patch", "authority": authority, "detail": "Pinned behavior and evidence."}]


def execution_citation():
    return [{"source": "findings/execution-results/test.log", "authority": "TOOL_RESULT", "detail": "Recorded passing run."}]


def requirement_citation():
    return [{"source": "jira-requirements/TEST-1.md", "authority": "ISSUE_FIELD", "detail": "Explicit behavior and acceptance.",
             "jira_citation": {"key": "TEST-1", "markdown": "jira-requirements/TEST-1.md", "section": "Description (Verbatim)"}}]


def check(check_id, status="PASS"):
    value = {"check_id": check_id, "status": status, "summary": "Checked the applicable behavior.",
             "evidence": citation(), "finding_ids": []}
    if status in {"GAP", "UNKNOWN"}:
        value.update(impact="Acceptance cannot be established.", closure="Supply the missing evidence.")
    return value


def lane(dimension):
    result = {"schema_version": "1.0", "review_dimension": dimension, "specialist": dimension,
              "evidence_manifest": "evidence-manifest.json", "repository": "sample",
              "before_sha": BEFORE, "after_sha": AFTER, "status": "COMPLETE", "findings": [],
              "checks": [check(value) for value in sorted(validator.SHARED_CHECKS.get(dimension, set()))],
              "assessments": []}
    for topic, check_ids in validator.ASSESSMENT_TOPICS.get(dimension, {}).items():
        item = {"id": "A-" + topic.upper(), "topic": topic, "functional_group_id": "FG-ONE",
                "status": "PASS", "summary": "Evidence supports the requirement within this scope.",
                "evidence": citation(), "finding_ids": [], "checks": [check(value) for value in sorted(check_ids)]}
        if topic == "requirements-quality":
            item["evidence"] = requirement_citation()
            for entry in item["checks"]:
                if entry["check_id"] != "R05":
                    entry["evidence"] = requirement_citation()
            item["complexity"] = {"level": "HIGH", "rationale": "ISR and task access shared state.",
                                  "risk_factors": ["Concurrency"], "required_depth": {
                                      "design": "State ownership and interruption behavior.",
                                      "impact": "Trace shared consumers.", "tests": "Interruption and hardware timing."},
                                  "evidence": citation()}
        if topic == "test-execution":
            item["execution_status"] = "EXECUTED_PASS"
            item["evidence"] = execution_citation()
            item["execution"] = {"tested_sha": AFTER, "configuration": "release", "environment": "test rig",
                                 "procedure": "Run concurrency regression.", "executed_at": "2026-09-20T12:00:00Z",
                                 "result_artifact": "findings/execution-results/test.log", "result_sha256": hashlib.sha256(TEST_LOG).hexdigest(),
                                 "applicability": "Exact reviewed code and configuration."}
        result["assessments"].append(item)
    return result


def validate(tmp_path, result, mapping=MAP, plan=PLAN):
    (tmp_path / "diff.patch").write_text("Pinned evidence\n", encoding="utf-8")
    log = tmp_path / "findings" / "execution-results" / "test.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes(TEST_LOG)
    requirement = tmp_path / "jira-requirements" / "TEST-1.md"
    requirement.parent.mkdir(exist_ok=True)
    requirement.write_text("## Description (Verbatim)\nExplicit fixture acceptance.\n", encoding="utf-8")
    validator.validate_against_schema(result, validator.FINDINGS_SCHEMA_PATH,
                                      "review-findings.schema.json", "result")
    validator.validate_assessments(result, plan, mapping, tmp_path, JIRA)


def manifest(role="Developer"):
    return {"repository": "sample", "before_sha": BEFORE, "after_sha": AFTER,
            "checks": [], "safety_route": "NOT_TRIGGERED", "review_role": role}


def synthesis(results, role="Developer", flattened=None, coverage=None, mapping=MAP):
    specialists = [{"review_dimension": item["review_dimension"], "specialist": item["specialist"],
                    "status": item["status"], "file": "findings/" + item["review_dimension"] + ".json",
                    "assessments": item.get("assessments", []), "checks": item.get("checks", [])} for item in results]
    return validator.synthesize(manifest(role), JIRA, specialists, flattened or [], [], mapping,
                                review_record_coverage=coverage)


@pytest.mark.parametrize("dimension", list(validator.REQUIRED_DIMENSIONS))
def test_full_checklist_records_positive_and_inapplicable_results(tmp_path, dimension):
    result = lane(dimension)
    validate(tmp_path, result)


def test_empty_findings_does_not_substitute_for_five_assessments(tmp_path):
    result = lane("tests")
    result["assessments"] = []
    with pytest.raises(validator.FindingsError, match="Missing required"):
        validate(tmp_path, result)
    validate(tmp_path, result, plan={})  # Existing packages remain readable.


def test_partial_checklist_and_unknown_ids_cannot_disappear(tmp_path):
    result = lane("architecture")
    result["assessments"][0]["checks"].pop()
    with pytest.raises(validator.FindingsError, match="required check IDs"):
        validate(tmp_path, result)


def test_unresolved_unknown_needs_finding_and_closure(tmp_path):
    result = lane("tests")
    item = result["assessments"][0]
    item.update(status="UNKNOWN", execution_status="NOT_RUN", impact="Execution unproven.", closure="Run test.")
    item["checks"][0] = check("T01", "UNKNOWN")
    with pytest.raises(validator.FindingsError, match="non-pass finding"):
        validate(tmp_path, result)


def test_cannot_claim_execution_from_test_source(tmp_path):
    result = lane("tests")
    result["assessments"][0]["evidence"] = citation("CODE")
    with pytest.raises(validator.FindingsError, match="execution result evidence"):
        validate(tmp_path, result)
    result["assessments"][0]["evidence"] = execution_citation()
    result["assessments"][0]["execution_status"] = "PLANNED"
    with pytest.raises(validator.FindingsError, match="executed passing tests"):
        validate(tmp_path, result)


def test_complexity_requires_depth_and_unknown_cannot_pass(tmp_path):
    result = lane("requirements")
    result["assessments"][0]["complexity"]["required_depth"].pop("tests")
    with pytest.raises(validator.FindingsError, match="missing tests"):
        validate(tmp_path, result)
    result = lane("requirements")
    result["assessments"][0]["complexity"]["level"] = "UNKNOWN"
    with pytest.raises(validator.FindingsError, match="UNKNOWN complexity"):
        validate(tmp_path, result)


def test_executed_tests_require_version_and_applicable_result_artifact(tmp_path):
    result = lane("tests")
    del result["assessments"][0]["execution"]
    with pytest.raises(validator.FindingsError, match="execution identity"):
        validate(tmp_path, result)


def test_generator_facts_cannot_be_relabelled_as_executed_tests(tmp_path):
    result = lane("tests")
    item = result["assessments"][0]
    item["execution"]["result_artifact"] = "diff.patch"
    item["evidence"] = citation("TOOL_RESULT")
    with pytest.raises(validator.FindingsError, match="not source or generator facts"):
        validate(tmp_path, result)


def test_result_log_changes_invalidate_the_execution_assessment(tmp_path):
    result = lane("tests")
    validate(tmp_path, result)
    (tmp_path / "findings" / "execution-results" / "test.log").write_text("FAILED", encoding="utf-8")
    with pytest.raises(validator.FindingsError, match="digest|SHA|hash",):
        validator.validate_assessments(result, PLAN, MAP, tmp_path, JIRA)


def test_jira_authority_must_bind_source_to_cited_issue(tmp_path):
    result = lane("requirements")
    (tmp_path / "jira-requirements").mkdir()
    (tmp_path / "jira-requirements" / "TEST-1.md").write_text("## Description (Verbatim)\n", encoding="utf-8")
    value = result["assessments"][0]["evidence"][0]
    value.update(source="diff.patch", authority="ISSUE_FIELD", jira_citation={"key": "TEST-1", "markdown": "jira-requirements/TEST-1.md",
                                                       "section": "Description (Verbatim)"})
    with pytest.raises(validator.FindingsError, match="source does not match"):
        validate(tmp_path, result)


def test_requirements_pass_needs_primary_evidence_for_every_linked_jira(tmp_path):
    result = lane("requirements")
    result["assessments"][0]["evidence"] = citation()
    with pytest.raises(validator.FindingsError, match="every linked Jira"):
        validate(tmp_path, result)
    result = lane("requirements")
    mapping = copy.deepcopy(MAP)
    mapping["groups"][0]["jira_links"].append({"key": "TEST-2"})
    with pytest.raises(validator.FindingsError, match="every linked Jira"):
        validate(tmp_path, result, mapping=mapping)
    result = lane("tests")
    result["assessments"][0]["execution"]["result_artifact"] = "missing-log.txt"
    with pytest.raises(validator.FindingsError):
        validate(tmp_path, result)


@pytest.mark.parametrize("source", ["missing.txt", "../outside.txt"])
def test_assessment_references_existing_package_evidence(tmp_path, source):
    result = lane("architecture")
    result["assessments"][0]["evidence"][0]["source"] = source
    with pytest.raises(validator.FindingsError):
        validate(tmp_path, result)


def test_blocked_mapping_preserves_explicit_package_unknowns(tmp_path):
    result = lane("requirements")
    result["status"] = "BLOCKED"
    for item in result["assessments"]:
        item.update(functional_group_id="PACKAGE", status="UNKNOWN", evidence=citation("EVIDENCE_GAP"),
                    impact="Scope cannot be established.", closure="Collect missing Jira map.")
        item["complexity"]["level"] = "UNKNOWN"
        item["checks"] = [check(value, "UNKNOWN") for value in sorted(validator.ASSESSMENT_TOPICS["requirements"][item["topic"]])]
    validate(tmp_path, result, mapping={"status": "BLOCKED", "groups": []})
    report = synthesis([result], mapping={"status": "BLOCKED", "groups": []})
    assert report["overall_outcome"] == "BLOCKED"
    assert report["assessments"][0]["functional_group_id"] == "PACKAGE"


def test_execution_and_coverage_are_independent_and_roll_up_without_averaging():
    results = [lane(name) for name in validator.REQUIRED_DIMENSIONS]
    tests = next(item for item in results if item["review_dimension"] == "tests")
    tests["assessments"][1]["status"] = "GAP"
    tests["assessments"][1]["closure"] = "Add concurrency regression."
    report = synthesis(results)
    assert report["overall_outcome"] == "CONDITIONAL"
    assert report["jira_assessments"][0]["status"] == "GAP"
    assert tests["assessments"][0]["execution_status"] == "EXECUTED_PASS"
    assert "A-TEST-COVERAGE" in report["jira_assessments"][0]["incomplete_assessment_ids"]


def test_unmapped_collected_jira_cannot_be_hidden_by_other_groups_pass():
    results = [lane(name) for name in validator.REQUIRED_DIMENSIONS]
    specialists = [{"review_dimension": item["review_dimension"], "specialist": item["specialist"],
                    "status": item["status"], "file": "findings/result.json", "assessments": item["assessments"],
                    "checks": item["checks"]} for item in results]
    facts = {**JIRA, "jira_keys": ["TEST-1", "TEST-2"]}
    report = validator.synthesize(manifest(), facts, specialists, [], [], MAP)
    assert report["overall_outcome"] == "CONDITIONAL"
    assert "jira:TEST-2:unassessed" in report["unknown_checks"]


def test_actual_results_resolve_current_obligations_without_rewriting_not_run():
    results = [lane(name) for name in validator.REQUIRED_DIMENSIONS]
    standards = next(item for item in results if item["review_dimension"] == "standards")
    standards["checks"][0]["evidence"] = execution_citation()
    specialists = [{"review_dimension": item["review_dimension"], "specialist": item["specialist"],
                    "status": item["status"], "file": "findings/result.json", "assessments": item["assessments"],
                    "checks": item["checks"]} for item in results]
    meta = manifest()
    meta["checks"] = [{"id": name, "status": "NOT_RUN"} for name in ("test_execution", "standards_execution")]
    report = validator.synthesize(meta, JIRA, specialists, [], [], MAP)
    assert report["overall_outcome"] == "PASS_WITHIN_SCOPE"
    assert not report["unknown_checks"]
    assert all(item["status"] == "NOT_RUN" for item in report["generation_checks"])
    assert all(item["status"] == "NOT_RUN" for item in meta["checks"])


@pytest.mark.parametrize("role,expected", [("Developer", "PASS_WITHIN_SCOPE"), ("Reviewer", "CONDITIONAL")])
def test_record_gate_only_applies_to_reviewer(role, expected):
    report = synthesis([lane(name) for name in validator.REQUIRED_DIMENSIONS], role)
    assert report["overall_outcome"] == expected
    assert report["technical_outcome"] == "PASS_WITHIN_SCOPE"
    validator.validate_against_schema(report, validator.SYNTHESIS_SCHEMA_PATH,
                                      "review-synthesis.schema.json", "synthesis")


@pytest.mark.parametrize("status,severity,outcome", [("COMPLETE", "Major", "FAIL"), ("BLOCKED", "Minor", "BLOCKED")])
def test_record_gaps_preserve_fail_and_blocked(status, severity, outcome):
    result = lane("design-and-logic")
    result["status"] = status
    finding = {"review_dimension": "design-and-logic", "finding": {"id": "F-DEFECT",
               "severity": severity, "outcome": "FAIL", "safety_route": "NOT_TRIGGERED"}}
    assert synthesis([result], "Reviewer", [finding])["overall_outcome"] == outcome


def test_final_output_uses_source_directory_name_and_evidence_links(tmp_path):
    source = tmp_path / "actual-name"
    source.mkdir()
    review = tmp_path / "actual-name-review"
    review.mkdir()
    evidence_root = review / "review-evidence"
    evidence_root.mkdir()
    (evidence_root / "diff.patch").write_text("diff", encoding="utf-8")
    meta = manifest()
    meta.update(repository_path=str(source), review_root=str(review))
    output = validator.final_output_root(meta)
    assert output == review / "actual-name-review-out"
    report = synthesis([lane("requirements")])
    report.update(evidence_root=str(evidence_root), review_output_root=str(output))
    assert "../review-evidence/diff.patch" in validator.render_checklist(report)
    technical = validator.render_technical_review(report)
    assert "HIGH" in technical and "Interruption and hardware timing" in technical
    meta["review_output_root"] = str(tmp_path / "outside")
    with pytest.raises(validator.FindingsError, match="review_output_root"):
        validator.final_output_root(meta)


def test_duplicate_functional_group_cannot_hide_missing_assessment(tmp_path):
    result = lane("architecture")
    result["assessments"].append(copy.deepcopy(result["assessments"][0]))
    with pytest.raises(validator.FindingsError, match="duplicate assessment"):
        validate(tmp_path, result)


def test_main_writes_all_deliverables_to_final_directory(tmp_path, monkeypatch, capsys):
    repository = tmp_path / "sample"
    repository.mkdir()
    review = tmp_path / "sample-review"
    review.mkdir()
    evidence_root = review / "review-evidence"
    (evidence_root / "mappings").mkdir(parents=True)
    (evidence_root / "diff.patch").write_text("diff", encoding="utf-8")
    meta = manifest("Reviewer")
    meta.update(repository_path=str(repository), review_root=str(review), output_root=str(evidence_root))
    (evidence_root / "evidence-manifest.json").write_text(json.dumps(meta), encoding="utf-8")
    results = [lane(name) for name in validator.REQUIRED_DIMENSIONS]
    specialists = [{**item, "file": "findings/" + item["review_dimension"] + ".json"} for item in results]
    # Keep only the validated merger contract; this test exercises final publication.
    specialists = [{key: item[key] for key in ("review_dimension", "specialist", "status", "file", "assessments", "checks")}
                   for item in specialists]
    monkeypatch.setattr(validator, "validate_package", lambda root: (meta, PLAN, {}, JIRA, MAP, set()))
    monkeypatch.setattr(validator, "load_sha_identities", lambda *args: None)
    monkeypatch.setattr(validator, "validate_specialists", lambda *args: (specialists, [], []))
    records = importlib.import_module("review_records")
    coverage = {"schema_version": "1.0", "repository": "sample", "before_sha": BEFORE, "after_sha": AFTER,
                "review_role": "Reviewer", "status": "GAP", "records": [], "commits": [],
                "gaps": ["Missing prior record"], "open_actions": ["Record the reviewed range."]}
    monkeypatch.setattr(records, "build_review_record_coverage", lambda *args: coverage)
    assert validator.main(["--evidence", str(evidence_root), "--synthesize"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["overall_outcome"] == "CONDITIONAL"
    output = review / "sample-review-out"
    assert {path.name for path in output.iterdir()} == {
        "technical-review.md", "review-synthesis.json", "checklist-results.md", "review-record-coverage.json"}
    assert not (evidence_root / "findings" / "review-synthesis.json").exists()
    assert "../review-evidence/diff.patch" in (output / "technical-review.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("role,all_ignored", [("Developer", False), ("Reviewer", False), ("Reviewer", True)])
def test_real_snapshot_to_final_reports(tmp_path, role, all_ignored, capsys):
    """Exercise the shared contracts with immutable Git objects and collected Jira."""
    snapshot = importlib.import_module("create_review_snapshot")
    extractor = importlib.import_module("extract_commit_jira_refs")
    collector = importlib.import_module("collect_jira_requirements")
    mapping_helpers = importlib.import_module("test_review_mapping_validation")
    repository = tmp_path / "sample"
    repository.mkdir()

    def git(*args):
        return subprocess.run(["git", "-C", str(repository), *args], check=True, capture_output=True,
                              text=True, encoding="utf-8").stdout.strip()

    def write(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, indent=2), encoding="utf-8")

    git("init", "--initial-branch=main")
    git("config", "user.name", "Review Fixture")
    git("config", "user.email", "review@example.invalid")
    git("config", "commit.gpgSign", "false")
    source_path = repository / (".github/fixture.txt" if all_ignored else "fixture.txt")
    source_path.parent.mkdir(exist_ok=True)
    source_path.write_text("baseline\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "baseline")
    before = git("rev-parse", "HEAD")
    git("branch", "baseline")
    source_path.write_text("baseline\nimplementation\n", encoding="utf-8")
    if not all_ignored:
        (repository / "Tools").mkdir()
        (repository / "Tools" / "ignored.txt").write_text("Excluded from product review.\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "TEST-1 Implement behavior")
    after = git("rev-parse", "HEAD")
    root = tmp_path / "sample-review"
    config = tmp_path / "repositories.json"
    write(config, {"repositories": {"sample": {"repository_path": str(repository),
                                              "review_root": str(root), "remote": "origin"}}})
    code, metadata = snapshot.run(snapshot.parse_arguments([
        "--repository", "sample", "--config", str(config), "--before", "baseline", "--after", "main", "--role", role]))
    assert code == 0
    input_path = root / "review-input.json"
    index_path = root / "review_input" / "commit-jira-index.json"
    index = extractor.write_index(metadata, input_path, index_path)
    issue = {"key": "TEST-1", "fields": {
        "summary": "Implement fixture behavior", "description": "Append implementation after baseline.",
        "acceptance_criteria": "The fixture contains exactly the expected two lines.",
        "issuetype": {"name": "Story"}, "status": {"name": "Open"},
        "comment": {"comments": [], "total": 0}, "attachment": []}}
    export = root / "tmp" / "jira-export.json"
    write(export, {"schema_version": "1.0", "source": "jira-mcp", "exported_at_utc": "2026-09-20T12:00:00Z",
                   "jira_base_url": "https://jira.example.invalid", "source_request_id": "smoke-test",
                   "issues": [{"issue": issue, "completeness": {
                       "issue_fields": {"status": "COMPLETE", "requested_fields": "*all", "field_names": sorted(issue["fields"])},
                       "comments": {"status": "COMPLETE", "total_reported": 0, "items_collected": 0, "pagination_complete": True},
                       "attachments": {"status": "COMPLETE", "total_reported": 0, "items_collected": 0, "listing_complete": True}}}]})
    collector.collect(collector.load_review_input(input_path), index, index_path, export, None,
                      "https://jira.example.invalid", "")
    evidence_root = root / "review-evidence"
    validator.evidence.create_package(metadata, input_path, evidence_root, False)
    log = evidence_root / "findings" / "execution-results" / "test.log"
    log.parent.mkdir()
    log.write_text("Fixture test executed and passed against " + after, encoding="utf-8")
    functional = mapping_helpers.mapping("TEST-1")
    functional.update(repository="sample", before_sha=before, after_sha=after, allowed_jira_keys=["TEST-1"])
    group = functional["groups"][0]
    group["functional_group"]["id"] = "FG-ONE"
    group["code_scope"]["files"] = ["fixture.txt"]
    group["code_scope"]["evidence"][0]["locator"] = "fixture.txt"
    group["jira_links"][0]["citation"]["artifact"] = "jira-requirements/TEST-1.md"
    functional["file_coverage"] = [{"path": "fixture.txt", "status": "GROUPED", "group_ids": ["FG-ONE"],
                                     "rationale": "The fixture implementation changes as described."}]
    if not all_ignored:
        write(evidence_root / "mappings" / "functional-jira-map.json", functional)
    plan = json.loads((evidence_root / "facts" / "plan.json").read_text(encoding="utf-8"))
    for dimension in plan["dimensions"]:
        result = lane(dimension["id"])
        result.update(before_sha=before, after_sha=after, specialist=dimension["role"])
        for item in result["assessments"]:
            if "execution" in item:
                item["execution"]["tested_sha"] = after
                item["execution"]["result_sha256"] = hashlib.sha256(log.read_bytes()).hexdigest()
        if all_ignored:
            result.update(status="NOT_APPLICABLE", assessments=[])
            for item in result["checks"]:
                item.update(status="PASS" if item["check_id"] == "B01" else "NOT_APPLICABLE",
                            summary="Git identity verified; source changes are all excluded by frozen scope.",
                            evidence=[{"source": "facts/review-scope.json", "authority": "TOOL_RESULT",
                                       "detail": "NO_REVIEWABLE_CHANGES; no technical code review performed."}])
        write(evidence_root / "findings" / (dimension["id"] + ".json"), result)
    assert validator.main(["--evidence", str(evidence_root), "--synthesize"]) == 0, capsys.readouterr().out
    report = json.loads(capsys.readouterr().out)
    output = root / "sample-review-out"
    assert (output / "technical-review.md").is_file()
    assert (output / "checklist-results.md").is_file()
    assert len(report["assessments"]) == (0 if all_ignored else 5)
    assert len(report["checklist"]) == (5 if all_ignored else 23)
    assert report["review_scope"]["status"] == ("NO_REVIEWABLE_CHANGES" if all_ignored else "READY")
    assert report["review_scope"]["ignored_changed_paths"] == ([".github/fixture.txt"] if all_ignored else ["Tools/ignored.txt"])
    assert report["review_role"] == role
    assert report["overall_outcome"] == "CONDITIONAL"  # Generation-time NOT_RUN remains visible.
    assert (output / "review-record-coverage.json").exists() == (role == "Reviewer")
    if role == "Reviewer":
        assert report["review_record_coverage"]["status"] == ("NOT_APPLICABLE" if all_ignored else "GAP")
        assert report["review_record_coverage"]["commits"][0]["status"] == ("NOT_APPLICABLE" if all_ignored else "UNCOVERED")
    else:
        assert report["review_record_coverage"]["status"] == "NOT_APPLICABLE"
    assert json.loads((root / "review-run.json").read_text(encoding="utf-8"))["status"] == "COMPLETE"
    # A role cannot be silently downgraded by editing only the evidence manifest.
    if role == "Reviewer":
        manifest_path = evidence_root / "evidence-manifest.json"
        damaged = json.loads(manifest_path.read_text(encoding="utf-8"))
        damaged["review_role"] = "Developer"
        write(manifest_path, damaged)
        assert validator.main(["--evidence", str(evidence_root)]) == 2
        assert "review_role" in capsys.readouterr().out
