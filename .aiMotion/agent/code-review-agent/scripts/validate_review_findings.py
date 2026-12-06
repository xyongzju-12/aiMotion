#!/usr/bin/env python3
"""Validate and synthesize SHA-bound specialist findings."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
FINDINGS_SCHEMA_PATH = AGENT_DIR / "schemas" / "review-findings.schema.json"
SYNTHESIS_SCHEMA_PATH = AGENT_DIR / "schemas" / "review-synthesis.schema.json"
FUNCTIONAL_JIRA_MAP_SCHEMA_PATH = AGENT_DIR / "schemas" / "functional-jira-map.schema.json"
REQUIRED_DIMENSIONS = {
    "requirements",
    "design-and-logic",
    "architecture",
    "standards",
    "tests",
    "safety-routing",
}
JIRA_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
ASSESSMENT_TOPICS = {
    "requirements": {"requirements-quality": {"R01", "R02", "R03", "R04", "R05"}},
    "design-and-logic": {"design-completeness": {"D01", "D02", "D03"}},
    "architecture": {"impact-analysis": {"I01", "I02", "I03", "I04"}},
    "tests": {"test-execution": {"T01", "T02", "T05"}, "test-coverage": {"T03", "T04", "T06"}},
}
SHARED_CHECKS = {
    "requirements": {"B01", "B02", "B03"},
    "design-and-logic": {"C01"},
    "standards": {"C02"},
}
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import create_review_evidence as evidence
import review_scope


class FindingsError(Exception):
    """Expected findings-package validation failure."""


def read_regular_json(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise FindingsError(f"Expected a regular JSON file: {path}")
    try:
        return evidence.read_json(path)
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error


def read_object(path: Path) -> dict[str, Any]:
    value = read_regular_json(path)
    if not isinstance(value, dict):
        raise FindingsError(f"JSON value is not an object: {path}")
    return value


def load_schema(path: Path, expected_id: str) -> dict[str, Any]:
    value = read_object(path)
    if value.get("$id") != expected_id:
        raise FindingsError(f"Unexpected schema identity at {path}")
    return value


def validate_against_schema(value: dict[str, Any], schema_path: Path, expected_id: str, label: str) -> None:
    schema = load_schema(schema_path, expected_id)
    try:
        evidence.validate_schema_value(value, schema, schema, label)
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error


def require_directory(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_dir():
        raise FindingsError(f"{label} is not a real directory: {path}")


def validate_jira_fact_identity(
    jira_facts: dict[str, Any],
    manifest: dict[str, Any],
) -> None:
    if jira_facts.get("schema_version") != "1.0":
        raise FindingsError("facts/jira-requirements.json has an unsupported schema version")
    if (
        jira_facts.get("repository") != manifest["repository"]
        or jira_facts.get("before_sha") != manifest["before_sha"]
        or jira_facts.get("after_sha") != manifest["after_sha"]
    ):
        raise FindingsError("Jira requirements fact identity does not match the evidence manifest")
    if jira_facts.get("status") not in {"READY", "BLOCKED"}:
        raise FindingsError("facts/jira-requirements.json has an unsupported status")
    keys = jira_facts.get("jira_keys")
    if not isinstance(keys, list) or any(
        not isinstance(key, str) or JIRA_KEY_PATTERN.fullmatch(key) is None for key in keys
    ) or len(set(keys)) != len(keys):
        raise FindingsError("facts/jira-requirements.json has an invalid Jira key list")
    if jira_facts["status"] == "READY" and not keys:
        raise FindingsError("Ready Jira requirements facts must contain Jira keys")
    if jira_facts["status"] == "BLOCKED" and keys:
        raise FindingsError("Blocked Jira requirements facts must not contain Jira keys")


def jira_requirements_fact(
    evidence_root: Path,
    manifest: dict[str, Any],
    plan: dict[str, Any],
) -> dict[str, Any]:
    facts = read_object(evidence_root / "facts" / "jira-requirements.json")
    validate_jira_fact_identity(facts, manifest)
    checks = manifest.get("checks")
    jira_checks = [
        check for check in checks
        if isinstance(check, dict) and check.get("id") == "jira_requirements"
    ] if isinstance(checks, list) else []
    expected_check_status = "PASS" if facts["status"] == "READY" else "BLOCKED"
    if len(jira_checks) != 1 or jira_checks[0].get("status") != expected_check_status:
        raise FindingsError("Evidence manifest Jira requirements check is inconsistent")
    dimensions = plan_dimensions(plan)
    expected_dimension_status = "READY" if facts["status"] == "READY" else "BLOCKED"
    if dimensions["requirements"].get("status") != expected_dimension_status:
        raise FindingsError("Requirements dimension gate is inconsistent with Jira facts")
    gates = plan.get("gates")
    if not isinstance(gates, list):
        raise FindingsError("facts/plan.json gates is not an array")
    jira_gates = [
        gate for gate in gates
        if isinstance(gate, dict) and gate.get("id") == "jira-requirements"
    ]
    expected_gate_status = "PASS" if facts["status"] == "READY" else "BLOCKED"
    if len(jira_gates) != 1 or jira_gates[0].get("status") != expected_gate_status:
        raise FindingsError("Jira requirements plan gate is inconsistent with Jira facts")
    package = evidence_root / "jira-requirements"
    require_directory(package, "Jira requirements directory")
    if facts["status"] == "BLOCKED":
        if "jira_source_digest" in manifest and manifest.get("jira_source_digest") is not None:
            raise FindingsError("Blocked Jira facts must have a null Jira source digest")
        if any(package.iterdir()):
            raise FindingsError("Blocked Jira requirements package must be empty")
        return facts
    jira_manifest_path = package / "jira-manifest.json"
    if (
        "jira_source_digest" in manifest
        and evidence.file_sha256(jira_manifest_path) != manifest.get("jira_source_digest")
    ):
        raise FindingsError("Copied Jira manifest digest does not match the evidence manifest")
    jira_manifest = read_object(jira_manifest_path)
    if (
        jira_manifest.get("schema_version") != "1.0"
        or jira_manifest.get("repository") != manifest["repository"]
        or jira_manifest.get("before_sha") != manifest["before_sha"]
        or jira_manifest.get("after_sha") != manifest["after_sha"]
        or jira_manifest.get("status") != "READY_FOR_REVIEW_REQUIREMENTS"
    ):
        raise FindingsError("Copied Jira manifest is stale or incomplete")
    manifest_keys = jira_manifest.get("jira_keys")
    if manifest_keys != facts["jira_keys"]:
        raise FindingsError("Copied Jira manifest keys do not match Jira facts")
    issue_records = jira_manifest.get("issues")
    if not isinstance(issue_records, list) or {
        item.get("key") for item in issue_records if isinstance(item, dict)
    } != set(facts["jira_keys"]):
        raise FindingsError("Copied Jira manifest issue records do not cover Jira facts")
    fact_requirements = facts.get("requirements")
    if not isinstance(fact_requirements, list) or {
        item.get("key") for item in fact_requirements if isinstance(item, dict)
    } != set(facts["jira_keys"]):
        raise FindingsError("Jira facts requirements do not cover Jira keys")
    manifest_issues = {
        item["key"]: item
        for item in issue_records
        if isinstance(item, dict) and isinstance(item.get("key"), str)
    }
    for item in fact_requirements:
        if not isinstance(item, dict):
            raise FindingsError("Jira facts contains an invalid requirement record")
        key = item.get("key")
        markdown = item.get("markdown")
        if not isinstance(key, str) or key not in facts["jira_keys"]:
            raise FindingsError("Jira facts contains an invalid requirement key")
        expected_markdown = f"jira-requirements/{key}.md"
        if markdown != expected_markdown:
            raise FindingsError(f"Jira facts Markdown path is not canonical for {key}")
        markdown_path = evidence_root / markdown
        if (
            markdown_path.is_symlink()
            or not markdown_path.is_file()
            or not evidence.paths_equal(markdown_path.parent, package)
        ):
            raise FindingsError(f"Jira requirement Markdown is missing or unsafe: {markdown_path}")
        manifest_item = manifest_issues[key]
        if (
            item.get("markdown_sha256") != manifest_item.get("requirement_markdown_sha256")
            or item.get("raw_issue") != "jira-requirements/" + str(manifest_item.get("raw_issue"))
            or item.get("raw_issue_sha256") != manifest_item.get("raw_issue_sha256")
            or item.get("attachments") != manifest_item.get("attachments")
            or item.get("source_completeness") != manifest_item.get("source_completeness")
            or item.get("evidence_roles") != manifest_item.get("evidence_roles")
        ):
            raise FindingsError(f"Jira facts do not faithfully mirror the manifest for {key}")
    try:
        evidence.validate_jira_package_files(package, jira_manifest)
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error
    return facts


def markdown_sections(path: Path) -> set[str]:
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise FindingsError(f"Cannot read Jira requirement Markdown {path}: {error}") from error
    return {
        line[3:].strip()
        for line in content.splitlines()
        if line.startswith("## ") and line[3:].strip()
    }


def validate_jira_citation(
    citation: dict[str, Any],
    finding: dict[str, Any],
    evidence_root: Path,
    jira_facts: dict[str, Any],
) -> None:
    if jira_facts["status"] != "READY":
        raise FindingsError(
            f"Finding {finding['id']} cites Jira evidence while Jira requirements are BLOCKED"
        )
    key = citation["key"]
    if key not in jira_facts["jira_keys"]:
        raise FindingsError(f"Finding {finding['id']} cites Jira key outside the evidence package: {key}")
    expected_markdown = f"jira-requirements/{key}.md"
    if citation["markdown"] != expected_markdown:
        raise FindingsError(
            f"Finding {finding['id']} cites a non-canonical Markdown path for {key}"
        )
    markdown_path = evidence_root / citation["markdown"]
    if citation["section"] not in markdown_sections(markdown_path):
        raise FindingsError(
            f"Finding {finding['id']} cites a missing Jira Markdown section: {citation['section']}"
        )


def validate_finding_jira_citations(
    result: dict[str, Any],
    evidence_root: Path,
    jira_facts: dict[str, Any],
    functional_map: dict[str, Any] | None = None,
) -> None:
    dimension = result["review_dimension"]
    for finding in result["findings"]:
        citations = []
        authorities: set[str] = set()
        for evidence_item in finding["evidence"]:
            authority = evidence_item.get("authority")
            if not isinstance(authority, str):
                raise FindingsError(f"Finding {finding['id']} has evidence without an authority")
            authorities.add(authority)
            citation = evidence_item.get("jira_citation")
            if citation is not None:
                if authority not in {"ISSUE_FIELD", "COMMENT", "ATTACHMENT"}:
                    raise FindingsError(
                        f"Finding {finding['id']} has a Jira citation with non-Jira authority {authority}"
                    )
                citations.append(citation)
                validate_jira_citation(citation, finding, evidence_root, jira_facts)
                section = citation["section"]
                if authority == "COMMENT" and section != "Comments (Verbatim, Chronological)":
                    raise FindingsError(
                        f"Finding {finding['id']} COMMENT evidence cites a non-comment section"
                    )
                if authority == "ATTACHMENT" and section != "Attachments":
                    raise FindingsError(
                        f"Finding {finding['id']} ATTACHMENT evidence cites a non-attachment section"
                    )
                if authority == "ISSUE_FIELD" and section in {
                    "Comments (Verbatim, Chronological)",
                    "Attachments",
                }:
                    raise FindingsError(
                        f"Finding {finding['id']} ISSUE_FIELD evidence cites contextual material"
                    )
            elif authority in {"ISSUE_FIELD", "COMMENT", "ATTACHMENT"}:
                raise FindingsError(
                    f"Finding {finding['id']} uses Jira authority {authority} without a Jira citation"
                )
        basis = finding.get("basis")
        confidence = finding.get("confidence")
        if basis == "VERIFIED_CODE_DEFECT" and "CODE" not in authorities:
            raise FindingsError(
                f"Finding {finding['id']} claims a verified code defect without CODE evidence"
            )
        if basis == "REQUIREMENT_GAP" and not authorities.intersection(
            {"ISSUE_FIELD", "EVIDENCE_GAP"}
        ):
            raise FindingsError(
                f"Finding {finding['id']} claims a requirement gap from contextual evidence alone"
            )
        if basis == "INFERRED_RISK" and "REVIEWER_INFERENCE" not in authorities:
            raise FindingsError(
                f"Finding {finding['id']} must expose its reviewer inference as evidence"
            )
        if basis == "EVIDENCE_GAP" and "EVIDENCE_GAP" not in authorities:
            raise FindingsError(
                f"Finding {finding['id']} claims an evidence gap without EVIDENCE_GAP evidence"
            )
        if basis == "INHERITED_RISK" and "CODE" not in authorities:
            raise FindingsError(
                f"Finding {finding['id']} claims inherited risk without CODE evidence"
            )
        if authorities and authorities.issubset({"COMMENT", "ATTACHMENT"}) and (
            basis not in {"INFERRED_RISK", "EVIDENCE_GAP"} or confidence == "HIGH"
        ):
            raise FindingsError(
                f"Finding {finding['id']} overstates contextual Jira evidence"
            )
        if dimension == "requirements" and jira_facts["status"] == "READY" and not citations:
            gap_group_ids = {
                group["functional_group"]["id"]
                for group in functional_map.get("groups", [])
                if group.get("mapping_status") in {"UNMAPPED", "AMBIGUOUS"}
            } if functional_map is not None else set()
            finding_group_ids = set(finding.get("functional_group_ids", []))
            if not finding_group_ids or not finding_group_ids.issubset(gap_group_ids):
                raise FindingsError(
                    f"Requirements finding {finding['id']} must cite a Jira key and Markdown section"
                )


def validate_functional_jira_map(
    evidence_root: Path,
    manifest: dict[str, Any],
    jira_facts: dict[str, Any],
    changed_paths: set[str],
    ignore_entries: list[str] | None = None,
) -> dict[str, Any]:
    """Validate the review-derived, many-to-many change/Jira traceability map."""
    mapping_path = evidence_root / "mappings" / "functional-jira-map.json"
    mapping = read_object(mapping_path)
    validate_against_schema(
        mapping,
        FUNCTIONAL_JIRA_MAP_SCHEMA_PATH,
        "functional-jira-map.schema.json",
        str(mapping_path),
    )
    if (
        mapping.get("repository") != manifest["repository"]
        or mapping.get("before_sha") != manifest["before_sha"]
        or mapping.get("after_sha") != manifest["after_sha"]
    ):
        raise FindingsError("Functional Jira map identity does not match the evidence manifest")
    if mapping.get("status") == "PENDING_REVIEW_DERIVATION":
        raise FindingsError(
            "Functional Jira map is still PENDING_REVIEW_DERIVATION; derive it before synthesis"
        )
    if jira_facts["status"] == "READY" and mapping.get("allowed_jira_keys") != jira_facts["jira_keys"]:
        raise FindingsError("Functional Jira map allowed keys do not match Jira facts")
    if jira_facts["status"] == "BLOCKED" and mapping.get("status") != "BLOCKED":
        raise FindingsError("Functional Jira map must be BLOCKED while Jira requirements are BLOCKED")
    if jira_facts["status"] == "BLOCKED" and mapping.get("allowed_jira_keys"):
        raise FindingsError("Blocked Jira facts cannot supply allowed keys to the functional map")

    changed = read_object(evidence_root / "changed-files.json")
    files = changed.get("files", [])
    expected_coverage = {
        (item.get("new_path") or item.get("old_path")).replace("\\", "/")
        for item in files
        if isinstance(item, dict) and isinstance(item.get("new_path") or item.get("old_path"), str)
    }
    groups = mapping.get("groups", [])
    group_by_id: dict[str, dict[str, Any]] = {}
    for group in groups:
        group_id = group["functional_group"]["id"]
        if group_id in group_by_id:
            raise FindingsError(f"Duplicate functional group ID: {group_id}")
        group_by_id[group_id] = group
        for file_path in group["code_scope"]["files"]:
            normalized = file_path.replace("\\", "/")
            reject_ignored_code_reference(normalized, ignore_entries or [], f"Functional group {group_id}")
            if normalized not in expected_coverage:
                raise FindingsError(
                    f"Functional group {group_id} cites a file outside the changed scope: {file_path}"
                )
        for citation in group["code_scope"]["evidence"]:
            reject_ignored_code_reference(citation["locator"], ignore_entries or [], f"Functional group {group_id}")
            artifact = citation["artifact"].replace("\\", "/").rstrip("/")
            try:
                evidence.safe_package_file(
                    evidence_root,
                    artifact,
                    f"Functional group {group_id} code citation",
                )
            except evidence.EvidenceError as error:
                raise FindingsError(str(error)) from error
        for link in group["jira_links"]:
            key = link["key"]
            if key not in jira_facts["jira_keys"]:
                raise FindingsError(
                    f"Functional group {group_id} links Jira key outside the evidence package: {key}"
                )
            artifact = link["citation"]["artifact"].replace("\\", "/").rstrip("/")
            locator = link["citation"]["locator"]
            try:
                evidence.safe_package_file(
                    evidence_root,
                    artifact,
                    f"Functional group {group_id} Jira-link citation",
                )
            except evidence.EvidenceError as error:
                raise FindingsError(str(error)) from error
            authority = link["authority"]
            canonical_markdown = f"jira-requirements/{key}.md"
            attachment_prefix = f"jira-requirements/attachments/{key}/"
            if authority in {"ISSUE_FIELD", "COMMENT"} and artifact != canonical_markdown:
                raise FindingsError(
                    f"Functional group {group_id} {authority} citation does not match Jira key {key}"
                )
            if authority == "COMMENT" and "comment" not in locator.lower():
                raise FindingsError(
                    f"Functional group {group_id} COMMENT citation does not identify comment material"
                )
            if authority == "ATTACHMENT" and not (
                artifact == canonical_markdown or artifact.startswith(attachment_prefix)
            ):
                raise FindingsError(
                    f"Functional group {group_id} ATTACHMENT citation does not match Jira key {key}"
                )
            if (
                authority == "ATTACHMENT"
                and artifact == canonical_markdown
                and "attachment" not in locator.lower()
            ):
                raise FindingsError(
                    f"Functional group {group_id} ATTACHMENT citation does not identify attachment material"
                )

    coverage = mapping.get("file_coverage", [])
    coverage_by_path: dict[str, dict[str, Any]] = {}
    for item in coverage:
        normalized = item["path"].replace("\\", "/")
        if normalized in coverage_by_path:
            raise FindingsError(f"Duplicate functional-map file coverage: {normalized}")
        coverage_by_path[normalized] = item
        if mapping["status"] == "READY" and item["status"] == "PENDING":
            raise FindingsError(f"Ready functional map retains pending file coverage: {normalized}")
        if mapping["status"] == "READY" and not item["group_ids"]:
            raise FindingsError(f"Ready functional map has ungrouped changed file: {normalized}")
        unknown_groups = sorted(set(item["group_ids"]) - set(group_by_id))
        if unknown_groups:
            raise FindingsError(
                f"Functional-map coverage {normalized} cites unknown groups: {', '.join(unknown_groups)}"
            )
        for group_id in item["group_ids"]:
            group_files = {
                value.replace("\\", "/") for value in group_by_id[group_id]["code_scope"]["files"]
            }
            if normalized not in group_files:
                raise FindingsError(
                    f"Functional-map coverage {normalized} is inconsistent with group {group_id}"
                )
        expected_status = (
            "UNMAPPED"
            if item["group_ids"]
            and all(group_by_id[group_id]["mapping_status"] == "UNMAPPED" for group_id in item["group_ids"])
            else "GROUPED"
        )
        if mapping["status"] == "READY" and item["status"] != expected_status:
            raise FindingsError(
                f"Functional-map coverage status is inconsistent for {normalized}: expected {expected_status}"
            )
    if mapping["status"] == "READY" and set(coverage_by_path) != expected_coverage:
        missing = sorted(expected_coverage - set(coverage_by_path))
        extra = sorted(set(coverage_by_path) - expected_coverage)
        raise FindingsError(
            "Functional Jira map does not cover the exact changed-file set: "
            f"missing={missing}, extra={extra}"
        )
    if mapping["status"] == "READY":
        for group_id, group in group_by_id.items():
            for file_path in group["code_scope"]["files"]:
                normalized = file_path.replace("\\", "/")
                coverage_item = coverage_by_path.get(normalized)
                if coverage_item is None or group_id not in coverage_item["group_ids"]:
                    raise FindingsError(
                        f"Functional group {group_id} is not represented in file coverage for {normalized}"
                    )
    return mapping


def validate_review_scope(evidence_root: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    """Recompute both sides of the frozen policy; neither JSON nor its digest is trusted alone."""
    fact = read_object(evidence_root / "facts" / "review-scope.json")
    review_root = Path(manifest["review_root"])
    try:
        entries = review_scope.load_ignore_entries(review_root)
        policy_digest = review_scope.ignore_file_sha256(review_root)
    except review_scope.ReviewScopeError as error:
        raise FindingsError(str(error)) from error
    repository = Path(manifest["repository_path"])
    all_files, _, _ = evidence.build_changed_files(repository, manifest["before_sha"], manifest["after_sha"])
    scoped_files, _, _ = evidence.build_changed_files(repository, manifest["before_sha"], manifest["after_sha"], entries)
    all_paths = {item[key] for item in all_files for key in ("old_path", "new_path") if item.get(key)}
    reviewed = sorted({item[key] for item in scoped_files for key in ("old_path", "new_path") if item.get(key)})
    expected = {
        "schema_version": "1.0", "before_sha": manifest["before_sha"], "after_sha": manifest["after_sha"],
        "ignore_file": "review-ignore.txt", "ignore_file_sha256": policy_digest,
        "ignore_entries": entries,
        "ignored_changed_paths": sorted(path for path in all_paths if review_scope.is_ignored(path, entries)),
        "reviewed_changed_paths": reviewed,
        "status": "READY" if reviewed else "NO_REVIEWABLE_CHANGES",
    }
    if fact != expected:
        raise FindingsError("Frozen review scope differs from review-ignore.txt or the immutable Git changes; regenerate evidence")
    if manifest.get("review_scope_status") != expected["status"]:
        raise FindingsError("Evidence manifest review_scope_status differs from frozen scope")
    return fact


def reject_ignored_code_reference(source: str, entries: list[str], label: str) -> None:
    """Check structured file references; PROJECT_RULE provenance is intentionally separate."""
    normalized = source.strip().replace("\\", "/")
    candidates = [normalized.split("#", 1)[0]]
    if "#" in normalized:
        candidates.append(normalized.split("#", 1)[1])
    for value in candidates:
        value = re.sub(r":\d+(?::\d+)?$", "", value)
        while value.startswith("./"):
            value = value[2:]
        for prefix in ("before/", "after/", "before:", "after:"):
            if value.casefold().startswith(prefix):
                value = value[len(prefix):].lstrip("/")
        if review_scope.is_ignored(value, entries):
            raise FindingsError(f"{label} refers to an ignored code path: {value}")


def validate_package(
    evidence_root: Path,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    set[str],
]:
    require_directory(evidence_root, "Evidence root")
    if not evidence.package_complete(evidence_root):
        raise FindingsError(f"Evidence package is incomplete or has unsafe links: {evidence_root}")
    manifest = read_object(evidence_root / "evidence-manifest.json")
    try:
        evidence.validate_evidence_manifest(manifest)
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error
    if not evidence.paths_equal(Path(manifest["output_root"]), evidence_root):
        raise FindingsError("Manifest output_root does not match the evidence path")
    repository = Path(manifest["repository_path"]).expanduser().resolve()
    review_root = Path(manifest["review_root"]).expanduser().resolve()
    before_snapshot = Path(manifest["before_snapshot"]).expanduser().resolve()
    after_snapshot = Path(manifest["after_snapshot"]).expanduser().resolve()
    if not repository.is_dir() or not review_root.is_dir():
        raise FindingsError("Manifest repository_path or review_root no longer exists")
    scope = validate_review_scope(evidence_root, manifest)
    if (
        not evidence.is_within(before_snapshot, review_root)
        or not evidence.is_within(after_snapshot, review_root)
    ):
        raise FindingsError("Manifest snapshots are outside the declared review_root")
    try:
        source_top = Path(evidence.run_git(repository, ["rev-parse", "--show-toplevel"]).strip()).resolve()
        if not evidence.paths_equal(source_top, repository):
            raise FindingsError("Manifest repository_path is not the Git top-level")
        evidence.verify_snapshot(before_snapshot, manifest["before_sha"])
        evidence.verify_snapshot(after_snapshot, manifest["after_sha"])
        evidence.verify_registered_snapshot(repository, before_snapshot, manifest["before_sha"])
        evidence.verify_registered_snapshot(repository, after_snapshot, manifest["after_sha"])
        evidence.run_git(
            repository,
            ["merge-base", "--is-ancestor", manifest["before_sha"], manifest["after_sha"]],
        )
        range_shas = [
            line.strip()
            for line in evidence.run_git(
                repository,
                ["rev-list", "--reverse", "--topo-order", f"{manifest['before_sha']}..{manifest['after_sha']}"],
            ).splitlines()
            if line.strip()
        ]
        if manifest["after_sha"] not in range_shas or manifest["before_sha"] in range_shas:
            raise FindingsError("before_sha is no longer a verified ancestor of after_sha")
        expected_patch = evidence.run_git_bytes(
            repository,
            [
                "diff",
                "--binary",
                "--full-index",
                "--find-renames",
                "--no-ext-diff",
                manifest["before_sha"],
                manifest["after_sha"],
            ] + review_scope.git_pathspecs(scope["ignore_entries"]),
        )
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error
    if (evidence_root / "diff.patch").read_bytes() != expected_patch:
        raise FindingsError("diff.patch no longer matches the immutable before/after SHAs")
    try:
        evidence.validate_evidence_artifact_digests(evidence_root, manifest)
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error
    plan = read_object(evidence_root / "facts" / "plan.json")
    plan["_validated_review_scope"] = scope
    safety_route = read_object(evidence_root / "facts" / "safety-route.json")
    for label, value in (("review plan", plan), ("safety route", safety_route)):
        if value.get("schema_version") != "1.0":
            raise FindingsError(f"{label} has an unsupported schema version")
    if plan.get("repository") != manifest["repository"] or plan.get("before_sha") != manifest["before_sha"] or plan.get("after_sha") != manifest["after_sha"]:
        raise FindingsError("Review plan identity does not match the evidence manifest")
    if "run_id" in manifest:
        try:
            metadata = evidence.validate_review_input(Path(manifest["input_file"]))
        except evidence.EvidenceError as error:
            raise FindingsError(str(error)) from error
        for field in ("repository", "before_sha", "after_sha", "review_role", "run_id", "evidence_root", "review_output_root"):
            if metadata.get(field) != manifest.get(field):
                raise FindingsError(f"Review input {field} does not match the current evidence run")
        for field in ("review_role", "run_id", "evidence_root", "review_output_root"):
            if plan.get(field) != manifest.get(field):
                raise FindingsError(f"Review plan {field} does not match the current evidence run")
    route_status = safety_route.get("status")
    if route_status != manifest.get("safety_route"):
        raise FindingsError("Safety-route identity does not match the evidence manifest")
    expected_marker = "SAFETY_REVIEW_REQUIRED" if route_status == "ROUTE_REQUIRED" else None
    if safety_route.get("marker") != expected_marker:
        raise FindingsError("Safety-route marker does not match its status")
    if not isinstance(safety_route.get("manual_confirmation_required"), bool):
        raise FindingsError("Safety-route manual_confirmation_required must be boolean")
    if safety_route["manual_confirmation_required"] != (route_status == "ROUTE_REQUIRED"):
        raise FindingsError("Safety-route manual confirmation flag is inconsistent")
    checks = manifest.get("checks")
    if not isinstance(checks, list):
        raise FindingsError("Evidence manifest checks is not an array")
    safety_checks = [
        check for check in checks
        if isinstance(check, dict) and check.get("id") == "safety_routing"
    ]
    if len(safety_checks) != 1 or safety_checks[0].get("status") != route_status:
        raise FindingsError("Evidence manifest safety-routing check is inconsistent")
    dimensions = plan_dimensions(plan)
    jira_facts = jira_requirements_fact(evidence_root, manifest, plan)
    expected_safety_gate = (
        "MANUAL_CONFIRMATION_REQUIRED" if route_status == "ROUTE_REQUIRED" else "PASS"
    )
    safety_dimension = dimensions["safety-routing"]
    if safety_dimension.get("status") != expected_safety_gate:
        raise FindingsError("Safety-routing dimension gate is inconsistent with the manifest")
    gates = plan.get("gates")
    if not isinstance(gates, list):
        raise FindingsError("facts/plan.json gates is not an array")
    safety_gates = [
        gate for gate in gates
        if isinstance(gate, dict) and gate.get("id") == "safety-routing"
    ]
    if len(safety_gates) != 1 or safety_gates[0].get("status") != expected_safety_gate:
        raise FindingsError("Safety-routing plan gate is inconsistent with the manifest")
    changed = read_object(evidence_root / "changed-files.json")
    if changed.get("before_sha") != manifest["before_sha"] or changed.get("after_sha") != manifest["after_sha"]:
        raise FindingsError("Changed-file identity does not match the evidence manifest")
    changed_paths: set[str] = set()
    files = changed.get("files")
    if not isinstance(files, list):
        raise FindingsError("changed-files.json files is not an array")
    try:
        expected_files, _, _ = evidence.build_changed_files(
            repository,
            manifest["before_sha"],
            manifest["after_sha"],
            scope["ignore_entries"],
        )
    except evidence.EvidenceError as error:
        raise FindingsError(str(error)) from error
    if files != expected_files or changed.get("changed_file_count") != len(expected_files):
        raise FindingsError("changed-files.json does not match the immutable Git comparison")
    for item in files:
        if not isinstance(item, dict):
            raise FindingsError("changed-files.json contains a non-object file record")
        for key in ("old_path", "new_path"):
            value = item.get(key)
            if isinstance(value, str) and value:
                changed_paths.add(value.replace("\\", "/"))
    functional_map = validate_functional_jira_map(
        evidence_root,
        manifest,
        jira_facts,
        changed_paths,
        scope["ignore_entries"],
    )
    return manifest, plan, safety_route, jira_facts, functional_map, changed_paths


def plan_dimensions(plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    values = plan.get("dimensions")
    if not isinstance(values, list):
        raise FindingsError("facts/plan.json dimensions is not an array")
    result: dict[str, dict[str, Any]] = {}
    for item in values:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            raise FindingsError("facts/plan.json contains an invalid dimension")
        dimension = item["id"]
        if dimension in result:
            raise FindingsError(f"Duplicate review dimension in plan: {dimension}")
        result[dimension] = item
    missing = sorted(REQUIRED_DIMENSIONS - set(result))
    unexpected = sorted(set(result) - REQUIRED_DIMENSIONS)
    if missing or unexpected:
        detail = []
        if missing:
            detail.append("missing " + ", ".join(missing))
        if unexpected:
            detail.append("unexpected " + ", ".join(unexpected))
        raise FindingsError("Review plan dimensions are invalid: " + "; ".join(detail))
    return result


def finding_files(findings_root: Path) -> list[Path]:
    require_directory(findings_root, "Findings directory")
    values: list[Path] = []
    for path in sorted(findings_root.iterdir(), key=lambda item: item.name.lower()):
        if path.name == "README.md" or path.name == "review-synthesis.json":
            continue
        if path.is_symlink():
            raise FindingsError(f"Symlinks are not allowed in findings: {path}")
        if path.is_file() and path.suffix.lower() == ".json":
            values.append(path)
    return values


def validate_location(
    finding: dict[str, Any],
    changed_paths: set[str],
    source: Path,
    manifest: dict[str, Any],
    ignore_entries: list[str] | None = None,
) -> None:
    location = finding.get("location")
    if location is None:
        return
    if not isinstance(location, dict) or not isinstance(location.get("file"), str):
        raise FindingsError(f"Invalid finding location in {source}")
    file_path = location["file"].replace("\\", "/")
    reject_ignored_code_reference(file_path, ignore_entries or [], f"Finding location in {source}")
    candidate = Path(file_path)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise FindingsError(f"Finding location escapes the snapshot scope in {source}: {file_path}")
    location_scope = location.get("scope")
    if file_path in changed_paths:
        if location_scope not in {None, "CHANGED"}:
            raise FindingsError(
                f"Changed finding location must use scope CHANGED in {source}: {file_path}"
            )
    else:
        if location_scope != "IMPACTED_UNCHANGED":
            raise FindingsError(
                f"Finding location is outside the changed set and must be explicitly marked "
                f"IMPACTED_UNCHANGED in {source}: {file_path}"
            )
        impact_chain = location.get("impact_chain")
        if not isinstance(impact_chain, list) or not impact_chain or any(
            not isinstance(item, str) or not item.strip() for item in impact_chain
        ):
            raise FindingsError(
                f"Impacted unchanged location requires a non-empty impact_chain in {source}: {file_path}"
            )
        candidate_paths = [
            Path(manifest["after_snapshot"]) / candidate,
            Path(manifest["before_snapshot"]) / candidate,
        ]
        if not any(path.is_file() and not path.is_symlink() for path in candidate_paths):
            raise FindingsError(
                f"Impacted unchanged location does not exist in either snapshot in {source}: {file_path}"
            )
    line = location.get("line")
    if line is not None and (not isinstance(line, int) or isinstance(line, bool) or line < 1):
        raise FindingsError(f"Finding line is invalid in {source}")


def load_sha_identities(
    evidence_root: Path,
    manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    """Return Git-verified identities for every reviewed commit in the range."""
    git_facts = read_object(evidence_root / "facts" / "git.json")
    if (
        git_facts.get("repository") != manifest["repository"]
        or git_facts.get("before_sha") != manifest["before_sha"]
        or git_facts.get("after_sha") != manifest["after_sha"]
    ):
        raise FindingsError("facts/git.json identity does not match the evidence manifest")

    repository = Path(manifest["repository_path"]).expanduser().resolve()
    range_shas = [
        line.strip()
        for line in evidence.run_git(
            repository,
            ["rev-list", "--reverse", "--topo-order", f"{manifest['before_sha']}..{manifest['after_sha']}"],
        ).splitlines()
        if line.strip()
    ]
    expected_shas = range_shas
    commits_between = git_facts.get("commits_between")
    if not isinstance(commits_between, list):
        raise FindingsError("facts/git.json commits_between is not an array")
    fact_records = commits_between
    fact_by_sha = {
        item["sha"]: item
        for item in fact_records
        if isinstance(item, dict) and isinstance(item.get("sha"), str)
    }
    if set(fact_by_sha) != set(expected_shas):
        raise FindingsError("facts/git.json does not cover the exact review commit range")
    if git_facts.get("after_commit") != fact_by_sha.get(manifest["after_sha"]):
        raise FindingsError("facts/git.json after_commit does not match its range commit identity")

    identities: list[dict[str, Any]] = []
    for sha in expected_shas:
        verified = evidence.commit_info(repository, sha)
        recorded = fact_by_sha[sha]
        # Older evidence packages contain the original four fields. Verify every
        # recorded field that participates in identity, then enrich from the same
        # immutable Git object. Newly generated packages contain the full identity.
        for key in (
            "sha",
            "author",
            "author_email",
            "authored_at",
            "committer",
            "committer_email",
            "committed_at",
            "subject",
        ):
            if key in recorded and recorded[key] != verified[key]:
                raise FindingsError(f"facts/git.json has stale {key} metadata for {sha}")
        role = (
            "after"
            if sha == manifest["after_sha"]
            else "intermediate"
        )
        identities.append(
            {
                "role": role,
                "sha": sha,
                "author": {
                    "name": verified["author"],
                    "email": verified["author_email"],
                },
                "committer": {
                    "name": verified["committer"],
                    "email": verified["committer_email"],
                },
                "authored_at": verified["authored_at"],
                "committed_at": verified["committed_at"],
                "subject": verified["subject"],
            }
        )
    return identities


def responsible_owners(
    finding: dict[str, Any],
    identity_by_sha: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    related_shas = finding.get("related_shas")
    if not isinstance(related_shas, list) or not related_shas:
        raise FindingsError(f"Finding {finding.get('id', '<unknown>')} has no related_shas")
    unknown = [sha for sha in related_shas if sha not in identity_by_sha]
    if unknown:
        raise FindingsError(
            f"Finding {finding['id']} cites SHA(s) outside the verified review identity: "
            + ", ".join(unknown)
        )
    return [
        {
            "sha": sha,
            "name": identity_by_sha[sha]["author"]["name"],
            "email": identity_by_sha[sha]["author"]["email"],
            "identity_source": "GIT_AUTHOR",
        }
        for sha in related_shas
    ]


def assessment_status(statuses: list[str]) -> str:
    """Preserve every gap and unknown instead of averaging functional groups."""
    for status in ("GAP", "UNKNOWN", "PASS"):
        if status in statuses:
            return status
    return "NOT_APPLICABLE"


def validate_assessment_evidence(
    items: list[dict[str, Any]], label: str, status: str,
    evidence_root: Path, jira_facts: dict[str, Any],
    ignore_entries: list[str] | None = None,
) -> None:
    for item in items:
        if item["authority"] == "CODE":
            reject_ignored_code_reference(item["source"], ignore_entries or [], label)
        # New assessments use package-relative artifact names; optional anchors
        # describe a line, section, or object within the artifact.
        source = item["source"].split("#", 1)[0]
        try:
            evidence.safe_package_file(evidence_root, source, label)
        except evidence.EvidenceError as error:
            raise FindingsError(str(error)) from error
        citation = item.get("jira_citation")
        authority = item["authority"]
        if authority in {"ISSUE_FIELD", "COMMENT", "ATTACHMENT"}:
            if citation is None:
                raise FindingsError(f"{label} needs a Jira citation for {authority}")
            validate_jira_citation(citation, {"id": label}, evidence_root, jira_facts)
            canonical = f"jira-requirements/{citation['key']}.md"
            if authority in {"ISSUE_FIELD", "COMMENT"} and source != canonical:
                raise FindingsError(f"{label} source does not match the cited Jira key")
            if authority == "ATTACHMENT" and source != canonical and not source.startswith(
                f"jira-requirements/attachments/{citation['key']}/"
            ):
                raise FindingsError(f"{label} attachment source does not match the cited Jira key")
            section = citation["section"]
            if authority == "COMMENT" and section != "Comments (Verbatim, Chronological)":
                raise FindingsError(f"{label} COMMENT evidence cites a non-comment section")
            if authority == "ATTACHMENT" and section != "Attachments":
                raise FindingsError(f"{label} ATTACHMENT evidence cites a non-attachment section")
            if authority == "ISSUE_FIELD" and section in {"Comments (Verbatim, Chronological)", "Attachments"}:
                raise FindingsError(f"{label} ISSUE_FIELD evidence cites contextual material")
        elif citation is not None:
            raise FindingsError(f"{label} has a Jira citation with non-Jira authority")
    if status == "PASS" and not any(
        item["authority"] not in {"EVIDENCE_GAP", "REVIEWER_INFERENCE"} for item in items
    ):
        raise FindingsError(f"{label} cannot PASS from missing evidence or inference alone")


def validate_check_result(
    item: dict[str, Any], label: str, findings: dict[str, dict[str, Any]],
    group_id: str, package_unknown_allowed: bool,
    evidence_root: Path, jira_facts: dict[str, Any],
    ignore_entries: list[str] | None = None,
) -> None:
    validate_assessment_evidence(item["evidence"], label, item["status"], evidence_root, jira_facts, ignore_entries)
    for finding_id in item["finding_ids"]:
        finding = findings.get(finding_id)
        if finding is None:
            raise FindingsError(f"{label} references a finding outside its specialist: {finding_id}")
        if group_id != "PACKAGE" and group_id not in finding.get("functional_group_ids", []):
            raise FindingsError(f"{label} references a finding for a different functional group")
        if item["status"] in {"GAP", "UNKNOWN"} and finding["outcome"] == "PASS_WITHIN_SCOPE":
            raise FindingsError(f"{label} cannot close its gap with a PASS finding")
    if item["status"] in {"GAP", "UNKNOWN"}:
        if not item.get("impact", "").strip() or not item.get("closure", "").strip():
            raise FindingsError(f"{label} needs impact and closure for {item['status']}")
        exception = package_unknown_allowed and group_id == "PACKAGE" and item["status"] == "UNKNOWN"
        if not item["finding_ids"] and not exception:
            raise FindingsError(f"{label} must disclose {item['status']} in a non-pass finding")


def is_execution_artifact(source: str) -> bool:
    # Collector snapshots, diffs and source files prove neither execution nor results.
    relative = source.split("#", 1)[0].replace("\\", "/")
    return relative.startswith(("findings/execution-results/", "jira-requirements/attachments/"))


def validate_assessments(
    result: dict[str, Any], plan: dict[str, Any], functional_map: dict[str, Any] | None,
    evidence_root: Path, jira_facts: dict[str, Any],
) -> None:
    contract = plan.get("review_assessment_contract")
    if contract is not None and contract != "1.0":
        raise FindingsError("Unsupported review_assessment_contract")
    enabled = contract == "1.0"
    scope = plan.get("_validated_review_scope", {})
    ignore_entries = scope.get("ignore_entries", [])
    dimension = result["review_dimension"]
    topics = ASSESSMENT_TOPICS.get(dimension, {})
    groups = {group["functional_group"]["id"] for group in (functional_map or {}).get("groups", [])}
    jira_by_group = {group["functional_group"]["id"]: {link["key"] for link in group.get("jira_links", [])}
                     for group in (functional_map or {}).get("groups", [])}
    blocked_map = functional_map is None or functional_map.get("status") != "READY"
    if blocked_map and not groups:
        groups = {"PACKAGE"}
    findings = {finding["id"]: finding for finding in result["findings"]}
    assessments = result.get("assessments", [])
    expected = {(topic, group_id) for topic in topics for group_id in groups}
    seen: set[tuple[str, str]] = set()
    for item in assessments:
        topic, group_id = item["topic"], item["functional_group_id"]
        pair = (topic, group_id)
        if pair not in expected or pair in seen:
            raise FindingsError(f"Unexpected or duplicate assessment topic/group: {pair}")
        seen.add(pair)
        if group_id == "PACKAGE" and item["status"] != "UNKNOWN":
            raise FindingsError("Unavailable mapping requires a PACKAGE UNKNOWN assessment")
        validate_check_result(item, item["id"], findings, group_id, blocked_map, evidence_root, jira_facts, ignore_entries)
        checks = item["checks"]
        check_ids = [check["check_id"] for check in checks]
        if len(set(check_ids)) != len(check_ids) or set(check_ids) != topics[topic]:
            raise FindingsError(f"{item['id']} does not cover the exact required check IDs")
        for check in checks:
            validate_check_result(check, f"{item['id']}/{check['check_id']}", findings, group_id,
                                  blocked_map, evidence_root, jira_facts, ignore_entries)
        if item["status"] != assessment_status([check["status"] for check in checks]):
            raise FindingsError(f"{item['id']} status hides a checklist gap or unknown")
        check_findings = {value for check in checks for value in check["finding_ids"]}
        if not check_findings.issubset(set(item["finding_ids"])):
            raise FindingsError(f"{item['id']} must retain its checks' finding_ids")
        if topic == "requirements-quality":
            required_keys = jira_by_group.get(group_id, set())
            for primary in [item, *(check for check in checks if check["check_id"] != "R05")]:
                if primary["status"] == "PASS":
                    cited_keys = {value["jira_citation"]["key"] for value in primary["evidence"]
                                  if value["authority"] == "ISSUE_FIELD" and "jira_citation" in value}
                    if not required_keys or not required_keys.issubset(cited_keys):
                        raise FindingsError(f"{item['id']} PASS requires ISSUE_FIELD evidence for every linked Jira key")
            complexity = item["complexity"]
            validate_assessment_evidence(complexity["evidence"], item["id"] + "/complexity",
                                         "UNKNOWN" if complexity["level"] == "UNKNOWN" else "PASS",
                                         evidence_root, jira_facts, ignore_entries)
            if complexity["level"] == "UNKNOWN" and item["status"] in {"PASS", "NOT_APPLICABLE"}:
                raise FindingsError(f"{item['id']} cannot PASS with UNKNOWN complexity")
        elif "complexity" in item:
            raise FindingsError("Only requirements-quality owns the complexity assessment")
        if topic == "test-execution":
            execution = item["execution_status"]
            if item["status"] == "PASS" and execution != "EXECUTED_PASS":
                raise FindingsError(f"{item['id']} cannot PASS without executed passing tests")
            if (item["status"] == "NOT_APPLICABLE") != (execution == "NOT_APPLICABLE"):
                raise FindingsError(f"{item['id']} has inconsistent test applicability")
            if execution in {"EXECUTED_PASS", "EXECUTED_FAIL", "PARTIAL"} and not any(
                value["authority"] in {"TOOL_RESULT", "ATTACHMENT"} for value in item["evidence"]
            ):
                raise FindingsError(f"{item['id']} needs execution result evidence, not test source presence")
            if execution in {"EXECUTED_PASS", "EXECUTED_FAIL", "PARTIAL"}:
                details = item.get("execution")
                if details is None:
                    raise FindingsError(f"{item['id']} requires exact execution identity and applicability")
                if not is_execution_artifact(details["result_artifact"]):
                    raise FindingsError(f"{item['id']} execution artifact must be an actual result, not source or generator facts")
                try:
                    artifact = evidence.safe_package_file(evidence_root, details["result_artifact"], item["id"] + "/execution")
                    evidence.require_sha256(artifact, details["result_sha256"], item["id"] + "/execution")
                except evidence.EvidenceError as error:
                    raise FindingsError(str(error)) from error
                if not any(value["source"].split("#", 1)[0] == details["result_artifact"]
                           and value["authority"] in {"TOOL_RESULT", "ATTACHMENT"} for value in item["evidence"]):
                    raise FindingsError(f"{item['id']} execution artifact must be cited as result evidence")
            elif "execution" in item:
                raise FindingsError(f"{item['id']} cannot supply an executed run for {execution}")
        elif "execution_status" in item or "execution" in item:
            raise FindingsError("Only test-execution owns execution_status")
    if enabled and seen != expected:
        raise FindingsError("Missing required per-functional-group assessments: " + str(sorted(expected - seen)))
    checks = result.get("checks", [])
    check_ids = [check["check_id"] for check in checks]
    if len(set(check_ids)) != len(check_ids) or not set(check_ids).issubset(SHARED_CHECKS.get(dimension, set())):
        raise FindingsError(f"Unexpected or duplicate shared checklist IDs for {dimension}")
    if enabled and set(check_ids) != SHARED_CHECKS.get(dimension, set()):
        raise FindingsError(f"Missing shared checklist IDs for {dimension}")
    for check in checks:
        validate_check_result(check, f"{dimension}/{check['check_id']}", findings, "PACKAGE",
                              blocked_map, evidence_root, jira_facts, ignore_entries)
    if scope.get("status") == "NO_REVIEWABLE_CHANGES":
        for check in checks:
            if check["check_id"] in {"C01", "C02"} and check["status"] != "NOT_APPLICABLE":
                raise FindingsError("No reviewable changes: C01/C02 must be NOT_APPLICABLE, not fabricated technical coverage")


def validate_specialists(
    evidence_root: Path,
    manifest: dict[str, Any],
    plan: dict[str, Any],
    safety_route: dict[str, Any],
    jira_facts: dict[str, Any],
    changed_paths: set[str],
    functional_map: dict[str, Any] | None = None,
    sha_identities: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    dimensions = plan_dimensions(plan)
    scope = plan.get("_validated_review_scope", {})
    ignore_entries = scope.get("ignore_entries", [])
    paths = finding_files(evidence_root / "findings")
    results: list[dict[str, Any]] = []
    flattened: list[dict[str, Any]] = []
    finding_ids: set[str] = set()
    seen_dimensions: set[str] = set()
    safety_route_finding_found = False
    route_escalation_found = False
    mapping_group_ids = {
        group["functional_group"]["id"]
        for group in functional_map.get("groups", [])
        if isinstance(group, dict) and isinstance(group.get("functional_group"), dict)
    } if functional_map is not None else set()
    requirements_group_refs: set[str] = set()
    assessment_ids: set[str] = set()
    identity_by_sha = {
        item["sha"]: item for item in sha_identities
    } if sha_identities is not None else None
    for path in paths:
        result = read_object(path)
        validate_against_schema(result, FINDINGS_SCHEMA_PATH, "review-findings.schema.json", str(path))
        dimension = result["review_dimension"]
        if dimension not in dimensions:
            raise FindingsError(f"Finding file uses a dimension absent from the plan: {path}")
        if dimension in seen_dimensions:
            raise FindingsError(f"Duplicate specialist result for dimension: {dimension}")
        seen_dimensions.add(dimension)
        expected_specialist = dimensions[dimension].get("role")
        if result["specialist"] != expected_specialist:
            raise FindingsError(f"Specialist role does not match the plan: {path}")
        if result["repository"] != manifest["repository"] or result["before_sha"] != manifest["before_sha"] or result["after_sha"] != manifest["after_sha"]:
            raise FindingsError(f"Specialist identity does not match the manifest: {path}")
        if result["evidence_manifest"] != "evidence-manifest.json":
            raise FindingsError(f"Specialist must reference evidence-manifest.json: {path}")
        if scope.get("status") == "NO_REVIEWABLE_CHANGES" and jira_facts["status"] == "READY":
            if result["status"] != "NOT_APPLICABLE":
                raise FindingsError("No reviewable changes: content specialists must explicitly report NOT_APPLICABLE")
            if result["findings"] or result.get("assessments"):
                raise FindingsError("No reviewable changes: do not invent code findings or functional assessments")
        if dimension == "requirements" and jira_facts["status"] == "BLOCKED" and result["status"] != "BLOCKED":
            raise FindingsError(
                "Requirements specialist must be BLOCKED until the SHA-bound Jira package is READY"
            )
        if (
            dimension == "requirements"
            and functional_map is not None
            and functional_map.get("status") != "READY"
            and result["status"] != "BLOCKED"
        ):
            raise FindingsError(
                "Requirements specialist must be BLOCKED until the functional Jira map is READY"
            )
        validate_finding_jira_citations(result, evidence_root, jira_facts, functional_map)
        validate_assessments(result, plan, functional_map, evidence_root, jira_facts)
        for assessment in result.get("assessments", []):
            if assessment["id"] in assessment_ids:
                raise FindingsError(f"Duplicate assessment ID: {assessment['id']}")
            assessment_ids.add(assessment["id"])
        specialist_findings = result["findings"]
        for finding in specialist_findings:
            if identity_by_sha is None:
                sha_identities = load_sha_identities(evidence_root, manifest)
                identity_by_sha = {item["sha"]: item for item in sha_identities}
            owners = responsible_owners(finding, identity_by_sha)
            if finding["id"] in finding_ids:
                raise FindingsError(f"Duplicate finding ID: {finding['id']}")
            finding_ids.add(finding["id"])
            group_refs = finding.get("functional_group_ids", [])
            if not isinstance(group_refs, list):
                raise FindingsError(f"Finding {finding['id']} has invalid functional_group_ids")
            if group_refs and (
                finding.get("basis") not in {
                    "VERIFIED_CODE_DEFECT",
                    "REQUIREMENT_GAP",
                    "INFERRED_RISK",
                    "EVIDENCE_GAP",
                    "INHERITED_RISK",
                    "SAFETY_ROUTING",
                }
                or finding.get("confidence") not in {"HIGH", "MEDIUM", "LOW"}
            ):
                raise FindingsError(
                    f"Finding {finding['id']} links functional groups without basis and confidence"
                )
            unknown_group_refs = sorted(set(group_refs) - mapping_group_ids)
            if unknown_group_refs:
                raise FindingsError(
                    f"Finding {finding['id']} cites unknown functional groups: "
                    + ", ".join(unknown_group_refs)
                )
            if dimension == "requirements":
                requirements_group_refs.update(group_refs)
            validate_location(finding, changed_paths, path, manifest, ignore_entries)
            for citation in finding["evidence"]:
                if citation["authority"] != "CODE":
                    continue
                code_source = citation["source"].replace("\\", "/")
                for root_name in ("before_snapshot", "after_snapshot", "repository_path"):
                    prefix = str(manifest.get(root_name, "")).replace("\\", "/").rstrip("/") + "/"
                    if code_source.casefold().startswith(prefix.casefold()):
                        code_source = code_source[len(prefix):]
                        break
                reject_ignored_code_reference(code_source, ignore_entries, f"Finding {finding['id']}")
            finding_route = finding.get("safety_route", "NOT_TRIGGERED")
            if finding_route == "SAFETY_REVIEW_REQUIRED":
                route_escalation_found = True
                if dimension == "safety-routing":
                    safety_route_finding_found = True
            if dimension == "safety-routing" and finding_route != "SAFETY_REVIEW_REQUIRED":
                raise FindingsError(f"Safety routing result lost SAFETY_REVIEW_REQUIRED: {path}")
            flattened.append(
                {
                    "review_dimension": dimension,
                    "specialist": result["specialist"],
                    "responsible_owners": owners,
                    "finding": copy.deepcopy(finding),
                }
            )
        results.append({
            "review_dimension": dimension, "specialist": result["specialist"],
            "status": result["status"], "file": path.relative_to(evidence_root).as_posix(),
            "assessments": copy.deepcopy(result.get("assessments", [])),
            "checks": copy.deepcopy(result.get("checks", [])),
        })
    missing = sorted(set(dimensions) - seen_dimensions)
    if missing:
        raise FindingsError("Missing specialist results: " + ", ".join(missing))
    if safety_route.get("status") not in {"NOT_TRIGGERED", "ROUTE_REQUIRED"}:
        raise FindingsError("Unsupported safety-route status")
    safety_result = next((item for item in results if item["review_dimension"] == "safety-routing"), None)
    if safety_result is None:
        raise FindingsError("A safety-routing specialist result is required")
    if safety_route.get("status") == "ROUTE_REQUIRED" or route_escalation_found:
        if safety_result["status"] != "COMPLETE" or not safety_route_finding_found:
            raise FindingsError(
                "SAFETY_REVIEW_REQUIRED requires a COMPLETE safety-routing result with SAFETY_REVIEW_REQUIRED"
            )
    if functional_map is not None and functional_map.get("status") == "READY":
        traceability_gap_ids = {
            group["functional_group"]["id"]
            for group in functional_map["groups"]
            if group["mapping_status"] in {"UNMAPPED", "AMBIGUOUS"}
        }
        missing_gap_findings = sorted(traceability_gap_ids - requirements_group_refs)
        if missing_gap_findings:
            raise FindingsError(
                "Requirements findings do not disclose unmapped/ambiguous functional groups: "
                + ", ".join(missing_gap_findings)
            )
    return results, flattened, sorted(finding_ids)


def unknown_checks(
    manifest: dict[str, Any],
    functional_map: dict[str, Any] | None = None,
) -> list[str]:
    values: list[str] = []
    checks = manifest.get("checks", [])
    if isinstance(checks, list):
        for check in checks:
            if isinstance(check, dict) and check.get("status") == "NOT_RUN" and isinstance(check.get("id"), str):
                if (
                    check["id"] == "functional_jira_mapping"
                    and functional_map is not None
                    and functional_map.get("status") == "READY"
                ):
                    continue
                values.append(check["id"])
    return sorted(values)


def synthesize(
    manifest: dict[str, Any],
    jira_facts: dict[str, Any],
    specialist_results: list[dict[str, Any]],
    flattened: list[dict[str, Any]],
    finding_ids: list[str],
    functional_map: dict[str, Any] | None = None,
    sha_identities: list[dict[str, Any]] | None = None,
    review_record_coverage: dict[str, Any] | None = None,
    review_scope_fact: dict[str, Any] | None = None,
    ignored_only_jira_keys: list[str] | None = None,
) -> dict[str, Any]:
    no_reviewable_changes = (review_scope_fact or {}).get("status") == "NO_REVIEWABLE_CHANGES"
    ignored_only_jira_keys = ignored_only_jira_keys or []
    review_role = manifest.get("review_role", "Developer")
    if not isinstance(review_role, str) or review_role not in {"Developer", "Reviewer"}:
        raise FindingsError("Invalid review_role; expected Developer or Reviewer")
    assessments = [copy.deepcopy(item) for result in specialist_results for item in result.get("assessments", [])]
    jira_by_group = {
        group["functional_group"]["id"]: sorted({link["key"] for link in group.get("jira_links", [])})
        for group in (functional_map or {}).get("groups", [])
    }
    ignored_only_jira_keys = [key for key in ignored_only_jira_keys
                              if not any(key in keys for keys in jira_by_group.values())]
    checklist = []
    for result in specialist_results:
        for check in result.get("checks", []):
            checklist.append({"review_dimension": result["review_dimension"], "functional_group_id": "PACKAGE",
                              "jira_keys": list(jira_facts["jira_keys"]), "check": copy.deepcopy(check)})
        for item in result.get("assessments", []):
            for check in item["checks"]:
                checklist.append({"review_dimension": result["review_dimension"],
                                  "functional_group_id": item["functional_group_id"],
                                  "jira_keys": jira_by_group.get(item["functional_group_id"], []),
                                  "check": copy.deepcopy(check)})
    unresolved_assessments = [item for item in assessments if item["status"] in {"GAP", "UNKNOWN"}]
    unresolved_checks = [item for item in checklist if item["check"]["status"] in {"GAP", "UNKNOWN"}]
    jira_assessments = []
    for key in jira_facts["jira_keys"]:
        groups = sorted(group_id for group_id, keys in jira_by_group.items() if key in keys)
        linked = [item for item in assessments if item["functional_group_id"] in groups]
        excluded = not groups and key in ignored_only_jira_keys
        row = {"jira_key": key, "functional_group_ids": groups,
               "status": assessment_status([item["status"] for item in linked]) if linked else "NOT_APPLICABLE" if excluded else "UNKNOWN",
               "incomplete_assessment_ids": [item["id"] for item in linked if item["status"] in {"GAP", "UNKNOWN"}]}
        if excluded:
            row["scope_reason"] = "This Jira is referenced only by commits without reviewable paths and has no in-scope functional group; its technical quality was not assessed."
        elif no_reviewable_changes and not groups:
            row["status"] = "NOT_APPLICABLE"
            row["scope_reason"] = "The filtered comparison contains no reviewable changes; no functional assessment was performed."
        jira_assessments.append(row)
    if review_record_coverage is None:
        review_record_coverage = {
            "schema_version": "1.0", "repository": manifest["repository"],
            "before_sha": manifest["before_sha"], "after_sha": manifest["after_sha"],
            "review_role": review_role,
            "status": "UNKNOWN" if review_role == "Reviewer" else "NOT_APPLICABLE",
            "records": [], "commits": [],
            "checks": [{"check_id": f"G{index:02d}",
                        "status": "UNKNOWN" if review_role == "Reviewer" else "NOT_APPLICABLE",
                        "summary": "Record coverage was not supplied." if review_role == "Reviewer" else "Developer does not require historical review records.",
                        "record_ids": []} for index in range(1, 7)],
            "gaps": ["Git Code Review record coverage was not supplied."] if review_role == "Reviewer" else [],
            "open_actions": ["Complete G01-G06 against all immutable range commits."] if review_role == "Reviewer" else [],
        }
    for field in ("repository", "before_sha", "after_sha"):
        if review_record_coverage.get(field) != manifest[field]:
            raise FindingsError(f"Review record coverage {field} does not match the manifest")
    if review_record_coverage.get("review_role") != review_role:
        raise FindingsError("Review record coverage role does not match the manifest")
    if review_record_coverage.get("status") not in {"NOT_APPLICABLE", "PASS", "GAP", "UNKNOWN"}:
        raise FindingsError("Invalid review record coverage status")
    record_na = review_record_coverage["status"] == "NOT_APPLICABLE" and bool(review_record_coverage.get("commits")) and all(
        item.get("status") == "NOT_APPLICABLE" and item.get("reviewable_paths") == []
        for item in review_record_coverage["commits"]
    )
    record_gap = review_role == "Reviewer" and review_record_coverage["status"] != "PASS" and not record_na
    severity_rank = {
        "Critical": 0,
        "Major": 1,
        "Minor": 2,
        "Observation": 3,
        "Inherited Risk": 4,
    }
    ordered_flattened = sorted(
        flattened,
        key=lambda item: (
            severity_rank.get(item["finding"]["severity"], 99),
            item["review_dimension"],
            item["finding"]["id"],
        ),
    )
    blocked_specialists = [item["review_dimension"] for item in specialist_results if item["status"] == "BLOCKED"]
    blocking_findings = [item["finding"] for item in ordered_flattened if item["finding"]["outcome"] == "BLOCKED"]
    critical_or_major = [item["finding"] for item in ordered_flattened if item["finding"]["severity"] in {"Critical", "Major"}]
    failed_findings = [item["finding"] for item in ordered_flattened if item["finding"]["outcome"] == "FAIL"]
    unknown = unknown_checks(manifest, functional_map)
    if no_reviewable_changes:
        unknown = [item for item in unknown if item not in {"test_execution", "standards_execution", "functional_jira_mapping"}]
    execution_assessments = [item for item in assessments if item["topic"] == "test-execution"]
    if execution_assessments and all(item["status"] in {"PASS", "NOT_APPLICABLE"} for item in execution_assessments):
        unknown = [item for item in unknown if item != "test_execution"]
    standards_checks = [row["check"] for row in checklist if row["check"]["check_id"] == "C02"]
    if standards_checks and all(item["status"] == "NOT_APPLICABLE" or (
        item["status"] == "PASS" and any(value["authority"] in {"TOOL_RESULT", "ATTACHMENT"}
                                         and is_execution_artifact(value["source"]) for value in item["evidence"])
    ) for item in standards_checks):
        unknown = [item for item in unknown if item != "standards_execution"]
    if assessments:
        unknown.extend(f"jira:{item['jira_key']}:unassessed" for item in jira_assessments
                       if item["status"] == "UNKNOWN" and not item["functional_group_ids"])
    unknown.extend(item["id"] for item in assessments if item["status"] == "UNKNOWN")
    unknown.extend(f"{item['review_dimension']}/{item['check']['check_id']}" for item in unresolved_checks
                   if item["functional_group_id"] == "PACKAGE" and item["check"]["status"] == "UNKNOWN")
    route = (
        "SAFETY_REVIEW_REQUIRED"
        if manifest["safety_route"] == "ROUTE_REQUIRED"
        or any(item["finding"].get("safety_route") == "SAFETY_REVIEW_REQUIRED" for item in ordered_flattened)
        else "NOT_TRIGGERED"
    )
    jira_blocked = jira_facts["status"] == "BLOCKED"
    mapping_blocked = functional_map is not None and functional_map.get("status") != "READY"
    if jira_blocked or mapping_blocked or blocked_specialists or blocking_findings:
        outcome = "BLOCKED"
    elif critical_or_major or failed_findings:
        outcome = "FAIL"
    elif no_reviewable_changes or flattened or unknown or unresolved_assessments or unresolved_checks or route == "SAFETY_REVIEW_REQUIRED":
        outcome = "CONDITIONAL"
    else:
        outcome = "PASS_WITHIN_SCOPE"
    technical_outcome = outcome
    if record_gap and outcome == "PASS_WITHIN_SCOPE":
        outcome = "CONDITIONAL"
    actions: list[str] = []
    if no_reviewable_changes:
        actions.append("NO_REVIEWABLE_CHANGES: no code remains in the filtered comparison. Technical code checks are not applicable; this is not a technical PASS for excluded content.")
    if critical_or_major:
        actions.append(
            "Human follow-up acknowledgement is recommended for every Critical/Major "
            "finding; this technical report does not make a release decision"
        )
    if route == "SAFETY_REVIEW_REQUIRED":
        actions.append("Obtain the dedicated safety review; this conventional review issues no safety conclusion")
    if unknown:
        actions.append("Supply reproducible evidence for checks marked NOT_RUN before treating them as acceptance evidence")
    if jira_blocked:
        actions.append("Collect complete SHA-bound Jira issues, comments, attachments, and requirement Markdown before treating the requirements assessment as complete")
    if mapping_blocked:
        actions.append(
            "Complete the reviewer-derived functional-group/Jira mapping before issuing a complete requirements assessment"
        )
    actions.extend(f"Resolve blocked specialist dimension: {dimension}" for dimension in blocked_specialists)
    actions.extend(f"{item['id']}: {item.get('closure', item['summary'])}" for item in unresolved_assessments)
    actions.extend(f"{item['check']['check_id']}: {item['check'].get('closure', item['check']['summary'])}"
                   for item in unresolved_checks if item["functional_group_id"] == "PACKAGE")
    if record_gap:
        actions.extend(review_record_coverage.get("open_actions", []))
        actions.append("Close the Reviewer Git record gaps; the current technical review is retained independently.")
    report = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "repository": manifest["repository"],
        "review_role": review_role,
        "before_sha": manifest["before_sha"],
        "after_sha": manifest["after_sha"],
        "commit_range": f"{manifest['before_sha']}..{manifest['after_sha']}",
        "sha_identities": sha_identities or [
            {
                "role": "after",
                "sha": manifest["after_sha"],
                "author": {"name": "Unknown", "email": ""},
                "committer": {"name": "Unknown", "email": ""},
                "authored_at": "UNKNOWN",
                "committed_at": "UNKNOWN",
                "subject": "",
            }
        ],
        "evidence_manifest": "evidence-manifest.json",
        "jira_requirements": {
            "status": jira_facts["status"],
            "jira_keys": jira_facts["jira_keys"],
            "detail": jira_facts["detail"],
            "commits_without_jira_keys": jira_facts.get("commits_without_jira_keys", []),
        },
        "functional_jira_mapping": {
            "status": functional_map.get("status", "BLOCKED") if functional_map else "BLOCKED",
            "file": "mappings/functional-jira-map.json",
            "group_count": len(functional_map.get("groups", [])) if functional_map else 0,
            "unmapped_group_ids": sorted(
                group["functional_group"]["id"]
                for group in functional_map.get("groups", [])
                if group.get("mapping_status") == "UNMAPPED"
            ) if functional_map else [],
            "ambiguous_group_ids": sorted(
                group["functional_group"]["id"]
                for group in functional_map.get("groups", [])
                if group.get("mapping_status") == "AMBIGUOUS"
            ) if functional_map else [],
        },
        "specialists": [{key: value for key, value in result.items() if key not in {"assessments", "checks"}}
                        for result in specialist_results],
        "assessments": assessments,
        "checklist": checklist,
        "jira_assessments": jira_assessments,
        "ignored_only_jira_keys": ignored_only_jira_keys,
        "review_record_coverage": copy.deepcopy(review_record_coverage),
        "findings": ordered_flattened,
        "finding_ids": [item["finding"]["id"] for item in ordered_flattened],
        "finding_count": len(ordered_flattened),
        "overall_outcome": outcome,
        "technical_outcome": technical_outcome,
        "safety_route": route,
        "human_attention": "RECOMMENDED" if critical_or_major else "NOT_REQUIRED",
        "decision_scope": "TECHNICAL_ADVICE_ONLY",
        "unknown_checks": unknown,
        "generation_checks": copy.deepcopy(manifest.get("checks", [])),
        "open_actions": actions,
    }
    for field in ("run_id", "review_output_root"):
        if field in manifest:
            report[field] = manifest[field]
    if "output_root" in manifest:
        report["evidence_root"] = manifest["output_root"]
    if review_scope_fact is not None:
        report["review_scope"] = copy.deepcopy(review_scope_fact)
    return report


def markdown_cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def artifact_link(report: dict[str, Any], source: str) -> str:
    """Link final reports back to artifacts without relocating their evidence."""
    if not report.get("evidence_root") or not report.get("review_output_root"):
        return markdown_cell(source)
    artifact, _, locator = source.partition("#")
    root = Path(report["evidence_root"])
    candidate = root / artifact
    if not evidence.is_within(candidate, root) or not candidate.is_file():
        return markdown_cell(source)
    relative = Path(os.path.relpath(candidate, Path(report["review_output_root"]))).as_posix()
    link = f"[{markdown_cell(artifact)}]({quote(relative, safe='/.-_')})"
    return link + (f" ({markdown_cell(locator)})" if locator else "")


def render_checklist(report: dict[str, Any]) -> str:
    lines = [f"# {report['repository']} Review checklist", "",
             f"- Role: `{report.get('review_role', 'Developer')}`",
             f"- Range: `{report['commit_range']}`", "",
             "| Jira | Functional group | Check | Status | Summary | Evidence | Impact / closure | Findings |",
             "|---|---|---|---|---|---|---|---|"]
    if report.get("review_scope", {}).get("status") == "NO_REVIEWABLE_CHANGES":
        lines[5:5] = ["NO_REVIEWABLE_CHANGES: no per-functional-group technical assessments were performed.", ""]
    for row in report.get("checklist", []):
        check = row["check"]
        values = [", ".join(row["jira_keys"]), row["functional_group_id"], check["check_id"],
                  check["status"], check["summary"]]
        sources = "; ".join(artifact_link(report, item["source"]) + ": " + markdown_cell(item["detail"])
                            for item in check["evidence"])
        lines.append("| " + " | ".join(markdown_cell(value) for value in values) + " | " + sources
                     + " | " + markdown_cell(check.get("impact", "") + " / " + check.get("closure", ""))
                     + " | " + markdown_cell(", ".join(check["finding_ids"])) + " |")
    if not report.get("checklist"):
        lines.append("Legacy evidence plan: no structured checklist results were supplied.")
    if report.get("review_role") == "Reviewer":
        lines.extend(["", "## G01-G06 Git Code Review records", "",
                      "See [review-record-coverage.json](review-record-coverage.json) for all commit coverage and gaps.",
                      f"Record status: `{report['review_record_coverage']['status']}`."])
        lines.extend(f"- {item['check_id']}: `{item['status']}` — {item['summary']}"
                     for item in report["review_record_coverage"].get("checks", []))
        lines.extend("- " + markdown_cell(gap) for gap in report["review_record_coverage"].get("gaps", []))
    return "\n".join(lines) + "\n"


def render_technical_review(report: dict[str, Any]) -> str:
    """Render the validated synthesis without inventing responsibility metadata."""
    lines = [
        f"# {report['repository']} Code Review 技术报告",
        "",
        "## Review 身份",
        "",
        f"- Repository: `{report['repository']}`",
        f"- Review role: `{report.get('review_role', 'Developer')}`",
        f"- Range: `{report['commit_range']}`",
        "- Jira keys: "
        + (", ".join(f"`{key}`" for key in report["jira_requirements"]["jira_keys"]) or "None"),
        "- 范围内无 Jira key 的 commits: "
        + (
            ", ".join(
                f"`{item['sha']}`" for item in report["jira_requirements"]["commits_without_jira_keys"]
            )
            or "None"
        ),
        f"- 综合结果: `{report['overall_outcome']}`",
        f"- Technical result: `{report.get('technical_outcome', report['overall_outcome'])}`",
        "- Evidence: " + artifact_link(report, "evidence-manifest.json"),
        "- [Detailed checklist](checklist-results.md)",
        f"- Safety route: `{report['safety_route']}`",
        "",
        "| Role | SHA | Git author（责任人来源） | Git committer | Author time | Subject |",
        "|---|---|---|---|---|---|",
    ]
    for identity in report["sha_identities"]:
        author = identity["author"]
        committer = identity["committer"]
        author_text = author["name"] + (f" <{author['email']}>" if author["email"] else "")
        committer_text = committer["name"] + (f" <{committer['email']}>" if committer["email"] else "")
        lines.append(
            "| "
            + " | ".join(
                markdown_cell(value)
                for value in (
                    identity["role"],
                    f"`{identity['sha']}`",
                    author_text,
                    committer_text,
                    identity["authored_at"],
                    identity["subject"],
                )
            )
            + " |"
        )
    scope = report.get("review_scope")
    if scope is not None:
        lines.extend(["", "## Review exclusions", "", f"- Scope status: `{scope['status']}`",
                      "- Policy: `review-ignore.txt` (literal paths relative to the source repository root)",
                      "- Ignored entries: " + (", ".join(f"`{path}`" for path in scope["ignore_entries"]) or "None"),
                      "- Actual skipped changed paths:"])
        lines.extend(f"  - `{path}`" for path in scope["ignored_changed_paths"])
        if not scope["ignored_changed_paths"]:
            lines.append("  - None")
        lines.append("- Reviewable changed paths: " + (", ".join(f"`{path}`" for path in scope["reviewed_changed_paths"]) or "None"))
        if scope["status"] == "NO_REVIEWABLE_CHANGES":
            lines.append("- No in-scope code review was performed. Excluded content has no technical PASS or functional-group assessment.")
    lines.extend(
        [
            "",
            "> 责任人按 finding 的 `related_shas` 自动取对应 Git author；Git committer 仅作为 SHA 身份溯源信息。",
            "",
            "本报告只提供技术建议，不是 merge、release、风险接受、安全批准或认证结论。",
            "",
            "## 功能—Jira 映射状态",
            "",
            f"- Status: `{report['functional_jira_mapping']['status']}`",
            f"- Functional groups: `{report['functional_jira_mapping']['group_count']}`",
            "- Unmapped: "
            + (
                ", ".join(f"`{value}`" for value in report["functional_jira_mapping"]["unmapped_group_ids"])
                or "None"
            ),
            "- Ambiguous: "
            + (
                ", ".join(f"`{value}`" for value in report["functional_jira_mapping"]["ambiguous_group_ids"])
                or "None"
            ),
            "",
            "## Review lanes",
            "",
            "| Dimension | Specialist | Status | Artifact |",
            "|---|---|---|---|",
        ]
    )
    lines.extend(
        "| "
        + " | ".join(
            markdown_cell(value)
            for value in (
                item["review_dimension"],
                item["specialist"],
                item["status"],
                artifact_link(report, item["file"]),
            )
        )
        + " |"
        for item in report["specialists"]
    )
    lines.extend(
        [
            "",
            "## Functional group assessments",
            "",
            "| Jira | Functional group | Topic | Status | Summary |",
            "|---|---|---|---|---|",
        ]
    )
    for item in report.get("assessments", []):
        jira_keys = sorted({row["jira_key"] for row in report.get("jira_assessments", [])
                            if item["functional_group_id"] in row["functional_group_ids"]})
        lines.append("| " + " | ".join(markdown_cell(value) for value in (
            ", ".join(jira_keys), item["functional_group_id"], item["topic"], item["status"], item["summary"]
        )) + " |")
    lines.append("")
    for item in report.get("assessments", []):
        lines.append(f"- {item['id']} evidence: " + "; ".join(
            artifact_link(report, entry["source"]) + ": " + entry["detail"] for entry in item["evidence"]))
        if item.get("impact") or item.get("closure"):
            lines.append(f"  - Impact: {item.get('impact', '')}; closure: {item.get('closure', '')}")
        if item.get("execution"):
            lines.append("  - Tested run: " + markdown_cell(json.dumps(item["execution"], ensure_ascii=False)))
    lines.extend(["", "## Complexity and required depth", ""])
    for item in report.get("assessments", []):
        complexity = item.get("complexity")
        if complexity:
            lines.extend([f"- {item['functional_group_id']}: **{complexity['level']}** — {complexity['rationale']}",
                          "  - Risks: " + ("; ".join(complexity["risk_factors"]) or "None identified"),
                          "  - Required depth: " + "; ".join(f"{key}: {value}" for key, value in complexity["required_depth"].items()),
                          "  - Evidence: " + "; ".join(artifact_link(report, entry["source"]) for entry in complexity["evidence"])])
        if item.get("execution_status"):
            lines.append(f"- {item['functional_group_id']} test execution: `{item['execution_status']}`")
    lines.extend(["", "## Jira assessment roll-up", ""])
    for row in report.get("jira_assessments", []):
        lines.append(f"- {row['jira_key']}: `{row['status']}`; groups: " + ", ".join(row["functional_group_ids"])
                     + "; incomplete assessments: " + (", ".join(row["incomplete_assessment_ids"]) or "None"))
        if row.get("scope_reason"):
            lines.append("  - " + row["scope_reason"])
    if report.get("review_role") == "Reviewer":
        coverage = report["review_record_coverage"]
        lines.extend(["", "## Existing Git Code Review records", "",
                      f"- Record result: `{coverage['status']}`",
                      "- [All records and commit coverage](review-record-coverage.json)"])
        lines.extend("- " + (f"{gap.get('check_id', '')}: `{gap.get('status', '')}` — {gap.get('detail', '')}; "
                              f"closure: {gap.get('closure', '')}" if isinstance(gap, dict) else markdown_cell(gap))
                     for gap in coverage.get("gaps", []))
        for commit in coverage.get("commits", []):
            lines.append(f"- `{commit.get('commit_sha', '')}`: `{commit.get('status', '')}`; "
                         + "uncovered paths: " + (", ".join(commit.get("uncovered_paths", [])) or "None"))
    lines.extend(
        [
            "",
            "## Findings",
            "",
        ]
    )
    if not report["findings"]:
        lines.append("未发现 finding。")
    for index, item in enumerate(report["findings"], start=1):
        finding = item["finding"]
        owners = "; ".join(
            owner["name"]
            + (f" <{owner['email']}>" if owner["email"] else "")
            + f" (`{owner['sha']}`)"
            for owner in item["responsible_owners"]
        )
        lines.extend(
            [
                f"### {index}. {finding['id']} — {finding['title']}",
                "",
                f"- 严重度 / 结果: `{finding['severity']}` / `{finding['outcome']}`",
                f"- Basis / Confidence: `{finding['basis']}` / `{finding['confidence']}`",
                f"- 相关 SHA: {', '.join(f'`{sha}`' for sha in finding['related_shas'])}",
                f"- 责任人: {owners}",
                f"- 影响: {finding['impact']}",
                f"- 关闭建议: {finding['closure']}",
                "- 证据:",
            ]
        )
        lines.extend(
            f"  - `{evidence_item['authority']}` — {artifact_link(report, evidence_item['source'])}: {evidence_item['detail']}"
            for evidence_item in finding["evidence"]
        )
        lines.append("")
    lines.extend(["## Open actions", ""])
    lines.extend(f"- {action}" for action in report["open_actions"])
    if not report["open_actions"]:
        lines.append("- None")
    lines.extend(["", "## Unknown / NOT_RUN checks", ""])
    lines.extend(f"- `{check}`" for check in report["unknown_checks"])
    if not report["unknown_checks"]:
        lines.append("- None")
    lines.extend(["", "## Evidence-generation checks", "",
                  "Generation-time NOT_RUN is retained; separately supplied applicable results can resolve review obligations."])
    lines.extend(f"- {item['id']}: `{item['status']}` — {item.get('detail', '')}"
                 for item in report.get("generation_checks", []))
    lines.append("")
    return "\n".join(lines)


def generate_docx_report(report: dict[str, Any], output_dir: Path) -> Path:
    """Generate a Word (.docx) report alongside the Markdown synthesis.

    Requires python-docx package.  Returns the path to the generated file.
    Falls back gracefully when python-docx is not installed."""
    try:
        from docx import Document  # type: ignore[import-untyped]
        from docx.shared import Inches, Pt, RGBColor  # type: ignore[import-untyped]
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore[import-untyped]
        from docx.enum.table import WD_TABLE_ALIGNMENT  # type: ignore[import-untyped]
    except ImportError:
        print("WARNING: python-docx is not installed. Skipping DOCX generation. "
              "Install with: pip install python-docx")
        return output_dir / "technical-review.docx"  # dummy return

    doc = Document()

    # -- Styles --
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    # -- Title --
    title = doc.add_heading("Code Review Synthesis", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # -- Metadata --
    doc.add_paragraph(f"Repository: {report.get('repository', 'N/A')}")
    doc.add_paragraph(f"Baseline SHA: {report.get('before_sha', 'N/A')}")
    doc.add_paragraph(f"Candidate SHA: {report.get('after_sha', 'N/A')}")
    doc.add_paragraph(f"Review Role: {report.get('review_role', 'N/A')}")
    doc.add_paragraph(f"Overall Outcome: {report.get('outcome', 'N/A')}")
    doc.add_paragraph(f"Generated: {report.get('generated_at_utc', 'N/A')} UTC")

    # -- Review Lanes --
    doc.add_heading("Review Lanes", level=1)
    table = doc.add_table(rows=1, cols=4)
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    hdr[0].text = "Dimension"
    hdr[1].text = "Specialist"
    hdr[2].text = "Status"
    hdr[3].text = "Artifact"
    for cell in hdr:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True

    for item in report.get("specialists", []):
        row = table.add_row().cells
        row[0].text = item.get("review_dimension", "")
        row[1].text = item.get("specialist", "")
        row[2].text = item.get("status", "")
        row[3].text = item.get("file", "")

    doc.add_paragraph("")

    # -- Key Findings --
    doc.add_heading("Key Findings", level=1)
    findings = report.get("findings", [])
    if not findings:
        doc.add_paragraph("No findings to report.")

    for finding in findings:
        severity = finding.get("severity", "")
        outcome = finding.get("outcome", "")
        title_text = finding.get("title", "Untitled Finding")

        # Color-code by severity
        heading = doc.add_heading(f"[{severity}] [{outcome}] {title_text}", level=2)
        if severity == "Critical":
            for run in heading.runs:
                run.font.color.rgb = RGBColor(255, 0, 0)

        doc.add_paragraph(f"ID: {finding.get('id', 'N/A')}")
        doc.add_paragraph(f"Basis: {finding.get('basis', 'N/A')}")
        doc.add_paragraph(f"Confidence: {finding.get('confidence', 'N/A')}")
        doc.add_paragraph(f"Impact: {finding.get('impact', 'N/A')}")
        doc.add_paragraph(f"Closure: {finding.get('closure', 'N/A')}")

        if finding.get("related_shas"):
            doc.add_paragraph(f"Related SHAs: {', '.join(finding['related_shas'])}")
        if finding.get("functional_group_ids"):
            doc.add_paragraph(f"Groups: {', '.join(finding['functional_group_ids'])}")

        # Evidence
        evidence_items = finding.get("evidence", [])
        if evidence_items:
            doc.add_heading("Evidence", level=3)
            for ev in evidence_items:
                p = doc.add_paragraph(style="List Bullet")
                p.add_run(f"[{ev.get('authority', '?')}] ").bold = True
                p.add_run(f"{ev.get('detail', 'No detail')}")
                p.add_run(f"  (source: {ev.get('source', 'N/A')})")

        doc.add_paragraph("")

    # -- Assessments --
    doc.add_heading("Functional Group Assessments", level=1)
    assessments = report.get("assessments", [])
    if not assessments:
        doc.add_paragraph("No assessments recorded.")

    for asm in assessments:
        doc.add_heading(f"{asm.get('id', '?')}: {asm.get('topic', '')}", level=2)
        doc.add_paragraph(f"Group: {asm.get('functional_group_id', 'N/A')}")
        doc.add_paragraph(f"Status: {asm.get('status', 'N/A')}")
        doc.add_paragraph(f"Summary: {asm.get('summary', 'N/A')}")

        # Complexity
        complexity = asm.get("complexity")
        if complexity:
            doc.add_paragraph(f"Complexity: {complexity.get('level', '?')} — {complexity.get('rationale', '')}")
            risks = complexity.get("risk_factors", [])
            if risks:
                doc.add_paragraph(f"Risk Factors: {'; '.join(risks)}")

        # Execution
        if asm.get("execution_status"):
            doc.add_paragraph(f"Execution Status: {asm['execution_status']}")

        doc.add_paragraph("")

    # -- Jira Roll-up --
    doc.add_heading("Jira Assessment Roll-up", level=1)
    jira_table = doc.add_table(rows=1, cols=4)
    jira_table.style = "Light Grid Accent 1"
    jhdr = jira_table.rows[0].cells
    jhdr[0].text = "Jira Key"
    jhdr[1].text = "Status"
    jhdr[2].text = "Groups"
    jhdr[3].text = "Incomplete"
    for cell in jhdr:
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True

    for row_data in report.get("jira_assessments", []):
        row = jira_table.add_row().cells
        row[0].text = row_data.get("jira_key", "")
        row[1].text = row_data.get("status", "")
        row[2].text = ", ".join(row_data.get("functional_group_ids", []))
        row[3].text = ", ".join(row_data.get("incomplete_assessment_ids", []) or ["None"])

    doc.add_paragraph("")

    # -- Review Scope --
    scope = report.get("review_scope")
    if scope:
        doc.add_heading("Review Scope", level=1)
        doc.add_paragraph(f"Status: {scope.get('status', 'N/A')}")
        doc.add_paragraph(f"Ignored entries: {', '.join(scope.get('ignore_entries', []) or ['None'])}")
        doc.add_paragraph(f"Reviewable changes: {', '.join(scope.get('reviewed_changed_paths', []) or ['None'])}")

    # -- Footer --
    doc.add_paragraph("")
    footer_para = doc.add_paragraph()
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_para.add_run(
        "This report provides technical advice only. It is not a merge decision, "
        "release gate, approval, certification, or acceptance of risk."
    ).italic = True

    # Save
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "technical-review.docx"
    doc.save(str(output_path))
    print(f"DOCX report written to {output_path}")
    return output_path


def generate_per_commit_summary_docx(report: dict[str, Any], output_dir: Path) -> Path:
    """Generate a per-commit, per-dimension review summary Word (.docx) report.

    Produces an A3-landscape table with each commit's status across all 6 review
    dimensions (Requirements, Design & Logic, Impact Analysis, Tests, Standards,
    Safety).  Dynamically derives statuses from the synthesis findings array.

    Requires python-docx package."""
    try:
        from docx import Document  # type: ignore[import-untyped]
        from docx.shared import Inches, Pt, RGBColor, Cm  # type: ignore[import-untyped]
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore[import-untyped]
        from docx.enum.table import WD_TABLE_ALIGNMENT  # type: ignore[import-untyped]
        from docx.oxml.ns import qn  # type: ignore[import-untyped]
        from docx.oxml import OxmlElement  # type: ignore[import-untyped]
    except ImportError:
        from docx import Document  # type: ignore[import-untyped]
        from docx.shared import Inches, Pt, RGBColor, Cm  # type: ignore[import-untyped]
        from docx.enum.text import WD_ALIGN_PARAGRAPH  # type: ignore[import-untyped]
        from docx.enum.table import WD_TABLE_ALIGNMENT  # type: ignore[import-untyped]
        from docx.oxml.ns import qn  # type: ignore[import-untyped]
        from docx.oxml import OxmlElement  # type: ignore[import-untyped]

    # ── Helpers ──
    PASS_BG = "D5F5E3"
    GAP_BG = "FADBD8"
    FAIL_BG = "F1948A"
    BLOCKED_BG = "F5B7B1"
    CONDITIONAL_BG = "FCF3CF"
    NA_BG = "E5E7E9"
    HEADER_BG = "2C3E50"
    HEADER_FG = "FFFFFF"

    STATUS_BG = {
        "PASS": PASS_BG, "PASS_WITHIN_SCOPE": PASS_BG,
        "GAP": GAP_BG, "FAIL": FAIL_BG, "BLOCKED": BLOCKED_BG,
        "CONDITIONAL": CONDITIONAL_BG, "OBSERVATION": CONDITIONAL_BG,
        "NOT_APPLICABLE": NA_BG, "N/A": NA_BG, "—": NA_BG,
    }

    DIMENSION_ORDER = [
        "requirements", "design-and-logic", "architecture",
        "tests", "standards", "safety-routing",
    ]
    DIMENSION_LABELS = {
        "requirements": "Requirements",
        "design-and-logic": "Design & Logic",
        "architecture": "Impact Analysis",
        "tests": "Tests",
        "standards": "Standards",
        "safety-routing": "Safety",
    }

    def _set_cell_bg(cell, color_hex: str) -> None:
        tc = cell._tc
        tcPr = tc.get_or_add_tcPr()
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), color_hex)
        shading.set(qn("w:val"), "clear")
        tcPr.append(shading)

    def _set_cell_text(cell, text: str, bold: bool = False, size: int = 8,
                       color: str | None = None) -> None:
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.name = "Calibri"
        if color:
            run.font.color.rgb = RGBColor.from_string(color)

    # ── Derive per-commit per-dimension data from report ──
    # Build: sha -> set of finding data by dimension
    sha_identities = report.get("sha_identities", [])
    review_shas = [
        si for si in sha_identities
        if si.get("role") in ("intermediate", "after")
    ]  # only reviewable (not before)

    # Group findings by SHA
    sha_findings: dict[str, list[dict[str, Any]]] = {
        si["sha"]: [] for si in review_shas
    }
    for finding_row in report.get("findings", []):
        dim = finding_row.get("review_dimension", "")
        fdata = finding_row.get("finding", {})
        fid = fdata.get("id", "?")
        severity = fdata.get("severity", "")
        outcome = fdata.get("outcome", "")
        title = fdata.get("title", "")
        owners = finding_row.get("responsible_owners", [])
        for owner in owners:
            sha = owner.get("sha", "")
            if sha in sha_findings:
                sha_findings[sha].append({
                    "dimension": dim, "id": fid, "severity": severity,
                    "outcome": outcome, "title": title,
                    "owner": owner.get("name", ""),
                })

    # Compute per-commit per-dimension worst status
    def _worst_status(outcomes: list[str]) -> str:
        order = {"BLOCKED": 0, "FAIL": 1, "CONDITIONAL": 2,
                 "PASS_WITHIN_SCOPE": 3, "PASS": 3, "Observation": 4}
        if not outcomes:
            return "N/A"
        return min(outcomes, key=lambda x: order.get(x, 99))

    def _summarize_findings(findings: list[dict[str, Any]]) -> str:
        if not findings:
            return "No findings."
        lines = []
        for f in sorted(findings, key=lambda x: (x.get("severity") != "Critical",
                                                    x.get("severity") != "Major",
                                                    x.get("id", ""))):
            lines.append(f"{f['id']}: [{f['severity']}] {f['title']}")
        return "\n".join(lines)

    commit_data: list[dict[str, Any]] = []
    for si in review_shas:
        sha = si["sha"]
        findings = sha_findings.get(sha, [])
        author = si.get("author", {}).get("name", "?")
        date_str = si.get("authored_at", "")[:10]
        subject = si.get("subject", "")
        short_sha = sha[:8]

        dim_statuses: dict[str, str] = {}
        dim_comments: dict[str, str] = {}
        for dim in DIMENSION_ORDER:
            dim_findings = [f for f in findings if f["dimension"] == dim]
            if dim_findings:
                outcomes = [f["outcome"] for f in dim_findings]
                dim_statuses[dim] = _worst_status(outcomes)
                dim_comments[dim] = _summarize_findings(dim_findings)
            else:
                dim_statuses[dim] = "N/A"
                dim_comments[dim] = "No findings for this dimension on this commit."

        commit_data.append({
            "sha": sha, "short_sha": short_sha, "author": author,
            "date": date_str, "subject": subject,
            "dim_statuses": dim_statuses, "dim_comments": dim_comments,
        })

    # ── Build document ──
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.left_margin = Cm(1.0)
    section.right_margin = Cm(1.0)
    section.top_margin = Cm(1.0)
    section.bottom_margin = Cm(1.0)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9)

    # Title
    title = doc.add_heading(
        f"{report.get('repository', 'N/A')} Code Review — Per-Commit Dimension Summary",
        level=0,
    )
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Metadata
    meta_table = doc.add_table(rows=6, cols=2)
    meta_table.style = "Light Grid Accent 1"
    meta_pairs = [
        ("Repository", report.get("repository", "N/A")),
        ("Review Range", f"{report.get('before_sha', '')[:8]}..{report.get('after_sha', '')[:8]}"),
        ("Review Role", report.get("review_role", "N/A")),
        ("Overall Outcome", report.get("overall_outcome", "N/A")),
        ("Generated", report.get("generated_at_utc", "")[:10]),
        ("Total Findings", f"{report.get('finding_count', 0)} findings across {len(DIMENSION_ORDER)} dimensions, {len(commit_data)} commits"),
    ]
    for i, (k, v) in enumerate(meta_pairs):
        _set_cell_text(meta_table.rows[i].cells[0], k, bold=True)
        _set_cell_text(meta_table.rows[i].cells[1], v)
    doc.add_paragraph("")

    # Legend
    doc.add_heading("Legend", level=2)
    legend = doc.add_table(rows=1, cols=6)
    legend.style = "Light Grid Accent 1"
    legend_data = [
        ("BLOCKED", BLOCKED_BG, "Indispensable evidence missing"),
        ("FAIL", FAIL_BG, "Open Critical/Major concern"),
        ("CONDITIONAL", CONDITIONAL_BG, "Corrections/unknowns remain"),
        ("GAP", GAP_BG, "Gap in required assessment"),
        ("PASS", PASS_BG, "Supported by evidence"),
        ("N/A", NA_BG, "Not applicable to this commit"),
    ]
    for j, (label, bg, desc) in enumerate(legend_data):
        cell = legend.rows[0].cells[j]
        _set_cell_bg(cell, bg)
        _set_cell_text(cell, f"{label}\n{desc}", bold=True, size=7)
    doc.add_paragraph("")

    # ── Per-Commit tables ──
    doc.add_heading("Per-Commit Dimension Summary", level=1)
    doc.add_paragraph(
        "Each commit is assessed across 6 review dimensions. The status cell "
        "shows the worst finding outcome. The Comment column lists findings."
    )

    for ci in commit_data:
        hdr = doc.add_heading(
            f"Commit {ci['short_sha']} — {ci['author']} — {ci['date']}",
            level=2,
        )
        doc.add_paragraph(f"Subject: {ci['subject']}")

        tbl = doc.add_table(rows=len(DIMENSION_ORDER) + 1, cols=3)
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        for row in tbl.rows:
            row.cells[0].width = Cm(3.0)
            row.cells[1].width = Cm(2.0)
            row.cells[2].width = Cm(22.0)

        # Header
        hdr_cells = tbl.rows[0].cells
        for j, label in enumerate(["Dimension", "Status", "Key Issues / Comments"]):
            _set_cell_bg(hdr_cells[j], HEADER_BG)
            _set_cell_text(hdr_cells[j], label, bold=True, size=9, color=HEADER_FG)

        for i, dim in enumerate(DIMENSION_ORDER):
            status = ci["dim_statuses"][dim]
            comment = ci["dim_comments"][dim]
            row = tbl.rows[i + 1]
            _set_cell_text(row.cells[0], DIMENSION_LABELS.get(dim, dim),
                           bold=True, size=8)
            _set_cell_text(row.cells[1], status, bold=True, size=8)
            bg_color = STATUS_BG.get(status, "FFFFFF")
            _set_cell_bg(row.cells[1], bg_color)
            if status in ("BLOCKED", "FAIL", "GAP", "CONDITIONAL"):
                _set_cell_text(row.cells[1], status, bold=True, size=8, color="C0392B")
            _set_cell_text(row.cells[2], comment, size=7)

        doc.add_paragraph("")

    # ── Cross-Commit Roll-Up ──
    doc.add_heading("Cross-Commit Roll-Up", level=1)
    doc.add_paragraph("Overall status per dimension aggregated across all commits:")

    rollup = doc.add_table(rows=len(DIMENSION_ORDER) + 1, cols=len(commit_data) + 1)
    rollup.style = "Table Grid"
    r_hdr = rollup.rows[0].cells
    _set_cell_bg(r_hdr[0], HEADER_BG)
    _set_cell_text(r_hdr[0], "Dimension", bold=True, size=9, color=HEADER_FG)
    for j, ci in enumerate(commit_data):
        _set_cell_bg(r_hdr[1 + j], HEADER_BG)
        _set_cell_text(r_hdr[1 + j], ci["short_sha"], bold=True, size=9, color=HEADER_FG)

    for i, dim in enumerate(DIMENSION_ORDER):
        row_cells = rollup.rows[i + 1].cells
        _set_cell_text(row_cells[0], DIMENSION_LABELS.get(dim, dim),
                       bold=True, size=8)
        for j, ci in enumerate(commit_data):
            status = ci["dim_statuses"][dim]
            _set_cell_text(row_cells[1 + j], status, bold=True, size=8)
            _set_cell_bg(row_cells[1 + j], STATUS_BG.get(status, "FFFFFF"))
            if status in ("BLOCKED", "FAIL", "GAP", "CONDITIONAL"):
                _set_cell_text(row_cells[1 + j], status, bold=True, size=8,
                               color="C0392B")

    doc.add_paragraph("")

    # ── Critical & Major findings ──
    doc.add_heading("Critical & Major Findings", level=1)
    all_critical = []
    for finding_row in report.get("findings", []):
        fdata = finding_row.get("finding", {})
        sev = fdata.get("severity", "")
        if sev in ("Critical", "Major"):
            owners = finding_row.get("responsible_owners", [])
            owner_name = owners[0].get("name", "") if owners else ""
            all_critical.append({
                "id": fdata.get("id", "?"), "outcome": fdata.get("outcome", "?"),
                "title": fdata.get("title", "?"), "severity": sev,
                "impact": fdata.get("impact", ""), "owner": owner_name,
            })

    if all_critical:
        fd_table = doc.add_table(rows=len(all_critical) + 1, cols=5)
        fd_table.style = "Table Grid"
        fd_hdr = fd_table.rows[0].cells
        for j, label in enumerate(["ID", "Outcome", "Title", "Detail", "Owner"]):
            _set_cell_bg(fd_hdr[j], HEADER_BG)
            _set_cell_text(fd_hdr[j], label, bold=True, size=9, color=HEADER_FG)

        for i, f in enumerate(sorted(all_critical,
                                      key=lambda x: (x["severity"] != "Critical",
                                                     x["outcome"]))):
            row_cells = fd_table.rows[i + 1].cells
            _set_cell_text(row_cells[0], f["id"], bold=True, size=8)
            _set_cell_text(row_cells[1], f["outcome"], bold=True, size=8)
            _set_cell_bg(row_cells[1], STATUS_BG.get(f["outcome"], "FFFFFF"))
            if f["outcome"] in ("BLOCKED", "GAP", "CONDITIONAL"):
                _set_cell_text(row_cells[1], f["outcome"], bold=True, size=8,
                               color="C0392B")
            _set_cell_text(row_cells[2], f"{f['title']}", bold=True, size=8)
            _set_cell_text(row_cells[3], f.get("impact", ""), size=7)
            _set_cell_text(row_cells[4], f["owner"], size=8)
    else:
        doc.add_paragraph("No Critical or Major findings.")

    doc.add_paragraph("")

    # ── Jira Roll-up ──
    doc.add_heading("Jira Issue Status", level=1)
    jira_rows = report.get("jira_assessments", [])
    if jira_rows:
        jt = doc.add_table(rows=len(jira_rows) + 1, cols=4)
        jt.style = "Table Grid"
        jh = jt.rows[0].cells
        for j, label in enumerate(["Jira Key", "Status", "Groups", "Incomplete"]):
            _set_cell_bg(jh[j], HEADER_BG)
            _set_cell_text(jh[j], label, bold=True, size=9, color=HEADER_FG)
        for i, row_data in enumerate(jira_rows):
            rc = jt.rows[i + 1].cells
            _set_cell_text(rc[0], row_data.get("jira_key", ""), bold=True, size=8)
            _set_cell_text(rc[1], row_data.get("status", ""), bold=True, size=8)
            _set_cell_bg(rc[1], STATUS_BG.get(row_data.get("status", ""), "FFFFFF"))
            _set_cell_text(rc[2], ", ".join(row_data.get("functional_group_ids", [])), size=8)
            incomplete = row_data.get("incomplete_assessment_ids", []) or ["None"]
            _set_cell_text(rc[3], ", ".join(incomplete), size=8)

    doc.add_paragraph("")

    # ── Safety ──
    safety = report.get("safety_route", "")
    if safety:
        doc.add_heading("Safety Route", level=1)
        if safety == "SAFETY_REVIEW_REQUIRED":
            p = doc.add_paragraph()
            p.add_run(
                "SAFETY_REVIEW_REQUIRED — Formal safety review is mandatory. "
                "Changes affect hardware supervision, PWM, CPLD, and "
                "STO-safe-state timing paths."
            ).bold = True
        else:
            doc.add_paragraph(f"Safety route: {safety}")

    # ── Footer ──
    doc.add_paragraph("")
    footer_para = doc.add_paragraph()
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_para.add_run(
        "This report provides technical advice only. It is not a merge decision, "
        "release gate, approval, certification, or acceptance of risk. "
        "Generated by Code Review Agent — Gate 6 Synthesis."
    )
    run.italic = True
    run.font.size = Pt(8)

    # Save
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "per-commit-review-summary.docx"
    doc.save(str(output_path))
    print(f"Per-commit summary DOCX written to {output_path}")
    return output_path


def final_output_root(manifest: dict[str, Any]) -> Path:
    for field in ("repository_path", "review_root"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            raise FindingsError(f"Final output requires a non-blank {field}")
    if "review_output_root" in manifest and not isinstance(manifest["review_output_root"], str):
        raise FindingsError("review_output_root must be a path string")
    repository = Path(manifest["repository_path"]).expanduser().resolve()
    review_root = repository.parent / f"{repository.name}-review"
    declared_root = Path(manifest["review_root"]).expanduser()
    if not evidence.paths_equal(declared_root, review_root):
        raise FindingsError("Final reports require the canonical sibling <repository>-review root")
    output_root = review_root / f"{repository.name}-review-out"
    declared_output = Path(manifest.get("review_output_root", output_root)).expanduser()
    for candidate in (declared_root, review_root, declared_output, output_root):
        if candidate.is_symlink() or getattr(candidate, "is_junction", lambda: False)():
            raise FindingsError(f"Final report directory cannot be a link or junction: {candidate}")
    if not evidence.paths_equal(declared_output, output_root):
        raise FindingsError("review_output_root must be <review_root>/<repository>-review-out")
    if output_root.exists() and not output_root.is_dir():
        raise FindingsError(f"Final report output is not a directory: {output_root}")
    return output_root


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, help="Evidence package directory")
    parser.add_argument("--synthesize", action="store_true", help="Write final reports to <repository>-review/<repository>-review-out")
    parser.add_argument("--batch", action="store_true",
                        help="Collect ALL validation errors before failing (batch mode). "
                             "Without this flag, stops at the first error for backward compatibility.")
    parser.add_argument("--docx", action="store_true",
                        help="Generate a Word (.docx) report alongside Markdown output. "
                             "Requires --synthesize.")
    return parser.parse_args(argv)


def jira_keys_without_reviewable_commit_paths(manifest: dict[str, Any], entries: list[str]) -> list[str]:
    import review_records
    import extract_commit_jira_refs as commit_git

    repository = Path(manifest["repository_path"])
    seen: set[str] = set()
    included: set[str] = set()
    try:
        for sha in commit_git.range_shas(repository, manifest["before_sha"], manifest["after_sha"]):
            commit = commit_git.commit_record(repository, sha, "after", True)
            keys = set(commit["jira_keys"])
            seen.update(keys)
            parents = commit_git.run_git(repository, ["rev-list", "--parents", "-n", "1", sha]).strip().split()[1:]
            paths = review_records._changed_paths(repository, sha, parents)
            if any(not review_scope.is_ignored(path, entries) for path in paths):
                included.update(keys)
    except commit_git.CommitJiraError as error:
        raise FindingsError(str(error)) from error
    return sorted(seen - included)


def run_synthesis(arguments: argparse.Namespace, evidence_root: Path) -> dict[str, Any]:
    manifest, plan, safety_route, jira_facts, functional_map, changed_paths = validate_package(evidence_root)
    sha_identities = load_sha_identities(evidence_root, manifest)
    specialist_results, flattened, finding_ids = validate_specialists(
        evidence_root,
        manifest,
        plan,
        safety_route,
        jira_facts,
        changed_paths,
        functional_map,
        sha_identities,
    )
    import review_records

    interpretations_path = evidence_root / "mappings" / "review-record-interpretation.json"
    interpretation = read_object(interpretations_path) if interpretations_path.exists() else None
    frozen_scope = plan.get("_validated_review_scope")
    try:
        record_coverage = (
            review_records.build_review_record_coverage(manifest, interpretation, frozen_scope["ignore_entries"])
            if frozen_scope is not None else review_records.build_review_record_coverage(manifest, interpretation)
        )
    except review_records.ReviewRecordError as error:
        raise FindingsError(str(error)) from error
    report = synthesize(
        manifest,
        jira_facts,
        specialist_results,
        flattened,
        finding_ids,
        functional_map,
        sha_identities,
        record_coverage,
        frozen_scope,
        jira_keys_without_reviewable_commit_paths(manifest, frozen_scope["ignore_entries"])
        if frozen_scope is not None else [],
    )
    if frozen_scope is not None:
        try:
            root = Path(manifest["review_root"])
            if (review_scope.load_ignore_entries(root) != frozen_scope["ignore_entries"]
                    or review_scope.ignore_file_sha256(root) != frozen_scope["ignore_file_sha256"]
                    or read_object(evidence_root / "facts" / "review-scope.json") != frozen_scope):
                raise FindingsError("Review exclusion policy changed during validation; regenerate evidence")
        except review_scope.ReviewScopeError as error:
            raise FindingsError(str(error)) from error
    output_root = final_output_root(manifest)
    report["review_output_root"] = str(output_root)
    validate_against_schema(report, SYNTHESIS_SCHEMA_PATH, "review-synthesis.schema.json", "review-synthesis")
    if arguments.synthesize:
        output_root.mkdir(exist_ok=True)
        evidence.atomic_write_json(output_root / "review-synthesis.json", report)
        evidence.atomic_write_text(
            output_root / "technical-review.md",
            render_technical_review(report),
        )
        evidence.atomic_write_text(output_root / "checklist-results.md", render_checklist(report))
        if report["review_role"] == "Reviewer":
            evidence.atomic_write_json(output_root / "review-record-coverage.json", record_coverage)
        if arguments.docx:
            try:
                generate_docx_report(report, output_root)
                generate_per_commit_summary_docx(report, output_root)
            except ImportError:
                print("WARNING: python-docx is not installed; DOCX generation skipped.")
    return report


class BatchErrorCollector:
    """Collect multiple validation errors instead of failing on the first one.

    Usage:
        collector = BatchErrorCollector()
        with collector:
            # operations that may raise FindingsError
            ...
        # collector.errors now contains all accumulated error messages
    """

    def __init__(self) -> None:
        self._errors: list[str] = []
        self._active = False

    def __enter__(self) -> "BatchErrorCollector":
        self._active = True
        return self

    def __exit__(self, exc_type: type[BaseException] | None,
                 exc_val: BaseException | None, exc_tb: Any) -> bool:
        if exc_type is FindingsError and self._active and exc_val is not None:
            self._errors.append(str(exc_val))
            return True  # Suppress the exception
        return False  # Don't suppress other exceptions

    @property
    def errors(self) -> list[str]:
        return list(self._errors)

    def has_errors(self) -> bool:
        return bool(self._errors)


def _pre_synthesis_checks(evidence_root: Path) -> list[str]:
    """Run all pre-synthesis validation checks. Returns list of error messages."""
    errors: list[str] = []

    # 1. Validate each specialist finding against the schema
    findings_dir = evidence_root / "findings"
    if findings_dir.is_dir():
        from validate_specialist_finding import validate_file as validate_specialist_file
        for finding_file in sorted(findings_dir.iterdir(), key=lambda f: f.name.lower()):
            if finding_file.name == "README.md" or finding_file.suffix.lower() != ".json":
                continue
            file_errors = validate_specialist_file(finding_file)
            errors.extend(file_errors)

    # 2. Cross-reference validation
    if findings_dir.is_dir():
        from validate_cross_references import validate_cross_references as cross_ref_validate
        cross_errors = cross_ref_validate(evidence_root)
        errors.extend(cross_errors)

    return errors


def main(argv: list[str]) -> int:
    """Main entry point. In batch mode, collects all errors before failing."""
    try:
        arguments = parse_arguments(argv)
        batch_mode: bool = arguments.batch
        evidence_root = Path(arguments.evidence).expanduser().resolve()
        initial_manifest = read_object(evidence_root / "evidence-manifest.json")
        final_output_root(initial_manifest)
        runtime = evidence.snapshot_runtime
        review_root = Path(initial_manifest["review_root"])

        # -- Pre-synthesis checks (always run in batch mode, optional otherwise) --
        pre_check_errors: list[str] = []
        if batch_mode:
            pre_check_errors = _pre_synthesis_checks(evidence_root)
            if pre_check_errors:
                print(f"WARNING: {len(pre_check_errors)} pre-synthesis check violation(s):")
                for err in pre_check_errors:
                    print(f"  {err}")
                print("")

        with runtime.review_operation_lock(review_root):
            metadata_for_state = None
            if "run_id" in initial_manifest:
                current_input = read_object(review_root / "review-input.json")
                runtime.validate_metadata(current_input)
                if current_input["run_id"] != initial_manifest["run_id"]:
                    raise FindingsError("Evidence run changed before synthesis acquired the operation lock")
                metadata_for_state = current_input

            # -- Batch mode: collect all synthesis errors --
            collector = BatchErrorCollector()
            report: dict[str, Any] | None = None

            try:
                if batch_mode:
                    with collector:
                        report = run_synthesis(arguments, evidence_root)
                else:
                    report = run_synthesis(arguments, evidence_root)

                if metadata_for_state is not None:
                    runtime.update_run_state(
                        review_root, metadata_for_state, "synthesis",
                        "COMPLETE" if arguments.synthesize else "VALIDATED"
                    )
            except (FindingsError, OSError, evidence.EvidenceError) as error:
                if metadata_for_state is not None:
                    runtime.update_run_state(
                        review_root, metadata_for_state, "synthesis", "BLOCKED", str(error)
                    )
                raise

        # -- Report results --
        if report is not None:
            print(json.dumps(report, ensure_ascii=True, indent=2))

        # Combine pre-check errors with synthesis errors
        all_errors = pre_check_errors + collector.errors
        if all_errors:
            print(f"\n{'='*60}")
            print(f"BATCH MODE: {len(all_errors)} total error(s) found:")
            for i, err in enumerate(all_errors, 1):
                print(f"  [{i}] {err}")
            print(f"{'='*60}")
            return 2

        if report is None:
            return 2

        return 0

    except (FindingsError, OSError, evidence.EvidenceError,
            evidence.snapshot_runtime.SnapshotError) as error:
        print(json.dumps({"status": "BLOCKED", "errors": [str(error)]},
                         ensure_ascii=True, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
