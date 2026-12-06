#!/usr/bin/env python3
"""Collect SHA-bound Jira requirements, comments, attachments, and Markdown inputs."""

from __future__ import annotations

import argparse
import base64
import hashlib
import html as html_module
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import create_review_snapshot as snapshot_runtime


SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
JIRA_SOURCE_SCHEMA_PATH = AGENT_DIR / "schemas" / "jira-source-export.schema.json"
FULL_SHA_PATTERN = re.compile(r"^[0-9a-f]{40}$")
JIRA_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
COMMENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")
JIRA_REFERENCE_PATTERN = re.compile(
    r"(?<![A-Z0-9_-])(?:#\s*)?([A-Z][A-Z0-9]*-\d+)(?![A-Z0-9_-])",
    re.IGNORECASE,
)
MANAGED_TOP_LEVEL = {
    "commit-jira-index.json",
    "jira-manifest.json",
    "issues",
    "requirements",
    "attachments",
}
TEXT_ATTACHMENT_SUFFIXES = {".txt", ".md", ".json", ".xml", ".csv", ".log", ".rst", ".adoc"}
WINDOWS_RESERVED_NAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{index}" for index in range(1, 10)),
    *(f"lpt{index}" for index in range(1, 10)),
}
EVIDENCE_ROLES = {
    "issue_fields": {
        "authority": "ISSUE_FIELD",
        "role": "REQUIREMENT_EVIDENCE_REQUIRING_REVIEW_INTERPRETATION",
    },
    "comments": {
        "authority": "COMMENT",
        "role": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
    },
    "attachments": {
        "authority": "ATTACHMENT",
        "role": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
    },
}


class RequirementsError(Exception):
    """Expected requirement collection or validation failure."""


class JiraHttpError(RequirementsError):
    """A Jira REST request failed without exposing credentials."""


def normalized_http_origin(value: str, label: str = "Jira URL") -> tuple[str, str, int]:
    """Return a browser-style HTTP origin, rejecting ambiguous credential targets."""
    if not isinstance(value, str) or not value.strip():
        raise JiraHttpError(f"{label} is blank")
    parsed = urllib.parse.urlsplit(value)
    scheme = parsed.scheme.lower()
    if scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise JiraHttpError(f"{label} must be an absolute HTTPS URL")
    if parsed.username is not None or parsed.password is not None:
        raise JiraHttpError(f"{label} must not contain user information")
    try:
        port = parsed.port
    except ValueError as error:
        raise JiraHttpError(f"{label} contains an invalid port") from error
    effective_port = port if port is not None else (443 if scheme == "https" else 80)
    return scheme, parsed.hostname.lower().rstrip("."), effective_port


def jira_request_url(path_or_url: str, base_url: str) -> str:
    """Resolve a Jira path and reject absolute or network URLs on another origin."""
    if not isinstance(path_or_url, str) or not path_or_url:
        raise JiraHttpError("Jira request URL is blank")
    allowed_origin = normalized_http_origin(base_url, "Configured Jira URL")
    parsed = urllib.parse.urlsplit(path_or_url)
    if parsed.scheme or parsed.netloc:
        if normalized_http_origin(path_or_url, "Jira request URL") != allowed_origin:
            raise JiraHttpError("Refusing to send Jira credentials to a cross-origin URL")
        return path_or_url
    if not path_or_url.startswith("/") or path_or_url.startswith("//") or "\\" in path_or_url:
        raise JiraHttpError("Jira request path must be an absolute path on the configured Jira origin")
    return base_url.rstrip("/") + path_or_url


class SameOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent urllib from forwarding the Authorization header across origins."""

    def __init__(self, base_url: str) -> None:
        super().__init__()
        self.base_url = base_url

    def redirect_request(
        self,
        request: urllib.request.Request,
        file_pointer: Any,
        code: int,
        message: str,
        headers: Any,
        new_url: str,
    ) -> urllib.request.Request | None:
        resolved_url = urllib.parse.urljoin(request.full_url, new_url)
        jira_request_url(resolved_url, self.base_url)
        return super().redirect_request(
            request,
            file_pointer,
            code,
            message,
            headers,
            resolved_url,
        )


class JiraClient:
    """Small stdlib-only Jira REST client used when MCP material is unavailable."""

    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        normalized_http_origin(self.base_url, "Configured Jira URL")
        parsed_base_url = urllib.parse.urlsplit(self.base_url)
        if parsed_base_url.query or parsed_base_url.fragment:
            raise JiraHttpError("Configured Jira URL must not contain a query or fragment")
        if parsed_base_url.path not in {"", "/"}:
            raise JiraHttpError(
                "Configured Jira URL must be an origin without a path; "
                "the collector adds /rest/api/2 automatically"
            )
        self.api_base_url = self.base_url + "/rest/api/2"
        self.token = token
        self.opener = urllib.request.build_opener(SameOriginRedirectHandler(self.base_url))

    def get_bytes(self, path_or_url: str, timeout: int = 60) -> bytes:
        parsed = urllib.parse.urlsplit(path_or_url)
        request_base_url = self.base_url if parsed.scheme or parsed.netloc else self.api_base_url
        url = jira_request_url(path_or_url, request_base_url)
        request = urllib.request.Request(
            url,
            headers={
                "Authorization": "Bearer " + self.token,
                "Accept": "application/json, application/octet-stream",
            },
        )
        try:
            with self.opener.open(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            raise JiraHttpError(f"Jira returned HTTP {error.code} for {safe_url(url)}") from error
        except urllib.error.URLError as error:
            raise JiraHttpError(f"Jira request failed for {safe_url(url)}: {error.reason}") from error

    def get_json(self, path: str) -> Any:
        try:
            return json.loads(self.get_bytes(path).decode("utf-8"))
        except UnicodeDecodeError as error:
            raise JiraHttpError(f"Jira returned non-UTF-8 JSON for {safe_url(path)}") from error
        except json.JSONDecodeError as error:
            raise JiraHttpError(f"Jira returned invalid JSON for {safe_url(path)}") from error


def safe_url(value: str) -> str:
    parsed = urllib.parse.urlsplit(value)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise RequirementsError(f"Expected a regular JSON file: {path}")
    try:
        with path.open("r", encoding="utf-8-sig") as file_handle:
            return json.load(file_handle)
    except (OSError, json.JSONDecodeError) as error:
        raise RequirementsError(f"Cannot read JSON file {path}: {error}") from error


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as file_handle:
        json.dump(value, file_handle, ensure_ascii=True, indent=2)
        file_handle.write("\n")


def validate_sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not FULL_SHA_PATTERN.fullmatch(value):
        raise RequirementsError(f"{label} must be a 40-character lowercase SHA")
    return value


def resolve_within(path: Path, parent: Path, label: str) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(parent.resolve())
    except ValueError as error:
        raise RequirementsError(f"{label} escapes its declared parent: {path}") from error
    return resolved


def load_review_input(path: Path) -> dict[str, Any]:
    try:
        snapshot_runtime.reject_path_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise RequirementsError(str(error)) from error
    value = read_json(path)
    if not isinstance(value, dict):
        raise RequirementsError("review-input.json must contain an object")
    if value.get("schema_version") != "1.0":
        raise RequirementsError("Only review-input schema version 1.0 is supported")
    if value.get("status") not in {"READY_FOR_REVIEW", "READY_WITH_WARNING"}:
        raise RequirementsError("Tier 0 review input is not ready for Jira collection")
    if not isinstance(value.get("repository"), str) or not value["repository"].strip():
        raise RequirementsError("review-input.json repository is blank")
    before_sha = validate_sha(value.get("before_sha"), "before_sha")
    after_sha = validate_sha(value.get("after_sha"), "after_sha")
    if before_sha == after_sha:
        raise RequirementsError("before_sha and after_sha must differ")
    comparison = value.get("comparison")
    if (
        not isinstance(comparison, dict)
        or comparison.get("mode") != "linear_range"
        or comparison.get("commit_range") != f"{before_sha}..{after_sha}"
        or comparison.get("ancestry_verified") is not True
    ):
        raise RequirementsError(
            "review-input.json does not prove the required linear before..after ancestry contract"
        )
    repository = Path(value.get("repository_path", "")).expanduser().resolve()
    review_root = Path(value.get("review_root", "")).expanduser().resolve()
    if not repository.is_dir() or not review_root.is_dir():
        raise RequirementsError("review-input.json repository_path or review_root does not exist")
    if path.resolve().parent != review_root:
        raise RequirementsError("review-input.json is not directly under review_root")
    role = value.get("review_role", "Developer")
    if not isinstance(role, str) or role not in {"Developer", "Reviewer"}:
        raise RequirementsError("review_role must be Developer or Reviewer")
    if "run_id" in value:
        try:
            snapshot_runtime.validate_metadata(value)
        except snapshot_runtime.SnapshotError as error:
            raise RequirementsError(str(error)) from error
    return {
        "metadata": value,
        "repository": repository,
        "review_root": review_root,
        "before_sha": before_sha,
        "after_sha": after_sha,
    }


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
        detail = result.stdout.strip() or "no output"
        raise RequirementsError(
            f"git -C {repository} {' '.join(arguments)} failed with exit code "
            f"{result.returncode}: {detail}"
        )
    return result.stdout


def git_is_ancestor(repository: Path, before_sha: str, after_sha: str) -> bool:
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
    detail = result.stdout.strip() or "no output"
    raise RequirementsError(
        f"git -C {repository} {' '.join(arguments)} failed with exit code "
        f"{result.returncode}: {detail}"
    )


def extract_jira_references(message: str) -> list[str]:
    return sorted({match.group(1).upper() for match in JIRA_REFERENCE_PATTERN.finditer(message)})


def git_commit_record(
    repository: Path,
    sha: str,
    role: str,
    in_review_range: bool,
) -> dict[str, Any]:
    output = run_git(
        repository,
        ["show", "-s", "--format=%H%x00%an%x00%aI%x00%P%x00%B", sha],
    )
    fields = output.split("\x00", 4)
    if len(fields) != 5 or fields[0] != sha:
        raise RequirementsError(f"Cannot reproduce commit metadata for {sha}")
    _, author, authored_at, parents, message = fields
    message = message.rstrip("\r\n")
    lines = message.splitlines()
    return {
        "sha": sha,
        "role": role,
        "in_review_range": in_review_range,
        "jira_required": False,
        "author": author,
        "authored_at": authored_at,
        "parents": parents.split() if parents else [],
        "subject": lines[0].strip() if lines else "",
        "comment": message,
        "jira_keys": extract_jira_references(message),
    }


def load_commit_index(path: Path, review: dict[str, Any]) -> dict[str, Any]:
    try:
        snapshot_runtime.reject_path_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise RequirementsError(str(error)) from error
    value = read_json(path)
    if not isinstance(value, dict):
        raise RequirementsError("commit-jira-index.json must contain an object")
    for field in (
        "repository",
        "before_sha",
        "after_sha",
        "comparison_mode",
        "jira_link_policy",
        "ancestor_verified",
        "range_expression",
        "range_commits",
        "jira_keys",
        "commits_without_jira_keys",
        "commits",
    ):
        if field not in value:
            raise RequirementsError(f"commit-jira-index.json is missing {field}")
    if value["repository"] != review["metadata"]["repository"]:
        raise RequirementsError("Commit Jira index repository does not match review-input.json")
    expected_role = review["metadata"].get("review_role", "Developer")
    if value.get("review_role", "Developer") != expected_role:
        raise RequirementsError("Commit Jira index review_role does not match review-input.json")
    if "run_id" in review["metadata"] and value.get("run_id") != review["metadata"]["run_id"]:
        raise RequirementsError("Commit Jira index run_id does not match review-input.json")
    if validate_sha(value["before_sha"], "commit index before_sha") != review["before_sha"]:
        raise RequirementsError("Commit Jira index before_sha does not match review-input.json")
    if validate_sha(value["after_sha"], "commit index after_sha") != review["after_sha"]:
        raise RequirementsError("Commit Jira index after_sha does not match review-input.json")
    if value["comparison_mode"] != "linear_range" or value["jira_link_policy"] != "range_has_jira":
        raise RequirementsError("Commit Jira index does not use the required linear range-level Jira policy")
    if value["ancestor_verified"] is not True:
        raise RequirementsError("Commit Jira index does not prove before/after ancestry")
    if value["range_expression"] != f"{review['before_sha']}..{review['after_sha']}":
        raise RequirementsError("Commit Jira index range_expression does not match review-input.json")
    if value.get("status") not in {"READY_FOR_JIRA", "READY_FOR_JIRA_WITH_WARNING"}:
        detail = value.get("status_detail", "commit/Jira extraction is blocked")
        raise RequirementsError(f"Commit Jira index is not ready: {detail}")

    repository = review["repository"]
    before_sha = review["before_sha"]
    after_sha = review["after_sha"]
    if not git_is_ancestor(repository, before_sha, after_sha):
        raise RequirementsError("Git no longer confirms that before_sha is an ancestor of after_sha")
    range_output = run_git(
        repository,
        ["rev-list", "--reverse", "--topo-order", f"{before_sha}..{after_sha}"],
    )
    actual_range = [line.strip() for line in range_output.splitlines() if line.strip()]
    if any(FULL_SHA_PATTERN.fullmatch(sha) is None for sha in actual_range):
        raise RequirementsError("Git returned an invalid SHA while reproducing before..after")
    if not actual_range or after_sha not in actual_range:
        raise RequirementsError("Git before..after range does not contain after_sha")
    if value["range_commits"] != actual_range:
        raise RequirementsError("Commit Jira index range_commits does not match the live Git before..after range")

    expected_records: list[dict[str, Any]] = []
    for sha in actual_range:
        role = "after" if sha == after_sha else "intermediate"
        expected_records.append(git_commit_record(repository, sha, role, True))
    commits = value["commits"]
    if not isinstance(commits, list) or len(commits) != len(expected_records):
        raise RequirementsError("Commit Jira index does not contain the exact Git commit record set")
    canonical_fields = {
        "sha",
        "role",
        "in_review_range",
        "jira_required",
        "author",
        "authored_at",
        "parents",
        "subject",
        "comment",
        "jira_keys",
    }
    for position, (record, expected) in enumerate(zip(commits, expected_records)):
        if not isinstance(record, dict):
            raise RequirementsError("Commit Jira index contains a non-object commit record")
        missing_fields = sorted(canonical_fields - set(record))
        if missing_fields:
            raise RequirementsError(
                f"Commit Jira index record {position} is missing: {', '.join(missing_fields)}"
            )
        for field in canonical_fields:
            if record[field] != expected[field]:
                raise RequirementsError(
                    f"Commit Jira index {field} does not match Git for {expected['sha']}"
                )

    range_records = expected_records
    expected_keys = sorted({key for record in range_records for key in record["jira_keys"]})
    keys = value["jira_keys"]
    if keys != expected_keys or not keys:
        raise RequirementsError("Commit Jira index Jira keys do not match the live Git before..after range")
    expected_unkeyed = [
        {
            "sha": record["sha"],
            "role": record["role"],
            "subject": record["subject"],
        }
        for record in range_records
        if not record["jira_keys"]
    ]
    if value["commits_without_jira_keys"] != expected_unkeyed:
        raise RequirementsError(
            "Commit Jira index commits_without_jira_keys does not match the live Git range"
        )
    if value.get("missing_jira_commits", []) != []:
        raise RequirementsError("Commit Jira index legacy missing_jira_commits must remain empty")
    return value


def validate_managed_review_input(path: Path) -> None:
    """Reject foreign material before an atomic requirements package replacement."""
    try:
        snapshot_runtime.reject_tree_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise RequirementsError(str(error)) from error
    if not path.exists():
        return
    if path.is_symlink() or not path.is_dir():
        raise RequirementsError(f"Managed review_input is not a real directory: {path}")
    entries = {entry.name for entry in path.iterdir()}
    unexpected = {
        entry.name
        for entry in path.iterdir()
        if entry.name not in MANAGED_TOP_LEVEL
        and not (entry.is_file() and entry.suffix.lower() == ".md" and JIRA_KEY_PATTERN.fullmatch(entry.stem))
    }
    if unexpected:
        raise RequirementsError(
            "Refusing to replace foreign review_input entries: " + ", ".join(sorted(unexpected))
            + ". Allowed entries: " + ", ".join(sorted(MANAGED_TOP_LEVEL))
            + " and *.md files with Jira-key names."
        )
    if entries - {"commit-jira-index.json"} and "jira-manifest.json" not in entries:
        raise RequirementsError(
            "Non-empty review_input has no managed jira-manifest.json marker. "
            "Current entries: " + ", ".join(sorted(entries)) + ". "
            "Run collect_jira_requirements.py to create a managed package."
        )
    for entry in path.rglob("*"):
        if entry.is_symlink():
            raise RequirementsError(f"Symlinks are not allowed in review_input: {entry}")


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    return str(value)


def nested_name(value: Any) -> str:
    if isinstance(value, dict):
        for field in ("displayName", "name", "value", "key"):
            candidate = value.get(field)
            if candidate:
                return normalize_text(candidate)
    return normalize_text(value)


def issue_key(issue: dict[str, Any]) -> str:
    candidate = issue.get("key")
    if not candidate and isinstance(issue.get("issue"), dict):
        candidate = issue["issue"].get("key")
    if not isinstance(candidate, str):
        raise RequirementsError("Jira issue response has no key")
    candidate = candidate.upper()
    if not JIRA_KEY_PATTERN.fullmatch(candidate):
        raise RequirementsError(f"Invalid Jira issue key returned by source: {candidate}")
    return candidate


def issue_fields(issue: dict[str, Any]) -> dict[str, Any]:
    if isinstance(issue.get("issue"), dict):
        issue = issue["issue"]
    fields = issue.get("fields")
    if not isinstance(fields, dict):
        raise RequirementsError(f"Jira issue {issue_key(issue)} has no fields object")
    return fields


def comments_from_issue(issue: dict[str, Any]) -> list[dict[str, Any]]:
    comment_value = issue_fields(issue).get("comment")
    if isinstance(comment_value, dict):
        comment_value = comment_value.get("comments", [])
    if not isinstance(comment_value, list):
        return []
    comments = [item for item in comment_value if isinstance(item, dict)]
    return sorted(comments, key=lambda item: normalize_text(item.get("created")))


def validate_comment_records(comments: list[Any], key: str) -> list[dict[str, Any]]:
    if any(not isinstance(item, dict) for item in comments):
        raise RequirementsError(f"Jira comments response for {key} contains a non-object item")
    identifiers: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in comments:
        assert isinstance(item, dict)
        identifier = item.get("id")
        if not isinstance(identifier, str) or COMMENT_ID_PATTERN.fullmatch(identifier) is None:
            raise RequirementsError(f"Jira comment for {key} has no valid id")
        if identifier in identifiers:
            raise RequirementsError(f"Jira comments response for {key} contains duplicate id {identifier}")
        identifiers.add(identifier)
        result.append(item)
    return result


def attachments_from_issue(issue: dict[str, Any]) -> list[dict[str, Any]]:
    value = issue_fields(issue).get("attachment", [])
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise RequirementsError(f"Jira issue {issue_key(issue)} has an invalid attachment collection")
    return value


def rest_issue(client: JiraClient, key: str) -> dict[str, Any]:
    encoded = urllib.parse.quote(key, safe="")
    issue = client.get_json(f"/issue/{encoded}?fields=*all")
    if not isinstance(issue, dict):
        raise RequirementsError(f"Jira issue {key} response is not an object")
    comments: list[dict[str, Any]] = []
    start_at = 0
    reported_total: int | None = None
    while True:
        comment_response = client.get_json(
            f"/issue/{encoded}/comment?startAt={start_at}&maxResults=100"
        )
        if not isinstance(comment_response, dict):
            raise RequirementsError(f"Jira comments response for {key} is not an object")
        page = comment_response.get("comments")
        if not isinstance(page, list):
            raise RequirementsError(f"Jira comments response for {key} has an invalid comments array")
        total = comment_response.get("total")
        if not isinstance(total, int) or isinstance(total, bool) or total < 0:
            raise RequirementsError(f"Jira comments response for {key} has an invalid total")
        if reported_total is None:
            reported_total = total
        elif total != reported_total:
            raise RequirementsError(f"Jira comments total changed while collecting {key}")
        comments.extend(validate_comment_records(page, key))
        if len(comments) > total:
            raise RequirementsError(f"Jira comments response for {key} exceeded its reported total")
        if len(comments) == total:
            break
        if not page:
            raise RequirementsError(f"Jira comments pagination for {key} ended before its reported total")
        start_at += len(page)
    if reported_total is None or len(comments) != reported_total:
        raise RequirementsError(f"Jira comments pagination for {key} is incomplete")
    validate_comment_records(comments, key)
    fields = issue.get("fields")
    if not isinstance(fields, dict):
        raise RequirementsError(f"Jira issue {key} has no fields object")
    fields["comment"] = {
        "comments": comments,
        "total": reported_total,
        "pagination_complete": True,
    }
    return issue


def rest_source_completeness(issue: dict[str, Any]) -> dict[str, Any]:
    comments = comments_from_issue(issue)
    attachments = attachments_from_issue(issue)
    fields = issue_fields(issue)
    if not fields:
        raise RequirementsError(f"REST issue fields for {issue_key(issue)} are empty")
    comment_value = fields.get("comment")
    reported_comments = comment_value.get("total") if isinstance(comment_value, dict) else len(comments)
    if reported_comments != len(comments):
        raise RequirementsError(
            f"REST comment completeness mismatch for {issue_key(issue)}: "
            f"reported={reported_comments}, collected={len(comments)}"
        )
    return {
        "issue_fields": {
            "status": "COMPLETE",
            "requested_fields": "*all",
            "field_names": sorted(fields),
            "assurance": "COLLECTOR_VERIFIED",
        },
        "comments": {
            "status": "COMPLETE",
            "total_reported": len(comments),
            "items_collected": len(comments),
            "pagination_complete": True,
            "assurance": "COLLECTOR_VERIFIED",
        },
        "attachments": {
            "status": "COMPLETE",
            "total_reported": len(attachments),
            "items_collected": len(attachments),
            "listing_complete": True,
            "assurance": "COLLECTOR_VERIFIED",
        },
    }


def validate_export_timestamp(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RequirementsError("MCP issue export exported_at_utc must be a timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise RequirementsError("MCP issue export exported_at_utc is not an ISO-8601 timestamp") from error
    if parsed.tzinfo is None:
        raise RequirementsError("MCP issue export exported_at_utc must include a timezone")
    return value


def validate_complete_count(
    completeness: dict[str, Any],
    label: str,
    actual_count: int,
    completion_field: str,
) -> dict[str, Any]:
    if completeness.get("status") != "COMPLETE":
        raise RequirementsError(f"MCP {label} completeness status must be COMPLETE")
    if completeness.get(completion_field) is not True:
        raise RequirementsError(f"MCP {label} must declare {completion_field}=true")
    total = completeness.get("total_reported")
    collected = completeness.get("items_collected")
    if (
        not isinstance(total, int)
        or isinstance(total, bool)
        or total < 0
        or not isinstance(collected, int)
        or isinstance(collected, bool)
        or collected < 0
    ):
        raise RequirementsError(f"MCP {label} completeness counts must be non-negative integers")
    if total != collected or collected != actual_count:
        raise RequirementsError(
            f"MCP {label} completeness count mismatch: "
            f"reported={total}, collected={collected}, actual={actual_count}"
        )
    return {
        "status": "COMPLETE",
        "total_reported": total,
        "items_collected": collected,
        completion_field: True,
        "assurance": "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED",
    }


def load_mcp_export(
    path: Path,
    expected_keys: list[str],
    jira_url: str,
) -> dict[str, Any]:
    """Load the auditable Jira MCP envelope; legacy bare issue lists are unsafe."""
    schema = read_json(JIRA_SOURCE_SCHEMA_PATH)
    if not isinstance(schema, dict) or schema.get("$id") != "jira-source-export.schema.json":
        raise RequirementsError(f"Jira MCP source schema is missing or invalid: {JIRA_SOURCE_SCHEMA_PATH}")
    if path.is_symlink() or not path.is_file():
        raise RequirementsError(f"Expected a regular MCP issue export: {path}")
    try:
        source_bytes = path.read_bytes()
        value = json.loads(source_bytes.decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RequirementsError(f"Cannot read MCP issue export {path}: {error}") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0" or value.get("source") != "jira-mcp":
        if isinstance(value, list) and not value and expected_keys:
            raise RequirementsError(
                f"MCP issue export has no Jira issue {expected_keys[0]}; "
                "a jira-source-export.schema.json envelope is required"
            )
        raise RequirementsError(
            "MCP issue export must conform to jira-source-export.schema.json; "
            "legacy bare issue objects/lists do not prove pagination completeness"
        )
    unexpected_export_fields = set(value) - {
        "schema_version",
        "source",
        "exported_at_utc",
        "jira_base_url",
        "source_request_id",
        "issues",
    }
    if unexpected_export_fields:
        raise RequirementsError(
            "MCP issue export has fields outside jira-source-export.schema.json: "
            + ", ".join(sorted(unexpected_export_fields))
        )
    if not isinstance(value.get("source_request_id"), str) or not value["source_request_id"].strip():
        raise RequirementsError("MCP issue export source_request_id is required and must be non-blank")
    exported_at = validate_export_timestamp(value.get("exported_at_utc"))
    base_url = value.get("jira_base_url")
    if not isinstance(base_url, str) or not base_url.strip():
        raise RequirementsError("MCP issue export jira_base_url is blank")
    if base_url.rstrip("/") != jira_url.rstrip("/"):
        raise RequirementsError("MCP issue export jira_base_url does not match --jira-url")
    candidates = value.get("issues")
    if not isinstance(candidates, list) or not candidates:
        raise RequirementsError("MCP issue export issues must be a non-empty array")
    result: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise RequirementsError("MCP issue export contains a non-object issue record")
        if set(candidate) != {"issue", "completeness"}:
            raise RequirementsError("MCP issue record must contain only issue and completeness")
        issue = candidate.get("issue")
        completeness = candidate.get("completeness")
        if not isinstance(issue, dict) or not isinstance(completeness, dict):
            raise RequirementsError("MCP issue record must contain issue and completeness objects")
        key = issue_key(issue)
        if key in result:
            raise RequirementsError(f"MCP issue export contains duplicate Jira issue {key}")
        if set(completeness) != {"issue_fields", "comments", "attachments"}:
            raise RequirementsError(
                f"MCP issue completeness for {key} must contain only issue_fields, comments, and attachments"
            )
        issue_fields_status = completeness.get("issue_fields")
        if (
            not isinstance(issue_fields_status, dict)
            or set(issue_fields_status) != {"status", "requested_fields", "field_names"}
            or issue_fields_status.get("status") != "COMPLETE"
            or issue_fields_status.get("requested_fields") != "*all"
        ):
            raise RequirementsError(
                f"MCP issue fields completeness for {key} must declare COMPLETE fields=*all provenance"
            )
        fields = issue_fields(issue)
        field_names = issue_fields_status.get("field_names")
        if not fields:
            raise RequirementsError(f"MCP issue {key} has an empty fields object")
        if (
            not isinstance(field_names, list)
            or not field_names
            or any(not isinstance(name, str) or not name for name in field_names)
            or len(field_names) != len(set(field_names))
            or set(field_names) != set(fields)
        ):
            raise RequirementsError(
                f"MCP issue fields inventory for {key} does not exactly match the exported fields"
            )
        raw_comment_value = fields.get("comment", [])
        raw_comments = (
            raw_comment_value.get("comments", [])
            if isinstance(raw_comment_value, dict)
            else raw_comment_value
        )
        raw_attachments = fields.get("attachment", [])
        if not isinstance(raw_comments, list) or any(not isinstance(item, dict) for item in raw_comments):
            raise RequirementsError(f"MCP issue {key} contains an invalid comments collection")
        validate_comment_records(raw_comments, key)
        if not isinstance(raw_attachments, list) or any(not isinstance(item, dict) for item in raw_attachments):
            raise RequirementsError(f"MCP issue {key} contains an invalid attachments collection")
        if (
            isinstance(raw_comment_value, dict)
            and "total" in raw_comment_value
            and raw_comment_value["total"] != len(raw_comments)
        ):
            raise RequirementsError(f"MCP issue {key} embedded comment total is incomplete")
        comments = comments_from_issue(issue)
        attachments = attachments_from_issue(issue)
        comment_status = completeness.get("comments")
        attachment_status = completeness.get("attachments")
        if not isinstance(comment_status, dict) or not isinstance(attachment_status, dict):
            raise RequirementsError(f"MCP issue completeness for {key} is missing comments or attachments")
        result[key] = {
            "issue": issue,
            "source_completeness": {
                "issue_fields": {
                    "status": "COMPLETE",
                    "requested_fields": "*all",
                    "field_names": field_names,
                    "assurance": "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED",
                },
                "comments": validate_complete_count(
                    comment_status,
                    f"comments for {key}",
                    len(comments),
                    "pagination_complete",
                ),
                "attachments": validate_complete_count(
                    attachment_status,
                    f"attachments for {key}",
                    len(attachments),
                    "listing_complete",
                ),
            },
        }
    missing = [key for key in expected_keys if key not in result]
    if missing:
        raise RequirementsError("MCP issue export has no Jira issue " + ", ".join(missing))
    unexpected = sorted(set(result) - set(expected_keys))
    if unexpected:
        raise RequirementsError(
            "MCP issue export contains Jira issues outside the commit-range key set: "
            + ", ".join(unexpected)
        )
    return {
        "schema": "jira-source-export.schema.json",
        "exported_at_utc": exported_at,
        "jira_base_url": base_url.rstrip("/"),
        "source_request_id": value.get("source_request_id"),
        "source_export_sha256": sha256_bytes(source_bytes),
        "issues": result,
    }


def safe_attachment_name(value: Any) -> str:
    if not isinstance(value, str):
        raise RequirementsError("Jira attachment filename is not a string")
    name = value
    if not name or name != name.strip() or name in {".", ".."}:
        raise RequirementsError("Jira attachment filename is blank or invalid")
    if any(ord(character) < 32 for character in name):
        raise RequirementsError("Jira attachment filename contains a control character")
    if any(character in name for character in '/\\:<>"|?*'):
        raise RequirementsError(f"Jira attachment filename contains a path component: {value!r}")
    if name.endswith((".", " ")) or Path(name).name != name:
        raise RequirementsError(f"Jira attachment filename is not a plain filename: {value!r}")
    if name.split(".", 1)[0].rstrip(" .").casefold() in WINDOWS_RESERVED_NAMES:
        raise RequirementsError(f"Jira attachment filename is reserved by Windows: {value!r}")
    return name


def attachment_name_key(value: str) -> str:
    """Use a portable key so case/canonical duplicates cannot overwrite on Windows/macOS."""
    return unicodedata.normalize("NFC", value).casefold()


def attachment_supports_text(filename: str) -> bool:
    suffix = Path(filename).suffix.lower()
    return suffix == ".docx" or suffix in TEXT_ATTACHMENT_SUFFIXES


def reserve_attachment_name(
    requested_name: Any,
    used_names: set[str],
    destination_dir: Path,
) -> str:
    """Allocate a unique raw filename and reserve its possible extracted sidecar."""
    original = safe_attachment_name(requested_name)
    path = Path(original)
    stem = path.stem
    suffix = path.suffix
    counter = 1
    while True:
        candidate = original if counter == 1 else f"{stem}-{counter}{suffix}"
        candidate = safe_attachment_name(candidate)
        materialized = [candidate]
        if attachment_supports_text(candidate):
            materialized.append(candidate + ".extracted.txt")
        keys = {attachment_name_key(name) for name in materialized}
        occupied = any(
            os.path.lexists(str(destination_dir / name))
            for name in materialized
        )
        if not occupied and used_names.isdisjoint(keys):
            used_names.update(keys)
            return candidate
        counter += 1


def attachment_source_path(attachment: dict[str, Any], base_dir: Path | None) -> Path | None:
    for field in ("local_path", "local_artifact_path", "path", "file_path"):
        value = attachment.get(field)
        if not isinstance(value, str) or not value.strip():
            continue
        candidate = Path(value).expanduser()
        if not candidate.is_absolute() and base_dir is not None:
            candidate = base_dir / candidate
        return candidate.resolve()
    return None


def extract_docx_text(raw: bytes) -> str:
    import io

    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", "replace")
    text_pattern = r"<w:t(?:\s[^>]*)?>(.*?)</w:t>"
    paragraph_pattern = r"<w:p(?:\s[^>]*)?>.*?</w:p>|<w:p/>"

    def paragraph_text(value: str) -> str:
        return "".join(html_module.unescape(item) for item in re.findall(text_pattern, value, re.S))

    body_match = re.search(r"<w:body>(.*)</w:body>", xml, re.S)
    scope = body_match.group(1) if body_match else xml
    lines: list[str] = []
    for match in re.finditer(r"<w:tbl(?:\s[^>]*)?>.*?</w:tbl>|%s" % paragraph_pattern, scope, re.S):
        chunk = match.group(0)
        if chunk.startswith("<w:tbl"):
            lines.append("[TABLE]")
            for row in re.findall(r"<w:tr(?:\s[^>]*)?>.*?</w:tr>", chunk, re.S):
                cells = []
                for cell in re.findall(r"<w:tc(?:\s[^>]*)?>.*?</w:tc>", row, re.S):
                    cells.append(" / ".join(paragraph_text(item) for item in re.findall(paragraph_pattern, cell, re.S)).strip())
                lines.append(" | ".join(cells))
            lines.append("[/TABLE]")
        else:
            lines.append(paragraph_text(chunk))
    return "\n".join(lines)


def extract_attachment_text(raw: bytes, filename: str) -> str | None:
    suffix = Path(filename).suffix.lower()
    if suffix == ".docx":
        return extract_docx_text(raw)
    if suffix in TEXT_ATTACHMENT_SUFFIXES:
        return raw.decode("utf-8", "replace")
    return None


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def read_attachment_bytes(
    attachment: dict[str, Any],
    client: JiraClient | None,
    base_dir: Path | None,
) -> tuple[bytes, str]:
    local_path = attachment_source_path(attachment, base_dir)
    if local_path is not None:
        if base_dir is None:
            raise RequirementsError("MCP local attachment paths require --mcp-attachments-dir")
        try:
            local_path.relative_to(base_dir.resolve())
        except ValueError as error:
            raise RequirementsError(f"MCP attachment path escapes --mcp-attachments-dir: {local_path}") from error
        if local_path.is_symlink() or not local_path.is_file():
            raise RequirementsError(f"MCP attachment path is not a regular file: {local_path}")
        try:
            return local_path.read_bytes(), "mcp-local-artifact"
        except OSError as error:
            raise RequirementsError(f"Cannot read MCP attachment {local_path}: {error}") from error
    encoded = attachment.get("content_base64") or attachment.get("data_base64")
    if isinstance(encoded, str) and encoded:
        try:
            return base64.b64decode(encoded, validate=True), "mcp-inline-artifact"
        except ValueError as error:
            raise RequirementsError("MCP attachment contains invalid base64 content") from error
    content_url = attachment.get("content") or attachment.get("url")
    if client is None or not isinstance(content_url, str) or not content_url:
        raise RequirementsError("Attachment has no accessible MCP artifact or REST content URL")
    return client.get_bytes(content_url, timeout=120), "jira-rest-attachment"


def fence_text(value: str) -> str:
    longest = max((len(match.group(0)) for match in re.finditer(r"`+", value)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}text\n{value}\n{fence}"


def display_issue_field(fields: dict[str, Any], name: str, default: str = "Unknown") -> str:
    value = fields.get(name)
    if value is None or value == "":
        return default
    if isinstance(value, list):
        return ", ".join(nested_name(item) for item in value) or default
    return nested_name(value) or default


def explicit_acceptance(issue: dict[str, Any]) -> str:
    candidates = [issue.get("acceptance_criteria"), issue.get("acceptanceCriteria")]
    fields = issue_fields(issue)
    candidates.extend(fields.get(name) for name in ("acceptance_criteria", "acceptanceCriteria"))
    for value in candidates:
        if isinstance(value, str) and value.strip():
            return normalize_text(value)
        if isinstance(value, list) and value:
            return "\n".join(normalize_text(item) for item in value)
    return ""


def render_requirement_markdown(
    issue: dict[str, Any],
    key: str,
    commit_records: list[dict[str, Any]],
    attachments: list[dict[str, Any]],
    jira_base_url: str = "https://jira.se.com",
) -> str:
    fields = issue_fields(issue)
    description = normalize_text(fields.get("description"))
    comments = comments_from_issue(issue)
    linked_commits = [record for record in commit_records if key in record.get("jira_keys", [])]
    lines = [
        f"# Jira evidence: {key}",
        "",
        f"- Browse URL: {jira_base_url.rstrip('/')}/browse/{key}",
        f"- Summary: {display_issue_field(fields, 'summary')}",
        f"- Issue type: {display_issue_field(fields, 'issuetype')}",
        f"- Status: {display_issue_field(fields, 'status')}",
        f"- Priority: {display_issue_field(fields, 'priority')}",
        f"- Reporter: {display_issue_field(fields, 'reporter')}",
        f"- Assignee: {display_issue_field(fields, 'assignee')}",
        f"- Labels: {display_issue_field(fields, 'labels')}",
        f"- Fix versions: {display_issue_field(fields, 'fixVersions')}",
        f"- Created: {display_issue_field(fields, 'created')}",
        f"- Updated: {display_issue_field(fields, 'updated')}",
        "",
        "## Evidence Interpretation Policy",
        "",
        "Jira material is requirement evidence, not an automatically authoritative specification. "
        "Issue fields must be evaluated against the code and diff. Comments and attachments are "
        "contextual, non-authoritative evidence unless the reviewer cites an applicable project "
        "governance rule that elevates them. Implementation names and current behavior must not be "
        "used to manufacture requirements.",
        "",
        "## Commit References",
        "",
    ]
    for record in linked_commits:
        lines.extend([f"- `{record['sha']}` ({record['role']}): {record['subject']}"])
    if not linked_commits:
        lines.append("- No commit in the extracted range references this key.")
    lines.extend([
        "",
        "## Description (Verbatim)",
        "",
        "> Evidence authority: `ISSUE_FIELD`; interpretation is required.",
        "",
        fence_text(description) if description else "Unknown: Jira returned no description.",
        "",
        "## Comments (Verbatim, Chronological)",
        "",
        "> Evidence authority: `COMMENT`; contextual and non-authoritative by default.",
        "",
    ])
    if comments:
        for index, comment in enumerate(comments, start=1):
            comment_id = normalize_text(comment.get("id"))
            if COMMENT_ID_PATTERN.fullmatch(comment_id) is None:
                raise RequirementsError(f"Jira comment for {key} has no valid id")
            author = nested_name(comment.get("author")) or "Unknown author"
            created = normalize_text(comment.get("created")) or "Unknown time"
            body = normalize_text(comment.get("body"))
            lines.extend([
                f"### Comment {index} - ID {comment_id} - {author} - {created}",
                "",
                f"- Jira comment ID: `{comment_id}`",
                "",
                fence_text(body),
                "",
            ])
    else:
        lines.append("Unknown: Jira returned no comments.\n")
    lines.extend([
        "## Explicit Acceptance Criteria",
        "",
        "> Evidence authority: `ISSUE_FIELD`; verify its formal standing and applicability.",
        "",
    ])
    acceptance = explicit_acceptance(issue)
    if acceptance:
        lines.extend([fence_text(acceptance), ""])
    else:
        lines.extend([
            "Unknown: no separately named acceptance-criteria field was returned. Do not infer acceptance criteria from implementation names or current behavior.",
            "",
        ])
    lines.extend([
        "## Attachments",
        "",
        "> Evidence authority: `ATTACHMENT`; contextual and non-authoritative by default.",
        "",
    ])
    if attachments:
        for attachment in attachments:
            lines.extend([
                f"- `{attachment['filename']}` ({attachment['mime_type']}, {attachment['size']} bytes)",
                f"  - Source status: {attachment['status']}",
                f"  - Local artifact: `{attachment.get('local_path', 'none')}`",
                f"  - SHA-256: `{attachment.get('sha256', 'none')}`",
            ])
            if attachment.get("extracted_text_path"):
                lines.append(f"  - Extracted text: `{attachment['extracted_text_path']}`")
            if attachment.get("extracted_text"):
                lines.extend(["", "  Extracted text (verbatim):", "", fence_text(attachment["extracted_text"]), ""])
    else:
        lines.append("- No attachments were returned by Jira.")
    lines.extend([
        "",
        "## Requirements Review Boundary",
        "",
        "The sections above preserve Jira source evidence. The reviewer must derive functional "
        "groups from code and diff logic, map each group to zero or more Jira issues with explicit "
        "citations and confidence, and identify missing, partial, contradictory, or untestable "
        "behavior. An unmapped group is a review result, not permission to guess a Jira link. "
        "Ambiguity or contextual evidence alone is not an implementation defect.",
        "",
    ])
    return "\n".join(lines)


def collect_attachment(
    attachment: dict[str, Any],
    key: str,
    stage: Path,
    client: JiraClient | None,
    base_dir: Path | None,
    used_names: set[str],
) -> dict[str, Any]:
    destination_dir = stage / "attachments" / key
    destination_dir.mkdir(parents=True, exist_ok=True)
    filename = reserve_attachment_name(
        attachment.get("filename", ""),
        used_names,
        destination_dir,
    )
    raw, source = read_attachment_bytes(attachment, client, base_dir)
    destination = destination_dir / filename
    with destination.open("xb") as file_handle:
        file_handle.write(raw)
    record: dict[str, Any] = {
        "id": normalize_text(attachment.get("id")),
        "filename": filename,
        "mime_type": normalize_text(attachment.get("mimeType") or attachment.get("mime_type")) or "unknown",
        "size": len(raw),
        "author": nested_name(attachment.get("author")),
        "created": normalize_text(attachment.get("created")),
        "source": source,
        "status": "DOWNLOADED",
        "local_path": str(destination.relative_to(stage)).replace("\\", "/"),
        "sha256": sha256_bytes(raw),
    }
    extracted = extract_attachment_text(raw, filename)
    if extracted is not None:
        extracted_path = destination.with_name(destination.name + ".extracted.txt")
        with extracted_path.open("x", encoding="utf-8", newline="\n") as file_handle:
            file_handle.write(extracted)
        record["extracted_text_path"] = str(extracted_path.relative_to(stage)).replace("\\", "/")
        record["extracted_text_sha256"] = sha256_bytes(extracted_path.read_bytes())
        record["extracted_text"] = extracted
        record["extraction_status"] = "PASS"
    else:
        record["extraction_status"] = "NOT_APPLICABLE"
    return record


def validate_output_tree(path: Path) -> None:
    try:
        snapshot_runtime.reject_tree_links(path)
    except snapshot_runtime.SnapshotError as error:
        raise RequirementsError(str(error)) from error
    if not path.is_dir() or path.is_symlink():
        raise RequirementsError(f"Generated requirements package is not a real directory: {path}")
    for entry in path.rglob("*"):
        if entry.is_symlink() or (entry.is_dir() is False and not entry.is_file()):
            raise RequirementsError(f"Generated requirements package contains an unsafe entry: {entry}")


def collect(
    review: dict[str, Any],
    index: dict[str, Any],
    index_path: Path,
    mcp_issues_path: Path | None,
    mcp_attachments_dir: Path | None,
    jira_url: str,
    token: str,
) -> dict[str, Any]:
    root = review["review_root"]
    metadata = review["metadata"]
    try:
        with snapshot_runtime.review_operation_lock(root):
            if "run_id" in metadata:
                current = load_review_input(root / "review-input.json")
                if current != review:
                    raise RequirementsError("Review input changed before collection acquired its run lock")
                if load_commit_index(index_path, current) != index:
                    raise RequirementsError("Commit Jira index changed before collection acquired its run lock")
            try:
                result = _collect_locked(review, index, index_path, mcp_issues_path, mcp_attachments_dir, jira_url, token)
                if "run_id" in metadata:
                    snapshot_runtime.update_run_state(root, metadata, "jira", "JIRA_READY")
                return result
            except (RequirementsError, OSError, subprocess.SubprocessError) as error:
                if "run_id" in metadata:
                    snapshot_runtime.update_run_state(root, metadata, "jira", "BLOCKED", str(error))
                raise
    except snapshot_runtime.SnapshotError as error:
        raise RequirementsError(str(error)) from error


def _collect_locked(
    review: dict[str, Any], index: dict[str, Any], index_path: Path,
    mcp_issues_path: Path | None, mcp_attachments_dir: Path | None, jira_url: str, token: str,
) -> dict[str, Any]:
    review_root = review["review_root"]
    output = review_root / "review_input"
    validate_managed_review_input(output)
    keys = [str(key).upper() for key in index["jira_keys"]]
    client = JiraClient(jira_url, token) if token else None
    mcp_export = (
        load_mcp_export(mcp_issues_path, keys, jira_url)
        if mcp_issues_path is not None
        else None
    )
    mcp_issues = mcp_export["issues"] if mcp_export is not None else {}
    source = "mcp-export" if mcp_issues_path is not None else "jira-rest"
    temporary_root = review_root / "tmp"
    snapshot_runtime.reject_path_links(temporary_root)
    temporary_root.mkdir(exist_ok=True)
    stage: Path | None = Path(tempfile.mkdtemp(prefix="requirements-", dir=temporary_root))
    try:
        assert stage is not None
        issues_dir = stage / "issues"
        attachments_dir = stage / "attachments"
        issues_dir.mkdir()
        attachments_dir.mkdir()
        issue_records: list[dict[str, Any]] = []
        for key in keys:
            if mcp_issues_path is not None:
                if key not in mcp_issues:
                    raise RequirementsError(f"MCP issue export has no Jira issue {key}")
                issue = mcp_issues[key]["issue"]
                source_completeness = mcp_issues[key]["source_completeness"]
            else:
                if client is None:
                    raise RequirementsError("No Jira MCP export was supplied and JIRA_PERSONAL_TOKEN is not set")
                issue = rest_issue(client, key)
                source_completeness = rest_source_completeness(issue)
            if issue_key(issue) != key:
                raise RequirementsError(f"Jira source key mismatch: expected {key}, got {issue_key(issue)}")
            raw_issue_path = issues_dir / f"{key}.json"
            write_json(raw_issue_path, issue)
            raw_issue_sha256 = sha256_bytes(raw_issue_path.read_bytes())
            attachment_records: list[dict[str, Any]] = []
            used_names: set[str] = set()
            for attachment in attachments_from_issue(issue):
                attachment_records.append(
                    collect_attachment(attachment, key, stage, client, mcp_attachments_dir, used_names)
                )
            source_completeness = dict(source_completeness)
            source_completeness["attachments"] = dict(source_completeness["attachments"])
            source_completeness["attachments"]["artifacts_downloaded"] = len(attachment_records)
            source_completeness["attachments"]["content_download_complete"] = (
                len(attachment_records) == source_completeness["attachments"]["items_collected"]
            )
            if not source_completeness["attachments"]["content_download_complete"]:
                raise RequirementsError(f"Not all declared Jira attachments were downloaded for {key}")
            markdown = render_requirement_markdown(
                issue,
                key,
                index["commits"],
                attachment_records,
                jira_url,
            )
            markdown_path = stage / f"{key}.md"
            markdown_path.write_text(markdown, encoding="utf-8", newline="\n")
            markdown_sha256 = sha256_bytes(markdown_path.read_bytes())
            manifest_attachments = []
            for attachment_record in attachment_records:
                manifest_record = dict(attachment_record)
                manifest_record.pop("extracted_text", None)
                manifest_attachments.append(manifest_record)
            issue_records.append({
                "key": key,
                "raw_issue": str(raw_issue_path.relative_to(stage)).replace("\\", "/"),
                "raw_issue_sha256": raw_issue_sha256,
                "requirement_markdown": str(markdown_path.relative_to(stage)).replace("\\", "/"),
                "requirement_markdown_sha256": markdown_sha256,
                "evidence_markdown": str(markdown_path.relative_to(stage)).replace("\\", "/"),
                "summary": display_issue_field(issue_fields(issue), "summary"),
                "comments_count": len(comments_from_issue(issue)),
                "attachments": manifest_attachments,
                "source_completeness": source_completeness,
                "evidence_roles": EVIDENCE_ROLES,
            })
        if index_path.is_symlink() or not index_path.is_file():
            raise RequirementsError(f"Commit Jira index is no longer a regular file: {index_path}")
        try:
            source_index_bytes = index_path.read_bytes()
            current_index = json.loads(source_index_bytes.decode("utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RequirementsError(f"Cannot re-read commit Jira index {index_path}: {error}") from error
        if current_index != index:
            raise RequirementsError("Commit Jira index changed after validation; rerun collection")
        copied_index_path = stage / "commit-jira-index.json"
        with copied_index_path.open("xb") as file_handle:
            file_handle.write(source_index_bytes)
        source_index_sha256 = sha256_bytes(copied_index_path.read_bytes())
        commits_without_keys = index.get(
            "commits_without_jira_keys",
            index.get("missing_jira_commits", []),
        )
        manifest = {
            "schema_version": "1.0",
            "generated_at_utc": now_utc(),
            "managed_by": "collect_jira_requirements.py",
            "repository": review["metadata"]["repository"],
            "repository_path": str(review["repository"]),
            "review_root": str(review_root),
            "review_role": review["metadata"].get("review_role", "Developer"),
            **({"run_id": review["metadata"]["run_id"]} if "run_id" in review["metadata"] else {}),
            "before_sha": review["before_sha"],
            "after_sha": review["after_sha"],
            "range_expression": index["range_expression"],
            "source_index": "commit-jira-index.json",
            "source_index_sha256": source_index_sha256,
            "collection_source": source,
            "collection_assurance": (
                "SOURCE_DECLARED_AND_STRUCTURALLY_VERIFIED"
                if source == "mcp-export"
                else "COLLECTOR_VERIFIED"
            ),
            "source_export": (
                {
                    "schema": mcp_export["schema"],
                    "exported_at_utc": mcp_export["exported_at_utc"],
                    "jira_base_url": mcp_export["jira_base_url"],
                    "source_request_id": mcp_export.get("source_request_id"),
                    "source_export_sha256": mcp_export["source_export_sha256"],
                }
                if mcp_export is not None
                else None
            ),
            "source_export_sha256": (
                mcp_export["source_export_sha256"] if mcp_export is not None else None
            ),
            "jira_base_url": jira_url.rstrip("/"),
            "jira_keys": keys,
            "commit_link_policy": "RANGE_REQUIRES_AT_LEAST_ONE_JIRA_KEY",
            "commits_without_jira_keys": commits_without_keys,
            "warnings": index.get("warnings", []),
            "evidence_policy": {
                "formal_requirement_status": "NOT_ASSUMED_FROM_JIRA_MATERIAL_ALONE",
                "issue_fields": "REQUIREMENT_EVIDENCE_REQUIRING_REVIEW_INTERPRETATION",
                "comments": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
                "attachments": "CONTEXTUAL_NON_AUTHORITATIVE_EVIDENCE",
                "implementation_as_requirement_source": "PROHIBITED",
                "functional_mapping": "DEFERRED_TO_REVIEW_REASONING",
            },
            "issues": issue_records,
            "status": "READY_FOR_REVIEW_REQUIREMENTS",
            "status_detail": (
                "All referenced Jira issues and declared comments/attachments were collected with "
                "completeness evidence; interpretation and functional mapping remain review work"
            ),
        }
        write_json(stage / "jira-manifest.json", manifest)
        validate_output_tree(stage)
        if output.exists():
            validate_managed_review_input(output)
            shutil.rmtree(output)
        os.replace(stage, output)
        stage = None
        return manifest
    finally:
        if stage and stage.exists():
            shutil.rmtree(stage, ignore_errors=True)


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    values = list(argv)
    if any(value == "--token" or value.startswith("--token=") for value in values):
        raise RequirementsError(
            "Raw PAT command-line input is forbidden; use the Jira Skill hidden launcher"
        )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-input", required=True, help="Path to a verified Tier 0 review-input.json")
    parser.add_argument(
        "--commit-index",
        help="Commit Jira index; default is <review-root>\\review_input\\commit-jira-index.json",
    )
    parser.add_argument(
        "--mcp-issues-json",
        help="Structured issue export produced through the Jira MCP Skill; skips REST issue calls",
    )
    parser.add_argument(
        "--mcp-attachments-dir",
        help="Base directory for attachment files materialized by the Jira MCP Skill",
    )
    parser.add_argument("--jira-url", default=os.environ.get("JIRA_URL", "https://jira.se.com"))
    return parser.parse_args(values)


def main(argv: Iterable[str]) -> int:
    try:
        arguments = parse_arguments(argv)
        input_path = snapshot_runtime.absolute_path(arguments.review_input)
        review = load_review_input(input_path)
        default_index = review["review_root"] / "review_input" / "commit-jira-index.json"
        index_path = snapshot_runtime.absolute_path(arguments.commit_index) if arguments.commit_index else default_index
        resolve_within(index_path, review["review_root"], "commit index")
        index = load_commit_index(index_path, review)
        mcp_path = Path(arguments.mcp_issues_json).expanduser().resolve() if arguments.mcp_issues_json else None
        attachment_dir = Path(arguments.mcp_attachments_dir).expanduser().resolve() if arguments.mcp_attachments_dir else None
        if mcp_path is not None and not mcp_path.is_file():
            raise RequirementsError(f"MCP issue export does not exist: {mcp_path}")
        if attachment_dir is not None and (attachment_dir.is_symlink() or not attachment_dir.is_dir()):
            raise RequirementsError(f"MCP attachment directory is not a real directory: {attachment_dir}")
        token = os.environ.get("JIRA_PERSONAL_TOKEN", "").strip()
        manifest = collect(review, index, index_path, mcp_path, attachment_dir, arguments.jira_url, token)
        print(json.dumps(manifest, ensure_ascii=True, indent=2))
        return 0
    except (RequirementsError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "BLOCKED", "errors": [str(error)]}, ensure_ascii=True, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
