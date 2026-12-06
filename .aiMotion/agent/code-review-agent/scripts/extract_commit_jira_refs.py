#!/usr/bin/env python3
"""Extract Jira keys from the immutable commit range of a Tier 0 review input."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import create_review_snapshot as snapshot_runtime


FULL_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
JIRA_KEY_PATTERN = re.compile(
    r"(?<![A-Z0-9_-])(?:#\s*)?([A-Z][A-Z0-9]*-\d+)(?![A-Z0-9_-])",
    re.IGNORECASE,
)


class CommitJiraError(Exception):
    """Expected input or Git extraction failure."""


class GitCommandError(CommitJiraError):
    """A Git command failed."""

    def __init__(self, repository: Path, arguments: list[str], returncode: int, output: str) -> None:
        detail = output.strip() or "no output"
        super().__init__(
            f"git -C {repository} {' '.join(arguments)} failed with exit code {returncode}: {detail}"
        )


def run_git(repository: Path, arguments: list[str]) -> str:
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
        raise GitCommandError(repository, arguments, result.returncode, result.stdout)
    return result.stdout


def read_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8-sig") as file_handle:
            return json.load(file_handle)
    except (OSError, json.JSONDecodeError) as error:
        raise CommitJiraError(f"Cannot read JSON file {path}: {error}") from error


def validate_sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not FULL_SHA_PATTERN.fullmatch(value):
        raise CommitJiraError(f"{label} must be a 40-character lowercase SHA")
    return value


def load_review_input(path: Path) -> dict[str, Any]:
    try:
        snapshot_runtime.reject_path_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise CommitJiraError(str(error)) from error
    if path.is_symlink() or not path.is_file():
        raise CommitJiraError(f"Review input is not a regular file: {path}")
    value = read_json(path)
    if not isinstance(value, dict):
        raise CommitJiraError("review-input.json is not a JSON object")
    required = {
        "schema_version",
        "repository",
        "repository_path",
        "review_root",
        "before_sha",
        "after_sha",
        "status",
    }
    missing = sorted(required - set(value))
    if missing:
        raise CommitJiraError("review-input.json is missing: " + ", ".join(missing))
    if value["schema_version"] != "1.0":
        raise CommitJiraError("Only review-input schema version 1.0 is supported")
    if value["status"] not in {"READY_FOR_REVIEW", "READY_WITH_WARNING"}:
        raise CommitJiraError("Tier 0 review input is not ready for Jira extraction")
    before_sha = validate_sha(value["before_sha"], "before_sha")
    after_sha = validate_sha(value["after_sha"], "after_sha")
    if before_sha == after_sha:
        raise CommitJiraError("before_sha and after_sha must be different")
    for field in ("repository_path", "review_root"):
        if not isinstance(value[field], str) or not value[field].strip():
            raise CommitJiraError(f"review-input field {field} must be non-blank")
    review_root = Path(value["review_root"]).expanduser().resolve()
    if not review_root.is_dir() or path.resolve().parent != review_root:
        raise CommitJiraError("review-input.json is not directly under its declared review_root")
    repository = Path(value["repository_path"]).expanduser().resolve()
    if not repository.is_dir():
        raise CommitJiraError(f"Configured repository does not exist: {repository}")
    role = value.get("review_role", "Developer")
    if not isinstance(role, str) or role not in {"Developer", "Reviewer"}:
        raise CommitJiraError("review_role must be Developer or Reviewer")
    if "run_id" in value:
        try:
            snapshot_runtime.validate_metadata(value)
        except snapshot_runtime.SnapshotError as error:
            raise CommitJiraError(str(error)) from error
    return value


def extract_jira_keys(comment: str) -> list[str]:
    return sorted({match.group(1).upper() for match in JIRA_KEY_PATTERN.finditer(comment)})


def commit_record(repository: Path, sha: str, role: str, in_review_range: bool) -> dict[str, Any]:
    output = run_git(
        repository,
        ["show", "-s", "--format=%H%x00%an%x00%aI%x00%P%x00%B", sha],
    )
    fields = output.split("\x00", 4)
    if len(fields) != 5:
        raise CommitJiraError(f"Cannot parse commit comment for {sha}")
    resolved_sha, author, authored_at, parents, comment = fields
    if resolved_sha != sha:
        raise CommitJiraError(f"Git returned an unexpected SHA for {sha}: {resolved_sha}")
    # ``%B`` returns the complete, unwrapped commit message. Git adds a record
    # terminating newline to pretty-format output, so remove line terminators
    # only; do not use ``strip()`` and accidentally alter message content.
    comment = comment.rstrip("\r\n")
    lines = comment.splitlines()
    subject = lines[0].strip() if lines else ""
    return {
        "sha": sha,
        "role": role,
        "in_review_range": in_review_range,
        # Retained for readers of schema 1.0. Jira linkage is required once
        # for the range, never independently for each commit.
        "jira_required": False,
        "author": author,
        "authored_at": authored_at,
        "parents": parents.split() if parents else [],
        "subject": subject,
        "comment": comment,
        "jira_keys": extract_jira_keys(comment),
    }


def range_shas(repository: Path, before_sha: str, after_sha: str) -> list[str]:
    output = run_git(repository, ["rev-list", "--reverse", "--topo-order", f"{before_sha}..{after_sha}"])
    values = [line.strip() for line in output.splitlines() if line.strip()]
    for value in values:
        validate_sha(value, "Git range SHA")
    return values


def is_ancestor(repository: Path, before_sha: str, after_sha: str) -> bool:
    """Return whether ``before_sha`` is an ancestor of ``after_sha``.

    ``git merge-base --is-ancestor`` uses exit status 1 for a valid negative
    answer. Other non-zero statuses are actual Git failures and must not be
    mistaken for a divergent history.
    """
    arguments = ["merge-base", "--is-ancestor", before_sha, after_sha]
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    raise GitCommandError(repository, arguments, result.returncode, result.stdout)


def base_index(
    metadata: dict[str, Any],
    repository: Path,
    before_sha: str,
    after_sha: str,
) -> dict[str, Any]:
    """Create the SHA-bound portion shared by READY and BLOCKED reports."""
    return {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "repository": metadata["repository"],
        "repository_path": str(repository),
        "review_root": str(Path(metadata["review_root"]).expanduser().resolve()),
        "review_role": metadata.get("review_role", "Developer"),
        **({"run_id": metadata["run_id"]} if "run_id" in metadata else {}),
        "before_sha": before_sha,
        "after_sha": after_sha,
        "comparison_mode": "linear_range",
        "jira_link_policy": "range_has_jira",
        "range_expression": f"{before_sha}..{after_sha}",
    }


def extract_index(metadata: dict[str, Any]) -> dict[str, Any]:
    repository = Path(metadata["repository_path"]).expanduser().resolve()
    before_sha = validate_sha(metadata["before_sha"], "before_sha")
    after_sha = validate_sha(metadata["after_sha"], "after_sha")
    report = base_index(metadata, repository, before_sha, after_sha)
    if not is_ancestor(repository, before_sha, after_sha):
        return {
            **report,
            "ancestor_verified": False,
            "range_commits": [],
            "commits": [],
            "jira_keys": [],
            "missing_jira_commits": [],
            "commits_without_jira_keys": [],
            "warnings": [],
            "status": "BLOCKED",
            "status_detail": (
                f"before_sha {before_sha} is not an ancestor of after_sha {after_sha}; "
                "linear-range review is not permitted"
            ),
        }

    changed_range = range_shas(repository, before_sha, after_sha)
    if after_sha not in changed_range:
        raise CommitJiraError(
            f"Verified range {before_sha}..{after_sha} does not contain after_sha"
        )
    ordered_shas: list[str] = []
    for sha in changed_range:
        if sha not in ordered_shas:
            ordered_shas.append(sha)
    records: list[dict[str, Any]] = []
    for sha in ordered_shas:
        if sha == after_sha:
            role = "after"
        else:
            role = "intermediate"
        in_review_range = True
        records.append(commit_record(repository, sha, role, in_review_range))
    range_records = records
    commits_without_keys = [
        {
            "sha": record["sha"],
            "role": record["role"],
            "subject": record["subject"],
        }
        for record in range_records
        if not record["jira_keys"]
    ]
    changed_keys = sorted({key for record in range_records for key in record["jira_keys"]})
    warnings = [
        {
            "code": "COMMIT_WITHOUT_JIRA_KEY",
            "commit_sha": record["sha"],
            "message": (
                f"Commit {record['sha']} has no Jira key; it remains review context "
                "and does not independently block the range"
            ),
        }
        for record in commits_without_keys
    ]
    ready = bool(changed_keys)
    return {
        **report,
        "ancestor_verified": True,
        "range_commits": changed_range,
        "commits": records,
        "jira_keys": changed_keys,
        "missing_jira_commits": [],
        "commits_without_jira_keys": commits_without_keys,
        "warnings": warnings,
        "status": "READY_FOR_JIRA" if ready else "BLOCKED",
        "status_detail": (
            f"Found {len(changed_keys)} Jira key(s) across the verified linear range; "
            f"{len(commits_without_keys)} commit(s) have no Jira key and remain review context"
            if ready
            else (
                "No Jira key was found in the verified commit range; at least one Jira key "
                f"is required across {before_sha}..{after_sha}"
            )
        ),
    }


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=".commit-jira-",
            suffix=".tmp",
            delete=False,
        ) as file_handle:
            temporary_path = Path(file_handle.name)
            json.dump(value, file_handle, ensure_ascii=True, indent=2)
            file_handle.write("\n")
            file_handle.flush()
            os.fsync(file_handle.fileno())
        os.replace(temporary_path, path)
    except OSError as error:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                pass
        raise CommitJiraError(f"Cannot atomically write {path}: {error}") from error


def reusable_existing_index(path: Path, candidate: dict[str, Any]) -> dict[str, Any] | None:
    """Return an equivalent prior index without changing its timestamp or file hash."""
    if not path.exists():
        return None
    if path.is_symlink() or not path.is_file():
        raise CommitJiraError(f"Existing commit Jira index is not a regular file: {path}")
    try:
        existing = read_json(path)
    except CommitJiraError:
        return None
    if not isinstance(existing, dict):
        return None
    existing_content = dict(existing)
    candidate_content = dict(candidate)
    existing_content.pop("generated_at_utc", None)
    candidate_content.pop("generated_at_utc", None)
    return existing if existing_content == candidate_content else None


def write_index(metadata: dict[str, Any], input_path: Path, output: Path) -> dict[str, Any]:
    """Hold the shared lifecycle lock while binding and publishing the index."""
    root = snapshot_runtime.absolute_path(metadata["review_root"])
    try:
        with snapshot_runtime.review_operation_lock(root):
            current = load_review_input(input_path)
            if current != metadata:
                raise CommitJiraError("Review input changed before extraction acquired its run lock")
            snapshot_runtime.reject_path_links(output)
            if not snapshot_runtime.paths_equal(output, root / "review_input" / "commit-jira-index.json"):
                raise CommitJiraError("Output must be <review_root>/review_input/commit-jira-index.json")
            try:
                report = extract_index(metadata)
                reusable = reusable_existing_index(output, report)
                if reusable is not None:
                    report = reusable
                else:
                    atomic_write_json(output, report)
                if "run_id" in metadata:
                    snapshot_runtime.update_run_state(root, metadata, "commit-index", report["status"])
                return report
            except (CommitJiraError, OSError, subprocess.SubprocessError) as error:
                if "run_id" in metadata:
                    snapshot_runtime.update_run_state(root, metadata, "commit-index", "BLOCKED", str(error))
                raise
    except snapshot_runtime.SnapshotError as error:
        raise CommitJiraError(str(error)) from error


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-input", required=True, help="Path to a verified Tier 0 review-input.json")
    parser.add_argument(
        "--output",
        help="Output JSON path; default is <review-root>\\review_input\\commit-jira-index.json",
    )
    return parser.parse_args(list(argv))


def main(argv: Iterable[str]) -> int:
    try:
        arguments = parse_arguments(argv)
        input_path = snapshot_runtime.absolute_path(arguments.review_input)
        metadata = load_review_input(input_path)
        default_output = Path(metadata["review_root"]).expanduser().resolve() / "review_input" / "commit-jira-index.json"
        output = snapshot_runtime.absolute_path(arguments.output) if arguments.output else default_output
        report = write_index(metadata, input_path, output)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0 if report["status"] == "READY_FOR_JIRA" else 2
    except (CommitJiraError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "BLOCKED", "errors": [str(error)]}, ensure_ascii=True, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
