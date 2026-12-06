#!/usr/bin/env python3
"""Create a deterministic Tier 0.5 evidence package for a verified review input."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import create_review_snapshot as snapshot_runtime
import review_scope


SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
SCHEMA_PATH = AGENT_DIR / "schemas" / "review-evidence.schema.json"
FUNCTIONAL_JIRA_MAP_SCHEMA_PATH = AGENT_DIR / "schemas" / "functional-jira-map.schema.json"
RULE_CATALOG_PATH = AGENT_DIR / "rules" / "rule-catalog.json"
FULL_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
JIRA_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
CONTROL_NAMES = {
    "catch",
    "for",
    "if",
    "switch",
    "while",
    "sizeof",
}
SOURCE_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
TEST_MARKERS = ("/test/", "/tests/", "_test.", "test_", "test.", "testcase")
BUILD_MARKERS = (
    ".ewp",
    ".ewd",
    ".ewt",
    ".eww",
    ".icf",
    ".xcl",
    ".ipcf",
    ".board",
    "cmakelists.txt",
    "makefile",
    "/build/",
)
GENERATED_MARKERS = (
    "/rzt_gen/",
    "/generated/",
    "/gen/",
    ".generated.",
    ".g.cs",
    ".designer.",
)
IMMUTABLE_EVIDENCE_ARTIFACTS = (
    "changed-files.json",
    "diff.patch",
    "facts/git.json",
    "facts/jira-requirements.json",
    "facts/plan.json",
    "facts/review-scope.json",
    "facts/safety-route.json",
    "facts/standards.json",
    "facts/symbols.json",
    "facts/tests.json",
)
SAFETY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:STO|SIL[123]?|PL[\s_-]*[a-e]?|PFH|SFF|HFT|FFI|CCF|PWM|"
    r"torque|watchdog|safety|safe[\s_-]*state|dangerous[\s_-]+failure|"
    r"diagnostic[\s_-]+coverage|fault[\s_-]+injection)(?![A-Za-z0-9])",
    re.IGNORECASE,
)
FORBIDDEN_PATTERN = re.compile(
    r"\b(?:new|delete|malloc|calloc|realloc|free|dynamic_cast|reinterpret_cast|"
    r"typeid|virtual|throw|catch)\b|<stdarg\.h>",
    re.IGNORECASE,
)


class EvidenceError(Exception):
    """Expected input, Git, transaction, or evidence-generation failure."""


class GitCommandError(EvidenceError):
    """A Git command failed."""

    def __init__(self, repository: Path, arguments: list[str], returncode: int, output: str) -> None:
        self.repository = repository
        self.arguments = arguments
        self.returncode = returncode
        self.output = output.strip()
        command = "git -C " + str(repository) + " " + " ".join(arguments)
        detail = self.output or "no output"
        super().__init__(f"{command} failed with exit code {returncode}: {detail}")


def run_git(repository: Path, arguments: list[str], check: bool = True) -> str:
    """Run Git with deterministic UTF-8 text handling."""
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if check and result.returncode != 0:
        raise GitCommandError(repository, arguments, result.returncode, result.stdout)
    return result.stdout


def run_git_bytes(repository: Path, arguments: list[str], check: bool = True) -> bytes:
    """Run Git and preserve binary patch output."""
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode != 0:
        output = result.stdout + result.stderr
        raise GitCommandError(
            repository,
            arguments,
            result.returncode,
            output.decode("utf-8", errors="replace"),
        )
    return result.stdout


def read_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8-sig") as file_handle:
            return json.load(file_handle)
    except (OSError, json.JSONDecodeError) as error:
        raise EvidenceError(f"Cannot read JSON file {path}: {error}") from error


def read_regular_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise EvidenceError(f"Expected a regular JSON file: {path}")
    return read_json(path)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as file_handle:
            for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as error:
        raise EvidenceError(f"Cannot hash evidence artifact {path}: {error}") from error
    return digest.hexdigest()


def safe_package_file(package: Path, relative_name: Any, label: str) -> Path:
    """Resolve a manifest path as one regular file inside ``package``."""
    if not isinstance(relative_name, str) or not relative_name or "\\" in relative_name:
        raise EvidenceError(f"{label} must be a non-blank forward-slash relative path")
    relative = Path(relative_name)
    if relative.is_absolute() or any(part in {"", ".", ".."} for part in relative.parts):
        raise EvidenceError(f"{label} is not a safe relative path: {relative_name!r}")
    resolved = package.joinpath(*relative.parts)
    if resolved.is_symlink() or not resolved.is_file() or not is_within(resolved, package):
        raise EvidenceError(f"{label} is missing, unsafe, or outside the package: {relative_name}")
    return resolved


def require_sha256(path: Path, expected_digest: Any, label: str) -> None:
    if (
        not isinstance(expected_digest, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_digest) is None
        or file_sha256(path) != expected_digest
    ):
        raise EvidenceError(f"{label} digest mismatch: {path}")


def resolve_schema_reference(schema: dict[str, Any], reference: str) -> dict[str, Any]:
    if not reference.startswith("#/"):
        raise EvidenceError(f"Unsupported JSON schema reference: {reference}")
    value: Any = schema
    for part in reference[2:].split("/"):
        key = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(value, dict) or key not in value:
            raise EvidenceError(f"Unresolvable JSON schema reference: {reference}")
        value = value[key]
    if not isinstance(value, dict):
        raise EvidenceError(f"JSON schema reference does not resolve to an object: {reference}")
    return value


def schema_type_matches(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "null":
        return value is None
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    raise EvidenceError(f"Unsupported JSON schema type: {expected_type}")


def validate_schema_value(
    value: Any,
    schema: dict[str, Any],
    root_schema: dict[str, Any],
    path: str,
) -> None:
    reference = schema.get("$ref")
    if reference is not None:
        if not isinstance(reference, str):
            raise EvidenceError(f"Invalid JSON schema reference at {path}")
        validate_schema_value(value, resolve_schema_reference(root_schema, reference), root_schema, path)
        return
    all_of = schema.get("allOf")
    if all_of is not None:
        if not isinstance(all_of, list) or any(not isinstance(item, dict) for item in all_of):
            raise EvidenceError(f"Invalid allOf schema at {path}")
        for item in all_of:
            validate_schema_value(value, item, root_schema, path)
    condition = schema.get("if")
    if condition is not None:
        if not isinstance(condition, dict):
            raise EvidenceError(f"Invalid conditional schema at {path}")
        try:
            validate_schema_value(value, condition, root_schema, path)
            condition_matches = True
        except EvidenceError:
            condition_matches = False
        selected = schema.get("then") if condition_matches else schema.get("else")
        if selected is not None:
            if not isinstance(selected, dict):
                raise EvidenceError(f"Invalid conditional branch schema at {path}")
            validate_schema_value(value, selected, root_schema, path)
    if "const" in schema and value != schema["const"]:
        raise EvidenceError(f"Schema validation failed at {path}: expected constant {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise EvidenceError(f"Schema validation failed at {path}: value is outside the allowed enum")
    expected_type = schema.get("type")
    if isinstance(expected_type, list):
        allowed_types = [item for item in expected_type if isinstance(item, str)]
        if len(allowed_types) != len(expected_type) or not any(
            schema_type_matches(value, item) for item in allowed_types
        ):
            raise EvidenceError(
                f"Schema validation failed at {path}: expected one of {', '.join(allowed_types)}"
            )
        expected_type = next(item for item in allowed_types if schema_type_matches(value, item))
    elif isinstance(expected_type, str) and not schema_type_matches(value, expected_type):
        raise EvidenceError(f"Schema validation failed at {path}: expected {expected_type}")
    elif expected_type is None:
        if "properties" in schema or "required" in schema or schema.get("additionalProperties") is False:
            expected_type = "object"
            if not schema_type_matches(value, expected_type):
                raise EvidenceError(f"Schema validation failed at {path}: expected object")
        elif "items" in schema or "minItems" in schema or "maxItems" in schema:
            expected_type = "array"
            if not schema_type_matches(value, expected_type):
                raise EvidenceError(f"Schema validation failed at {path}: expected array")
    if expected_type == "object":
        required = schema.get("required", [])
        if not isinstance(required, list):
            raise EvidenceError(f"Invalid required list in JSON schema at {path}")
        missing = [name for name in required if name not in value]
        if missing:
            raise EvidenceError(f"Schema validation failed at {path}: missing {', '.join(missing)}")
        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            raise EvidenceError(f"Invalid properties object in JSON schema at {path}")
        if schema.get("additionalProperties") is False:
            unexpected = sorted(set(value) - set(properties))
            if unexpected:
                raise EvidenceError(
                    f"Schema validation failed at {path}: unexpected fields {', '.join(unexpected)}"
                )
        for name, property_schema in properties.items():
            if name in value:
                if not isinstance(property_schema, dict):
                    raise EvidenceError(f"Invalid property schema for {path}.{name}")
                validate_schema_value(value[name], property_schema, root_schema, f"{path}.{name}")
    elif expected_type == "array":
        minimum_items = schema.get("minItems")
        if isinstance(minimum_items, int) and len(value) < minimum_items:
            raise EvidenceError(f"Schema validation failed at {path}: too few items")
        maximum_items = schema.get("maxItems")
        if isinstance(maximum_items, int) and len(value) > maximum_items:
            raise EvidenceError(f"Schema validation failed at {path}: too many items")
        if schema.get("uniqueItems") is True:
            canonical_items = [
                json.dumps(item, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                for item in value
            ]
            if len(set(canonical_items)) != len(canonical_items):
                raise EvidenceError(f"Schema validation failed at {path}: duplicate array items")
        item_schema = schema.get("items")
        if item_schema is not None:
            if not isinstance(item_schema, dict):
                raise EvidenceError(f"Invalid items schema at {path}")
            for index, item in enumerate(value):
                validate_schema_value(item, item_schema, root_schema, f"{path}[{index}]")
    elif expected_type == "string":
        minimum_length = schema.get("minLength")
        if isinstance(minimum_length, int) and len(value) < minimum_length:
            raise EvidenceError(f"Schema validation failed at {path}: string is too short")
        pattern = schema.get("pattern")
        if isinstance(pattern, str) and re.search(pattern, value) is None:
            raise EvidenceError(f"Schema validation failed at {path}: string does not match pattern")
        if schema.get("format") == "date-time":
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError as error:
                raise EvidenceError(
                    f"Schema validation failed at {path}: invalid date-time"
                ) from error
            if parsed.tzinfo is None:
                raise EvidenceError(
                    f"Schema validation failed at {path}: date-time has no timezone"
                )
    elif expected_type in {"integer", "number"}:
        minimum = schema.get("minimum")
        if isinstance(minimum, (int, float)) and value < minimum:
            raise EvidenceError(f"Schema validation failed at {path}: number is below minimum")


def atomic_write_bytes(path: Path, content: bytes) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=".review-evidence-",
            suffix=".tmp",
            delete=False,
        ) as file_handle:
            temporary_path = Path(file_handle.name)
            file_handle.write(content)
            file_handle.flush()
            os.fsync(file_handle.fileno())
        os.replace(temporary_path, path)
    except OSError as error:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except OSError:
                pass
        raise EvidenceError(f"Cannot atomically write {path}: {error}") from error


def atomic_write_text(path: Path, content: str) -> None:
    atomic_write_bytes(path, content.encode("utf-8"))


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    atomic_write_text(path, json.dumps(value, ensure_ascii=True, indent=2) + "\n")


def path_key(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def paths_equal(left: Path, right: Path) -> bool:
    return path_key(left) == path_key(right)


def is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def validate_jira_package_files(package: Path, manifest: dict[str, Any]) -> None:
    """Verify every copied Jira source artifact against its manifest digest."""
    if package.is_symlink() or not package.is_dir():
        raise EvidenceError(f"Jira evidence package is not a real directory: {package}")
    keys = manifest.get("jira_keys")
    issues = manifest.get("issues")
    if not isinstance(keys, list) or not isinstance(issues, list):
        raise EvidenceError("Jira manifest has no valid key/issue inventory")

    expected_top_level = {
        "jira-manifest.json",
        "commit-jira-index.json",
        "issues",
        "attachments",
        *(f"{key}.md" for key in keys),
    }
    actual_top_level = {entry.name for entry in package.iterdir()}
    if actual_top_level != expected_top_level:
        missing = sorted(expected_top_level - actual_top_level)
        extra = sorted(actual_top_level - expected_top_level)
        raise EvidenceError(
            "Jira package top-level inventory mismatch: "
            f"missing={missing}, extra={extra}"
        )

    expected_files = {"jira-manifest.json"}
    source_index_name = manifest.get("source_index")
    if source_index_name != "commit-jira-index.json":
        raise EvidenceError("Jira manifest source_index is not canonical")
    source_index_path = safe_package_file(package, source_index_name, "Jira source index")
    require_sha256(
        source_index_path,
        manifest.get("source_index_sha256"),
        "Jira source index",
    )
    expected_files.add(source_index_name)

    for item in issues:
        if not isinstance(item, dict):
            raise EvidenceError("Jira manifest contains an invalid issue record")
        key = item.get("key")
        if not isinstance(key, str) or key not in keys:
            raise EvidenceError("Jira manifest contains an issue outside its key inventory")
        markdown_name = item.get("requirement_markdown")
        raw_issue_name = item.get("raw_issue")
        if (
            markdown_name != f"{key}.md"
            or item.get("evidence_markdown") != markdown_name
            or raw_issue_name != f"issues/{key}.json"
        ):
            raise EvidenceError(f"Jira manifest issue paths are not canonical for {key}")
        markdown_path = safe_package_file(package, markdown_name, f"Jira Markdown for {key}")
        raw_issue_path = safe_package_file(package, raw_issue_name, f"raw Jira issue for {key}")
        require_sha256(
            markdown_path,
            item.get("requirement_markdown_sha256"),
            f"Jira Markdown for {key}",
        )
        require_sha256(
            raw_issue_path,
            item.get("raw_issue_sha256"),
            f"raw Jira issue for {key}",
        )
        raw_issue = read_regular_json(raw_issue_path)
        raw_fields = raw_issue.get("fields") if isinstance(raw_issue, dict) else None
        issue_fields_proof = item.get("source_completeness", {}).get("issue_fields")
        if (
            not isinstance(raw_issue, dict)
            or raw_issue.get("key") != key
            or not isinstance(raw_fields, dict)
            or not isinstance(issue_fields_proof, dict)
            or sorted(raw_fields) != issue_fields_proof.get("field_names")
        ):
            raise EvidenceError(
                f"Raw Jira issue field inventory does not match completeness proof for {key}"
            )
        expected_files.update({markdown_name, raw_issue_name})

        attachments = item.get("attachments")
        if not isinstance(attachments, list):
            raise EvidenceError(f"Jira manifest attachment inventory is invalid for {key}")
        for attachment in attachments:
            if not isinstance(attachment, dict):
                raise EvidenceError(f"Jira manifest contains an invalid attachment for {key}")
            local_name = attachment.get("local_path")
            expected_prefix = f"attachments/{key}/"
            if not isinstance(local_name, str) or not local_name.startswith(expected_prefix):
                raise EvidenceError(f"Jira attachment path is not canonical for {key}")
            attachment_path = safe_package_file(
                package,
                local_name,
                f"Jira attachment for {key}",
            )
            require_sha256(
                attachment_path,
                attachment.get("sha256"),
                f"Jira attachment for {key}",
            )
            expected_files.add(local_name)
            extracted_name = attachment.get("extracted_text_path")
            if extracted_name is not None:
                if (
                    not isinstance(extracted_name, str)
                    or not extracted_name.startswith(expected_prefix)
                ):
                    raise EvidenceError(f"Jira extracted-text path is not canonical for {key}")
                extracted_path = safe_package_file(
                    package,
                    extracted_name,
                    f"Jira extracted attachment text for {key}",
                )
                require_sha256(
                    extracted_path,
                    attachment.get("extracted_text_sha256"),
                    f"Jira extracted attachment text for {key}",
                )
                expected_files.add(extracted_name)

    actual_files = {
        entry.relative_to(package).as_posix()
        for entry in package.rglob("*")
        if entry.is_file() and not entry.is_symlink()
    }
    if any(entry.is_symlink() for entry in package.rglob("*")):
        raise EvidenceError(f"Jira package contains an unsafe link: {package}")
    if actual_files != expected_files:
        missing = sorted(expected_files - actual_files)
        extra = sorted(actual_files - expected_files)
        raise EvidenceError(
            "Jira package file inventory mismatch: "
            f"missing={missing}, extra={extra}"
        )


def validate_evidence_artifact_digests(package: Path, manifest: dict[str, Any]) -> None:
    """Validate the immutable generated inputs consumed by every review lane."""
    records = manifest.get("artifact_digests")
    if not isinstance(records, list):
        raise EvidenceError("Evidence manifest has no artifact digest inventory")
    by_path: dict[str, dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != {"path", "sha256"}:
            raise EvidenceError("Evidence manifest contains an invalid artifact digest record")
        relative_name = record.get("path")
        if not isinstance(relative_name, str) or relative_name in by_path:
            raise EvidenceError("Evidence manifest contains a duplicate or invalid artifact path")
        by_path[relative_name] = record
    expected = set(IMMUTABLE_EVIDENCE_ARTIFACTS)
    if set(by_path) != expected:
        raise EvidenceError(
            "Evidence artifact digest inventory is incomplete: "
            f"missing={sorted(expected - set(by_path))}, extra={sorted(set(by_path) - expected)}"
        )
    for relative_name in IMMUTABLE_EVIDENCE_ARTIFACTS:
        artifact = safe_package_file(package, relative_name, "Evidence artifact")
        require_sha256(
            artifact,
            by_path[relative_name].get("sha256"),
            f"Evidence artifact {relative_name}",
        )


def validate_sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not FULL_SHA_PATTERN.fullmatch(value):
        raise EvidenceError(f"review-input field {label} must be a 40-character lowercase SHA")
    return value


def validate_review_input(input_path: Path) -> dict[str, Any]:
    try:
        snapshot_runtime.reject_path_links(input_path)
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error
    if input_path.is_symlink() or not input_path.is_file():
        raise EvidenceError(f"Review input is not a regular file: {input_path}")
    value = read_json(input_path)
    if not isinstance(value, dict):
        raise EvidenceError(f"Review input is not a JSON object: {input_path}")
    required = {
        "schema_version",
        "repository",
        "repository_path",
        "review_root",
        "before_sha",
        "before_snapshot",
        "after_sha",
        "after_snapshot",
        "comparison",
        "verification",
        "status",
    }
    missing = sorted(required - set(value))
    if missing:
        raise EvidenceError(f"Review input is missing fields: {', '.join(missing)}")
    if value.get("schema_version") != "1.0":
        raise EvidenceError("Only review-input schema version 1.0 is supported")
    if value.get("status") not in {"READY_FOR_REVIEW", "READY_WITH_WARNING"}:
        raise EvidenceError("Tier 0 input must be READY_FOR_REVIEW or READY_WITH_WARNING")
    verification = value.get("verification")
    if not isinstance(verification, dict) or not verification or not all(value is True for value in verification.values()):
        raise EvidenceError("Tier 0 verification is incomplete or contains a false result")
    before_sha = validate_sha(value["before_sha"], "before_sha")
    after_sha = validate_sha(value["after_sha"], "after_sha")
    if before_sha == after_sha:
        raise EvidenceError("before_sha and after_sha must identify different commits")
    comparison = value.get("comparison")
    if (
        not isinstance(comparison, dict)
        or comparison.get("mode") != "linear_range"
        or comparison.get("commit_range") != f"{before_sha}..{after_sha}"
        or comparison.get("ancestry_verified") is not True
    ):
        raise EvidenceError(
            "Tier 0 input does not prove the required linear before..after ancestry contract"
        )
    for field in ("repository_path", "review_root", "before_snapshot", "after_snapshot"):
        if not isinstance(value[field], str) or not value[field].strip():
            raise EvidenceError(f"review-input field {field} must be non-blank")
    try:
        snapshot_runtime.validate_metadata(value)
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error
    return value


def load_evidence_schema() -> dict[str, Any]:
    schema = read_json(SCHEMA_PATH)
    if not isinstance(schema, dict) or schema.get("$id") != "review-evidence.schema.json":
        raise EvidenceError(f"Evidence schema is missing or invalid: {SCHEMA_PATH}")
    return schema


def validate_evidence_schema() -> None:
    load_evidence_schema()


def validate_evidence_manifest(manifest: dict[str, Any]) -> None:
    schema = load_evidence_schema()
    validate_schema_value(manifest, schema, schema, "$manifest")


def load_functional_jira_map_schema() -> dict[str, Any]:
    schema = read_json(FUNCTIONAL_JIRA_MAP_SCHEMA_PATH)
    if not isinstance(schema, dict) or schema.get("$id") != "functional-jira-map.schema.json":
        raise EvidenceError(
            f"Functional Jira map schema is missing or invalid: {FUNCTIONAL_JIRA_MAP_SCHEMA_PATH}"
        )
    return schema


def validate_functional_jira_map(value: dict[str, Any]) -> None:
    schema = load_functional_jira_map_schema()
    validate_schema_value(value, schema, schema, "$functional_jira_map")
    if value.get("status") == "PENDING_REVIEW_DERIVATION":
        if value.get("groups"):
            raise EvidenceError("Pending functional Jira map must not contain inferred groups")
        if value.get("derived_at_utc") is not None or value.get("derived_by") is not None:
            raise EvidenceError("Pending functional Jira map must not claim derivation provenance")


def verify_snapshot(snapshot: Path, expected_sha: str) -> None:
    if snapshot.is_symlink() or not snapshot.is_dir():
        raise EvidenceError(f"Snapshot is not a real directory: {snapshot}")
    actual_sha = run_git(snapshot, ["rev-parse", "HEAD"]).strip()
    if actual_sha != expected_sha:
        raise EvidenceError(
            f"Snapshot SHA mismatch at {snapshot}: expected {expected_sha}, got {actual_sha}"
        )
    status = run_git(snapshot, ["status", "--porcelain", "--untracked-files=all"]).strip()
    if status:
        raise EvidenceError(f"Snapshot is not clean: {snapshot}")


def verify_registered_snapshot(repository: Path, snapshot: Path, expected_sha: str) -> None:
    """Require the snapshot to remain a worktree registered by the source repo."""
    output = run_git(repository, ["worktree", "list", "--porcelain"])
    current_path: Path | None = None
    current_head: str | None = None
    records: list[tuple[Path, str | None]] = []
    for line in [*output.splitlines(), ""]:
        if not line:
            if current_path is not None:
                records.append((current_path, current_head))
            current_path = None
            current_head = None
        elif line.startswith("worktree "):
            if current_path is not None:
                records.append((current_path, current_head))
            current_path = Path(line[len("worktree ") :]).resolve()
            current_head = None
        elif line.startswith("HEAD "):
            current_head = line[len("HEAD ") :].strip()
    for registered_path, registered_head in records:
        if paths_equal(registered_path, snapshot):
            if registered_head != expected_sha:
                raise EvidenceError(
                    f"Registered snapshot SHA mismatch at {snapshot}: "
                    f"expected {expected_sha}, got {registered_head}"
                )
            return
    raise EvidenceError(f"Snapshot is not registered by the source repository: {snapshot}")


def verify_input_snapshots(input_path: Path, metadata: dict[str, Any]) -> tuple[Path, Path, Path, Path]:
    repository = snapshot_runtime.absolute_path(metadata["repository_path"])
    review_root = snapshot_runtime.absolute_path(metadata["review_root"])
    before_snapshot = snapshot_runtime.absolute_path(metadata["before_snapshot"])
    after_snapshot = snapshot_runtime.absolute_path(metadata["after_snapshot"])
    try:
        snapshot_runtime.validate_review_layout(repository, review_root)
        for path in (before_snapshot, after_snapshot):
            snapshot_runtime.reject_path_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error
    if not repository.is_dir() or not review_root.is_dir():
        raise EvidenceError("Configured repository or review root does not exist")
    if not paths_equal(input_path.parent, review_root):
        raise EvidenceError("review-input.json is not located under its declared review_root")
    if not is_within(before_snapshot, review_root) or not is_within(after_snapshot, review_root):
        raise EvidenceError("Declared snapshots must be located under the declared review_root")
    source_top = Path(run_git(repository, ["rev-parse", "--show-toplevel"]).strip()).resolve()
    if not paths_equal(source_top, repository):
        raise EvidenceError("repository_path does not match the source Git worktree top-level")
    verify_snapshot(before_snapshot, validate_sha(metadata["before_sha"], "before_sha"))
    verify_snapshot(after_snapshot, validate_sha(metadata["after_sha"], "after_sha"))
    verify_registered_snapshot(repository, before_snapshot, metadata["before_sha"])
    verify_registered_snapshot(repository, after_snapshot, metadata["after_sha"])
    return repository, review_root, before_snapshot, after_snapshot


def validate_jira_source_completeness(item: dict[str, Any]) -> None:
    key = item.get("key", "unknown")
    completeness = item.get("source_completeness")
    if not isinstance(completeness, dict):
        raise EvidenceError(f"Jira issue {key} has no source completeness evidence")
    issue_fields = completeness.get("issue_fields")
    comments = completeness.get("comments")
    attachments = completeness.get("attachments")
    if (
        not isinstance(issue_fields, dict)
        or issue_fields.get("status") != "COMPLETE"
        or issue_fields.get("requested_fields") != "*all"
        or not isinstance(issue_fields.get("field_names"), list)
        or not issue_fields["field_names"]
        or any(
            not isinstance(name, str) or not name
            for name in issue_fields["field_names"]
        )
        or issue_fields["field_names"] != sorted(set(issue_fields["field_names"]))
    ):
        raise EvidenceError(f"Jira issue fields are not complete for {key}")
    if not isinstance(comments, dict) or not isinstance(attachments, dict):
        raise EvidenceError(f"Jira comments/attachments completeness is missing for {key}")
    comments_count = item.get("comments_count")
    attachment_records = item.get("attachments")
    if not isinstance(comments_count, int) or isinstance(comments_count, bool) or comments_count < 0:
        raise EvidenceError(f"Jira issue {key} has an invalid comments_count")
    if not isinstance(attachment_records, list):
        raise EvidenceError(f"Jira issue {key} has an invalid attachment list")
    expected = (
        (comments, comments_count, "pagination_complete", "comments"),
        (attachments, len(attachment_records), "listing_complete", "attachments"),
    )
    for record, actual_count, completion_field, label in expected:
        if (
            record.get("status") != "COMPLETE"
            or record.get(completion_field) is not True
            or record.get("total_reported") != actual_count
            or record.get("items_collected") != actual_count
        ):
            raise EvidenceError(f"Jira {label} completeness proof is inconsistent for {key}")
    if (
        attachments.get("artifacts_downloaded") != len(attachment_records)
        or attachments.get("content_download_complete") is not True
    ):
        raise EvidenceError(f"Jira attachment content collection is incomplete for {key}")
    roles = item.get("evidence_roles")
    if not isinstance(roles, dict):
        raise EvidenceError(f"Jira issue {key} has no evidence authority classification")
    expected_roles = {
        "issue_fields": ("ISSUE_FIELD", "REQUIREMENT_EVIDENCE_REQUIRING_REVIEW_INTERPRETATION"),
        "comments": ("COMMENT", "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE"),
        "attachments": ("ATTACHMENT", "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE"),
    }
    for name, (authority, role) in expected_roles.items():
        record = roles.get(name)
        if not isinstance(record, dict) or record.get("authority") != authority or record.get("role") != role:
            raise EvidenceError(f"Jira evidence role {name} is invalid for {key}")


def jira_requirements_source(review_root: Path, metadata: dict[str, Any]) -> tuple[dict[str, Any], Path] | None:
    """Validate the optional SHA-bound Jira package and return its manifest and root."""
    package = review_root / "review_input"
    if not package.exists():
        return None
    if package.is_symlink() or not package.is_dir():
        raise EvidenceError(f"Managed Jira input is not a real directory: {package}")
    manifest_path = package / "jira-manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        return None
    manifest = read_regular_json(manifest_path)
    if not isinstance(manifest, dict):
        raise EvidenceError(f"Jira manifest is not an object: {manifest_path}")
    if (
        manifest.get("schema_version") != "1.0"
        or manifest.get("repository") != metadata.get("repository")
        or manifest.get("before_sha") != metadata.get("before_sha")
        or manifest.get("after_sha") != metadata.get("after_sha")
        or manifest.get("status") != "READY_FOR_REVIEW_REQUIREMENTS"
    ):
        raise EvidenceError("Jira manifest is stale, incomplete, or has the wrong review identity")
    if "run_id" in metadata and (
        manifest.get("run_id") != metadata["run_id"]
        or manifest.get("review_role") != metadata["review_role"]
    ):
        raise EvidenceError("Jira manifest has the wrong run_id or review_role")
    keys = manifest.get("jira_keys")
    issues = manifest.get("issues")
    if (
        not isinstance(keys, list)
        or not keys
        or any(not isinstance(key, str) or JIRA_KEY_PATTERN.fullmatch(key) is None for key in keys)
        or len(keys) != len(set(keys))
    ):
        raise EvidenceError("Jira manifest has no valid Jira key list")
    if (
        not isinstance(issues, list)
        or len(issues) != len(keys)
        or {item.get("key") for item in issues if isinstance(item, dict)} != set(keys)
    ):
        raise EvidenceError("Jira manifest issue records do not cover exactly its Jira keys")
    if manifest.get("collection_assurance") not in {
        "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED",
        "COLLECTOR_VERIFIED",
    }:
        raise EvidenceError("Jira manifest has no supported collection assurance")
    collection_source = manifest.get("collection_source")
    source_export = manifest.get("source_export")
    if collection_source == "mcp-export":
        if (
            manifest.get("collection_assurance") != "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED"
            or not isinstance(source_export, dict)
            or source_export.get("schema") != "jira-source-export.schema.json"
            or source_export.get("jira_base_url") != manifest.get("jira_base_url")
            or not isinstance(source_export.get("source_request_id"), str)
            or not source_export["source_request_id"].strip()
            or not isinstance(manifest.get("source_export_sha256"), str)
            or SHA256_PATTERN.fullmatch(manifest["source_export_sha256"]) is None
            or source_export.get("source_export_sha256")
            != manifest.get("source_export_sha256")
        ):
            raise EvidenceError("Jira MCP manifest provenance is incomplete or inconsistent")
    elif collection_source == "jira-rest":
        if (
            manifest.get("collection_assurance") != "COLLECTOR_VERIFIED"
            or source_export is not None
            or manifest.get("source_export_sha256") is not None
        ):
            raise EvidenceError("Jira REST manifest provenance is incomplete or inconsistent")
    else:
        raise EvidenceError("Jira manifest collection_source is unsupported")
    evidence_policy = manifest.get("evidence_policy")
    if (
        not isinstance(evidence_policy, dict)
        or evidence_policy.get("comments") != "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE"
        or evidence_policy.get("attachments") != "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE"
        or evidence_policy.get("functional_mapping") != "DEFERRED_TO_REVIEW_REASONING"
    ):
        raise EvidenceError("Jira manifest evidence interpretation policy is missing or unsafe")
    for item in issues:
        if not isinstance(item, dict):
            raise EvidenceError("Jira manifest contains an invalid issue record")
        validate_jira_source_completeness(item)
    validate_jira_package_files(package, manifest)
    return manifest, package


def build_jira_requirements_facts(
    review_root: Path,
    metadata: dict[str, Any],
) -> tuple[dict[str, Any], Path | None]:
    source = jira_requirements_source(review_root, metadata)
    if source is None:
        return {
            "schema_version": "1.0",
            "status": "BLOCKED",
            "repository": metadata["repository"],
            "before_sha": metadata["before_sha"],
            "after_sha": metadata["after_sha"],
            "jira_keys": [],
            "package_root": None,
            "evidence_policy": {
                "formal_requirement_status": "NOT_ASSUMED_FROM_JIRA_MATERIAL_ALONE",
                "comments": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
                "attachments": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
                "functional_mapping": "BLOCKED_WITHOUT_JIRA_EVIDENCE",
            },
            "functional_mapping_status": "BLOCKED",
            "detail": "No complete SHA-bound Jira requirements package is available",
        }, None
    manifest, package = source
    return {
        "schema_version": "1.0",
        "status": "READY",
        "repository": metadata["repository"],
        "before_sha": metadata["before_sha"],
        "after_sha": metadata["after_sha"],
        "jira_keys": manifest["jira_keys"],
        "collection_source": manifest.get("collection_source", "unknown"),
        "collection_assurance": manifest["collection_assurance"],
        "evidence_policy": manifest["evidence_policy"],
        "commits_without_jira_keys": manifest.get("commits_without_jira_keys", []),
        "warnings": manifest.get("warnings", []),
        "functional_mapping_status": "PENDING_REVIEW_DERIVATION",
        "manifest": "jira-requirements/jira-manifest.json",
        "requirements": [
            {
                "key": item["key"],
                "markdown": "jira-requirements/" + item["requirement_markdown"],
                "markdown_sha256": item["requirement_markdown_sha256"],
                "raw_issue": "jira-requirements/" + item["raw_issue"],
                "raw_issue_sha256": item["raw_issue_sha256"],
                "comments_count": item.get("comments_count", 0),
                "attachments": item.get("attachments", []),
                "source_completeness": item["source_completeness"],
                "evidence_roles": item["evidence_roles"],
            }
            for item in manifest["issues"]
        ],
        "detail": (
            "All referenced Jira evidence is present with completeness and authority metadata; "
            "functional interpretation remains review work"
        ),
    }, package


def parse_name_status(raw: str) -> list[dict[str, Any]]:
    fields = raw.split("\0")
    records: list[dict[str, Any]] = []
    index = 0
    while index < len(fields) and fields[index]:
        status_detail = fields[index]
        if index + 2 >= len(fields):
            raise EvidenceError("Unexpected NUL-delimited name-status output")
        if status_detail[:1] in {"R", "C"}:
            old_path = fields[index + 1]
            new_path = fields[index + 2]
            index += 3
        else:
            old_path = None if status_detail[:1] != "D" else fields[index + 1]
            new_path = None if status_detail[:1] == "D" else fields[index + 1]
            index += 2
        records.append(
            {
                "status": status_detail[:1],
                "status_detail": status_detail,
                "old_path": old_path,
                "new_path": new_path,
            }
        )
    return records


def parse_numstat(raw: str) -> dict[str, tuple[int | None, int | None]]:
    values: dict[str, tuple[int | None, int | None]] = {}
    for line in raw.splitlines():
        fields = line.split("\t")
        if len(fields) < 3:
            continue
        added = None if fields[0] == "-" else int(fields[0])
        deleted = None if fields[1] == "-" else int(fields[1])
        path = fields[-1]
        if " => " in path:
            path = path.rsplit(" => ", 1)[-1].strip("{}")
        values[path] = (added, deleted)
    return values


def parse_numstat_zero(raw: str) -> dict[str, tuple[int | None, int | None]]:
    """Read NUL-delimited paths, including rename endpoints and embedded whitespace."""
    values: dict[str, tuple[int | None, int | None]] = {}
    chunks = raw.split("\0")
    index = 0
    while index < len(chunks) and chunks[index]:
        fields = chunks[index].split("\t", 2)
        index += 1
        if len(fields) != 3:
            raise EvidenceError("Unexpected NUL-delimited numstat output")
        added, deleted, path = fields
        if not path:
            if index + 1 >= len(chunks):
                raise EvidenceError("Incomplete rename in NUL-delimited numstat output")
            path = chunks[index + 1]
            index += 2
        values[path] = (None if added == "-" else int(added), None if deleted == "-" else int(deleted))
    return values


def path_categories(path: str) -> list[str]:
    normalized = "/" + path.replace("\\", "/").lower().strip("/") + "/"
    categories: list[str] = []
    if any(marker in normalized for marker in TEST_MARKERS):
        categories.append("test")
    if any(marker in normalized for marker in GENERATED_MARKERS):
        categories.append("generated")
    if any(marker in normalized for marker in BUILD_MARKERS):
        categories.append("build")
    suffix = Path(path).suffix.lower()
    if suffix in SOURCE_EXTENSIONS:
        categories.append("source")
    elif suffix in {".md", ".txt", ".rst", ".adoc"}:
        categories.append("documentation")
    elif suffix in {".json", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".conf"}:
        categories.append("configuration")
    if not categories:
        categories.append("other")
    return list(dict.fromkeys(categories))


def build_changed_files(
    repository: Path,
    before_sha: str,
    after_sha: str,
    ignore_entries: list[str] | None = None,
) -> tuple[list[dict[str, Any]], str, str]:
    pathspecs = review_scope.git_pathspecs(ignore_entries) if ignore_entries is not None else []
    name_status_raw = run_git(
        repository,
        ["diff", "--name-status", "--find-renames", "-z", "--no-ext-diff", before_sha, after_sha, *pathspecs],
    )
    numstat_raw = run_git(
        repository,
        ["diff", "--numstat", "--find-renames", *(["-z"] if ignore_entries is not None else []), "--no-ext-diff", before_sha, after_sha, *pathspecs],
    )
    numstat = parse_numstat_zero(numstat_raw) if ignore_entries is not None else parse_numstat(numstat_raw)
    records = parse_name_status(name_status_raw)
    for record in records:
        if ignore_entries is not None and any(
            review_scope.is_ignored(path, ignore_entries)
            for path in (record["old_path"], record["new_path"]) if path
        ):
            raise EvidenceError("Git returned a changed path outside the declared Review scope")
        lookup_path = record["new_path"] or record["old_path"]
        added, deleted = numstat.get(lookup_path, (None, None))
        record["added_lines"] = added
        record["deleted_lines"] = deleted
        record["categories"] = path_categories(lookup_path)
    return records, name_status_raw, numstat_raw


def build_review_scope(
    repository: Path, review_root: Path, before_sha: str, after_sha: str,
    ignore_entries: list[str],
) -> dict[str, Any]:
    """Inventory both rename endpoints so exclusion decisions remain auditable."""
    raw = run_git(repository, ["diff", "--name-only", "--no-renames", "-z", "--no-ext-diff", before_sha, after_sha, "--"])
    paths = sorted({path for path in raw.split("\0") if path})
    ignored = [path for path in paths if review_scope.is_ignored(path, ignore_entries)]
    reviewed = [path for path in paths if not review_scope.is_ignored(path, ignore_entries)]
    return {
        "schema_version": "1.0", "before_sha": before_sha, "after_sha": after_sha,
        "ignore_file": review_scope.IGNORE_FILE,
        "ignore_file_sha256": review_scope.ignore_file_sha256(review_root),
        "ignore_entries": ignore_entries,
        "ignored_changed_paths": ignored,
        "reviewed_changed_paths": reviewed,
        "status": "READY" if reviewed else "NO_REVIEWABLE_CHANGES",
    }


def commit_info(repository: Path, sha: str) -> dict[str, str]:
    output = run_git(
        repository,
        [
            "show",
            "-s",
            "--format=%H%x00%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%s",
            sha,
        ],
    ).strip("\x00\r\n")
    fields = output.split("\x00", 7)
    if len(fields) != 8:
        raise EvidenceError(f"Cannot read commit metadata for {sha}")
    return {
        "sha": fields[0],
        "author": fields[1],
        "author_email": fields[2],
        "authored_at": fields[3],
        "committer": fields[4],
        "committer_email": fields[5],
        "committed_at": fields[6],
        "subject": fields[7],
    }


def range_commits(repository: Path, before_sha: str, after_sha: str) -> list[dict[str, str]]:
    output = run_git(repository, ["rev-list", "--reverse", "--topo-order", f"{before_sha}..{after_sha}"])
    shas = [line.strip() for line in output.splitlines() if FULL_SHA_PATTERN.fullmatch(line.strip())]
    return [commit_info(repository, sha) for sha in shas]


def build_git_facts(
    metadata: dict[str, Any],
    repository: Path,
    before_sha: str,
    after_sha: str,
    changed_files: list[dict[str, Any]],
    diff_stat: str,
    ignore_entries: list[str] | None = None,
) -> dict[str, Any]:
    ancestor_result = subprocess.run(
        ["git", "-C", str(repository), "merge-base", "--is-ancestor", before_sha, after_sha],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if ancestor_result.returncode == 0:
        branch_order = {
            "status": "PASS",
            "detail": "before is an ancestor of after; before..after is the authoritative commit range",
        }
    elif ancestor_result.returncode == 1:
        raise EvidenceError(
            "before commit is not an ancestor of after commit; evidence generation is blocked "
            "because the commit/Jira scope would be ambiguous"
        )
    else:
        detail = ancestor_result.stderr.decode("utf-8", errors="replace").strip()
        raise EvidenceError(f"Cannot verify before/after ancestry: {detail or 'merge-base failed'}")
    return {
        "schema_version": "1.0",
        "repository": metadata["repository"],
        "repository_path": str(repository),
        "before_sha": before_sha,
        "after_sha": after_sha,
        "before_branch": metadata.get("before_branch", ""),
        "after_branch": metadata.get("after_branch", ""),
        "after_commit": commit_info(repository, after_sha),
        "commits_between": range_commits(repository, before_sha, after_sha),
        "changed_file_count": len(changed_files),
        "diff_stat": diff_stat,
        "branch_order": branch_order,
        "source_worktree_dirty": metadata.get("source_worktree_dirty"),
        "commands": [subprocess.list2cmdline([
            "git", "diff", mode, "--find-renames", before_sha, after_sha,
            *(review_scope.git_pathspecs(ignore_entries) if ignore_entries is not None else []),
        ]) for mode in ("--name-status", "--numstat", "--stat")],
    }


def added_lines_by_file(patch_text: str) -> dict[str, list[str]]:
    current_file = ""
    lines: dict[str, list[str]] = {}
    for line in patch_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
            lines.setdefault(current_file, [])
        elif current_file and line.startswith("+") and not line.startswith("+++"):
            lines[current_file].append(line[1:])
    return lines


def build_symbol_facts(after_snapshot: Path, patch_text: str, ignore_entries: list[str] | None = None) -> dict[str, Any]:
    added_by_file = added_lines_by_file(patch_text)
    function_pattern = re.compile(r"\b([A-Za-z_]\w*(?:::[A-Za-z_]\w*)?)\s*\(")
    type_pattern = re.compile(r"\b(?:class|struct|enum|union|namespace)\s+([A-Za-z_]\w*)")
    macro_pattern = re.compile(r"^\s*#\s*define\s+([A-Za-z_]\w*)")
    hints: list[dict[str, str]] = []
    names: set[str] = set()
    for file_path, lines in added_by_file.items():
        if ignore_entries is not None and review_scope.is_ignored(file_path, ignore_entries):
            continue
        for line in lines:
            for match in function_pattern.finditer(line):
                name = match.group(1)
                short_name = name.rsplit("::", 1)[-1]
                if short_name in CONTROL_NAMES or len(short_name) < 2:
                    continue
                names.add(name)
                hints.append({"kind": "call_or_definition", "name": name, "file": file_path})
            for match in type_pattern.finditer(line):
                names.add(match.group(1))
                hints.append({"kind": "type", "name": match.group(1), "file": file_path})
            macro_match = macro_pattern.match(line)
            if macro_match:
                names.add(macro_match.group(1))
                hints.append({"kind": "macro", "name": macro_match.group(1), "file": file_path})
    unique_hints = sorted(
        {json.dumps(item, sort_keys=True): item for item in hints}.values(),
        key=lambda item: (item["name"], item["file"], item["kind"]),
    )
    search_names = sorted(names)[:32]
    references: list[dict[str, Any]] = []
    search_status = "NOT_APPLICABLE"
    search_detail = "No stable symbol names were found in added lines"
    if search_names:
        # Git -E uses POSIX ERE, whose grouping syntax has no (?:...) form.
        pattern = "(" + "|".join(re.escape(name) for name in search_names) + ")"
        output = run_git(after_snapshot, ["grep", "-n", "-I", "-E", pattern,
            *(review_scope.git_pathspecs(ignore_entries) if ignore_entries is not None else ["--"])], check=False)
        if output:
            for line in output.splitlines()[:200]:
                file_name, separator, remainder = line.partition(":")
                line_number, separator_two, text = remainder.partition(":")
                if separator and separator_two and line_number.isdigit():
                    if ignore_entries is not None and review_scope.is_ignored(file_name, ignore_entries):
                        continue
                    references.append(
                        {"file": file_name, "line": int(line_number), "text": text[:240]}
                    )
        search_status = "PASS" if output else "WARN"
        search_detail = "Heuristic text references only; use LSP for semantic callers"
    return {
        "schema_version": "1.0",
        "method": "added-line regular-expression hints plus git grep text search",
        "semantic": False,
        "symbol_hints": unique_hints,
        "reference_search": {
            "status": search_status,
            "detail": search_detail,
            "names_searched": search_names,
            "references": references,
            "truncated": bool(output and len(output.splitlines()) > 200) if search_names else False,
        },
    }


def build_tests_facts(changed_files: list[dict[str, Any]]) -> dict[str, Any]:
    test_files = [
        record["new_path"] or record["old_path"]
        for record in changed_files
        if "test" in record["categories"]
    ]
    source_files = [
        record["new_path"] or record["old_path"]
        for record in changed_files
        if "source" in record["categories"]
    ]
    return {
        "schema_version": "1.0",
        "changed_test_files": test_files,
        "changed_source_files": source_files,
        "test_discovery": {
            "status": "PASS" if test_files else "WARN",
            "detail": "Changed test files were identified" if test_files else "No changed test file was identified",
        },
        "execution": {
            "status": "NOT_RUN",
            "detail": "Product tests were deliberately not executed by Tier 0.5 evidence generation",
        },
        "coverage": {
            "status": "NOT_RUN",
            "detail": "Coverage evidence must be supplied by the project test pipeline",
        },
    }


def build_standards_facts(after_snapshot: Path, patch_text: str, changed_files: list[dict[str, Any]]) -> dict[str, Any]:
    added_text = "\n".join(
        line[1:]
        for line in patch_text.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )
    source_files = [
        record["new_path"] or record["old_path"]
        for record in changed_files
        if "source" in record["categories"]
    ]
    forbidden_hits = sorted(set(match.group(0) for match in FORBIDDEN_PATTERN.finditer(added_text)))
    rule_catalog = read_json(RULE_CATALOG_PATH)
    catalog_rules = rule_catalog.get("rules") if isinstance(rule_catalog, dict) else None
    if not isinstance(catalog_rules, list) or not catalog_rules:
        raise EvidenceError(f"Review rule catalog has no non-empty rules array: {RULE_CATALOG_PATH}")
    candidate_rule_hits: list[dict[str, Any]] = []
    for rule in catalog_rules:
        verification = rule.get("verification") if isinstance(rule, dict) else None
        if not isinstance(verification, dict) or verification.get("mode") != "CANDIDATE_SCAN":
            continue
        matches: set[str] = set()
        for pattern in verification.get("patterns", []):
            try:
                matches.update(
                    match.group(0)[:160]
                    for match in re.finditer(pattern, added_text, re.MULTILINE)
                )
            except (re.error, TypeError) as error:
                raise EvidenceError(
                    f"Invalid candidate pattern for rule {rule.get('id')}: {error}"
                ) from error
        candidate_rule_hits.append(
            {
                "rule_id": rule.get("id"),
                "status": "CANDIDATE_FOUND" if matches else "NO_CANDIDATE",
                "matches": sorted(matches),
                "proof_limit": "Lexical scan only; inspect changed code context before any finding or PASS claim",
            }
        )
    clang_format_path = after_snapshot / ".clang-format"
    return {
        "schema_version": "1.0",
        "review_rule_catalog": {
            "status": "READY",
            "path": ".aiMotion/agent/code-review-agent/rules/rule-catalog.json",
            "sha256": file_sha256(RULE_CATALOG_PATH),
            "catalog": rule_catalog,
        },
        "changed_source_files": source_files,
        "clang_format_file": {
            "status": "PASS" if clang_format_path.is_file() else "WARN",
            "path": ".clang-format",
        },
        "heuristic_added_line_hits": {
            "status": "CANDIDATE_FOUND" if forbidden_hits else "NO_CANDIDATE",
            "forbidden_constructs": forbidden_hits,
            "detail": "Compatibility scan only; absence is not standards PASS",
        },
        "candidate_rule_hits": candidate_rule_hits,
        "tool_checks": [
            {
                "id": "clang-format",
                "status": "NOT_RUN",
                "detail": "Formatting was not changed or executed by the evidence generator",
            },
            {
                "id": "cppcheck",
                "status": "NOT_RUN",
                "detail": "Static analysis was not executed by the evidence generator",
            },
            {
                "id": "coverity",
                "status": "NOT_RUN",
                "detail": "Certified analysis evidence must come from the project pipeline",
            },
            {
                "id": "product-build",
                "status": "NOT_RUN",
                "detail": "Product build was not executed by the evidence generator",
            },
        ],
    }


def build_functional_jira_map_template(
    metadata: dict[str, Any],
    changed_files: list[dict[str, Any]],
    jira_requirements: dict[str, Any],
    review_scope_status: str | None = None,
) -> dict[str, Any]:
    """Create a non-inferential handoff that the merged reviewer must resolve."""
    changed_paths = [
        record["new_path"] or record["old_path"]
        for record in changed_files
        if record.get("new_path") or record.get("old_path")
    ]
    jira_ready = jira_requirements.get("status") == "READY"
    value = {
        "schema_version": "1.0",
        "status": "PENDING_REVIEW_DERIVATION" if jira_ready else "BLOCKED",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "derived_at_utc": None,
        "derived_by": None,
        "repository": metadata["repository"],
        "before_sha": metadata["before_sha"],
        "after_sha": metadata["after_sha"],
        "derivation_stage": "BEFORE_SPECIALIST_DISPATCH",
        "source_artifacts": [
            "diff.patch",
            "changed-files.json",
            "facts/git.json",
            "facts/symbols.json",
            "facts/jira-requirements.json",
            "jira-requirements/",
        ],
        "allowed_jira_keys": list(jira_requirements.get("jira_keys", [])),
        "derivation_rules": [
            "Derive functional groups from code paths, symbols, call relationships, and diff behavior; never from filenames alone.",
            "Link a group only to Jira keys in allowed_jira_keys and cite the exact evidence authority and artifact location.",
            "A direct Jira citation must belong to the same key: fields/comments use that key's Markdown and attachments use that key's Markdown or attachment directory.",
            "Treat comments and attachments as contextual, non-authoritative evidence unless an applicable governance rule proves otherwise.",
            "Use mapping_status UNMAPPED with an empty jira_links array when evidence does not support a link; do not guess.",
            "Use mapping_status AMBIGUOUS and explain limitations when multiple interpretations remain plausible.",
            "Set status READY only after every changed file has GROUPED or UNMAPPED coverage; READY means derivation is complete, not that every group maps to Jira.",
            "Keep group code_scope.files and file_coverage.group_ids bidirectionally consistent.",
        ],
        "groups": [],
        "file_coverage": [
            {
                "path": path,
                "status": "PENDING",
                "group_ids": [],
                "rationale": "Awaiting review-time functional grouping from code and diff evidence.",
            }
            for path in changed_paths
        ],
        "blocking_reasons": (
            []
            if jira_ready
            else ["A complete SHA-bound Jira evidence package is unavailable; Jira links cannot be derived."]
        ),
    }
    if jira_ready and not changed_paths and review_scope_status == "NO_REVIEWABLE_CHANGES":
        value["status"] = "READY"
        value["derived_at_utc"] = value["generated_at_utc"]
        value["derived_by"] = "review-scope/no-reviewable-changes"
        value["derivation_rules"].append("facts/review-scope.json proves there are no reviewable changed paths; no functional groups were inferred.")
    validate_functional_jira_map(value)
    return value


def build_review_plan(
    metadata: dict[str, Any],
    changed_files: list[dict[str, Any]],
    safety_route: dict[str, Any],
    jira_requirements: dict[str, Any],
    review_scope_status: str = "READY",
) -> dict[str, Any]:
    categories = sorted(
        {
            category
            for record in changed_files
            for category in record["categories"]
        }
    )
    safety_gate = "MANUAL_CONFIRMATION_REQUIRED" if safety_route["status"] == "ROUTE_REQUIRED" else "PASS"
    dimensions = [
        {
            "id": "requirements",
            "role": "requirements-reviewer",
            "parallel": True,
            "inputs": [
                "facts/git.json",
                "facts/jira-requirements.json",
                "jira-requirements/",
                "changed-files.json",
                "diff.patch",
            ],
            "status": "READY" if jira_requirements["status"] == "READY" else "BLOCKED",
        },
        {
            "id": "design-and-logic",
            "role": "functional-logic-reviewer",
            "parallel": True,
            "inputs": ["facts/git.json", "facts/symbols.json", "changed-files.json", "diff.patch"],
            "status": "READY",
        },
        {
            "id": "architecture",
            "role": "architecture-reviewer",
            "parallel": True,
            "inputs": ["facts/git.json", "facts/symbols.json", "changed-files.json", "diff.patch"],
            "status": "READY",
        },
        {
            "id": "standards",
            "role": "cpp-standards-reviewer",
            "parallel": True,
            "inputs": ["facts/standards.json", "changed-files.json", "diff.patch"],
            "status": "READY",
        },
        {
            "id": "tests",
            "role": "test-evidence-reviewer",
            "parallel": True,
            "inputs": ["facts/tests.json", "facts/git.json", "changed-files.json", "diff.patch"],
            "status": "READY",
        },
        {
            "id": "safety-routing",
            "role": "safety-review-router",
            "parallel": True,
            "inputs": ["facts/safety-route.json", "changed-files.json", "diff.patch"],
            "status": safety_gate,
        },
    ]
    for dimension in dimensions:
        dimension["inputs"].append("mappings/functional-jira-map.json")
        dimension["inputs"].append("facts/review-scope.json")
    return {
        "schema_version": "1.0",
        "repository": metadata["repository"],
        "review_role": metadata.get("review_role", "Developer"),
        "run_id": metadata.get("run_id"),
        "evidence_root": metadata.get("evidence_root"),
        "review_output_root": metadata.get("review_output_root"),
        "review_scope_status": review_scope_status,
        "review_record_check": {
            "required": metadata.get("review_role", "Developer") == "Reviewer",
            "check_ids": ["G01", "G02", "G03", "G04", "G05", "G06"],
            "inputs": ["facts/git.json", "changed-files.json", "diff.patch", "mappings/functional-jira-map.json"],
            "output": "review-record-coverage.json",
            "missing_record_verdict": "CONDITIONAL",
        },
        "before_sha": metadata["before_sha"],
        "after_sha": metadata["after_sha"],
        "mode": "evidence_first_parallel_review",
        "review_assessment_contract": "1.0",
        "changed_categories": categories,
        "dimensions": dimensions,
        "gates": [
            {
                "id": "tier0-input",
                "status": "PASS",
                "condition": "review-input.json is verified and both snapshots are clean",
            },
            {
                "id": "evidence-integrity",
                "status": "PASS",
                "condition": "diff, changed-files, and fact files are generated from the recorded SHAs",
            },
            {
                "id": "jira-requirements",
                "status": "PASS" if jira_requirements["status"] == "READY" else "BLOCKED",
                "condition": "the linear before..after range has at least one Jira key and every referenced issue has a complete SHA-bound evidence package",
            },
            {
                "id": "functional-jira-mapping",
                "status": ("PASS" if review_scope_status == "NO_REVIEWABLE_CHANGES" else "OPEN") if jira_requirements["status"] == "READY" else "BLOCKED",
                "condition": (
                    "mappings/functional-jira-map.json must be derived from code/diff/Jira evidence "
                    "before requirements or other mapping-dependent review; Git-only lanes may "
                    "continue with the blocked context disclosed"
                ),
            },
            {
                "id": "safety-routing",
                "status": safety_gate,
                "condition": "safety-boundary claims remain outside the conventional verdict",
            },
            {
                "id": "specialist-findings",
                "status": "OPEN",
                "condition": "all applicable specialist findings reference this package and exact SHAs",
            },
            {
                "id": "human-attention",
                "status": "OPEN",
                "condition": "Critical/Major technical advice receives explicit follow-up acknowledgement; this is not an approval gate",
            },
        ],
        "consumption_rules": [
            "Read this plan and facts before opening snapshots",
            "Apply facts/review-scope.json to source reads and findings; excluded source paths are not ordinary review targets, while every commit remains indexed",
            "NO_REVIEWABLE_CHANGES is a scope outcome, never a technical PASS; retain applicable input/Jira checks and report CONDITIONAL or a stronger independent BLOCKED/FAIL",
            "Resolve mappings/functional-jira-map.json before requirements or mapping-dependent review; disclose BLOCKED mapping context in Git-only lanes",
            "Run parallel dimensions independently; do not repeat repository-wide discovery",
            "Use targeted source reads or LSP only for unresolved symbols listed in facts/symbols.json",
            "A NOT_RUN check remains unknown and cannot support PASS",
            "Record per-functional-group requirements quality/complexity, design completeness, impact analysis, test execution, and test coverage assessments; an empty findings list does not demonstrate review coverage",
            "Review checklist B01-B03/R01-R05/D01-D03/I01-I04/T01-T06/C01-C02 with evidence, including PASS and justified NOT_APPLICABLE results",
            "Reviewer additionally checks G01-G06 across every commit and modification; range-level records may cover multiple commits, but partial/uncovered/unverifiable changes remain explicit",
            "Missing Reviewer Code Review records never skip technical review and prevent PASS_WITHIN_SCOPE: default CONDITIONAL unless independent defects or blockers require FAIL/BLOCKED",
            "Synthesis preserves distinct findings and may not close a safety route",
        ],
    }


def build_safety_route(metadata: dict[str, Any], changed_files: list[dict[str, Any]], patch_text: str) -> dict[str, Any]:
    path_text = "\n".join(record["new_path"] or record["old_path"] for record in changed_files)
    matches = sorted(set(match.group(0) for match in SAFETY_PATTERN.finditer(path_text + "\n" + patch_text)))
    routed = bool(matches)
    return {
        "schema_version": "1.0",
        "status": "ROUTE_REQUIRED" if routed else "NOT_TRIGGERED",
        "marker": "SAFETY_REVIEW_REQUIRED" if routed else None,
        "matched_terms": matches,
        "detail": (
            "Potential safety-boundary or safety-claim content was detected; this package does not issue a safety conclusion"
            if routed
            else "No configured safety marker was detected; reviewers remain responsible for routing"
        ),
        "manual_confirmation_required": routed,
        "source_status": metadata.get("status"),
    }


def expected_top_level_entries() -> set[str]:
    return {
        "changed-files.json",
        "diff.patch",
        "evidence-manifest.json",
        "facts",
        "findings",
        "jira-requirements",
        "mappings",
    }


def expected_fact_entries() -> set[str]:
    return {
        "git.json",
        "jira-requirements.json",
        "plan.json",
        "review-scope.json",
        "safety-route.json",
        "standards.json",
        "symbols.json",
        "tests.json",
    }


def manifest_matches(
    path: Path,
    metadata: dict[str, Any],
    output: Path,
    jira_source_digest: str | None = None,
    check_jira_digest: bool = False,
) -> bool:
    manifest_path = path / "evidence-manifest.json"
    if not manifest_path.is_file():
        return False
    try:
        value = read_json(manifest_path)
    except EvidenceError:
        return False
    if not isinstance(value, dict):
        return False
    output_root = value.get("output_root")
    identity_matches = (
        isinstance(output_root, str)
        and value.get("schema_version") == "1.0"
        and value.get("repository") == metadata.get("repository")
        and value.get("before_sha") == metadata.get("before_sha")
        and value.get("after_sha") == metadata.get("after_sha")
        and value.get("run_id") == metadata.get("run_id")
        and value.get("review_role") == metadata.get("review_role")
        and paths_equal(Path(output_root), output)
    )
    return identity_matches and (
        not check_jira_digest or value.get("jira_source_digest") == jira_source_digest
    )


def package_complete(path: Path) -> bool:
    try:
        snapshot_runtime.reject_tree_links(path)
    except snapshot_runtime.SnapshotError:
        return False
    if (
        not path.is_dir()
        or path.is_symlink()
        or any(entry.is_symlink() for entry in path.rglob("*"))
        or set(entry.name for entry in path.iterdir()) != expected_top_level_entries()
    ):
        return False
    facts = path / "facts"
    findings = path / "findings"
    jira_requirements = path / "jira-requirements"
    mappings = path / "mappings"
    return (
        facts.is_dir()
        and set(entry.name for entry in facts.iterdir()) == expected_fact_entries()
        and all((facts / name).is_file() for name in expected_fact_entries())
        and findings.is_dir()
        and jira_requirements.is_dir()
        and mappings.is_dir()
        and {entry.name for entry in mappings.iterdir()} in (
            {"functional-jira-map.json"},
            {"functional-jira-map.json", "review-record-interpretation.json"},
        )
        and all(entry.is_file() for entry in mappings.iterdir())
        and (findings / "README.md").is_file()
        and (mappings / "functional-jira-map.json").is_file()
        and all((path / name).is_file() for name in {"changed-files.json", "diff.patch", "evidence-manifest.json"})
    )


def validate_replaceable_package(path: Path, metadata: dict[str, Any], output: Path) -> None:
    try:
        snapshot_runtime.reject_tree_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error
    if path.is_symlink() or not path.is_dir():
        raise EvidenceError(f"Refusing to replace a non-directory evidence path: {path}")
    if not manifest_matches(path, metadata, output):
        raise EvidenceError(
            f"Evidence output exists but is not a verified package for these SHAs: {path}"
        )
    allowed_entries = {
        "changed-files.json",
        "diff.patch",
        "evidence-manifest.json",
        "facts",
        "findings",
        "jira-requirements",
        "mappings",
    }
    if set(entry.name for entry in path.iterdir()) - allowed_entries:
        raise EvidenceError(f"Refusing to remove unexpected evidence-package entries under {path}")
    facts = path / "facts"
    jira_requirements = path / "jira-requirements"
    mappings = path / "mappings"
    if (
        not facts.is_dir()
        or (jira_requirements.exists() and not jira_requirements.is_dir())
        or (mappings.exists() and not mappings.is_dir())
        or any(entry.is_symlink() for entry in path.rglob("*"))
    ):
        raise EvidenceError(f"Evidence package contains unexpected links or structure: {path}")


def default_output(review_root: Path) -> Path:
    return review_root / "review-evidence"


def write_findings_readme(path: Path) -> None:
    content = """# Findings handoff\n\nPlace one JSON file per specialist review in this directory.\n\nEach file must validate against `review-findings.schema.json` in the repository and\nmust reference the exact `before_sha`, `after_sha`, and `evidence-manifest.json` used by\nthis package. Every finding must declare one or more exact `related_shas` from the\nreview range (after_sha and intermediate commits). The validator derives\nthe responsible owner from each SHA's verified Git author. Do not type an owner name\nfrom memory. `NOT_RUN` evidence is not a PASS. Safety findings must retain the\n`SAFETY_REVIEW_REQUIRED` route and must not be converted into a conventional PASS.\n\nRecommended files: `requirements.json`, `logic.json`, `architecture.json`,\n`standards.json`, `tests.json`, and `safety-routing.json`.\n"""
    atomic_write_text(path / "README.md", content)


