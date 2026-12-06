"""Contract tests for the SHA-bound Jira review enrichment workflow."""

from __future__ import annotations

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
extractor: ModuleType = importlib.import_module("extract_commit_jira_refs")
findings: ModuleType = importlib.import_module("validate_review_findings")

BEFORE_SHA = "a" * 40
AFTER_SHA = "b" * 40
INTERMEDIATE_SHA = "c" * 40
JIRA_KEY = "MLXM1X-9716"
OTHER_JIRA_KEY = "MLXM1X-9717"
DIMENSIONS = (
    "requirements",
    "design-and-logic",
    "architecture",
    "standards",
    "tests",
    "safety-routing",
)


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
        raise AssertionError(
            f"git {' '.join(arguments)} failed with exit code {result.returncode}: {result.stdout}"
        )
    return result.stdout.strip()


def build_review_fixture(tmp_path: Path) -> dict[str, Any]:
    review_root = tmp_path / "review"
    repository = tmp_path / "source"
    review_root.mkdir()
    repository.mkdir()
    run_test_git(repository, "init", "--quiet")
    run_test_git(repository, "config", "user.name", "Review Fixture")
    run_test_git(repository, "config", "user.email", "review@example.invalid")
    run_test_git(repository, "config", "commit.gpgSign", "false")
    source_file = repository / "fixture.txt"
    source_file.write_text("baseline\n", encoding="utf-8")
    run_test_git(repository, "add", "fixture.txt")
    run_test_git(repository, "commit", "--quiet", "-m", "Baseline")
    before_sha = run_test_git(repository, "rev-parse", "HEAD")
    source_file.write_text("baseline\nimplementation\n", encoding="utf-8")
    run_test_git(repository, "add", "fixture.txt")
    run_test_git(repository, "commit", "--quiet", "-m", f"Implement requirement # {JIRA_KEY}")
    after_sha = run_test_git(repository, "rev-parse", "HEAD")
    input_path = review_root / "review-input.json"
    review_input_dir = review_root / "review_input"
    review_input_dir.mkdir()
    metadata = {
        "schema_version": "1.0",
        "status": "READY_FOR_REVIEW",
        "repository": "LXM18H",
        "repository_path": str(repository),
        "review_root": str(review_root),
        "before_sha": before_sha,
        "after_sha": after_sha,
        "comparison": {
            "direction": "before_to_after",
            "mode": "linear_range",
            "commit_range": f"{before_sha}..{after_sha}",
            "ancestry_verified": True,
            "changed_file_count": 1,
            "diff_stat": "fixture",
        },
    }
    write_json(input_path, metadata)
    index_path = review_input_dir / "commit-jira-index.json"
    index = extractor.extract_index(metadata)
    write_json(index_path, index)
    issue_export_path = tmp_path / "mcp-issues.json"
    attachment_dir = tmp_path / "mcp-attachments"
    attachment_dir.mkdir()
    (attachment_dir / "acceptance.txt").write_text(
        "The output shall remain inhibited until both channels are valid.",
        encoding="utf-8",
    )
    binary_content = bytes(range(256))
    (attachment_dir / "trace.bin").write_bytes(binary_content)
    issue = {
        "key": JIRA_KEY,
        "fields": {
            "summary": "Diagnostic inhibit behavior",
            "description": "Preserve the diagnostic contract.",
            "issuetype": {"name": "Story"},
            "status": {"name": "Open"},
            "acceptance_criteria": "Both channel diagnostics must be recorded.",
            "comment": {
                "comments": [
                    {
                        "id": "10001",
                        "author": {"displayName": "Requirement Owner"},
                        "created": "2026-09-01T10:00:00.000+0000",
                        "body": "Include the diagnostic evidence in review.",
                    }
                ],
                "total": 1,
            },
            "attachment": [
                {
                    "id": "att-text",
                    "filename": "acceptance.txt",
                    "mimeType": "text/plain",
                    "local_path": "acceptance.txt",
                },
                {
                    "id": "att-binary",
                    "filename": "trace.bin",
                    "mimeType": "application/octet-stream",
                    "local_path": "trace.bin",
                },
            ],
        },
    }
    write_json(
        issue_export_path,
        {
            "schema_version": "1.0",
            "source": "jira-mcp",
            "exported_at_utc": "2026-09-02T00:00:00Z",
            "jira_base_url": "https://jira.se.com",
            "source_request_id": "review-contract-fixture-request",
            "issues": [
                {
                    "issue": issue,
                    "completeness": {
                        "issue_fields": {
                            "status": "COMPLETE",
                            "requested_fields": "*all",
                            "field_names": sorted(issue["fields"]),
                        },
                        "comments": {
                            "status": "COMPLETE",
                            "total_reported": 1,
                            "items_collected": 1,
                            "pagination_complete": True,
                        },
                        "attachments": {
                            "status": "COMPLETE",
                            "total_reported": 2,
                            "items_collected": 2,
                            "listing_complete": True,
                        },
                    },
                }
            ],
        },
    )
    return {
        "review_root": review_root,
        "input_path": input_path,
        "index_path": index_path,
        "issue_export_path": issue_export_path,
        "attachment_dir": attachment_dir,
        "binary_content": binary_content,
        "review": collector.load_review_input(input_path),
        "index": collector.load_commit_index(index_path, collector.load_review_input(input_path)),
    }


