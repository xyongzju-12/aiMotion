#!/usr/bin/env python3
"""Create a reproducible Tier 0 review-input package from two Git refs."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

import review_scope


SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
DEFAULT_CONFIG_PATH = AGENT_DIR / "config" / "repositories.json"
CONFIG_ENV_VAR = "CODE_REVIEW_REPOSITORIES_CONFIG"
SCHEMA_PATH = AGENT_DIR / "schemas" / "review-input.schema.json"
FULL_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
REF_PATTERN = re.compile(r"^[A-Za-z0-9._/-]+$")


class SnapshotError(Exception):
    """Expected input, Git, transaction, or verification failure."""


class GitCommandError(SnapshotError):
    """A Git command failed."""

    def __init__(self, args: list[str], returncode: int, output: str) -> None:
        self.args = args
        self.returncode = returncode
        self.output = output.strip()
        command = "git " + " ".join(args)
        detail = self.output or "no output"
        super().__init__(f"{command} failed with exit code {returncode}: {detail}")


class RunContext:
    """State owned by this invocation for deterministic cleanup."""

    def __init__(self) -> None:
        self.created_worktrees: list[Path] = []
        self.staging_root: Path | None = None
        self.review_root_created = False
        self.lock_path: Path | None = None


def run_git(repository: Path, arguments: list[str], check: bool = True) -> str:
    """Run Git without invoking a shell and return UTF-8 text output."""
    command = ["git", "-C", str(repository), *arguments]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and result.returncode != 0:
        raise GitCommandError(command[1:], result.returncode, result.stdout)
    return result.stdout


def run_git_at(repository: Path, arguments: list[str], check: bool = True) -> str:
    """Alias used when the argument list already describes a Git operation."""
    return run_git(repository, arguments, check=check)


def normalize_path(path: Path) -> str:
    """Normalize an absolute path for Windows case-insensitive comparisons."""
    return os.path.normcase(str(path.resolve()))


def paths_equal(left: Path, right: Path) -> bool:
    return normalize_path(left) == normalize_path(right)


def absolute_path(value: str | Path) -> Path:
    """Expand a path without resolving away a link that must be rejected."""
    return Path(os.path.abspath(os.path.expandvars(str(Path(value).expanduser()))))


def is_link(path: Path) -> bool:
    """Recognize Windows junctions and other reparse points as well as symlinks."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def reject_path_links(path: Path) -> None:
    for component in (path, *path.parents):
        if is_link(component):
            raise SnapshotError(f"Links and junctions are not allowed in Review paths: {component}")


def reject_tree_links(root: Path) -> None:
    """Check before traversing each directory; never follow a reparse point."""
    reject_path_links(root)
    if not root.exists():
        return
    pending = [root]
    while pending:
        current = pending.pop()
        for entry in current.iterdir():
            if is_link(entry):
                raise SnapshotError(f"Links and junctions are not allowed in Review contents: {entry}")
            if entry.is_dir():
                pending.append(entry)


def validate_review_layout(repository_path: Path, review_root: Path) -> None:
    source = absolute_path(repository_path)
    root = absolute_path(review_root)
    reject_path_links(source)
    reject_path_links(root)
    expected = source.with_name(source.name + "-review")
    if os.path.normcase(str(root)) != os.path.normcase(str(expected)):
        raise SnapshotError(f"Review root must be the exact sibling outside the source repository: {expected}")
    if root.exists() and not root.is_dir():
        raise SnapshotError(f"Review root exists but is not a directory: {root}")


def update_run_state(review_root: Path, metadata: dict[str, Any], stage: str, status: str, error: str | None = None) -> None:
    """Keep current-run state separate from a technical-review verdict."""
    if not re.fullmatch(r"[a-z][a-z0-9-]*", stage):
        raise SnapshotError("Run-state stage must be a plain lowercase identifier")
    for target in (review_root / "review-run.json", review_root / "logs" / f"{stage}.json"):
        reject_path_links(target)
    state = {key: metadata[key] for key in (
        "run_id", "review_role", "repository", "repository_path", "review_root",
        "evidence_root", "review_output_root", "before_sha", "after_sha",
    )}
    state.update({"schema_version": "1.0", "rules_version": "review-checklist/1.0",
                  "updated_at_utc": datetime.now(timezone.utc).isoformat(),
                  "stage": stage, "status": status, "errors": [error] if error else []})
    atomic_write_json(review_root / "review-run.json", state)
    atomic_write_json(review_root / "logs" / f"{stage}.json", state)


