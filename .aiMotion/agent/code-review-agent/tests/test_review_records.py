"""Real Git histories exercise review-record range coverage and false-pass defenses."""

from __future__ import annotations

import copy
import importlib
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
records = importlib.import_module("review_records")


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8")
    return result.stdout.strip()


def commit(repo: Path, message: str, files: dict[str, str] | None = None) -> str:
    for name, value in (files or {}).items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(value, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "--quiet", "--allow-empty", "-m", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def history(tmp_path):
    repo = tmp_path / "source"
    repo.mkdir()
    git(repo, "init", "--quiet")
    git(repo, "config", "user.name", "Review fixture")
    git(repo, "config", "user.email", "review@example.invalid")
    git(repo, "config", "commit.gpgSign", "false")
    before = commit(repo, "Baseline", {"a.c": "0\n", "b.c": "0\n"})
    first = commit(repo, "APP-123 first change", {"a.c": "1\n"})
    second = commit(repo, "Second change", {"b.c": "2\n"})
    return repo, before, first, second


def message(before, after, scope="ALL_CHANGES", exclusions="none", result="PASS_WITHIN_SCOPE", extra=""):
    return (f"Record completed review\n\nCode Review:\n"
            f"  Reviewed-Range: {before}..{after}\n  Scope: {scope}\n"
            f"  Result: {result}\n  Findings: no defects identified\n"
            f"  Open-Items: none\n  Exclusions: {exclusions}\n{extra}").rstrip()


def manifest(repo, before, after, role="Reviewer"):
    return {"repository": "TEST", "repository_path": str(repo), "before_sha": before,
            "after_sha": after, "review_role": role}


def test_one_range_record_covers_all_prior_commits_and_empty_carrier(history):
    repo, before, first, second = history
    carrier = commit(repo, message(before, second))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "PASS"
    assert [item["commit_sha"] for item in actual["commits"]] == [first, second, carrier]
    assert [item["status"] for item in actual["commits"]] == ["COVERED", "COVERED", "NOT_APPLICABLE"]
    assert len(actual["records"]) == 1


def test_carrier_code_and_later_changes_do_not_inherit_review(history):
    repo, before, _, second = history
    carrier = commit(repo, message(before, second), {"a.c": "3\n"})
    after = commit(repo, "Follow-up", {"b.c": "4\n"})
    actual = records.build_review_record_coverage(manifest(repo, before, after))
    uncovered = {item["commit_sha"]: item["uncovered_paths"] for item in actual["commits"] if item["uncovered_paths"]}
    assert uncovered == {carrier: ["a.c"], after: ["b.c"]}
    assert actual["status"] == "GAP"


def test_scope_exclusions_cannot_be_hidden_by_range(history):
    repo, before, _, second = history
    carrier = commit(repo, message(before, second, exclusions="b.c"))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "GAP"
    assert actual["commits"][1]["uncovered_paths"] == ["b.c"]


def test_multiple_records_union_file_coverage(history):
    repo, before, _, second = history
    commit(repo, message(before, second, scope="a.c"))
    carrier = commit(repo, message(before, second, scope="b.c"))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "PASS"
    assert len(actual["records"]) == 2


def test_complete_final_range_does_not_require_earlier_draft_records(history):
    repo, before, _, second = history
    commit(repo, "Code Review: will document result later")
    carrier = commit(repo, message(before, second))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "PASS"
    assert len(actual["records"]) == 2


def test_superset_record_validates_its_whole_scope_before_intersection(history):
    repo, before, first, second = history
    carrier = commit(repo, message(before, second, scope="a.c,b.c"))
    actual = records.build_review_record_coverage(manifest(repo, first, carrier))
    assert actual["status"] == "PASS"
    assert [item["commit_sha"] for item in actual["commits"]] == [second, carrier]


def test_later_withdrawal_cannot_be_hidden_by_prior_full_coverage(history):
    repo, before, _, second = history
    commit(repo, message(before, second))
    carrier = commit(repo, "Code Review:\nResult: FAIL\nReason: Prior review withdrawn due to a missed defect")
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "UNKNOWN"
    assert next(check for check in actual["checks"] if check["check_id"] == "G05")["status"] == "UNKNOWN"


@pytest.mark.parametrize("prefix,findings", [
    ("diagnostics remains unreviewed", "no defects identified"),
    ("", "major unresolved issue in diagnostics"),
])
def test_contradictory_prose_requires_semantic_review(history, prefix, findings):
    repo, before, _, second = history
    text = message(before, second).replace("no defects identified", findings)
    if prefix:
        text = text.replace("\n\nCode Review:", f"\n\n{prefix}\n\nCode Review:")
    carrier = commit(repo, text)
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "UNKNOWN"


def test_missing_record_is_gap_but_developer_is_not_applicable(history):
    repo, before, _, after = history
    actual = records.build_review_record_coverage(manifest(repo, before, after))
    assert actual["status"] == "GAP"
    assert any(item["check_id"] == "G01" for item in actual["gaps"])
    assert records.build_review_record_coverage(manifest(repo, before, after, "Developer"))["status"] == "NOT_APPLICABLE"


@pytest.mark.parametrize("body", ["Code Review:\nPASS", "Code Review: completed", "Reviewed successfully"])
def test_keywords_cannot_prove_coverage(history, body):
    repo, before, _, _ = history
    carrier = commit(repo, body)
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] != "PASS"
    assert all(item["status"] != "COVERED" for item in actual["commits"])


