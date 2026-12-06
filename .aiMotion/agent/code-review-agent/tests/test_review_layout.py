"""Review lifecycle tests use temporary repositories only, never product checkouts."""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
snapshot = importlib.import_module("create_review_snapshot")
evidence = importlib.import_module("create_review_evidence")


def git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args], check=True, capture_output=True,
        text=True, encoding="utf-8",
    ).stdout.strip()


@pytest.fixture
def review(tmp_path: Path):
    source = tmp_path / "product"
    source.mkdir()
    git(source, "init")
    git(source, "config", "user.name", "Review Fixture")
    git(source, "config", "user.email", "review@example.invalid")
    (source / "logic.txt").write_text("before\n", encoding="utf-8")
    git(source, "add", "logic.txt")
    git(source, "commit", "-m", "baseline")
    git(source, "branch", "before")
    (source / "logic.txt").write_text("after\n", encoding="utf-8")
    git(source, "add", "logic.txt")
    git(source, "commit", "-m", "TEST-1 change")
    git(source, "branch", "after")
    root = source.with_name("product-review")
    config = tmp_path / "repositories.json"
    config.write_text(json.dumps({"repositories": {"TEST": {
        "repository_path": str(source), "review_root": str(root), "remote": "origin",
    }}}), encoding="utf-8")
    args = snapshot.parse_arguments([
        "--repository", "TEST", "--config", str(config),
        "--before", "before", "--after", "after",
    ])
    return source, root, args


def test_new_run_replaces_all_old_content_and_only_its_snapshots(review, tmp_path: Path):
    source, root, args = review
    other = tmp_path / "other-worktree"
    git(source, "worktree", "add", "--detach", str(other), "before")
    external_legacy = tmp_path / "product-review-evidence"
    external_legacy.mkdir()
    (external_legacy / "keep.txt").write_text("legacy", encoding="utf-8")
    (source / "local.txt").write_text("keep local changes", encoding="utf-8")
    refs_before = git(source, "show-ref")
    _, first = snapshot.run(args)
    assert first["review_role"] == "Developer"
    assert first["replacement_performed"] is False
    assert Path(first["evidence_root"]) == root / "review-evidence"
    assert Path(first["review_output_root"]) == root / "product-review-out"
    for name in ("review_input", "tools", "logs", "tmp", "product-review-out"):
        assert (root / name).is_dir()
    (root / "product-review-out" / "old-report.md").write_text("old", encoding="utf-8")
    (root / "arbitrary-old.txt").write_text("old", encoding="utf-8")
    (root / "before" / "untracked.txt").write_text("old", encoding="utf-8")
    _, second = snapshot.run(args)
    assert second["replacement_performed"] is True
    assert second["run_id"] != first["run_id"]
    assert not (root / "arbitrary-old.txt").exists()
    assert not (root / "product-review-out" / "old-report.md").exists()
    assert not (root / "before" / "untracked.txt").exists()
    assert (source / "local.txt").read_text(encoding="utf-8") == "keep local changes"
    assert (external_legacy / "keep.txt").read_text(encoding="utf-8") == "legacy"
    assert git(source, "show-ref") == refs_before
    records = snapshot.parse_worktree_records(source)
    assert len(records) == 4
    assert {Path(item["path"]).resolve() for item in records} == {
        source.resolve(), other.resolve(), (root / "before").resolve(), (root / "after").resolve(),
    }


def test_reviewer_identity_propagates_and_later_phase_keeps_existing_results(review):
    _, root, args = review
    args.role = "Reviewer"
    _, metadata = snapshot.run(args)
    output = evidence.default_output(root)
    marker = root / "product-review-out" / "notes.md"
    marker.write_text("same run", encoding="utf-8")
    manifest = evidence.create_package(metadata, root / "review-input.json", output, False)
    assert manifest["review_role"] == "Reviewer"
    assert manifest["run_id"] == metadata["run_id"]
    assert manifest["review_output_root"] == str(root / "product-review-out")
    interpretation = output / "mappings" / "review-record-interpretation.json"
    interpretation.write_text("{}\n", encoding="utf-8")
    assert evidence.package_complete(output)
    assert evidence.create_package(metadata, root / "review-input.json", output, False) == manifest
    assert interpretation.read_text(encoding="utf-8") == "{}\n"
    assert marker.read_text(encoding="utf-8") == "same run"
    plan = json.loads((output / "facts" / "plan.json").read_text(encoding="utf-8"))
    assert plan["evidence_root"] == manifest["evidence_root"]
    assert plan["review_record_check"]["required"] is True
    assert len(plan["dimensions"]) == 6
    assert plan["review_record_check"]["missing_record_verdict"] == "CONDITIONAL"
    assert json.loads((root / "review-run.json").read_text())["status"] == "EVIDENCE_READY"