def read_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8-sig") as file_handle:
            return json.load(file_handle)
    except (OSError, json.JSONDecodeError) as error:
        raise SnapshotError(f"Cannot read JSON file {path}: {error}") from error


def load_repository_config(
    repository_name: str,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> dict[str, str]:
    config = read_json(config_path)
    repositories = config.get("repositories") if isinstance(config, dict) else None
    if not isinstance(repositories, dict):
        raise SnapshotError(f"Repository config has no object named 'repositories': {config_path}")
    entry = repositories.get(repository_name)
    if not isinstance(entry, dict):
        raise SnapshotError(
            f"Unknown repository {repository_name!r}; add an explicit mapping to {config_path}"
        )
    required = ("repository_path", "review_root", "remote")
    missing = [key for key in required if not isinstance(entry.get(key), str) or not entry[key].strip()]
    if missing:
        raise SnapshotError(f"Repository mapping is missing non-blank values: {', '.join(missing)}")
    return {key: entry[key] for key in required}


def validate_input(value: str, label: str) -> str:
    if not value or not value.strip():
        raise SnapshotError(f"{label} must not be blank")
    if "\x00" in value:
        raise SnapshotError(f"{label} contains a NUL character")
    return value


def validate_sha(value: str, label: str) -> str:
    value = validate_input(value, label)
    if not FULL_SHA_PATTERN.fullmatch(value):
        raise SnapshotError(f"{label} must be a 40-character lowercase commit SHA")
    return value


def validate_source_repository(repository_path: Path, review_root: Path) -> None:
    validate_review_layout(repository_path, review_root)
    if not repository_path.is_dir():
        raise SnapshotError(f"Configured source repository does not exist: {repository_path}")
    if paths_equal(repository_path, review_root):
        raise SnapshotError("Configured source repository and review root must be different paths")
    try:
        review_root.relative_to(repository_path)
    except ValueError:
        pass
    else:
        raise SnapshotError(
            f"Review root must be outside the source repository: {review_root}"
        )
    try:
        is_worktree = run_git_at(repository_path, ["rev-parse", "--is-inside-work-tree"]).strip()
        top_level = Path(run_git_at(repository_path, ["rev-parse", "--show-toplevel"]).strip()).resolve()
    except (GitCommandError, OSError) as error:
        raise SnapshotError(f"Configured source is not a usable Git worktree: {error}") from error
    if is_worktree.lower() != "true":
        raise SnapshotError(f"Configured source is not a Git worktree: {repository_path}")
    if not paths_equal(top_level, repository_path):
        raise SnapshotError(
            f"Git top-level {top_level} does not match configured source {repository_path}"
        )
    common_dir = Path(run_git_at(repository_path, ["rev-parse", "--path-format=absolute", "--git-common-dir"]).strip()).resolve()
    if common_dir == review_root or review_root in common_dir.parents:
        raise SnapshotError("Source Git metadata must not be inside the Review root")


def source_is_dirty(repository_path: Path) -> bool:
    return bool(run_git_at(repository_path, ["status", "--porcelain", "--untracked-files=all"]).strip())


def source_worktree_state(repository_path: Path) -> tuple[str, str]:
    """Return the source worktree HEAD and symbolic ref without changing it."""
    head = run_git_at(repository_path, ["rev-parse", "HEAD"]).strip()
    symbolic_ref = run_git_at(
        repository_path,
        ["symbolic-ref", "--quiet", "--short", "HEAD"],
        check=False,
    ).strip()
    if not FULL_SHA_PATTERN.fullmatch(head):
        raise SnapshotError(f"Source worktree HEAD is not a full SHA: {head!r}")
    return head, symbolic_ref


def verify_source_worktree_state(
    repository_path: Path,
    expected_head: str,
    expected_ref: str,
) -> None:
    """Fail if an external operation changed the source worktree during the run."""
    actual_head, actual_ref = source_worktree_state(repository_path)
    if actual_head != expected_head or actual_ref != expected_ref:
        raise SnapshotError(
            "Source worktree changed during snapshot creation: "
            f"expected HEAD/ref {expected_head}/{expected_ref or '<detached>'}, "
            f"got {actual_head}/{actual_ref or '<detached>'}"
        )


def candidate_refs(input_ref: str, remote: str) -> list[str]:
    if input_ref.startswith("refs/"):
        return [input_ref]
    if not REF_PATTERN.fullmatch(input_ref):
        raise SnapshotError(f"Branch/ref {input_ref!r} contains unsupported characters")
    candidates = [f"refs/heads/{input_ref}", f"refs/remotes/{remote}/{input_ref}"]
    return list(dict.fromkeys(candidates))


def matching_refs(repository_path: Path, input_ref: str, remote: str) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    for ref_name in candidate_refs(input_ref, remote):
        output = run_git_at(
            repository_path,
            ["show-ref", "--verify", "--hash", ref_name],
            check=False,
        ).strip()
        if not output:
            continue
        sha = run_git_at(repository_path, ["rev-parse", "--verify", f"{ref_name}^{{commit}}"], check=False).strip()
        if FULL_SHA_PATTERN.fullmatch(sha):
            matches.append((ref_name, sha))
    return matches


def available_matching_refs(repository_path: Path, input_ref: str, remote: str) -> list[str]:
    token = input_ref.lower()
    output = run_git_at(repository_path, ["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"])
    return [
        line.strip()
        for line in output.splitlines()
        if line.strip() and (token in line.lower() or input_ref.lower() in line.lower())
    ]


def resolve_ref(
    repository_path: Path,
    input_ref: str,
    remote: str,
    label: str,
    requested_sha: str | None = None,
) -> tuple[str, str]:
    matches = matching_refs(repository_path, input_ref, remote)
    if not matches:
        available = available_matching_refs(repository_path, input_ref, remote)
        suffix = f" Available matching refs: {available}" if available else " No matching refs are available."
        raise SnapshotError(f"{label} ref {input_ref!r} could not be resolved.{suffix}")
    distinct_shas = {sha for _, sha in matches}
    if len(distinct_shas) > 1:
        details = ", ".join(f"{ref}={sha}" for ref, sha in matches)
        raise SnapshotError(f"{label} ref {input_ref!r} is ambiguous: {details}")
    if requested_sha is not None:
        requested_sha = validate_sha(requested_sha, f"{label}_sha")
        resolved_sha = run_git_at(
            repository_path,
            ["rev-parse", "--verify", f"{requested_sha}^{{commit}}"],
            check=False,
        ).strip()
        if resolved_sha != requested_sha:
            raise SnapshotError(
                f"{label} SHA {requested_sha!r} is not an available commit object in the repository"
            )
        selected_ref, selected_tip = matches[0]
        reachability = subprocess.run(
            [
                "git",
                "-C",
                str(repository_path),
                "merge-base",
                "--is-ancestor",
                requested_sha,
                selected_tip,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if reachability.returncode == 1:
            raise SnapshotError(
                f"{label} SHA {requested_sha!r} is not reachable from the declared "
                f"ref {input_ref!r} ({selected_ref})"
            )
        if reachability.returncode != 0:
            detail = reachability.stderr.decode("utf-8", errors="replace").strip()
            raise SnapshotError(
                f"Cannot verify that {label} SHA belongs to {selected_ref}: "
                f"{detail or 'merge-base failed'}"
            )
        return selected_ref, requested_sha
    return matches[0]


def parse_worktree_records(repository_path: Path) -> list[dict[str, str]]:
    output = run_git_at(repository_path, ["worktree", "list", "--porcelain"])
    records: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in output.splitlines():
        if not line.strip():
            if current:
                records.append(current)
                current = {}
            continue
        key, _, value = line.partition(" ")
        if key == "worktree":
            if current:
                records.append(current)
                current = {}
            current["path"] = value
        elif key in {"HEAD", "branch"}:
            current[key] = value
    if current:
        records.append(current)
    return records


def worktree_record(repository_path: Path, target: Path) -> dict[str, str] | None:
    target_key = normalize_path(target)
    for record in parse_worktree_records(repository_path):
        if "path" in record and normalize_path(Path(record["path"])) == target_key:
            return record
    return None


def verify_snapshot(repository_path: Path, snapshot_path: Path, expected_sha: str) -> None:
    if not snapshot_path.is_dir():
        raise SnapshotError(f"Snapshot directory does not exist: {snapshot_path}")
    actual_sha = run_git_at(snapshot_path, ["rev-parse", "HEAD"]).strip()
    if actual_sha != expected_sha:
        raise SnapshotError(
            f"Snapshot SHA mismatch at {snapshot_path}: expected {expected_sha}, got {actual_sha}"
        )
    status = run_git_at(snapshot_path, ["status", "--porcelain", "--untracked-files=all"]).strip()
    if status:
        raise SnapshotError(f"Snapshot is not clean: {snapshot_path}")
    record = worktree_record(repository_path, snapshot_path)
    if record is None:
        raise SnapshotError(f"Snapshot is not registered by the source repository: {snapshot_path}")
    if record.get("HEAD") != expected_sha:
        raise SnapshotError(
            f"Registered Worktree SHA mismatch at {snapshot_path}: expected {expected_sha}, got {record.get('HEAD')}"
        )


def diff_facts(repository_path: Path, before_sha: str, after_sha: str) -> tuple[int, str]:
    name_status = run_git_at(repository_path, ["diff", "--name-status", before_sha, after_sha])
    diff_stat = run_git_at(repository_path, ["diff", "--stat", before_sha, after_sha]).strip()
    changed_file_count = len([line for line in name_status.splitlines() if line.strip()])
    return changed_file_count, diff_stat


def require_before_ancestor(repository_path: Path, before_sha: str, after_sha: str) -> None:
    """Require a linear review range so Git diff and commit/Jira scope agree."""
    result = subprocess.run(
        ["git", "-C", str(repository_path), "merge-base", "--is-ancestor", before_sha, after_sha],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode == 0:
        return
    if result.returncode == 1:
        raise SnapshotError(
            "before commit must be an ancestor of after commit; divergent or reversed "
            "snapshots do not have an unambiguous before..after commit/Jira range"
        )
    output = result.stderr.decode("utf-8", errors="replace").strip()
    raise SnapshotError(f"Cannot check branch order: {output or 'merge-base failed'}")


def acquire_lock(review_root: Path, context: RunContext) -> None:
    reject_path_links(review_root)
    lock_path = Path(str(review_root) + ".lock")
    try:
        lock_path.mkdir()
    except FileExistsError as error:
        raise SnapshotError(f"Another Review operation holds the lock: {lock_path}") from error
    except OSError as error:
        raise SnapshotError(f"Cannot create Review package lock {lock_path}: {error}") from error
    context.lock_path = lock_path


def remove_lock(context: RunContext) -> None:
    if context.lock_path is not None:
        try:
            context.lock_path.rmdir()
        except OSError:
            pass
        context.lock_path = None


@contextmanager
def review_operation_lock(review_root: Path):
    """Serialize all phases with new-run replacement; the lock survives root cleanup."""
    context = RunContext()
    acquire_lock(review_root, context)
    try:
        yield
    finally:
        remove_lock(context)


def validate_metadata(metadata: dict[str, Any]) -> None:
    required = {
        "schema_version",
        "created_at_utc",
        "repository",
        "repository_path",
        "review_root",
        "review_role",
        "run_id",
        "evidence_root",
        "review_output_root",
        "remote",
        "before_branch",
        "before_ref",
        "before_sha",
        "before_snapshot",
        "after_branch",
        "after_ref",
        "after_sha",
        "after_snapshot",
        "source_worktree_dirty",
        "source_worktree_head",
        "source_worktree_ref",
        "replacement_performed",
        "comparison",
        "verification",
        "status",
        "warnings",
    }
    if set(metadata) != required:
        missing = sorted(required - set(metadata))
        extra = sorted(set(metadata) - required)
        pieces = []
        if missing:
            pieces.append("missing=" + ",".join(missing))
        if extra:
            pieces.append("extra=" + ",".join(extra))
        raise SnapshotError("Metadata does not match the review-input schema: " + "; ".join(pieces))
    if metadata["schema_version"] != "1.0":
        raise SnapshotError("Metadata schema_version must be '1.0'")
    if not isinstance(metadata["review_role"], str) or metadata["review_role"] not in {"Developer", "Reviewer"}:
        raise SnapshotError("Metadata review_role must be Developer or Reviewer")
    if not isinstance(metadata["run_id"], str) or not re.fullmatch(r"[0-9a-f]{32}", metadata["run_id"]):
        raise SnapshotError("Metadata run_id must be a 32-character lowercase UUID hex value")
    for key in ("created_at_utc", "repository", "repository_path", "review_root", "remote", "before_branch", "before_ref", "before_snapshot", "after_branch", "after_ref", "after_snapshot", "evidence_root", "review_output_root"):
        if not isinstance(metadata[key], str) or not metadata[key].strip():
            raise SnapshotError(f"Metadata {key} must be a non-blank string")
    source, root = Path(metadata["repository_path"]), Path(metadata["review_root"])
    validate_review_layout(source, root)
    for field, expected in (("evidence_root", root / "review-evidence"),
                            ("review_output_root", root / (source.name + "-review-out")),
                            ("before_snapshot", root / "before"), ("after_snapshot", root / "after")):
        reject_path_links(Path(metadata[field]))
        if not paths_equal(Path(metadata[field]), expected):
            raise SnapshotError(f"Metadata {field} must equal {expected}")
    for key in ("before_sha", "after_sha"):
        if not isinstance(metadata[key], str) or not FULL_SHA_PATTERN.fullmatch(metadata[key]):
            raise SnapshotError(f"Metadata field {key} must be a 40-character lowercase SHA")
    if not isinstance(metadata["source_worktree_dirty"], bool):
        raise SnapshotError("Metadata source_worktree_dirty must be boolean")
    for key in ("source_worktree_head",):
        if not isinstance(metadata[key], str) or not FULL_SHA_PATTERN.fullmatch(metadata[key]):
            raise SnapshotError(f"Metadata field {key} must be a 40-character lowercase SHA")
    if not isinstance(metadata["source_worktree_ref"], str):
        raise SnapshotError("Metadata source_worktree_ref must be a string")
    if not isinstance(metadata["replacement_performed"], bool):
        raise SnapshotError("Metadata replacement_performed must be boolean")
    comparison = metadata["comparison"]
    comparison_keys = {
        "direction",
        "mode",
        "commit_range",
        "ancestry_verified",
        "changed_file_count",
        "diff_stat",
    }
    if not isinstance(comparison, dict) or set(comparison) != comparison_keys:
        raise SnapshotError("Metadata comparison object does not match the review-input schema")
    if (
        comparison["direction"] != "before_to_after"
        or comparison["mode"] != "linear_range"
        or comparison["commit_range"] != f"{metadata['before_sha']}..{metadata['after_sha']}"
        or comparison["ancestry_verified"] is not True
        or not isinstance(comparison["changed_file_count"], int)
        or comparison["changed_file_count"] < 0
        or not isinstance(comparison["diff_stat"], str)
    ):
        raise SnapshotError("Metadata comparison values are invalid")
    verification = metadata["verification"]
    verification_keys = {"before_sha_verified", "after_sha_verified", "before_clean", "after_clean", "source_worktree_unchanged", "metadata_valid"}
    if not isinstance(verification, dict) or set(verification) != verification_keys or not all(isinstance(verification[key], bool) for key in verification_keys):
        raise SnapshotError("Metadata verification object does not match the review-input schema")
    if not all(verification.values()):
        raise SnapshotError("Metadata verification contains a false result")
    if metadata["status"] not in {"READY_FOR_REVIEW", "READY_WITH_WARNING", "BLOCKED"}:
        raise SnapshotError("Metadata status is invalid")
    if not isinstance(metadata["warnings"], list) or not all(isinstance(item, str) for item in metadata["warnings"]):
        raise SnapshotError("Metadata warnings must be an array of strings")
    expected_status = "READY_WITH_WARNING" if metadata["warnings"] else "READY_FOR_REVIEW"
    if metadata["status"] != expected_status:
        raise SnapshotError("Metadata status does not agree with warnings")


def validate_schema_file() -> None:
    schema = read_json(SCHEMA_PATH)
    if not isinstance(schema, dict) or schema.get("$id") != "review-input.schema.json":
        raise SnapshotError(f"Review-input schema is missing or invalid: {SCHEMA_PATH}")


def validate_replaceable_output(repository_path: Path, review_root: Path) -> None:
    """Authorize the exact sibling only, retaining worktree and path identity defenses."""
    validate_review_layout(repository_path, review_root)
    reject_tree_links(review_root)
    owned = {normalize_path(review_root / name) for name in ("before", "after")}
    registered: set[str] = set()
    for record in parse_worktree_records(repository_path):
        registered_path = absolute_path(record["path"])
        if paths_equal(registered_path, review_root) or review_root.resolve() in registered_path.resolve().parents:
            if normalize_path(registered_path) not in owned or "branch" in record:
                raise SnapshotError(f"Refusing to remove a non-snapshot Worktree: {registered_path}")
            registered.add(normalize_path(registered_path))
    if not review_root.exists():
        return
    for entry in review_root.rglob(".git"):
        if normalize_path(entry.parent) not in registered or not entry.is_file():
            raise SnapshotError(f"Refusing to remove an unrelated Git repository or Worktree: {entry.parent}")
        common = Path(run_git_at(entry.parent, ["rev-parse", "--path-format=absolute", "--git-common-dir"]).strip())
        source_common = Path(run_git_at(repository_path, ["rev-parse", "--path-format=absolute", "--git-common-dir"]).strip())
        if not paths_equal(common, source_common):
            raise SnapshotError(f"Existing snapshot belongs to a different repository: {entry.parent}")


def discard_existing_package(repository_path: Path, review_root: Path) -> None:
    """Remove only a previously validated Review package before publishing its replacement."""
    validate_replaceable_output(repository_path, review_root)
    for name in ("before", "after"):
        snapshot_path = review_root / name
        if worktree_record(repository_path, snapshot_path) is not None:
            run_git_at(repository_path, ["worktree", "remove", "--force", str(snapshot_path)])
    if review_root.exists():
        validate_review_layout(repository_path, review_root)
        reject_tree_links(review_root)
        try:
            shutil.rmtree(review_root)
        except OSError as error:
            raise SnapshotError(f"Cannot remove old Review root {review_root}: {error}") from error


def create_worktree(repository_path: Path, target: Path, sha: str, context: RunContext) -> None:
    if target.exists():
        raise SnapshotError(f"Snapshot target unexpectedly exists: {target}")
    run_git_at(repository_path, ["worktree", "add", "--detach", str(target), sha])
    context.created_worktrees.append(target)


def remove_created_worktrees(repository_path: Path, context: RunContext) -> list[str]:
    cleanup_errors: list[str] = []
    for path in reversed(context.created_worktrees):
        if not path.exists() and worktree_record(repository_path, path) is None:
            continue
        try:
            run_git_at(repository_path, ["worktree", "remove", "--force", str(path)])
        except SnapshotError as error:
            cleanup_errors.append(str(error))
    context.created_worktrees.clear()
    return cleanup_errors


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=".review-input-",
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
        raise SnapshotError(f"Cannot atomically write metadata {path}: {error}") from error


def make_metadata(
    repository_name: str,
    repository_path: Path,
    review_root: Path,
    remote: str,
    before_branch: str,
    before_ref: str,
    before_sha: str,
    before_snapshot: Path,
    after_branch: str,
    after_ref: str,
    after_sha: str,
    after_snapshot: Path,
    source_worktree_head: str,
    source_worktree_ref: str,
    source_dirty: bool,
    replacement_performed: bool,
    changed_file_count: int,
    diff_stat: str,
    warnings: list[str],
    review_role: str = "Developer",
    run_id: str | None = None,
) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "created_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "repository": repository_name,
        "repository_path": str(repository_path),
        "review_root": str(review_root),
        "review_role": review_role,
        "run_id": run_id or uuid4().hex,
        "evidence_root": str(review_root / "review-evidence"),
        "review_output_root": str(review_root / (repository_path.name + "-review-out")),
        "remote": remote,
        "before_branch": before_branch,
        "before_ref": before_ref,
        "before_sha": before_sha,
        "before_snapshot": str(before_snapshot),
        "after_branch": after_branch,
        "after_ref": after_ref,
        "after_sha": after_sha,
        "after_snapshot": str(after_snapshot),
        "source_worktree_dirty": source_dirty,
        "source_worktree_head": source_worktree_head,
        "source_worktree_ref": source_worktree_ref,
        "replacement_performed": replacement_performed,
        "comparison": {
            "direction": "before_to_after",
            "mode": "linear_range",
            "commit_range": f"{before_sha}..{after_sha}",
            "ancestry_verified": True,
            "changed_file_count": changed_file_count,
            "diff_stat": diff_stat,
        },
        "verification": {
            "before_sha_verified": True,
            "after_sha_verified": True,
            "before_clean": True,
            "after_clean": True,
            "source_worktree_unchanged": True,
            "metadata_valid": True,
        },
        "status": "READY_WITH_WARNING" if warnings else "READY_FOR_REVIEW",
        "warnings": warnings,
    }


def run(arguments: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    repository_name = validate_input(arguments.repository, "repository")
    before_branch = validate_input(arguments.before, "before_branch")
    after_branch = validate_input(arguments.after, "after_branch")
    before_sha_pin = None if arguments.before_sha is None else validate_sha(arguments.before_sha, "before_sha")
    after_sha_pin = None if arguments.after_sha is None else validate_sha(arguments.after_sha, "after_sha")
    review_role = getattr(arguments, "role", "Developer")
    if review_role not in {"Developer", "Reviewer"}:
        raise SnapshotError("role must be Developer or Reviewer")
    run_id = uuid4().hex

    config_path = Path(getattr(arguments, "config", DEFAULT_CONFIG_PATH)).expanduser().resolve()
    mapping = load_repository_config(repository_name, config_path)
    repository_path = absolute_path(mapping["repository_path"])
    review_root = absolute_path(mapping["review_root"])
    remote = mapping["remote"]
    validate_source_repository(repository_path, review_root)
    validate_schema_file()
    review_scope.default_ignore_entries()
    source_worktree_head, source_worktree_ref = source_worktree_state(repository_path)

    before_ref, before_sha = resolve_ref(repository_path, before_branch, remote, "before", before_sha_pin)
    after_ref, after_sha = resolve_ref(repository_path, after_branch, remote, "after", after_sha_pin)
    if before_sha == after_sha:
        raise SnapshotError("before and after must identify different full commit SHAs")
    source_dirty = source_is_dirty(repository_path)
    warnings: list[str] = []
    if source_dirty:
        warnings.append("source repository has uncommitted changes; snapshots use resolved Git objects only")
    require_before_ancestor(repository_path, before_sha, after_sha)
    changed_file_count, diff_stat = diff_facts(repository_path, before_sha, after_sha)

    context = RunContext()
    parent = review_root.parent
    parent.mkdir(parents=True, exist_ok=True)
    acquire_lock(review_root, context)
    try:
        # Every Tier 0 invocation starts a new run, including identical SHAs.
        validate_replaceable_output(repository_path, review_root)
        replacement_performed = review_root.exists()
        verify_source_worktree_state(repository_path, source_worktree_head, source_worktree_ref)
        discard_existing_package(repository_path, review_root)
        review_root.mkdir()
        context.review_root_created = True
        for directory in ("review_input", "tools", "logs", "tmp", repository_path.name + "-review-out"):
            (review_root / directory).mkdir()
        review_scope.write_default_ignore_file(review_root)
        metadata = make_metadata(
            repository_name, repository_path, review_root, remote,
            before_branch, before_ref, before_sha, review_root / "before",
            after_branch, after_ref, after_sha, review_root / "after",
            source_worktree_head, source_worktree_ref, source_dirty, replacement_performed,
            changed_file_count, diff_stat, warnings, review_role, run_id,
        )
        update_run_state(review_root, metadata, "snapshot", "RUNNING")
        context.staging_root = Path(tempfile.mkdtemp(prefix="snapshot-", dir=review_root / "tmp"))
        staging_before = context.staging_root / "before"
        staging_after = context.staging_root / "after"
        create_worktree(repository_path, staging_before, before_sha, context)
        create_worktree(repository_path, staging_after, after_sha, context)
        verify_snapshot(repository_path, staging_before, before_sha)
        verify_snapshot(repository_path, staging_after, after_sha)

        final_before = review_root / "before"
        final_after = review_root / "after"
        run_git_at(repository_path, ["worktree", "move", str(staging_before), str(final_before)])
        context.created_worktrees[context.created_worktrees.index(staging_before)] = final_before
        run_git_at(repository_path, ["worktree", "move", str(staging_after), str(final_after)])
        context.created_worktrees[context.created_worktrees.index(staging_after)] = final_after
        staging_root = context.staging_root
        if staging_root.exists():
            staging_root.rmdir()
        context.staging_root = None
        verify_snapshot(repository_path, final_before, before_sha)
        verify_snapshot(repository_path, final_after, after_sha)
        verify_source_worktree_state(repository_path, source_worktree_head, source_worktree_ref)

        metadata = make_metadata(
            repository_name,
            repository_path,
            review_root,
            remote,
            before_branch,
            before_ref,
            before_sha,
            final_before,
            after_branch,
            after_ref,
            after_sha,
            final_after,
            source_worktree_head,
            source_worktree_ref,
            source_dirty,
            replacement_performed,
            changed_file_count,
            diff_stat,
            warnings,
            review_role,
            run_id,
        )
        validate_metadata(metadata)
        atomic_write_json(review_root / "review-input.json", metadata)
        validate_metadata(read_json(review_root / "review-input.json"))
        update_run_state(review_root, metadata, "snapshot", "SNAPSHOT_READY")
        return 0, metadata
    except Exception as error:
        cleanup_errors = remove_created_worktrees(repository_path, context)
        if context.staging_root is not None and context.staging_root.exists():
            shutil.rmtree(context.staging_root, ignore_errors=True)
        if context.review_root_created and review_root.exists():
            try:
                if "metadata" in locals():
                    update_run_state(review_root, metadata, "snapshot", "BLOCKED", str(error))
            except OSError:
                pass
        if cleanup_errors:
            raise SnapshotError("Snapshot creation failed; cleanup also failed: " + " | ".join(cleanup_errors))
        raise
    finally:
        remove_lock(context)


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="Configured repository identifier")
    parser.add_argument("--role", choices=("Developer", "Reviewer"), default="Developer", help="Review role (default: Developer)")
    parser.add_argument(
        "--config",
        default=os.environ.get(CONFIG_ENV_VAR, str(DEFAULT_CONFIG_PATH)),
        help=(
            "Repository mapping JSON (default: bundled config, or the "
            f"{CONFIG_ENV_VAR} environment variable)"
        ),
    )
    parser.add_argument("--before", required=True, help="Reviewer-selected before branch/ref")
    parser.add_argument(
        "--before-sha",
        help="Optional full 40-character SHA pin for the before snapshot",
    )
    parser.add_argument("--after", required=True, help="Reviewer-selected after branch/ref")
    parser.add_argument(
        "--after-sha",
        help="Optional full 40-character SHA pin for the after snapshot",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Compatibility flag; each snapshot invocation already replaces the exact managed Review root",
    )
    return parser.parse_args(list(argv))


def main(argv: Iterable[str]) -> int:
    try:
        arguments = parse_arguments(argv)
        code, report = run(arguments)
    except (SnapshotError, review_scope.ReviewScopeError) as error:
        report = {"status": "BLOCKED", "errors": [str(error)], "warnings": []}
        code = 2
    except (OSError, subprocess.SubprocessError) as error:
        report = {"status": "BLOCKED", "errors": [str(error)], "warnings": []}
        code = 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
