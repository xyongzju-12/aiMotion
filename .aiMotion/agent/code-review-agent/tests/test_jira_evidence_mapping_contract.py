"""Focused tests for Jira evidence provenance and review-derived functional mapping."""

from __future__ import annotations

import copy
import importlib
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

collector: ModuleType = importlib.import_module("collect_jira_requirements")
evidence: ModuleType = importlib.import_module("create_review_evidence")
extractor: ModuleType = importlib.import_module("extract_commit_jira_refs")

BEFORE_SHA = "a" * 40
AFTER_SHA = "b" * 40
JIRA_KEYS = ["MLXM1X-9716", "MLXM1X-9717"]
JIRA_URL = "https://jira.se.com"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def run_test_git(repository: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(result.stdout)
    return result.stdout.strip()


def issue_record(key: str, summary: str, comment_bodies: list[str] | None = None) -> dict[str, Any]:
    bodies = comment_bodies or []
    comments = [
        {
            "id": str(10000 + index),
            "author": {"displayName": "Reviewer"},
            "created": f"2026-09-{index + 1:02d}T10:00:00+00:00",
            "body": body,
        }
        for index, body in enumerate(bodies)
    ]
    return {
        "issue": {
            "key": key,
            "fields": {
                "summary": summary,
                "description": f"Evidence for {summary}",
                "comment": {"comments": comments, "total": len(comments)},
                "attachment": [],
            },
        },
        "completeness": {
            "issue_fields": {
                "status": "COMPLETE",
                "requested_fields": "*all",
                "field_names": ["attachment", "comment", "description", "summary"],
            },
            "comments": {
                "status": "COMPLETE",
                "total_reported": len(comments),
                "items_collected": len(comments),
                "pagination_complete": True,
            },
            "attachments": {
                "status": "COMPLETE",
                "total_reported": 0,
                "items_collected": 0,
                "listing_complete": True,
            },
        },
    }


def mcp_export(records: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "source": "jira-mcp",
        "exported_at_utc": "2026-09-02T00:00:00Z",
        "jira_base_url": JIRA_URL,
        "source_request_id": "mapping-contract-fixture-request",
        "issues": records,
    }


def review_and_index(tmp_path: Path) -> tuple[dict[str, Any], dict[str, Any], Path]:
    repository = tmp_path / "repository"
    review_root = tmp_path / "review"
    review_input = review_root / "review_input"
    repository.mkdir()
    review_input.mkdir(parents=True)
    run_test_git(repository, "init", "--quiet")
    run_test_git(repository, "config", "user.name", "Mapping Fixture")
    run_test_git(repository, "config", "user.email", "mapping@example.invalid")
    run_test_git(repository, "config", "commit.gpgSign", "false")
    source = repository / "mapping.txt"
    source.write_text("baseline\n", encoding="utf-8")
    run_test_git(repository, "add", "mapping.txt")
    run_test_git(repository, "commit", "--quiet", "-m", "Baseline")
    before_sha = run_test_git(repository, "rev-parse", "HEAD")
    source.write_text("baseline\nfirst\n", encoding="utf-8")
    run_test_git(repository, "add", "mapping.txt")
    run_test_git(repository, "commit", "--quiet", "-m", f"Implement {JIRA_KEYS[0]}")
    source.write_text("baseline\nfirst\nformat\n", encoding="utf-8")
    run_test_git(repository, "add", "mapping.txt")
    run_test_git(repository, "commit", "--quiet", "-m", "Formatting follow-up")
    source.write_text("baseline\nfirst\nformat\nsecond\n", encoding="utf-8")
    run_test_git(repository, "add", "mapping.txt")
    run_test_git(repository, "commit", "--quiet", "-m", f"Complete {JIRA_KEYS[1]}")
    after_sha = run_test_git(repository, "rev-parse", "HEAD")
    review = {
        "metadata": {"repository": "LXM18H"},
        "repository": repository,
        "review_root": review_root,
        "before_sha": before_sha,
        "after_sha": after_sha,
    }
    index = extractor.extract_index({
        "repository": "LXM18H",
        "repository_path": str(repository),
        "review_root": str(review_root),
        "before_sha": before_sha,
        "after_sha": after_sha,
    })
    index_path = review_input / "commit-jira-index.json"
    write_json(index_path, index)
    return review, index, index_path


def test_mcp_export_requires_completeness_envelope(tmp_path: Path) -> None:
    legacy_path = tmp_path / "legacy.json"
    write_json(legacy_path, [issue_record(JIRA_KEYS[0], "Legacy")["issue"]])

    with pytest.raises(collector.RequirementsError, match="legacy bare issue"):
        collector.load_mcp_export(legacy_path, [JIRA_KEYS[0]], JIRA_URL)


def test_mcp_export_requires_source_request_id(tmp_path: Path) -> None:
    export = mcp_export([issue_record(JIRA_KEYS[0], "Provenance")])
    del export["source_request_id"]
    export_path = tmp_path / "mcp.json"
    write_json(export_path, export)

    with pytest.raises(collector.RequirementsError, match="source_request_id is required"):
        collector.load_mcp_export(export_path, [JIRA_KEYS[0]], JIRA_URL)


def test_mcp_export_rejects_declared_comment_count_mismatch(tmp_path: Path) -> None:
    record = issue_record(JIRA_KEYS[0], "Mismatch", ["one comment"])
    record["completeness"]["comments"]["items_collected"] = 2
    export_path = tmp_path / "mcp.json"
    write_json(export_path, mcp_export([record]))

    with pytest.raises(collector.RequirementsError, match="completeness count mismatch"):
        collector.load_mcp_export(export_path, [JIRA_KEYS[0]], JIRA_URL)


def test_mcp_export_rejects_inexact_issue_field_inventory(tmp_path: Path) -> None:
    record = issue_record(JIRA_KEYS[0], "Inventory")
    record["completeness"]["issue_fields"]["field_names"].remove("summary")
    export_path = tmp_path / "mcp.json"
    write_json(export_path, mcp_export([record]))

    with pytest.raises(collector.RequirementsError, match="inventory"):
        collector.load_mcp_export(export_path, [JIRA_KEYS[0]], JIRA_URL)


def test_mcp_export_rejects_empty_issue_fields(tmp_path: Path) -> None:
    record = issue_record(JIRA_KEYS[0], "Empty fields")
    record["issue"]["fields"] = {}
    record["completeness"]["issue_fields"]["field_names"] = []
    export_path = tmp_path / "mcp.json"
    write_json(export_path, mcp_export([record]))

    with pytest.raises(collector.RequirementsError, match="empty fields"):
        collector.load_mcp_export(export_path, [JIRA_KEYS[0]], JIRA_URL)


def test_mcp_export_rejects_missing_comment_id(tmp_path: Path) -> None:
    record = issue_record(JIRA_KEYS[0], "Missing provenance", ["context"])
    del record["issue"]["fields"]["comment"]["comments"][0]["id"]
    export_path = tmp_path / "mcp.json"
    write_json(export_path, mcp_export([record]))

    with pytest.raises(collector.RequirementsError, match="no valid id"):
        collector.load_mcp_export(export_path, [JIRA_KEYS[0]], JIRA_URL)


def test_collect_preserves_multiple_jira_and_non_authoritative_context(tmp_path: Path) -> None:
    review, index, index_path = review_and_index(tmp_path)
    export_path = tmp_path / "mcp.json"
    write_json(
        export_path,
        mcp_export(
            [
                issue_record(JIRA_KEYS[0], "Channel inhibit", ["Design discussion only"]),
                issue_record(JIRA_KEYS[1], "Diagnostic reporting"),
            ]
        ),
    )

    manifest = collector.collect(
        review,
        index,
        index_path,
        export_path,
        None,
        JIRA_URL,
        "",
    )

    assert manifest["jira_keys"] == JIRA_KEYS
    assert [item["key"] for item in manifest["issues"]] == JIRA_KEYS
    assert manifest["collection_assurance"] == "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED"
    assert manifest["commits_without_jira_keys"] == index["commits_without_jira_keys"]
    assert manifest["evidence_policy"]["comments"] == "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE"
    assert manifest["evidence_policy"]["functional_mapping"] == "DEFERRED_TO_REVIEW_REASONING"
    assert all(item["source_completeness"]["comments"]["pagination_complete"] for item in manifest["issues"])
    markdown = (review["review_root"] / "review_input" / f"{JIRA_KEYS[0]}.md").read_text(encoding="utf-8")
    assert "contextual and non-authoritative by default" in markdown
    assert "An unmapped group is a review result" in markdown


def test_commit_index_allows_commits_without_jira_when_range_has_keys(tmp_path: Path) -> None:
    review, _, index_path = review_and_index(tmp_path)

    loaded = collector.load_commit_index(index_path, review)

    assert loaded["jira_keys"] == JIRA_KEYS
    assert len(loaded["commits_without_jira_keys"]) == 1


def test_functional_map_template_contains_no_guessed_groups() -> None:
    metadata = {
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
    }
    changed_files = [
        {"new_path": "src/control.cpp", "old_path": None},
        {"new_path": "tests/control_test.cpp", "old_path": None},
    ]
    jira_facts = {"status": "READY", "jira_keys": JIRA_KEYS}

    mapping = evidence.build_functional_jira_map_template(metadata, changed_files, jira_facts)

    assert mapping["status"] == "PENDING_REVIEW_DERIVATION"
    assert mapping["groups"] == []
    assert mapping["allowed_jira_keys"] == JIRA_KEYS
    assert {item["path"] for item in mapping["file_coverage"]} == {
        "src/control.cpp",
        "tests/control_test.cpp",
    }
    assert all(item["status"] == "PENDING" for item in mapping["file_coverage"])


def ready_mapping() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "status": "READY",
        "generated_at_utc": "2026-09-02T00:00:00Z",
        "derived_at_utc": "2026-09-02T00:01:00Z",
        "derived_by": "code-review-agent",
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "derivation_stage": "BEFORE_SPECIALIST_DISPATCH",
        "source_artifacts": [
            "diff.patch",
            "changed-files.json",
            "facts/symbols.json",
            "facts/jira-requirements.json",
            "jira-requirements/",
        ],
        "allowed_jira_keys": JIRA_KEYS,
        "derivation_rules": ["Use code and evidence."],
        "groups": [
            {
                "functional_group": {
                    "id": "FG-CONTROL",
                    "name": "Control inhibit",
                    "description": "Coordinates channel validation and output inhibition.",
                },
                "mapping_status": "MAPPED",
                "code_scope": {
                    "files": ["src/control.cpp"],
                    "symbols": ["Control::update"],
                    "logic_summary": "Invalid channels keep the output inhibited.",
                    "evidence": [
                        {
                            "artifact": "diff.patch",
                            "locator": "src/control.cpp:42",
                            "detail": "The changed branch implements the inhibit transition.",
                        }
                    ],
                },
                "jira_links": [
                    {
                        "key": JIRA_KEYS[0],
                        "relationship": "IMPLEMENTS",
                        "authority": "ISSUE_FIELD",
                        "citation": {
                            "artifact": f"jira-requirements/{JIRA_KEYS[0]}.md",
                            "locator": "Description (Verbatim)",
                            "detail": "The issue describes the channel validity behavior.",
                        },
                    }
                ],
                "rationale": "The code transition and Jira behavior describe the same functional outcome.",
                "confidence": {
                    "level": "HIGH",
                    "basis": "Direct behavioral correspondence in the diff and issue description.",
                    "limitations": [],
                },
            },
            {
                "functional_group": {
                    "id": "FG-BUILD",
                    "name": "Build registration",
                    "description": "Registers the modified source in the product build.",
                },
                "mapping_status": "UNMAPPED",
                "code_scope": {
                    "files": ["project.ewp"],
                    "symbols": [],
                    "logic_summary": "Adds the source file to the build graph.",
                    "evidence": [
                        {
                            "artifact": "diff.patch",
                            "locator": "project.ewp",
                            "detail": "The project file registration changed.",
                        }
                    ],
                },
                "jira_links": [],
                "rationale": "No Jira evidence explicitly or inferentially covers build registration.",
                "confidence": {
                    "level": "MEDIUM",
                    "basis": "Both Jira issues were examined and neither discusses build integration.",
                    "limitations": ["The project may use an external build-governance requirement."],
                },
            },
        ],
        "file_coverage": [
            {
                "path": "src/control.cpp",
                "status": "GROUPED",
                "group_ids": ["FG-CONTROL"],
                "rationale": "Primary implementation file.",
            },
            {
                "path": "project.ewp",
                "status": "GROUPED",
                "group_ids": ["FG-BUILD"],
                "rationale": "Supporting build integration group.",
            },
        ],
        "blocking_reasons": [],
    }


def test_ready_functional_map_allows_explicit_unmapped_group() -> None:
    evidence.validate_functional_jira_map(ready_mapping())


def test_unmapped_group_must_not_contain_a_guessed_jira_link() -> None:
    mapping = copy.deepcopy(ready_mapping())
    mapping["groups"][1]["jira_links"] = copy.deepcopy(mapping["groups"][0]["jira_links"])

    with pytest.raises(evidence.EvidenceError, match="too many items"):
        evidence.validate_functional_jira_map(mapping)


def test_functional_map_is_blocked_without_jira_evidence() -> None:
    mapping = evidence.build_functional_jira_map_template(
        {"repository": "LXM18H", "before_sha": BEFORE_SHA, "after_sha": AFTER_SHA},
        [{"new_path": "src/control.cpp", "old_path": None}],
        {"status": "BLOCKED", "jira_keys": []},
    )

    assert mapping["status"] == "BLOCKED"
    assert mapping["blocking_reasons"]