def test_phase_lock_prevents_new_run_and_evidence_without_deleting_results(review):
    _, root, args = review
    _, metadata = snapshot.run(args)
    with snapshot.review_operation_lock(root):
        with pytest.raises(snapshot.SnapshotError, match="holds the lock"):
            snapshot.run(args)
        with pytest.raises(evidence.EvidenceError, match="holds the lock"):
            evidence.create_package(metadata, root / "review-input.json", evidence.default_output(root), False)
    assert json.loads((root / "review-input.json").read_text())["run_id"] == metadata["run_id"]
    assert not Path(str(root) + ".lock").exists()


def test_invalid_role_and_unsafe_output_rejected_without_mutation(review, tmp_path: Path):
    source, root, args = review
    args.role = "reviewer"
    with pytest.raises(snapshot.SnapshotError, match="role"):
        snapshot.run(args)
    assert not root.exists()
    args.role = "Developer"
    with pytest.raises(snapshot.SnapshotError, match="exact sibling"):
        snapshot.validate_source_repository(source, tmp_path / "unrelated")
    _, metadata = snapshot.run(args)
    with pytest.raises(evidence.EvidenceError, match="must equal"):
        evidence.create_package(metadata, root / "review-input.json", tmp_path / "outside", False)
    assert not (tmp_path / "outside").exists()


def test_failed_new_snapshot_retains_current_failure_and_removes_old_report(review, monkeypatch):
    _, root, args = review
    _, old = snapshot.run(args)
    (root / "product-review-out" / "old.md").write_text("PASS", encoding="utf-8")
    def fail(*_args):
        raise snapshot.SnapshotError("simulated snapshot creation failure")
    monkeypatch.setattr(snapshot, "create_worktree", fail)
    with pytest.raises(snapshot.SnapshotError, match="simulated"):
        snapshot.run(args)
    state = json.loads((root / "review-run.json").read_text())
    assert state["status"] == "BLOCKED"
    assert state["run_id"] != old["run_id"]
    assert "simulated" in state["errors"][0]
    assert not (root / "product-review-out" / "old.md").exists()
    assert not (root / "review-input.json").exists()
    assert (root / "logs" / "snapshot.json").is_file()


def test_unrelated_git_repository_inside_root_is_preserved(review):
    _, root, args = review
    root.mkdir()
    foreign = root / "foreign"
    foreign.mkdir()
    git(foreign, "init")
    with pytest.raises(snapshot.SnapshotError, match="unrelated Git"):
        snapshot.run(args)
    assert (foreign / ".git").is_dir()


def test_missing_own_snapshot_registration_is_removed_without_global_prune(review):
    source, root, args = review
    snapshot.run(args)
    target = (root / "before").resolve()
    assert root.resolve() in target.parents
    shutil.rmtree(target)
    snapshot.run(args)
    assert len(snapshot.parse_worktree_records(source)) == 3


@pytest.mark.parametrize("at_root", [True, False])
def test_junction_or_symlink_never_causes_external_deletion(review, tmp_path: Path, at_root: bool):
    _, root, args = review
    outside = tmp_path / "outside"
    outside.mkdir()
    marker = outside / "keep.txt"
    marker.write_text("untouched", encoding="utf-8")
    if not at_root:
        root.mkdir()
    link = root if at_root else root / "linked"
    if os.name == "nt":
        result = subprocess.run([
            "powershell", "-NoProfile", "-Command",
            "New-Item -ItemType Junction -Path '" + str(link).replace("'", "''")
            + "' -Target '" + str(outside).replace("'", "''") + "' | Out-Null",
        ], capture_output=True, text=True)
        if result.returncode:
            pytest.skip("Junction creation unavailable: " + result.stderr)
    else:
        link.symlink_to(outside, target_is_directory=True)
    try:
        with pytest.raises(snapshot.SnapshotError, match="Links and junctions"):
            snapshot.run(args)
        assert marker.read_text(encoding="utf-8") == "untouched"
    finally:
        if os.name == "nt":
            os.rmdir(link)
        else:
            link.unlink()


def test_stale_run_input_is_rejected_after_new_snapshot(review):
    _, root, args = review
    _, old = snapshot.run(args)
    _, new = snapshot.run(args)
    with pytest.raises(evidence.EvidenceError, match="changed before"):
        evidence.create_package(old, root / "review-input.json", evidence.default_output(root), False)
    assert json.loads((root / "review-input.json").read_text())["run_id"] == new["run_id"]