def invalidate_final_reports(metadata: dict[str, Any], review_root: Path) -> None:
    """Remove only stale tool-owned conclusions when publishing a new evidence package."""
    source = snapshot_runtime.absolute_path(metadata["repository_path"])
    final_root = snapshot_runtime.absolute_path(metadata["review_output_root"])
    expected = review_root / (source.name + "-review-out")
    targets = [final_root / name for name in (
        "technical-review.md", "review-synthesis.json", "checklist-results.md",
        "review-record-coverage.json",
    )]
    try:
        snapshot_runtime.validate_review_layout(source, review_root)
        snapshot_runtime.reject_path_links(final_root)
        if not snapshot_runtime.paths_equal(final_root, expected):
            raise EvidenceError(f"Review output root must equal {expected}")
        if final_root.exists() and not final_root.is_dir():
            raise EvidenceError(f"Review output root is not a real directory: {final_root}")
        # Validate every target before deleting any report, so an unsafe later
        # target does not cause partial removal of otherwise valid reports.
        for target in targets:
            snapshot_runtime.reject_path_links(target)
            if target.exists() and not target.is_file():
                raise EvidenceError(f"Final Review report is not a regular file: {target}")
        for target in targets:
            if target.exists():
                target.unlink()
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error


def create_package(
    metadata: dict[str, Any],
    input_path: Path,
    output: Path,
    replace_existing: bool,
) -> dict[str, Any]:
    root = snapshot_runtime.absolute_path(metadata["review_root"])
    try:
        with snapshot_runtime.review_operation_lock(root):
            current = validate_review_input(input_path)
            if current != metadata:
                raise EvidenceError("Review input changed before evidence generation acquired its run lock")
            try:
                result = _create_package_locked(metadata, input_path, output, replace_existing)
                snapshot_runtime.update_run_state(root, metadata, "evidence", "EVIDENCE_READY")
                return result
            except (EvidenceError, review_scope.ReviewScopeError, OSError, subprocess.SubprocessError) as error:
                snapshot_runtime.update_run_state(root, metadata, "evidence", "BLOCKED", str(error))
                raise
    except (snapshot_runtime.SnapshotError, review_scope.ReviewScopeError) as error:
        raise EvidenceError(str(error)) from error


