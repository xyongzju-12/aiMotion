"""Adverse historical assertions require explicit, Git-bound reconciliation."""

from __future__ import annotations

import copy

import pytest

from test_review_records import history, commit, git, interpretation, manifest, message, records


def adverse_message(before: str, after: str) -> str:
    return message(before, after, result="FAIL").replace(
        "no defects identified", "major unresolved defect in a.c",
    )


def assert_rejected_or_not_pass(review_manifest, semantic):
    try:
        actual = records.build_review_record_coverage(review_manifest, semantic)
    except records.ReviewRecordError:
        return
    assert actual["status"] in {"GAP", "UNKNOWN"}
    assert actual["gaps"]


def reconciled_history(history):
    repo, before, _first, second = history
    rejected = commit(repo, adverse_message(before, second))
    corrected = commit(repo, "APP-123 correct the reviewed defect", {"a.c": "corrected\n"})
    quote = f"Resolved historical review {rejected}: verified correction and closure evidence."
    carrier = commit(repo, message(before, corrected) + "\n\n" + quote)
    semantic = interpretation(repo, before, carrier, carrier, corrected)
    semantic["records"][0].update({
        "resolved_record_shas": [rejected],
        "closure_quote": quote,
    })
    return repo, before, carrier, rejected, semantic


def test_later_clean_pass_cannot_erase_historical_adverse_assertion(history):
    repo, before, _first, second = history
    commit(repo, adverse_message(before, second))
    carrier = commit(repo, message(before, second))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] in {"GAP", "UNKNOWN"}
    assert actual["gaps"]
    assert any(item["check_id"] == "G05" and item["status"] != "PASS" for item in actual["checks"])


def test_explicit_verbatim_closure_can_resolve_ancestor_adverse_review(history):
    repo, before, carrier, _rejected, semantic = reconciled_history(history)
    actual = records.build_review_record_coverage(manifest(repo, before, carrier), semantic)
    assert actual["status"] == "PASS"
    assert actual["gaps"] == []
    assert all(item["status"] == "PASS" for item in actual["checks"])


def test_invented_closure_quote_cannot_resolve_adverse_review(history):
    repo, before, carrier, _rejected, semantic = reconciled_history(history)
    semantic["records"][0]["closure_quote"] += " Fabricated evidence."
    assert_rejected_or_not_pass(manifest(repo, before, carrier), semantic)


def test_closure_quote_must_bind_the_resolved_commit_sha(history):
    repo, before, carrier, _rejected, semantic = reconciled_history(history)
    semantic["records"][0]["closure_quote"] = "verified correction and closure evidence."
    assert_rejected_or_not_pass(manifest(repo, before, carrier), semantic)


def test_nonancestor_record_cannot_be_resolved_by_sibling_branch_carrier(history):
    repo, before, _first, second = history
    rejected = commit(repo, adverse_message(before, second))
    git(repo, "switch", "--detach", second)
    quote = f"Resolved historical review {rejected}: verified correction and closure evidence."
    carrier = commit(repo, message(before, second) + "\n\n" + quote)
    git(repo, "merge", "--no-ff", "--no-edit", rejected)
    after = git(repo, "rev-parse", "HEAD")
    semantic = interpretation(repo, before, after, carrier, second)
    semantic["records"][0].update({"resolved_record_shas": [rejected], "closure_quote": quote})
    assert_rejected_or_not_pass(manifest(repo, before, after), semantic)


def test_partial_scope_cannot_claim_complete_historical_reconciliation(history):
    repo, before, carrier, _rejected, semantic = reconciled_history(history)
    partial = copy.deepcopy(semantic)
    partial["records"][0]["covered_paths"] = ["a.c"]
    # A separate record supplies all other code coverage, isolating the closure
    # requirement from a straightforward missing-file coverage failure.
    second_carrier = commit(repo, message(before, carrier, scope="b.c"))
    partial["after_sha"] = second_carrier
    assert_rejected_or_not_pass(manifest(repo, before, second_carrier), partial)


@pytest.mark.parametrize("verification", ["UNKNOWN", "CONFLICT"])
def test_semantic_adverse_record_is_not_erased_when_verification_unresolved(history, verification):
    repo, before, _first, second = history
    rejected = commit(repo, adverse_message(before, second))
    carrier = commit(repo, message(before, second))
    semantic = interpretation(repo, before, carrier, rejected, second)
    semantic["records"][0].update({
        "result": "FAIL", "findings_summary": "Major unresolved defect in a.c",
        "verification_status": verification,
    })
    assert_rejected_or_not_pass(manifest(repo, before, carrier), semantic)


@pytest.mark.parametrize("old_message", [
    "Code Review: rejected; diagnostics does not meet requirements.",
    "代码评审：存在问题，需要整改。",
])
def test_uninterpreted_adverse_wording_is_not_treated_as_draft(history, old_message):
    repo, before, _first, second = history
    commit(repo, old_message)
    carrier = commit(repo, message(before, second))
    actual = records.build_review_record_coverage(manifest(repo, before, carrier))
    assert actual["status"] in {"GAP", "UNKNOWN"}
    assert actual["gaps"]
