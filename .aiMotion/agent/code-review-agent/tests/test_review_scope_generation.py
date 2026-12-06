"""Excluded paths are omitted consistently, with an immutable auditable scope."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

from test_review_layout import git, snapshot, evidence


scope = importlib.import_module("review_scope")


@pytest.mark.parametrize("entry", scope.DEFAULT_IGNORE_ENTRIES)
def test_default_entry_is_root_relative_literal_and_case_insensitive(entry):
    defaults = scope.default_ignore_entries()
    assert scope.is_ignored(entry.swapcase(), defaults)
    assert scope.is_ignored(entry.swapcase() + "/nested/file.cpp", defaults)
    assert not scope.is_ignored(entry + "Extra/file.cpp", defaults)
    assert not scope.is_ignored("src/" + entry + "/file.cpp", defaults)


@pytest.mark.parametrize("entry", ["../src", "src/../safe", "/source", "C:/source", "\\\\server\\share", "*.cpp", "src/?.c", "src/[abc].c", ".", "src//file", "!Tools", ":(exclude)src"])
def test_invalid_policy_entries_are_rejected(entry):
    with pytest.raises(scope.ReviewScopeError):
        scope.parse_ignore_text(entry)


def test_editable_policy_supports_comments_spaces_file_paths_and_empty_override(tmp_path: Path):
    assert scope.load_ignore_entries(tmp_path) == list(scope.DEFAULT_IGNORE_ENTRIES)
    path = tmp_path / scope.IGNORE_FILE
    path.write_text("# local scope\nTest Report\nsrc/custom.txt\nTOOLS/\ntools\n", encoding="utf-8")
    assert scope.load_ignore_entries(tmp_path) == ["Test Report", "src/custom.txt", "TOOLS"]
    assert scope.is_ignored("src/custom.txt", scope.load_ignore_entries(tmp_path))
    assert not scope.is_ignored("src/custom.txt.backup", scope.load_ignore_entries(tmp_path))
    path.write_text("# intentionally review all paths\n", encoding="utf-8")
    assert scope.load_ignore_entries(tmp_path) == []
    assert scope.ignore_file_sha256(tmp_path)


@pytest.fixture
def scoped_history(tmp_path: Path):
    repo = tmp_path / "product"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.name", "Scope Fixture")
    git(repo, "config", "user.email", "scope@example.invalid")
    git(repo, "config", "commit.gpgSign", "false")
    files = {
        "src/main.cpp": "int SharedName() { return 0; }\n",
        "Tools/exit.cpp": "int moving_out_unchanged() { return 10; }\n",
        "src/enter.cpp": "int moving_in_unchanged() { return 20; }\n",
        "src/old report.cpp": "int renamed_unchanged() { return 30; }\n",
        "Tools/hidden.cpp": "int hidden() { return SharedName(); }\n",
        "ToolsExtra/visible.cpp": "int visible() { return SharedName(); }\n",
        "src/Tools/visible.cpp": "int nested() { return SharedName(); }\n",
    }
    for i, entry in enumerate(scope.DEFAULT_IGNORE_ENTRIES):
        files[entry if entry == "reference" else entry + f"/excluded-{i}.txt"] = f"before {entry}\n"
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "baseline")
    before = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "before")
    for name in files:
        if name.endswith(".txt") or name == "reference":
            (repo / name).write_text("ignored update\n", encoding="utf-8")
    (repo / "src/main.cpp").write_text("int SharedName() { return 1; }\n", encoding="utf-8")
    (repo / "Tools/exit.cpp").rename(repo / "src/exit.cpp")
    (repo / "src/enter.cpp").rename(repo / "Tools/enter.cpp")
    (repo / "src/old report.cpp").rename(repo / "src/new report.cpp")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "TEST-1 scoped changes")
    after = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "after")
    root = tmp_path / "product-review"
    config = tmp_path / "repos.json"
    config.write_text(json.dumps({"repositories": {"TEST": {
        "repository_path": str(repo), "review_root": str(root), "remote": "origin",
    }}}), encoding="utf-8")
    args = snapshot.parse_arguments(["--repository", "TEST", "--config", str(config), "--before", "before", "--after", "after"])
    return repo, root, before, after, args


def test_diff_filtering_splits_boundary_renames_and_preserves_whole_scope_renames(scoped_history):
    repo, _root, before, after, _args = scoped_history
    defaults = scope.default_ignore_entries()
    full, _, _ = evidence.build_changed_files(repo, before, after)
    filtered, _, _ = evidence.build_changed_files(repo, before, after, defaults)
    assert len(full) > len(filtered)
    by_path = {item["new_path"] or item["old_path"]: item for item in filtered}
    assert set(by_path) == {"src/main.cpp", "src/exit.cpp", "src/enter.cpp", "src/new report.cpp"}
    assert by_path["src/exit.cpp"]["status"] == "A"
    assert by_path["src/exit.cpp"]["old_path"] is None
    assert by_path["src/enter.cpp"]["status"] == "D"
    assert by_path["src/enter.cpp"]["new_path"] is None
    assert by_path["src/new report.cpp"]["status"] == "R"
    assert by_path["src/new report.cpp"]["old_path"] == "src/old report.cpp"
    assert by_path["src/new report.cpp"]["added_lines"] == 0
    assert by_path["src/exit.cpp"]["added_lines"] == 1
    assert by_path["src/enter.cpp"]["deleted_lines"] == 1


def test_package_freezes_scope_omits_ignored_patch_symbols_and_requires_regeneration(scoped_history):
    repo, root, before, after, args = scoped_history
    _, metadata = snapshot.run(args)
    assert scope.load_ignore_entries(root) == list(scope.DEFAULT_IGNORE_ENTRIES)
    output = evidence.default_output(root)
    manifest = evidence.create_package(metadata, root / "review-input.json", output, False)
    frozen = json.loads((output / "facts/review-scope.json").read_text(encoding="utf-8"))
    assert frozen["status"] == manifest["review_scope_status"] == "READY"
    assert frozen["ignore_file_sha256"] == scope.ignore_file_sha256(root)
    assert "Tools/exit.cpp" in frozen["ignored_changed_paths"]
    assert "src/exit.cpp" in frozen["reviewed_changed_paths"]
    assert "src/old report.cpp" in frozen["reviewed_changed_paths"]
    assert "facts/review-scope.json" in {item["path"] for item in manifest["artifact_digests"]}
    patch = (output / "diff.patch").read_text(encoding="utf-8")
    assert "Tools/" not in patch
    assert "ignored update" not in patch
    symbols = json.loads((output / "facts/symbols.json").read_text(encoding="utf-8"))
    references = {item["file"] for item in symbols["reference_search"]["references"]}
    assert "Tools/hidden.cpp" not in references
    assert "ToolsExtra/visible.cpp" in references
    assert "src/Tools/visible.cpp" in references
    facts = json.loads((output / "facts/git.json").read_text(encoding="utf-8"))
    assert [item["sha"] for item in facts["commits_between"]] == [after]
    final_root = Path(metadata["review_output_root"])
    reports = [final_root / name for name in (
        "technical-review.md", "review-synthesis.json", "checklist-results.md",
        "review-record-coverage.json",
    )]
    for report in reports:
        report.write_text("old PASS conclusion", encoding="utf-8")
    notes = final_root / "notes.md"
    notes.write_text("keep user notes", encoding="utf-8")
    assert evidence.create_package(metadata, root / "review-input.json", output, False) == manifest
    assert all(report.read_text(encoding="utf-8") == "old PASS conclusion" for report in reports)
    with (root / scope.IGNORE_FILE).open("a", encoding="utf-8") as handle:
        handle.write("src\n")
    with pytest.raises(evidence.EvidenceError, match="ignore policy or scope changed"):
        evidence.create_package(metadata, root / "review-input.json", output, False)
    assert all(report.exists() for report in reports)
    assert json.loads((root / "review-run.json").read_text())["status"] == "BLOCKED"
    new_manifest = evidence.create_package(metadata, root / "review-input.json", output, True)
    assert not any(report.exists() for report in reports)
    assert notes.read_text(encoding="utf-8") == "keep user notes"
    assert new_manifest["review_scope_status"] == "NO_REVIEWABLE_CHANGES"
    assert new_manifest["changed_file_count"] == 0
    assert (output / "diff.patch").read_bytes() == b""
    assert json.loads((output / "facts/git.json").read_text())["commits_between"] == facts["commits_between"]
    mapping = json.loads((output / "mappings/functional-jira-map.json").read_text())
    assert mapping["status"] == "BLOCKED"  # No Jira evidence was provided in this fixture.
    assert mapping["groups"] == mapping["file_coverage"] == []


def test_no_reviewable_changes_produces_empty_ready_mapping_only_with_jira_ready():
    metadata = {"repository": "TEST", "before_sha": "a" * 40, "after_sha": "b" * 40}
    mapping = evidence.build_functional_jira_map_template(
        metadata, [], {"status": "READY", "jira_keys": ["TEST-1"]}, "NO_REVIEWABLE_CHANGES",
    )
    assert mapping["status"] == "READY"
    assert mapping["groups"] == mapping["file_coverage"] == []
    assert mapping["derived_by"] == "review-scope/no-reviewable-changes"
    assert mapping["derived_at_utc"]


def test_report_invalidation_checks_every_target_before_removing_any_file(tmp_path: Path):
    source = tmp_path / "source"
    source.mkdir()
    root = tmp_path / "source-review"
    final_root = root / "source-review-out"
    final_root.mkdir(parents=True)
    first = final_root / "technical-review.md"
    first.write_text("previous result", encoding="utf-8")
    unsafe = final_root / "review-record-coverage.json"
    unsafe.mkdir()
    with pytest.raises(evidence.EvidenceError, match="not a regular file"):
        evidence.invalidate_final_reports({
            "repository_path": str(source), "review_output_root": str(final_root),
        }, root)
    assert first.read_text(encoding="utf-8") == "previous result"
    assert unsafe.is_dir()


def test_report_invalidation_rejects_noncanonical_output_root(tmp_path: Path):
    source = tmp_path / "source"
    source.mkdir()
    root = tmp_path / "source-review"
    root.mkdir()
    foreign = tmp_path / "unrelated"
    foreign.mkdir()
    report = foreign / "technical-review.md"
    report.write_text("untouched", encoding="utf-8")
    with pytest.raises(evidence.EvidenceError, match="must equal"):
        evidence.invalidate_final_reports({
            "repository_path": str(source), "review_output_root": str(foreign),
        }, root)
    assert report.read_text(encoding="utf-8") == "untouched"