def interpretation(repo, before, after, carrier, reviewed_after):
    return {"schema_version": "1.0", "repository": "TEST", "before_sha": before, "after_sha": after,
        "records": [{"record_commit_sha": carrier, "source_text": git(repo, "show", "-s", "--format=%B", carrier),
            "reviewed_before_sha": before, "reviewed_after_sha": reviewed_after,
            "scope": "All modifications in the stated range", "covered_paths": ["*"], "exclusions": [],
            "result": "PASS_WITHIN_SCOPE", "findings_summary": "No defects", "open_items": "none",
            "rationale": "The original message explicitly states the exact range and all changes, no findings or open items",
            "confidence": "HIGH", "verification_status": "VERIFIED"}]}


def test_semantic_natural_language_record_supported_and_bound_to_original(history):
    repo, before, _, second = history
    carrier = commit(repo, f"代码评审：已审核 {before} 至 {second} 间全部修改，无问题，无未关闭项。")
    value = interpretation(repo, before, carrier, carrier, second)
    actual = records.build_review_record_coverage(manifest(repo, before, carrier), value)
    assert actual["status"] == "PASS"
    forged = copy.deepcopy(value)
    forged["records"][0]["source_text"] += "fabricated"
    with pytest.raises(records.ReviewRecordError, match="exact complete message"):
        records.build_review_record_coverage(manifest(repo, before, carrier), forged)


def test_semantic_record_cannot_cover_future_changes(history):
    repo, before, _, second = history
    carrier = commit(repo, "代码评审：历史范围审核完成。")
    after = commit(repo, "Unreviewed followup", {"a.c": "9\n"})
    value = interpretation(repo, before, after, carrier, after)
    actual = records.build_review_record_coverage(manifest(repo, before, after), value)
    assert actual["status"] != "PASS"
    assert not any(item["status"] == "COVERED" for item in actual["commits"])


def test_external_report_requires_verification_and_open_items_remain_visible(history):
    repo, before, _, second = history
    carrier = commit(repo, message(before, second, extra="  Evidence: reports/review.md"))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] == "UNKNOWN"
    value = interpretation(repo, before, carrier, carrier, second)
    value["records"][0]["result"] = "CONDITIONAL"
    actual = records.build_review_record_coverage(manifest(repo, before, carrier), value)
    assert actual["status"] == "GAP"
    assert any(item["check_id"] == "G05" for item in actual["gaps"])


def test_schema_rejects_missing_semantic_rationale(history):
    repo, before, _, second = history
    carrier = commit(repo, message(before, second))
    value = interpretation(repo, before, carrier, carrier, second)
    del value["records"][0]["rationale"]
    with pytest.raises(records.ReviewRecordError, match="rationale"):
        records.build_review_record_coverage(manifest(repo, before, carrier), value)