def build_manifest(check_status: str = "PASS") -> dict[str, Any]:
    return {
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "safety_route": "NOT_TRIGGERED",
        "checks": [{"id": "jira_requirements", "status": check_status}],
    }


def build_plan(jira_status: str) -> dict[str, Any]:
    dimension_status = "READY" if jira_status == "READY" else "BLOCKED"
    roles = {
        "requirements": "requirements-reviewer",
        "design-and-logic": "design-and-logic-reviewer",
        "architecture": "architecture-reviewer",
        "standards": "standards-reviewer",
        "tests": "tests-reviewer",
        "safety-routing": "safety-routing-reviewer",
    }
    return {
        "dimensions": [
            {
                "id": dimension,
                "role": roles[dimension],
                "status": dimension_status,
            }
            for dimension in DIMENSIONS
        ],
        "gates": [
            {
                "id": "jira-requirements",
                "status": "PASS" if jira_status == "READY" else "BLOCKED",
            }
        ],
    }


def build_jira_facts(status: str) -> dict[str, Any]:
    if status == "BLOCKED":
        return {
            "schema_version": "1.0",
            "status": "BLOCKED",
            "repository": "LXM18H",
            "before_sha": BEFORE_SHA,
            "after_sha": AFTER_SHA,
            "jira_keys": [],
            "detail": "No complete SHA-bound Jira requirements package is available",
        }
    return {
        "schema_version": "1.0",
        "status": "READY",
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "jira_keys": [JIRA_KEY],
        "requirements": [
            {
                "key": JIRA_KEY,
                "markdown": f"jira-requirements/{JIRA_KEY}.md",
            }
        ],
        "detail": "All Jira issues, comments, attachments, and requirement Markdown files are present",
    }


def test_extract_jira_keys_deduplicates_hash_and_plain_references() -> None:
    comment = f"Fixes # {JIRA_KEY}; also {JIRA_KEY} and #{OTHER_JIRA_KEY}."

    result = extractor.extract_jira_keys(comment)

    assert result == [JIRA_KEY, OTHER_JIRA_KEY]


def test_rest_issue_collects_all_comment_pages() -> None:
    class FakeClient:
        def get_json(self, path: str) -> dict[str, Any]:
            if path == f"/issue/{JIRA_KEY}?fields=*all":
                return {"key": JIRA_KEY, "fields": {"summary": "Paged comments"}}
            if path == f"/issue/{JIRA_KEY}/comment?startAt=0&maxResults=100":
                return {
                    "comments": [{"id": "1", "created": "2026-09-01", "body": "First"}],
                    "total": 2,
                }
            if path == f"/issue/{JIRA_KEY}/comment?startAt=1&maxResults=100":
                return {
                    "comments": [{"id": "2", "created": "2026-09-02", "body": "Second"}],
                    "total": 2,
                }
            raise AssertionError(f"Unexpected Jira request: {path}")

    issue = collector.rest_issue(FakeClient(), JIRA_KEY)

    assert [item["body"] for item in collector.comments_from_issue(issue)] == ["First", "Second"]


def test_rest_issue_rejects_changed_comment_total() -> None:
    class FakeClient:
        def get_json(self, path: str) -> dict[str, Any]:
            if path == f"/issue/{JIRA_KEY}?fields=*all":
                return {"key": JIRA_KEY, "fields": {"summary": "Paged comments"}}
            if "startAt=0" in path:
                return {"comments": [{"id": "1", "body": "First"}], "total": 2}
            return {"comments": [{"id": "2", "body": "Second"}], "total": 3}

    with pytest.raises(collector.RequirementsError, match="total changed"):
        collector.rest_issue(FakeClient(), JIRA_KEY)


