"""Verify commit-message review records against the complete immutable Git range.

Structured records are parsed conservatively. Other wording can be interpreted by
the review agent in a SHA- and verbatim-message-bound mapping; it is never silently
accepted by keyword matching. A historical claim is not product approval.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath
from typing import Any

import create_review_evidence as evidence
import extract_commit_jira_refs as git
import review_scope


SCHEMA = Path(__file__).resolve().parents[1] / "schemas" / "review-record-interpretation.schema.json"
OUTCOMES = {"PASS_WITHIN_SCOPE", "CONDITIONAL", "FAIL", "BLOCKED"}
FIELD = re.compile(r"^\s*([A-Za-z][A-Za-z-]*)\s*:\s*(.*?)\s*$")
HEADER = re.compile(r"^\s*(?:code[ -]?review|代码审[核查]|代码评审)\s*[:：]?\s*$", re.I | re.M)
NONE = {"none", "no", "n/a", "无", "无排除", "无未关闭事项"}
CLEAN_FINDINGS = NONE | {"no defects", "no defects identified", "no issues", "no issues found", "未发现问题", "无问题"}
ADVERSE = re.compile(r"\b(?:FAIL|BLOCKED|CONDITIONAL|withdrawn|unresolved|unreviewed|missed defect)\b|未解决|撤回|撤销|漏审", re.I)
DRAFT_ONLY = re.compile(
    r"\s*(?:code[ -]?review\s*[:：]\s*(?:draft|pending|will document result later|not yet performed)"
    r"|代码评审\s*[:：]\s*(?:草稿|待补充|尚未开始))\s*[.]?\s*", re.I,
)


class ReviewRecordError(Exception):
    """Invalid identity, unsafe evidence or fabricated interpretation."""


def _paths(value: str, *, scope: bool = False) -> list[str] | None:
    if scope and value.strip().upper() in {"ALL_CHANGES", "ALL", "*"}:
        return ["*"]
    if not scope and value.strip().casefold() in NONE:
        return []
    values = [part.strip() for part in value.split(",") if part.strip()]
    if not values or any(not _safe_path(part) for part in values):
        return None
    return values


def _safe_path(value: str) -> bool:
    path = PurePosixPath(value)
    return bool(value and not path.is_absolute() and ".." not in path.parts
                and "\\" not in value and ":" not in value
                and not any(char in value for char in "*?\r\n\x00"))


def _structured(sha: str, message: str) -> list[dict[str, Any]]:
    headers = list(HEADER.finditer(message))
    records: list[dict[str, Any]] = []
    if not headers and re.search(r"^\s*(?:code[ -]?review\b|reviewed\b|review-result\b|代码审[核查]|代码评审)", message, re.I | re.M):
        return [{"record_commit_sha": sha, "source_text": message,
                 "interpretation": "CANDIDATE", "valid": False,
                 "adverse_claim": bool(ADVERSE.search(message)),
                 "draft_only": bool(DRAFT_ONLY.fullmatch(message)),
                 "reason": "Natural-language review candidate requires a verbatim-bound semantic interpretation"}]
    for index, header in enumerate(headers):
        end = headers[index + 1].start() if index + 1 < len(headers) else len(message)
        block = message[header.end():end]
        fields: dict[str, str] = {}
        duplicate = False
        unparsed = False
        for line in block.splitlines():
            if not line.strip():
                continue
            match = FIELD.fullmatch(line)
            if match is None:
                unparsed = True
                continue
            key, value = match.groups()
            key = key.lower()
            duplicate |= key in fields
            fields[key] = value
        required = {"reviewed-range", "scope", "result", "findings", "open-items", "exclusions"}
        record: dict[str, Any] = {
            "record_commit_sha": sha, "source_text": message,
            "interpretation": "STRUCTURED", "valid": False,
            "adverse_claim": bool(ADVERSE.search(message)),
            "draft_only": bool(DRAFT_ONLY.fullmatch(message)),
            "reason": "Record requires a semantic interpretation of its range, result and complete scope",
        }
        span = re.fullmatch(r"([0-9a-f]{40})\.\.([0-9a-f]{40})", fields.get("reviewed-range", ""))
        paths = _paths(fields.get("scope", ""), scope=True)
        exclusions = _paths(fields.get("exclusions", ""))
        if (duplicate or unparsed or not required <= fields.keys() or not span
                or any(not fields[key].strip() for key in required)
                or fields.get("result") not in OUTCOMES or paths is None or exclusions is None):
            records.append(record)
            continue
        record.update({
            "reviewed_before_sha": span[1], "reviewed_after_sha": span[2],
            "scope": fields["scope"], "covered_paths": paths, "exclusions": exclusions,
            "result": fields["result"], "findings_summary": fields["findings"],
            "open_items": fields["open-items"], "confidence": "HIGH",
            "verification_status": "UNKNOWN" if fields.get("evidence", "").casefold() not in NONE | {""} else "VERIFIED",
            "assurance": "COMMIT_DECLARATION_ONLY",
            "valid": True, "reason": "Explicit commit-declared review range and whole-path scope",
        })
        # Preserve declared scope even when its interpretation is unresolved, so
        # an explicitly bound later reconciliation can address an adverse record.
        prefix_lines = message[:headers[0].start()].splitlines()
        if (any(line.strip() for line in prefix_lines[1:])
                or fields["findings"].casefold() not in CLEAN_FINDINGS):
            record["valid"] = False
            record["reason"] = "Additional prose or substantive findings require semantic reconciliation"
        # Unknown fields may qualify the purported result or exclude behavior.
        if set(fields) - required - {"reviewer", "reviewed-at", "evidence"}:
            record["valid"] = False
            record["reason"] = "Additional fields require semantic review; do not ignore possible scope limitations"
        records.append(record)
    return records


def _changed_paths(repository: Path, sha: str, parents: list[str]) -> list[str]:
    # Union against every parent preserves merge-resolution changes. Neither merge
    # nor revert subjects grant an exemption from coverage inspection.
    if parents:
        paths: set[str] = set()
        for parent in parents:
            paths.update(git.run_git(repository, ["diff", "--name-only", "--no-renames", "-z", parent, sha, "--"]).rstrip("\n").split("\0"))
    else:
        paths = set(git.run_git(repository, ["diff-tree", "--root", "--no-commit-id", "--name-only", "--no-renames", "-r", "-z", sha, "--"]).rstrip("\n").split("\0"))
    return sorted(path for path in paths if path)


def _semantic_records(value: dict[str, Any], manifest: dict[str, Any], messages: dict[str, str]) -> list[dict[str, Any]]:
    schema = evidence.read_json(SCHEMA)
    try:
        evidence.validate_schema_value(value, schema, schema, "review-record-interpretation")
    except evidence.EvidenceError as error:
        raise ReviewRecordError(str(error)) from error
    for key in ("repository", "before_sha", "after_sha"):
        if value[key] != manifest[key]:
            raise ReviewRecordError(f"Review-record interpretation has stale {key}")
    result = []
    seen: set[tuple[str, str, str]] = set()
    for item in value["records"]:
        sha = item["record_commit_sha"]
        if sha not in messages or item["source_text"] != messages[sha]:
            raise ReviewRecordError("Interpretation must cite the exact complete message of a commit in the review range")
        key = (sha, item["reviewed_before_sha"], item["reviewed_after_sha"])
        if key in seen:
            raise ReviewRecordError("Duplicate semantic review-record range")
        seen.add(key)
        for field in ("covered_paths", "exclusions"):
            if any(not (path == "*" and field == "covered_paths") and not _safe_path(path) for path in item[field]):
                raise ReviewRecordError("Review record contains an unsafe or ambiguous scope path")
        if "*" in item["covered_paths"] and item["covered_paths"] != ["*"]:
            raise ReviewRecordError("ALL_CHANGES wildcard must not be combined with explicit paths")
        resolved = item.get("resolved_record_shas", [])
        quote = item.get("closure_quote", "")
        if bool(resolved) != bool(quote) or (resolved and (
                quote not in item["source_text"] or any(sha not in quote for sha in resolved))):
            raise ReviewRecordError("Closure quote must be verbatim and identify every resolved record SHA")
        result.append({**item, "interpretation": "REVIEWER_INFERENCE", "valid": True,
                       "adverse_claim": (item["result"] != "PASS_WITHIN_SCOPE"
                                         or item["open_items"].casefold() not in NONE
                                         or item["verification_status"] == "CONFLICT"
                                         or bool(ADVERSE.search(item["source_text"]))),
                       "draft_only": False,
                       "assurance": "REVIEWER_INTERPRETED_COMMIT_DECLARATION",
                       "reason": item["rationale"]})
    return result


def _resolved_by(
    record: dict[str, Any], records: list[dict[str, Any]], repository: Path,
    ignore_entries: list[str],
) -> str | None:
    """A clean later claim alone does not close a historical adverse assertion."""
    for candidate in records:
        if (record["record_commit_sha"] not in candidate.get("resolved_record_shas", [])
                or not candidate["valid"] or candidate.get("confidence") != "HIGH"
                or candidate.get("verification_status") != "VERIFIED"
                or candidate.get("result") != "PASS_WITHIN_SCOPE"
                or candidate.get("open_items", "").casefold() not in NONE):
            continue
        if not all(field in record for field in ("reviewed_before_sha", "reviewed_after_sha", "covered_paths", "exclusions")):
            continue
        old_start, old_end = record["reviewed_before_sha"], record["reviewed_after_sha"]
        try:
            if (candidate["record_commit_sha"] == record["record_commit_sha"]
                    or not git.is_ancestor(repository, record["record_commit_sha"], candidate["record_commit_sha"])
                    or not git.is_ancestor(repository, old_start, old_end)
                    or not git.is_ancestor(repository, old_end, record["record_commit_sha"])
                    or not git.is_ancestor(repository, candidate["reviewed_before_sha"], old_start)
                    or not git.is_ancestor(repository, old_end, candidate["reviewed_after_sha"])):
                continue
            paths: set[str] = set()
            for sha in git.range_shas(repository, old_start, old_end):
                parents = git.run_git(repository, ["show", "-s", "--format=%P", sha]).strip().split()
                paths.update(_changed_paths(repository, sha, parents))
            paths = {path for path in paths if not review_scope.is_ignored(path, ignore_entries)}
            old_scope = paths if record["covered_paths"] == ["*"] else paths & set(record["covered_paths"])
            old_scope -= set(record["exclusions"])
            new_scope = paths if candidate["covered_paths"] == ["*"] else set(candidate["covered_paths"])
            new_scope -= set(candidate["exclusions"])
            if old_scope <= new_scope:
                return candidate["id"]
        except git.CommitJiraError:
            continue
    return None


def build_review_record_coverage(
    manifest: dict[str, Any], semantic_records: dict[str, Any] | None = None,
    ignore_entries: list[str] | None = None,
) -> dict[str, Any]:
    """Return a coverage ledger; never write files or upgrade the technical verdict."""
    role = manifest.get("review_role", "Developer")
    if role not in {"Developer", "Reviewer"}:
        raise ReviewRecordError(f"Unknown review role: {role}")
    report: dict[str, Any] = {
        "schema_version": "1.0", "repository": manifest["repository"],
        "before_sha": manifest["before_sha"], "after_sha": manifest["after_sha"],
        "review_role": role, "status": "NOT_APPLICABLE", "records": [],
        "commits": [], "gaps": [], "checks": [], "open_actions": [],
    }
    if role == "Developer":
        return report
    repository = Path(manifest["repository_path"])
    try:
        if ignore_entries is None:
            ignore_entries = (review_scope.load_ignore_entries(Path(manifest["review_root"]))
                              if manifest.get("review_root") else review_scope.default_ignore_entries())
        report["ignore_entries"] = ignore_entries
        before = git.validate_sha(manifest["before_sha"], "before_sha")
        after = git.validate_sha(manifest["after_sha"], "after_sha")
        if before == after or not git.is_ancestor(repository, before, after):
            raise ReviewRecordError("Review-record coverage requires a nonempty verified linear range")
        shas = git.range_shas(repository, before, after)
        messages: dict[str, str] = {}
        changes: dict[str, list[str]] = {}
        records: list[dict[str, Any]] = []
        for sha in shas:
            commit = git.commit_record(repository, sha, "range", True)
            messages[sha] = commit["comment"]
            changes[sha] = _changed_paths(repository, sha, commit["parents"])
            records.extend(_structured(sha, messages[sha]))
        if semantic_records is not None:
            interpreted = _semantic_records(semantic_records, manifest, messages)
            overridden = {item["record_commit_sha"] for item in interpreted}
            records = [item for item in records if item["record_commit_sha"] not in overridden] + interpreted
        membership: dict[int, set[str]] = {}
        for index, record in enumerate(records):
            record["id"] = f"CR-{index + 1:03d}"
            if not record["valid"]:
                continue
            start, end = record["reviewed_before_sha"], record["reviewed_after_sha"]
            try:
                if start == end or not git.is_ancestor(repository, start, end):
                    raise ReviewRecordError("Record does not describe an ordered nonempty range")
                if not git.is_ancestor(repository, end, record["record_commit_sha"]):
                    raise ReviewRecordError("Record cannot cover code newer than or unrelated to its carrier commit")
                members = set(git.range_shas(repository, start, end))
                declared = (set(record["covered_paths"]) - {"*"}) | set(record["exclusions"])
                # Validate a superset record against its own full interval, then
                # intersect with the current review when assigning coverage.
                all_paths: set[str] = set()
                for member in members:
                    if member not in changes:
                        parents = git.run_git(repository, ["show", "-s", "--format=%P", member]).strip().split()
                        changes[member] = _changed_paths(repository, member, parents)
                    all_paths.update(changes[member])
                if not declared <= all_paths:
                    raise ReviewRecordError("Declared file scope is not an exact changed path in the recorded range")
                effective = (all_paths if record["covered_paths"] == ["*"]
                             else all_paths & set(record["covered_paths"])) - set(record["exclusions"])
                current_paths = {path for member in members.intersection(shas) for path in changes[member]}
                current_effective = effective & current_paths
                if (effective and record.get("confidence") == "HIGH"
                        and record.get("verification_status") == "VERIFIED"
                        and all(review_scope.is_ignored(path, ignore_entries) for path in current_effective)):
                    record["scope_status"] = "NOT_APPLICABLE"
                    record["reason"] = "The verified record has no included path changes within the current review range"
                    continue
                membership[index] = members
            except (git.CommitJiraError, ReviewRecordError) as error:
                record["valid"] = False
                record["reason"] = str(error)
        has_unknown = any((not item["valid"] or item.get("verification_status") != "VERIFIED"
                          or item.get("confidence") != "HIGH") for item in records
                          if item.get("scope_status") != "NOT_APPLICABLE")
        for sha in shas:
            ignored = {path for path in changes[sha] if review_scope.is_ignored(path, ignore_entries)}
            paths = set(changes[sha]) - ignored
            covered: set[str] = set()
            ids: list[str] = []
            for index, record in enumerate(records):
                if (sha not in membership.get(index, set()) or not record["valid"]
                        or record.get("confidence") != "HIGH" or record.get("verification_status") != "VERIFIED"):
                    continue
                selected = paths if record["covered_paths"] == ["*"] else paths & set(record["covered_paths"])
                selected = selected - set(record["exclusions"])
                if selected:
                    covered.update(selected)
                    ids.append(record["id"])
            missing = sorted(paths - covered)
            status = ("NOT_APPLICABLE" if not paths else "COVERED" if not missing else
                      "PARTIAL" if covered else "UNVERIFIABLE" if has_unknown else "UNCOVERED")
            item = {"commit_sha": sha, "changed_paths": changes[sha], "reviewable_paths": sorted(paths),
                    "ignored_paths": sorted(ignored), "covered_paths": sorted(covered),
                    "uncovered_paths": missing, "record_ids": ids, "status": status,
                    "detail": ("All changed paths are ignored" if ignored else "Verified empty tree change")
                    if not paths else "Coverage is based on verified range membership and explicit whole-path scope"}
            report["commits"].append(item)
            if missing:
                report["gaps"].append({"check_id": "G06", "commit_sha": sha, "status": "UNKNOWN" if status == "UNVERIFIABLE" else "GAP",
                    "uncovered_paths": missing, "detail": "Code Review record coverage is missing, partial, or cannot be verified",
                    "closure": "Supply an explicit review result for these modifications or validate a verbatim-bound semantic interpretation"})
        if not any(item["reviewable_paths"] for item in report["commits"]):
            report["records"] = records
            report["checks"] = [{"check_id": f"G{index:02d}", "status": "NOT_APPLICABLE",
                                 "summary": "Every commit was inspected; no reviewable path changes remain after exclusions.",
                                 "record_ids": []} for index in range(1, 7)]
            return report
        applicable_records = [item for item in records if item.get("scope_status") != "NOT_APPLICABLE"]
        if not applicable_records:
            report["gaps"].append({"check_id": "G01", "status": "GAP", "detail": "No verifiable Code Review result found in the complete commit messages",
                                   "closure": "Record the actual review range, result, findings and open items in a commit message"})
        uncovered_remains = any(item["uncovered_paths"] for item in report["commits"])
        used_ids = {record_id for item in report["commits"] for record_id in item["record_ids"]}
        used_records = [item for item in records if item["id"] in used_ids]
        for record in applicable_records:
            resolution = _resolved_by(record, applicable_records, repository, ignore_entries)
            if resolution:
                record["resolved_by"] = resolution
                continue
            if not record["valid"] or record.get("verification_status") != "VERIFIED" or record.get("confidence") != "HIGH":
                # An earlier draft or unusable candidate cannot invalidate a later
                # explicit record that independently covers all modified paths.
                # A later withdrawal/contradiction must never be ignored.
                superseded = record.get("draft_only", False) and not record.get("adverse_claim", False) and bool(used_records) and all(
                    record["record_commit_sha"] != used["record_commit_sha"]
                    and git.is_ancestor(repository, record["record_commit_sha"], used["record_commit_sha"])
                    for used in used_records
                )
                if uncovered_remains or not superseded:
                    report["gaps"].append({"check_id": "G03", "status": "UNKNOWN", "record_id": record["id"],
                        "detail": record["reason"], "closure": "Verify record scope and referenced evidence using a semantic interpretation"})
            elif record["result"] != "PASS_WITHIN_SCOPE" or record["open_items"].strip().casefold() not in NONE:
                report["gaps"].append({"check_id": "G05", "status": "GAP", "record_id": record["id"],
                    "detail": "Historical review reports open items or a non-pass result; reconcile their closure in this review",
                    "closure": "Provide closure evidence and a current review record; do not inherit historical approval"})
        report["records"] = records
        report["status"] = ("GAP" if any(item["status"] == "GAP" for item in report["gaps"]) else
                            "UNKNOWN" if report["gaps"] else "PASS")
        usable = any(item["valid"] and item.get("verification_status") == "VERIFIED"
                     and item.get("confidence") == "HIGH" for item in applicable_records)
        record_status = "PASS" if usable else "UNKNOWN" if applicable_records else "GAP"
        coverage_status = ("PASS" if not uncovered_remains else
                           "GAP" if any(item["status"] in {"UNCOVERED", "PARTIAL"} for item in report["commits"]) else "UNKNOWN")
        checks = [
            ("G01", record_status, "Read every full commit message and locate a substantive review result"),
            ("G02", record_status, "Check explicit review scope, result, findings and open items"),
            ("G03", "UNKNOWN" if any(gap["check_id"] == "G03" for gap in report["gaps"]) else coverage_status,
             "Verify recorded SHA boundaries and whole-path coverage against Git"),
            ("G04", coverage_status, "Account for changes in the carrier commit and every subsequent commit"),
            ("G05", "GAP" if any(gap["check_id"] == "G05" for gap in report["gaps"]) else
             "UNKNOWN" if any(gap["check_id"] == "G03" for gap in report["gaps"]) else record_status,
             "Reconcile declared result and open items; verify any cited reports through semantic evidence review"),
            ("G06", coverage_status, "List every commit and every covered or unverified modification"),
        ]
        report["checks"] = [{"check_id": check_id, "status": status, "summary": summary,
                              "record_ids": sorted(used_ids)} for check_id, status, summary in checks]
        if report["gaps"]:
            report["open_actions"] = ["Complete or verify the Code Review record coverage; continue all applicable technical review checks"]
        return report
    except (git.CommitJiraError, evidence.EvidenceError, review_scope.ReviewScopeError, OSError) as error:
        raise ReviewRecordError(str(error)) from error
