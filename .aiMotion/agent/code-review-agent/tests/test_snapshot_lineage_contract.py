"""Behavioral tests for the linear, ref-bound snapshot contract."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

snapshot: ModuleType = importlib.import_module("create_review_snapshot")


def git(repository: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def commit_file(repository: Path, name: str, content: str, message: str) -> str:
    (repository / name).write_text(content, encoding="utf-8")
    git(repository, "add", name)
    git(repository, "commit", "-m", message)
    return git(repository, "rev-parse", "HEAD")


@pytest.fixture
def repository(tmp_path: Path) -> tuple[Path, str, str, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.name", "Review Test")
    git(repo, "config", "user.email", "review@example.invalid")
    before = commit_file(repo, "base.txt", "base\n", "base")
    git(repo, "branch", "linear")
    after = commit_file(repo, "base.txt", "base\nafter\n", "after")
    git(repo, "switch", "--detach", before)
    divergent = commit_file(repo, "other.txt", "other\n", "divergent")
    git(repo, "switch", "-")
    return repo, before, after, divergent


def test_before_must_be_ancestor_of_after(
    repository: tuple[Path, str, str, str],
) -> None:
    repo, before, after, divergent = repository

    snapshot.require_before_ancestor(repo, before, after)

    with pytest.raises(snapshot.SnapshotError, match="must be an ancestor"):
        snapshot.require_before_ancestor(repo, after, before)
    with pytest.raises(snapshot.SnapshotError, match="must be an ancestor"):
        snapshot.require_before_ancestor(repo, divergent, after)


def test_pinned_sha_must_be_reachable_from_declared_ref(
    repository: tuple[Path, str, str, str],
) -> None:
    repo, before, _after, divergent = repository

    selected_ref, selected_sha = snapshot.resolve_ref(
        repo,
        "linear",
        "origin",
        "before",
        before,
    )
    assert selected_ref == "refs/heads/linear"
    assert selected_sha == before

    with pytest.raises(snapshot.SnapshotError, match="is not reachable"):
        snapshot.resolve_ref(repo, "linear", "origin", "before", divergent)