@pytest.mark.parametrize(
    ("comments", "total", "message"),
    [
        (["not-an-object"], 1, "non-object item"),
        ([{"id": "1"}, {"id": "2"}], 1, "exceeded its reported total"),
        ([{"id": "1"}], True, "invalid total"),
    ],
)
def test_rest_issue_rejects_invalid_comment_pages(
    comments: list[Any],
    total: Any,
    message: str,
) -> None:
    class FakeClient:
        def get_json(self, path: str) -> dict[str, Any]:
            if path == f"/issue/{JIRA_KEY}?fields=*all":
                return {"key": JIRA_KEY, "fields": {"summary": "Invalid page"}}
            return {"comments": comments, "total": total}

    with pytest.raises(collector.RequirementsError, match=message):
        collector.rest_issue(FakeClient(), JIRA_KEY)


def test_commit_record_preserves_multiline_comment_and_exact_sha(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    comment = f"Implement behavior {JIRA_KEY}\n\nDesign context line 1.\nDesign context line 2."
    monkeypatch.setattr(
        extractor,
        "run_git",
        lambda *_: (
            f"{AFTER_SHA}\x00Review Author\x002026-09-01T00:00:00+00:00"
            f"\x00{BEFORE_SHA}\x00{comment}\n"
        ),
    )

    result = extractor.commit_record(tmp_path, AFTER_SHA, "after", True)

    assert result["sha"] == AFTER_SHA
    assert result["comment"] == comment
    assert result["subject"] == f"Implement behavior {JIRA_KEY}"
    assert result["jira_keys"] == [JIRA_KEY]
    assert result["in_review_range"] is True
    assert result["jira_required"] is False


def test_extract_index_reads_every_commit_in_verified_linear_range(tmp_path: Path) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    run_test_git(repository, "init", "--quiet")
    run_test_git(repository, "config", "user.name", "Review Test")
    run_test_git(repository, "config", "user.email", "review@example.invalid")
    run_test_git(repository, "config", "commit.gpgSign", "false")

    source = repository / "review.txt"
    source.write_text("baseline\n", encoding="utf-8")
    run_test_git(repository, "add", "review.txt")
    run_test_git(repository, "commit", "--quiet", "-m", f"Baseline {OTHER_JIRA_KEY}")
    before_sha = run_test_git(repository, "rev-parse", "HEAD")

    source.write_text("baseline\ncontext\n", encoding="utf-8")
    run_test_git(repository, "add", "review.txt")
    run_test_git(repository, "commit", "--quiet", "-m", "Add review context")
    context_sha = run_test_git(repository, "rev-parse", "HEAD")

    source.write_text("baseline\ncontext\nimplementation\n", encoding="utf-8")
    run_test_git(repository, "add", "review.txt")
    run_test_git(
        repository,
        "commit",
        "--quiet",
        "-m",
        f"Implement {JIRA_KEY}",
        "-m",
        "Preserve the complete design rationale for reviewers.",
    )
    after_sha = run_test_git(repository, "rev-parse", "HEAD")

    result = extractor.extract_index(
        {
            "repository_path": str(repository),
            "review_root": str(tmp_path),
            "repository": "LXM18H",
            "before_sha": before_sha,
            "after_sha": after_sha,
        }
    )

    assert result["ancestor_verified"] is True
    assert result["range_commits"] == [context_sha, after_sha]
    assert result["jira_keys"] == [JIRA_KEY]
    assert result["baseline_jira_keys"] == [OTHER_JIRA_KEY]
    assert result["status"] == "READY_FOR_JIRA"
    assert result["commits_without_jira_keys"][0]["sha"] == context_sha
    after_record = next(record for record in result["commits"] if record["sha"] == after_sha)
    assert after_record["comment"] == (
        f"Implement {JIRA_KEY}\n\nPreserve the complete design rationale for reviewers."
    )


def test_extract_index_warns_when_an_intermediate_commit_has_no_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metadata = {
        "repository_path": str(tmp_path),
        "review_root": str(tmp_path),
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
    }
    monkeypatch.setattr(extractor, "is_ancestor", lambda *_: True)
    monkeypatch.setattr(extractor, "range_shas", lambda *_: [INTERMEDIATE_SHA, AFTER_SHA])

    def fake_commit_record(
        _repository: Path,
        sha: str,
        role: str,
        in_review_range: bool,
    ) -> dict[str, Any]:
        return {
            "sha": sha,
            "role": role,
            "in_review_range": in_review_range,
            "jira_required": False,
            "author": "test",
            "authored_at": "2026-09-01T00:00:00+00:00",
            "parents": [],
            "subject": "test commit",
            "comment": "",
            "jira_keys": (
                [JIRA_KEY]
                if sha == AFTER_SHA
                else [OTHER_JIRA_KEY]
                if sha == BEFORE_SHA
                else []
            ),
        }

    monkeypatch.setattr(extractor, "commit_record", fake_commit_record)

    result = extractor.extract_index(metadata)

    assert result["comparison_mode"] == "linear_range"
    assert result["jira_link_policy"] == "range_has_jira"
    assert result["ancestor_verified"] is True
    assert result["range_commits"] == [INTERMEDIATE_SHA, AFTER_SHA]
    assert result["status"] == "READY_FOR_JIRA"
    assert result["jira_keys"] == [JIRA_KEY]
    assert result["baseline_jira_keys"] == [OTHER_JIRA_KEY]
    assert result["missing_jira_commits"] == []
    assert result["commits_without_jira_keys"] == [
        {"sha": INTERMEDIATE_SHA, "role": "intermediate", "subject": "test commit"}
    ]
    assert result["warnings"][0]["commit_sha"] == INTERMEDIATE_SHA


def test_extract_index_blocks_when_range_has_no_jira_key(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metadata = {
        "repository_path": str(tmp_path),
        "review_root": str(tmp_path),
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
    }
    monkeypatch.setattr(extractor, "is_ancestor", lambda *_: True)
    monkeypatch.setattr(extractor, "range_shas", lambda *_: [AFTER_SHA])
    monkeypatch.setattr(
        extractor,
        "commit_record",
        lambda _repository, sha, role, in_review_range: {
            "sha": sha,
            "role": role,
            "in_review_range": in_review_range,
            "jira_required": False,
            "author": "test",
            "authored_at": "2026-09-01T00:00:00+00:00",
            "parents": [],
            "subject": "commit without Jira",
            "comment": "commit without Jira",
            "jira_keys": [],
        },
    )

    result = extractor.extract_index(metadata)

    assert result["ancestor_verified"] is True
    assert result["status"] == "BLOCKED"
    assert result["jira_keys"] == []
    assert result["commits_without_jira_keys"][0]["sha"] == AFTER_SHA
    assert "at least one Jira key is required" in result["status_detail"]


def test_extract_index_blocks_before_reading_range_when_before_is_not_ancestor(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metadata = {
        "repository_path": str(tmp_path),
        "review_root": str(tmp_path),
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
    }
    monkeypatch.setattr(extractor, "is_ancestor", lambda *_: False)

    def unexpected_range_read(*_args: Any) -> list[str]:
        raise AssertionError("range must not be read for divergent snapshots")

    monkeypatch.setattr(extractor, "range_shas", unexpected_range_read)

    result = extractor.extract_index(metadata)

    assert result["comparison_mode"] == "linear_range"
    assert result["ancestor_verified"] is False
    assert result["status"] == "BLOCKED"
    assert result["range_commits"] == []
    assert result["commits"] == []
    assert "is not an ancestor" in result["status_detail"]


def test_extractor_reuses_semantically_identical_index_without_changing_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    review_root = tmp_path / "review"
    review_input_dir = review_root / "review_input"
    review_input_dir.mkdir(parents=True)
    input_path = review_root / "review-input.json"
    input_path.write_text("{}\n", encoding="utf-8")
    output_path = review_input_dir / "commit-jira-index.json"
    existing = {
        "generated_at_utc": "2026-09-03T00:00:00Z",
        "repository": "LXM18H",
        "status": "READY_FOR_JIRA",
        "jira_keys": [JIRA_KEY],
    }
    candidate = dict(existing)
    candidate["generated_at_utc"] = "2026-09-03T01:00:00Z"
    extractor.atomic_write_json(output_path, existing)
    original_bytes = output_path.read_bytes()

    monkeypatch.setattr(
        extractor,
        "load_review_input",
        lambda _path: {"review_root": str(review_root)},
    )
    monkeypatch.setattr(extractor, "extract_index", lambda _metadata: candidate)

    assert extractor.main(["--review-input", str(input_path)]) == 0
    assert output_path.read_bytes() == original_bytes
    assert json.loads(output_path.read_text(encoding="utf-8")) == existing


def test_collect_writes_markdown_with_comments_and_attachment_sections(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)

    manifest = collector.collect(
        fixture["review"],
        fixture["index"],
        fixture["index_path"],
        fixture["issue_export_path"],
        fixture["attachment_dir"],
        "https://jira.se.com",
        "",
    )

    output = fixture["review_root"] / "review_input"
    markdown = output / f"{JIRA_KEY}.md"
    content = markdown.read_text(encoding="utf-8")

    assert manifest["status"] == "READY_FOR_REVIEW_REQUIREMENTS"
    assert markdown.is_file()
    assert "## Comments (Verbatim, Chronological)" in content
    assert "### Comment 1 - ID 10001" in content
    assert "Jira comment ID: `10001`" in content
    assert "Include the diagnostic evidence in review." in content
    assert "## Explicit Acceptance Criteria" in content
    assert "## Attachments" in content
    copied_index = output / "commit-jira-index.json"
    assert manifest["source_index_sha256"] == collector.sha256_bytes(copied_index.read_bytes())
    assert manifest["source_export_sha256"] == collector.sha256_bytes(
        fixture["issue_export_path"].read_bytes()
    )
    assert manifest["source_export"]["source_export_sha256"] == manifest["source_export_sha256"]
    assert manifest["source_export"]["source_request_id"] == "review-contract-fixture-request"
    text_attachment = next(
        item for item in manifest["issues"][0]["attachments"]
        if item["filename"] == "acceptance.txt"
    )
    extracted_path = output / text_attachment["extracted_text_path"]
    assert text_attachment["extracted_text_sha256"] == collector.sha256_bytes(
        extracted_path.read_bytes()
    )


def test_collect_preserves_binary_attachment_bytes(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)

    collector.collect(
        fixture["review"],
        fixture["index"],
        fixture["index_path"],
        fixture["issue_export_path"],
        fixture["attachment_dir"],
        "https://jira.se.com",
        "",
    )

    binary_path = (
        fixture["review_root"]
        / "review_input"
        / "attachments"
        / JIRA_KEY
        / "trace.bin"
    )

    assert binary_path.read_bytes() == fixture["binary_content"]


def test_collect_rejects_missing_mcp_issue_without_replacing_input(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)
    empty_export = tmp_path / "empty-mcp.json"
    write_json(empty_export, [])

    with pytest.raises(collector.RequirementsError, match=f"has no Jira issue {JIRA_KEY}"):
        collector.collect(
            fixture["review"],
            fixture["index"],
            fixture["index_path"],
            empty_export,
            fixture["attachment_dir"],
            "https://jira.se.com",
            "",
        )

    assert (fixture["review_root"] / "review_input" / "commit-jira-index.json").is_file()
    assert not (fixture["review_root"] / "review_input" / "jira-manifest.json").exists()


def test_collect_blocks_without_mcp_export_or_token(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)

    with pytest.raises(collector.RequirementsError, match="JIRA_PERSONAL_TOKEN is not set"):
        collector.collect(
            fixture["review"],
            fixture["index"],
            fixture["index_path"],
            None,
            None,
            "https://jira.se.com",
            "",
        )


def test_attachment_path_traversal_is_rejected(tmp_path: Path) -> None:
    attachment_dir = tmp_path / "attachments"
    attachment_dir.mkdir()
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"outside")

    with pytest.raises(collector.RequirementsError, match="escapes"):
        collector.read_attachment_bytes(
            {"local_path": "..\\outside.bin"},
            None,
            attachment_dir,
        )


def test_stale_commit_index_sha_is_rejected(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)
    stale_index = dict(fixture["index"])
    stale_index["before_sha"] = "d" * 40
    stale_path = tmp_path / "stale-index.json"
    write_json(stale_path, stale_index)

    with pytest.raises(collector.RequirementsError, match="before_sha does not match"):
        collector.load_commit_index(stale_path, fixture["review"])


def test_commit_index_rejects_tampered_full_commit_message(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)
    tampered_index = json.loads(json.dumps(fixture["index"]))
    tampered_index["commits"][-1]["comment"] += "\nForged context"
    tampered_path = fixture["review_root"] / "tampered-message.json"
    write_json(tampered_path, tampered_index)

    with pytest.raises(collector.RequirementsError, match="comment does not match Git"):
        collector.load_commit_index(tampered_path, fixture["review"])


def test_commit_index_rejects_tampered_range_order(tmp_path: Path) -> None:
    fixture = build_review_fixture(tmp_path)
    tampered_index = json.loads(json.dumps(fixture["index"]))
    tampered_index["range_commits"] = list(reversed(tampered_index["range_commits"])) + [
        fixture["review"]["before_sha"]
    ]
    tampered_path = fixture["review_root"] / "tampered-range.json"
    write_json(tampered_path, tampered_index)

    with pytest.raises(collector.RequirementsError, match="range_commits does not match"):
        collector.load_commit_index(tampered_path, fixture["review"])


def test_ready_jira_fact_rejects_missing_markdown(tmp_path: Path) -> None:
    evidence_root = tmp_path / "evidence"
    (evidence_root / "facts").mkdir(parents=True)
    (evidence_root / "jira-requirements").mkdir()
    jira_facts = build_jira_facts("READY")
    write_json(evidence_root / "facts" / "jira-requirements.json", jira_facts)
    write_json(
        evidence_root / "jira-requirements" / "jira-manifest.json",
        {
            "schema_version": "1.0",
            "repository": "LXM18H",
            "before_sha": BEFORE_SHA,
            "after_sha": AFTER_SHA,
            "status": "READY_FOR_REVIEW_REQUIREMENTS",
            "jira_keys": [JIRA_KEY],
            "issues": [{"key": JIRA_KEY}],
        },
    )

    with pytest.raises(findings.FindingsError, match="Markdown is missing"):
        findings.jira_requirements_fact(
            evidence_root,
            build_manifest(),
            build_plan("READY"),
        )


def test_requirements_complete_is_rejected_when_jira_is_blocked(tmp_path: Path) -> None:
    evidence_root = tmp_path / "evidence"
    findings_root = evidence_root / "findings"
    findings_root.mkdir(parents=True)
    write_json(
        findings_root / "requirements.json",
        {
            "schema_version": "1.0",
            "review_dimension": "requirements",
            "specialist": "requirements-reviewer",
            "evidence_manifest": "evidence-manifest.json",
            "repository": "LXM18H",
            "before_sha": BEFORE_SHA,
            "after_sha": AFTER_SHA,
            "status": "COMPLETE",
            "findings": [],
        },
    )

    with pytest.raises(findings.FindingsError, match="must be BLOCKED"):
        findings.validate_specialists(
            evidence_root,
            build_manifest("BLOCKED"),
            build_plan("BLOCKED"),
            {"status": "NOT_TRIGGERED"},
            build_jira_facts("BLOCKED"),
            set(),
        )


def test_ready_requirements_finding_requires_a_jira_citation(tmp_path: Path) -> None:
    evidence_root = tmp_path / "evidence"
    markdown_path = evidence_root / "jira-requirements" / f"{JIRA_KEY}.md"
    markdown_path.parent.mkdir(parents=True)
    markdown_path.write_text("## Explicit Acceptance Criteria\n", encoding="utf-8")
    result = {
        "review_dimension": "requirements",
        "findings": [
            {
                "id": "REQ-1",
                "evidence": [
                    {
                        "source": "diff.patch",
                        "detail": "The behavior changed.",
                        "authority": "CODE",
                    }
                ],
            }
        ],
    }

    with pytest.raises(findings.FindingsError, match="must cite a Jira key"):
        findings.validate_finding_jira_citations(
            result,
            evidence_root,
            build_jira_facts("READY"),
        )


def test_ready_requirements_finding_accepts_a_valid_jira_citation(tmp_path: Path) -> None:
    evidence_root = tmp_path / "evidence"
    markdown_path = evidence_root / "jira-requirements" / f"{JIRA_KEY}.md"
    markdown_path.parent.mkdir(parents=True)
    markdown_path.write_text(
        "## Description (Verbatim)\n\n## Explicit Acceptance Criteria\n",
        encoding="utf-8",
    )
    result = {
        "review_dimension": "requirements",
        "findings": [
            {
                "id": "REQ-3",
                "evidence": [
                        {
                            "source": "diff.patch",
                            "detail": "The behavior changed.",
                            "authority": "ISSUE_FIELD",
                            "jira_citation": {
                            "key": JIRA_KEY,
                            "markdown": f"jira-requirements/{JIRA_KEY}.md",
                            "section": "Explicit Acceptance Criteria",
                        },
                    }
                ],
            }
        ],
    }

    findings.validate_finding_jira_citations(
        result,
        evidence_root,
        build_jira_facts("READY"),
    )


def test_invalid_jira_key_path_and_section_are_rejected(tmp_path: Path) -> None:
    evidence_root = tmp_path / "evidence"
    markdown_path = evidence_root / "jira-requirements" / f"{JIRA_KEY}.md"
    markdown_path.parent.mkdir(parents=True)
    markdown_path.write_text("## Explicit Acceptance Criteria\n", encoding="utf-8")
    finding = {"id": "REQ-2"}
    jira_facts = build_jira_facts("READY")

    with pytest.raises(findings.FindingsError, match="outside the evidence package"):
        findings.validate_jira_citation(
            {
                "key": OTHER_JIRA_KEY,
                "markdown": f"jira-requirements/{OTHER_JIRA_KEY}.md",
                "section": "Explicit Acceptance Criteria",
            },
            finding,
            evidence_root,
            jira_facts,
        )

    with pytest.raises(findings.FindingsError, match="non-canonical Markdown path"):
        findings.validate_jira_citation(
            {
                "key": JIRA_KEY,
                "markdown": "jira-requirements/other.md",
                "section": "Explicit Acceptance Criteria",
            },
            finding,
            evidence_root,
            jira_facts,
        )

    with pytest.raises(findings.FindingsError, match="missing Jira Markdown section"):
        findings.validate_jira_citation(
            {
                "key": JIRA_KEY,
                "markdown": f"jira-requirements/{JIRA_KEY}.md",
                "section": "Comments (Verbatim, Chronological)",
            },
            finding,
            evidence_root,
            jira_facts,
        )


def test_blocked_jira_citation_is_rejected(tmp_path: Path) -> None:
    result = {
        "review_dimension": "design-and-logic",
        "findings": [
            {
                "id": "LOGIC-1",
                "evidence": [
                        {
                            "source": "diff.patch",
                            "detail": "The behavior changed.",
                            "authority": "ISSUE_FIELD",
                            "jira_citation": {
                            "key": JIRA_KEY,
                            "markdown": f"jira-requirements/{JIRA_KEY}.md",
                            "section": "Explicit Acceptance Criteria",
                        },
                    }
                ],
            }
        ],
    }

    with pytest.raises(findings.FindingsError, match="Jira requirements are BLOCKED"):
        findings.validate_finding_jira_citations(
            result,
            tmp_path,
            build_jira_facts("BLOCKED"),
        )


def test_synthesis_is_blocked_when_jira_is_unavailable() -> None:
    manifest = {
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "safety_route": "NOT_TRIGGERED",
    }

    report = findings.synthesize(
        manifest,
        build_jira_facts("BLOCKED"),
        [],
        [],
        [],
    )

    assert report["overall_outcome"] == "BLOCKED"
    assert report["jira_requirements"]["status"] == "BLOCKED"


def test_commit_identity_preserves_author_and_committer(tmp_path: Path) -> None:
    repository = tmp_path / "source"
    repository.mkdir()
    run_test_git(repository, "init", "--quiet")
    run_test_git(repository, "config", "user.name", "Committer Person")
    run_test_git(repository, "config", "user.email", "committer@example.invalid")
    (repository / "item.txt").write_text("content\n", encoding="utf-8")
    run_test_git(repository, "add", "item.txt")
    run_test_git(
        repository,
        "-c",
        "user.name=Committer Person",
        "-c",
        "user.email=committer@example.invalid",
        "commit",
        "--quiet",
        "--author=Author Person <author@example.invalid>",
        "-m",
        "Identity fixture",
    )
    sha = run_test_git(repository, "rev-parse", "HEAD")

    identity = findings.evidence.commit_info(repository, sha)

    assert identity["author"] == "Author Person"
    assert identity["author_email"] == "author@example.invalid"
    assert identity["committer"] == "Committer Person"
    assert identity["committer_email"] == "committer@example.invalid"
    assert identity["committed_at"]


def test_responsible_owner_is_derived_from_related_sha_author() -> None:
    identity_by_sha = {
        AFTER_SHA: {
            "role": "after",
            "sha": AFTER_SHA,
            "author": {"name": "Change Author", "email": "author@example.invalid"},
        }
    }

    owners = findings.responsible_owners(
        {"id": "LOGIC_OWNER", "basis": "VERIFIED_CODE_DEFECT", "related_shas": [AFTER_SHA]},
        identity_by_sha,
    )

    assert owners == [
        {
            "sha": AFTER_SHA,
            "name": "Change Author",
            "email": "author@example.invalid",
            "identity_source": "GIT_AUTHOR",
        }
    ]


def test_non_inherited_finding_cannot_assign_baseline_responsibility() -> None:
    identity_by_sha = {
        BEFORE_SHA: {
            "role": "before",
            "sha": BEFORE_SHA,
            "author": {"name": "Baseline Author", "email": "baseline@example.invalid"},
        }
    }

    with pytest.raises(findings.FindingsError, match="baseline responsibility"):
        findings.responsible_owners(
            {"id": "LOGIC_BASELINE", "basis": "VERIFIED_CODE_DEFECT", "related_shas": [BEFORE_SHA]},
            identity_by_sha,
        )


def test_findings_schema_requires_related_shas(tmp_path: Path) -> None:
    result = {
        "schema_version": "1.0",
        "review_dimension": "design-and-logic",
        "specialist": "functional-logic-reviewer",
        "evidence_manifest": "evidence-manifest.json",
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "status": "COMPLETE",
        "findings": [
            {
                "id": "LOGIC_MISSING_SHA",
                "severity": "Major",
                "outcome": "FAIL",
                "title": "Missing related SHA",
                "evidence": [
                    {"source": "diff.patch", "detail": "Changed.", "authority": "CODE"}
                ],
                "impact": "Impact",
                "closure": "Closure",
                "basis": "VERIFIED_CODE_DEFECT",
                "confidence": "HIGH",
            }
        ],
    }

    with pytest.raises(findings.FindingsError, match="missing related_shas"):
        findings.validate_against_schema(
            result,
            findings.FINDINGS_SCHEMA_PATH,
            "review-findings.schema.json",
            "fixture",
        )


def test_technical_report_lists_sha_identity_and_finding_owner() -> None:
    sha_identities = [
        {
            "role": "before",
            "sha": BEFORE_SHA,
            "author": {"name": "Baseline Author", "email": "baseline@example.invalid"},
            "committer": {"name": "Baseline Committer", "email": "base-commit@example.invalid"},
            "authored_at": "2026-09-01T00:00:00Z",
            "committed_at": "2026-09-01T00:01:00Z",
            "subject": "Baseline",
        },
        {
            "role": "after",
            "sha": AFTER_SHA,
            "author": {"name": "Change Author", "email": "author@example.invalid"},
            "committer": {"name": "Change Committer", "email": "commit@example.invalid"},
            "authored_at": "2026-09-02T00:00:00Z",
            "committed_at": "2026-09-02T00:01:00Z",
            "subject": "Change",
        },
    ]
    finding = {
        "id": "LOGIC_OWNER",
        "title": "Owner appears in report",
        "severity": "Major",
        "outcome": "FAIL",
        "basis": "VERIFIED_CODE_DEFECT",
        "confidence": "HIGH",
        "related_shas": [AFTER_SHA],
        "impact": "Impact",
        "closure": "Closure",
        "evidence": [{"authority": "CODE", "source": "diff.patch", "detail": "Changed."}],
    }
    report = {
        "repository": "LXM18H",
        "commit_range": f"{BEFORE_SHA}..{AFTER_SHA}",
        "overall_outcome": "FAIL",
        "safety_route": "NOT_TRIGGERED",
        "sha_identities": sha_identities,
        "jira_requirements": {"jira_keys": [], "commits_without_jira_keys": []},
        "functional_jira_mapping": {
            "status": "READY",
            "group_count": 0,
            "unmapped_group_ids": [],
            "ambiguous_group_ids": [],
        },
        "specialists": [
            {
                "review_dimension": "design-and-logic",
                "specialist": "functional-logic-reviewer",
                "status": "COMPLETE",
                "file": "findings/logic.json",
            }
        ],
        "findings": [
            {
                "review_dimension": "design-and-logic",
                "specialist": "functional-logic-reviewer",
                "responsible_owners": findings.responsible_owners(
                    finding, {item["sha"]: item for item in sha_identities}
                ),
                "finding": finding,
            }
        ],
        "open_actions": [],
        "unknown_checks": [],
    }

    markdown = findings.render_technical_review(report)

    assert "## Review 身份" in markdown
    assert "Change Author <author@example.invalid>" in markdown
    assert "Change Committer <commit@example.invalid>" in markdown
    assert "- 责任人: Change Author <author@example.invalid>" in markdown
    assert AFTER_SHA in markdown