def _create_package_locked(
    metadata: dict[str, Any], input_path: Path, output: Path, replace_existing: bool,
) -> dict[str, Any]:
    validate_evidence_schema()
    repository, review_root, before_snapshot, after_snapshot = verify_input_snapshots(input_path, metadata)
    before_sha = validate_sha(metadata["before_sha"], "before_sha")
    after_sha = validate_sha(metadata["after_sha"], "after_sha")
    ignore_entries = review_scope.load_ignore_entries(review_root)
    scope_facts = build_review_scope(repository, review_root, before_sha, after_sha, ignore_entries)
    jira_facts, jira_package = build_jira_requirements_facts(review_root, metadata)
    jira_source_digest = (
        file_sha256(jira_package / "jira-manifest.json") if jira_package is not None else None
    )
    try:
        snapshot_runtime.reject_path_links(output)
        snapshot_runtime.reject_path_links(review_root / "tmp")
    except snapshot_runtime.SnapshotError as error:
        raise EvidenceError(str(error)) from error
    if not paths_equal(output, default_output(review_root)):
        raise EvidenceError("Evidence output must equal <review_root>/review-evidence")
    output.parent.mkdir(parents=True, exist_ok=True)
    lock_path = Path(str(output) + ".lock")
    try:
        lock_path.mkdir()
    except FileExistsError as error:
        raise EvidenceError(f"Another evidence generation run holds the lock: {lock_path}") from error
    except OSError as error:
        raise EvidenceError(f"Cannot create evidence lock {lock_path}: {error}") from error

    try:
        if output.exists():
            if (
                not replace_existing
                and manifest_matches(
                    output,
                    metadata,
                    output,
                    jira_source_digest,
                    check_jira_digest=True,
                )
                and package_complete(output)
            ):
                manifest = read_json(output / "evidence-manifest.json")
                if not isinstance(manifest, dict):
                    raise EvidenceError(f"Evidence manifest is not a JSON object: {output}")
                validate_evidence_manifest(manifest)
                validate_evidence_artifact_digests(output, manifest)
                frozen_scope = read_regular_json(output / "facts" / "review-scope.json")
                if frozen_scope != scope_facts:
                    raise EvidenceError("Review ignore policy or scope changed; regenerate evidence with --replace-existing and repeat review")
                copied_jira = output / "jira-requirements"
                if jira_source_digest is None:
                    if any(copied_jira.iterdir()):
                        raise EvidenceError("Blocked Jira evidence directory is not empty")
                else:
                    copied_jira_manifest_path = safe_package_file(
                        copied_jira,
                        "jira-manifest.json",
                        "Copied Jira manifest",
                    )
                    require_sha256(
                        copied_jira_manifest_path,
                        jira_source_digest,
                        "Copied Jira manifest",
                    )
                    copied_jira_manifest = read_regular_json(copied_jira_manifest_path)
                    if not isinstance(copied_jira_manifest, dict):
                        raise EvidenceError("Copied Jira manifest is not an object")
                    validate_jira_package_files(copied_jira, copied_jira_manifest)
                return manifest
            if not replace_existing:
                raise EvidenceError(
                    f"Evidence output already exists and is incomplete or for different SHAs: {output}"
                )
            validate_replaceable_package(output, metadata, output)

        changed_files, _, _ = build_changed_files(repository, before_sha, after_sha, ignore_entries)
        scope_pathspecs = review_scope.git_pathspecs(ignore_entries)
        diff_stat = run_git(repository, ["diff", "--stat", "--find-renames", "--no-ext-diff", before_sha, after_sha, *scope_pathspecs]).strip()
        patch_bytes = run_git_bytes(
            repository,
            ["diff", "--binary", "--full-index", "--find-renames", "--no-ext-diff", before_sha, after_sha, *scope_pathspecs],
        )
        patch_text = patch_bytes.decode("utf-8", errors="replace")
        git_facts = build_git_facts(metadata, repository, before_sha, after_sha, changed_files, diff_stat, ignore_entries)
        symbol_facts = build_symbol_facts(after_snapshot, patch_text, ignore_entries)
        test_facts = build_tests_facts(changed_files)
        standards_facts = build_standards_facts(after_snapshot, patch_text, changed_files)
        safety_route = build_safety_route(metadata, changed_files, patch_text)
        functional_jira_map = build_functional_jira_map_template(metadata, changed_files, jira_facts, scope_facts["status"])
        review_plan = build_review_plan(metadata, changed_files, safety_route, jira_facts, scope_facts["status"])

        staging: Path | None = Path(tempfile.mkdtemp(prefix=output.name + ".staging-", dir=review_root / "tmp"))
        try:
            (staging / "facts").mkdir()
            (staging / "findings").mkdir()
            (staging / "mappings").mkdir()
            if jira_package is None:
                (staging / "jira-requirements").mkdir()
            else:
                shutil.copytree(jira_package, staging / "jira-requirements")
            atomic_write_bytes(staging / "diff.patch", patch_bytes)
            atomic_write_json(
                staging / "changed-files.json",
                {
                    "schema_version": "1.0",
                    "before_sha": before_sha,
                    "after_sha": after_sha,
                    "changed_file_count": len(changed_files),
                    "files": changed_files,
                },
            )
            atomic_write_json(staging / "facts" / "git.json", git_facts)
            atomic_write_json(staging / "facts" / "symbols.json", symbol_facts)
            atomic_write_json(staging / "facts" / "tests.json", test_facts)
            atomic_write_json(staging / "facts" / "standards.json", standards_facts)
            atomic_write_json(staging / "facts" / "safety-route.json", safety_route)
            atomic_write_json(staging / "facts" / "jira-requirements.json", jira_facts)
            atomic_write_json(staging / "facts" / "plan.json", review_plan)
            atomic_write_json(staging / "facts" / "review-scope.json", scope_facts)
            atomic_write_json(staging / "mappings" / "functional-jira-map.json", functional_jira_map)
            write_findings_readme(staging / "findings")
            artifact_digests = [
                {
                    "path": relative_name,
                    "sha256": file_sha256(staging / relative_name),
                }
                for relative_name in IMMUTABLE_EVIDENCE_ARTIFACTS
            ]
            manifest = {
                "schema_version": "1.0",
                "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
                "repository": metadata["repository"],
                "repository_path": str(repository),
                "review_root": str(review_root),
                "review_role": metadata["review_role"],
                "run_id": metadata["run_id"],
                "evidence_root": str(output),
                "review_output_root": metadata["review_output_root"],
                "output_root": str(output),
                "input_file": str(input_path),
                "before_sha": before_sha,
                "after_sha": after_sha,
                "before_snapshot": str(before_snapshot),
                "after_snapshot": str(after_snapshot),
                "jira_source_digest": jira_source_digest,
                "artifact_digests": artifact_digests,
                "changed_file_count": len(changed_files),
                "review_scope_status": scope_facts["status"],
                "safety_route": safety_route["status"],
                "artifacts": [
                    "diff.patch",
                    "changed-files.json",
                    "facts/git.json",
                    "facts/symbols.json",
                    "facts/tests.json",
                    "facts/standards.json",
                    "facts/safety-route.json",
                    "facts/jira-requirements.json",
                    "facts/plan.json",
                    "facts/review-scope.json",
                    "jira-requirements/",
                    "mappings/functional-jira-map.json",
                    "findings/README.md",
                ],
                "checks": [
                    {"id": "tier0_input", "status": "PASS", "detail": "Verified review-input.json and both clean snapshots"},
                    {"id": "git_diff", "status": "PASS", "detail": "Diff and patch were generated from the recorded SHAs"},
                    {"id": "review_scope", "status": "PASS" if changed_files else "WARN", "detail": scope_facts["status"] + "; exclusions are frozen in facts/review-scope.json"},
                    {"id": "symbol_hints", "status": "PASS", "detail": "Heuristic hints generated; semantic caller analysis remains separate"},
                    {"id": "review_rule_catalog", "status": "PASS", "detail": "Versioned rule catalog embedded in facts/standards.json with SHA-256"},
                    {"id": "test_execution", "status": "NOT_RUN", "detail": "Product tests are not executed in Tier 0.5"},
                    {"id": "standards_execution", "status": "NOT_RUN", "detail": "Product lint/static analysis/build are not executed in Tier 0.5"},
                    {"id": "safety_routing", "status": safety_route["status"], "detail": safety_route["detail"]},
                    {"id": "jira_requirements", "status": "PASS" if jira_facts["status"] == "READY" else "BLOCKED", "detail": jira_facts["detail"]},
                    {
                        "id": "functional_jira_mapping",
                        "status": ("PASS" if scope_facts["status"] == "NO_REVIEWABLE_CHANGES" else "NOT_RUN") if jira_facts["status"] == "READY" else "BLOCKED",
                        "detail": (
                            ("No reviewable changed paths; the empty mapping records no inferred functional groups"
                             if scope_facts["status"] == "NO_REVIEWABLE_CHANGES"
                             else "Review-time functional grouping and Jira mapping must run before specialist dispatch")
                            if jira_facts["status"] == "READY"
                            else "Functional Jira mapping is blocked because Jira evidence is unavailable"
                        ),
                    },
                ],
                "consumption_rules": [
                    "Use before_sha and after_sha from this manifest; do not follow moving branches",
                    "Read facts before opening the full snapshots",
                    "Treat NOT_RUN as unknown, never as PASS",
                    "Use the rule catalog embedded in facts/standards.json; candidate scans are triage, not proof",
                    "Requirements review is BLOCKED unless facts/jira-requirements.json is READY and its Markdown package is present",
                    "Derive mappings/functional-jira-map.json from code, diff, symbols, and Jira evidence before specialist dispatch",
                    "A READY functional Jira map may contain explicit UNMAPPED groups; never invent links to obtain full coverage",
                    "Use LSP or targeted source reads when heuristic references are insufficient",
                    "Keep safety routing separate from the conventional content-review verdict",
                    "Use the immutable facts/review-scope.json exclusion policy for all source targets; changing review-ignore.txt requires evidence regeneration and a fresh review of the package",
                    "NO_REVIEWABLE_CHANGES is not a technical PASS; keep applicable input/Jira checks and report the absence of reviewable source changes explicitly",
                ],
            }
            validate_evidence_manifest(manifest)
            atomic_write_json(staging / "evidence-manifest.json", manifest)
            written_manifest = read_json(staging / "evidence-manifest.json")
            if not isinstance(written_manifest, dict):
                raise EvidenceError("Generated evidence manifest is not a JSON object")
            validate_evidence_manifest(written_manifest)
            validate_evidence_artifact_digests(staging, written_manifest)
            if (review_scope.load_ignore_entries(review_root) != ignore_entries
                    or review_scope.ignore_file_sha256(review_root) != scope_facts["ignore_file_sha256"]):
                raise EvidenceError("Review ignore policy changed during evidence generation; retry with a stable policy")
            if output.exists():
                validate_replaceable_package(output, metadata, output)
            invalidate_final_reports(metadata, review_root)
            if output.exists():
                shutil.rmtree(output)
            os.replace(staging, output)
            staging = None
            return manifest
        finally:
            if staging and staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
    finally:
        try:
            lock_path.rmdir()
        except OSError:
            pass


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--review-input",
        required=True,
        help="Path to a verified Tier 0 review-input.json",
    )
    parser.add_argument(
        "--output",
        help="Evidence output directory; must equal <review_root>/review-evidence",
    )
    parser.add_argument(
        "--replace-existing",
        action="store_true",
        help="Replace only an existing verified evidence package for the same input",
    )
    return parser.parse_args(list(argv))


def main(argv: Iterable[str]) -> int:
    try:
        arguments = parse_arguments(argv)
        input_path = snapshot_runtime.absolute_path(arguments.review_input)
        metadata = validate_review_input(input_path)
        output = (
            snapshot_runtime.absolute_path(arguments.output)
            if arguments.output
            else default_output(Path(metadata["review_root"]).expanduser().resolve())
        )
        report = create_package(metadata, input_path, output, arguments.replace_existing)
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    except (EvidenceError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "BLOCKED", "errors": [str(error)]}, ensure_ascii=True, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
