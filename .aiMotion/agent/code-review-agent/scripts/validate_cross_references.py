#!/usr/bin/env python3
"""Cross-file reference validator for specialist findings.

Usage:
    py scripts/validate_cross_references.py --evidence <evidence-root>

Checks:
    1. All functional_group_ids reference groups that exist in functional-jira-map.json
    2. All jira_citation keys exist in jira-requirements facts
    3. All jira_citation sections exist in the actual Markdown files
    4. All evidence source paths reference files that exist in the evidence package
    5. All finding IDs are unique across all specialist files

Returns all errors at once (batch mode by default)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent


class CrossRefError(Exception):
    """One or more cross-reference validation errors."""


JIRA_KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
FINDING_ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9_-]+$")


def read_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise CrossRefError(f"Not a JSON object: {path}")
    return value


def resolve_snapshot_prefix(source: str, manifest: dict[str, Any]) -> Path | None:
    """Try to resolve a source reference that may include a before/after snapshot prefix."""
    normalized = source.strip()
    for prefix, key in [("before/", "before_snapshot"), ("after/", "after_snapshot")]:
        if normalized.startswith(prefix):
            rel = normalized[len(prefix):]
            return Path(manifest[key]) / rel
    return None


def load_whitelist(evidence_root: Path, manifest: dict[str, Any]) -> set[str]:
    """Build the set of allowed evidence source paths (relative from evidence_root)."""
    allowed: set[str] = set()

    # All JSON files in evidence_root
    for path in evidence_root.rglob("*.json"):
        try:
            rel = path.resolve().relative_to(evidence_root.resolve()).as_posix()
            allowed.add(rel)
        except ValueError:
            continue

    # All Markdown files in evidence_root
    for path in evidence_root.rglob("*.md"):
        try:
            rel = path.resolve().relative_to(evidence_root.resolve()).as_posix()
            allowed.add(rel)
        except ValueError:
            continue

    # Snapshot paths (before/ and after/)
    before = Path(manifest["before_snapshot"])
    after = Path(manifest["after_snapshot"])
    for snap in [before, after]:
        if snap.is_dir():
            for path in snap.rglob("*"):
                if path.is_file() and not path.is_symlink():
                    rel = path.resolve().as_posix()
                    allowed.add(rel)
                    # Also add the shorthand form
                    try:
                        shorthand = str(path.resolve().relative_to(snap.resolve())).replace("\\", "/")
                        allowed.add(shorthand)
                    except ValueError:
                        pass

    return allowed


def validate_cross_references(evidence_root: Path) -> list[str]:
    """Validate all cross-references in the findings directory. Returns list of errors."""
    errors: list[str] = []
    findings_dir = evidence_root / "findings"

    if not findings_dir.is_dir():
        return [f"{findings_dir}: findings directory not found"]

    # Load core references
    try:
        manifest = read_object(evidence_root / "evidence-manifest.json")
    except (OSError, json.JSONDecodeError) as e:
        return [f"{evidence_root}/evidence-manifest.json: cannot read manifest: {e}"]

    # Load Jira facts for key validation
    try:
        jira_facts = read_object(evidence_root / "facts" / "jira-requirements.json")
    except (OSError, json.JSONDecodeError):
        jira_facts = {}

    jira_keys: set[str] = set(jira_facts.get("jira_keys", []))
    jira_status = jira_facts.get("status", "BLOCKED")

    # Load functional map for group validation
    functional_groups: dict[str, dict[str, Any]] = {}
    mapping_status = "BLOCKED"
    try:
        func_map = read_object(evidence_root / "mappings" / "functional-jira-map.json")
        if isinstance(func_map.get("status"), str):
            mapping_status = func_map["status"]
        for group in func_map.get("groups", []):
            if isinstance(group, dict) and "functional_group" in group:
                fg = group["functional_group"]
                if isinstance(fg, dict) and isinstance(fg.get("id"), str):
                    functional_groups[fg["id"]] = group
    except (OSError, json.JSONDecodeError):
        pass  # Map may not exist yet

    # With no usable mapping the review uses a single package-wide PACKAGE group.
    # validate_review_findings.py treats the same placeholder as valid, so accept it
    # here as well whenever the map supplies no real functional groups.
    package_group_allowed = not functional_groups and mapping_status != "READY"

    # Load git facts for SHA validation
    range_shas: set[str] = set()
    try:
        git_facts = read_object(evidence_root / "facts" / "git.json")
        for commit in git_facts.get("commits", []):
            if isinstance(commit, dict) and isinstance(commit.get("sha"), str):
                range_shas.add(commit["sha"])
    except (OSError, json.JSONDecodeError):
        pass

    # Build whitelist of allowed evidence sources
    allowed_sources = load_whitelist(evidence_root, manifest)

    # Collect all findings across all specialist files
    all_finding_ids: dict[str, str] = {}  # finding_id -> file_name
    all_assessment_ids: dict[str, str] = {}
    all_check_ids: dict[str, str] = {}

    for finding_file in sorted(findings_dir.iterdir(), key=lambda f: f.name.lower()):
        if finding_file.name == "README.md" or finding_file.suffix.lower() != ".json":
            continue
        if finding_file.is_symlink():
            errors.append(f"{finding_file.name}: symlinks not allowed in findings directory")
            continue

        try:
            data = read_object(finding_file)
        except (OSError, json.JSONDecodeError, CrossRefError) as e:
            errors.append(f"{finding_file.name}: cannot read: {e}")
            continue

        file_label = finding_file.name

        # --- Validate finding IDs uniqueness ---
        for finding in data.get("findings", []):
            if not isinstance(finding, dict):
                continue
            fid = finding.get("id")
            if not isinstance(fid, str):
                errors.append(f"{file_label}: finding without a string 'id'")
                continue
            if fid in all_finding_ids:
                errors.append(
                    f"{file_label}: duplicate finding ID '{fid}' "
                    f"(first seen in {all_finding_ids[fid]})"
                )
            else:
                all_finding_ids[fid] = file_label

            # --- Validate functional_group_ids ---
            group_ids = finding.get("functional_group_ids", [])
            for gid in (group_ids if isinstance(group_ids, list) else []):
                if not isinstance(gid, str):
                    errors.append(f"{file_label}.{fid}: invalid functional_group_id (not a string)")
                elif gid not in functional_groups:
                    errors.append(
                        f"{file_label}.{fid}: functional_group_id '{gid}' "
                        f"does not exist in functional-jira-map.json"
                    )

            # --- Validate related_shas ---
            shas = finding.get("related_shas", [])
            for sha in (shas if isinstance(shas, list) else []):
                if not isinstance(sha, str):
                    errors.append(f"{file_label}.{fid}: invalid related_sha (not a string)")
                elif range_shas and sha not in range_shas:
                    errors.append(
                        f"{file_label}.{fid}: related_sha '{sha[:8]}...' "
                        f"not found in the verified commit range"
                    )

            # --- Validate evidence sources ---
            for i, ev in enumerate(finding.get("evidence", [])):
                if not isinstance(ev, dict):
                    continue
                source = ev.get("source")
                if not isinstance(source, str):
                    errors.append(f"{file_label}.{fid}.evidence[{i}]: missing 'source'")
                    continue

                # Check if source is a snapshot shorthand (before/... or after/...)
                snapshot_path = resolve_snapshot_prefix(source, manifest)
                if snapshot_path:
                    if not snapshot_path.is_file():
                        errors.append(
                            f"{file_label}.{fid}.evidence[{i}]: snapshot source not found: {source}"
                        )
                else:
                    # Check against whitelist (relative paths within evidence)
                    normalized = source.replace("\\", "/")
                    if normalized not in allowed_sources:
                        # Try as absolute path
                        abs_path = Path(source)
                        if not abs_path.is_file():
                            errors.append(
                                f"{file_label}.{fid}.evidence[{i}]: source '{source}' "
                                "not found in evidence package or snapshots"
                            )

                # --- Validate jira_citation ---
                cit = ev.get("jira_citation")
                if cit and isinstance(cit, dict):
                    key = cit.get("key", "")
                    if not isinstance(key, str) or not JIRA_KEY_PATTERN.match(key):
                        errors.append(
                            f"{file_label}.{fid}.evidence[{i}].jira_citation: "
                            f"invalid Jira key '{key}'"
                        )
                    elif jira_keys and key not in jira_keys:
                        errors.append(
                            f"{file_label}.{fid}.evidence[{i}].jira_citation: "
                            f"Jira key '{key}' not in evidence package"
                        )

                    # Validate section exists
                    section = cit.get("section", "")
                    markdown = cit.get("markdown", "")
                    if isinstance(markdown, str) and isinstance(section, str) and section:
                        md_path = evidence_root / markdown
                        if md_path.is_file() and not md_path.is_symlink():
                            try:
                                content = md_path.read_text(encoding="utf-8")
                                md_sections = {
                                    line[3:].strip()
                                    for line in content.splitlines()
                                    if line.startswith("## ") and line[3:].strip()
                                }
                                if section not in md_sections:
                                    errors.append(
                                        f"{file_label}.{fid}.evidence[{i}].jira_citation: "
                                        f"section '{section}' not found in {markdown} "
                                        f"(available: {sorted(md_sections)})"
                                    )
                            except OSError:
                                errors.append(
                                    f"{file_label}.{fid}.evidence[{i}].jira_citation: "
                                    f"cannot read {markdown}"
                                )
                        else:
                            errors.append(
                                f"{file_label}.{fid}.evidence[{i}].jira_citation: "
                                f"markdown file '{markdown}' not found"
                            )

        # --- Validate assessment IDs uniqueness ---
        for asm in data.get("assessments", []):
            if not isinstance(asm, dict):
                continue
            aid = asm.get("id")
            if not isinstance(aid, str):
                errors.append(f"{file_label}: assessment without a string 'id'")
                continue
            if aid in all_assessment_ids:
                errors.append(
                    f"{file_label}: duplicate assessment ID '{aid}' "
                    f"(first seen in {all_assessment_ids[aid]})"
                )
            else:
                all_assessment_ids[aid] = file_label

            # Validate finding_ids in assessments
            for fid in asm.get("finding_ids", []):
                if isinstance(fid, str) and fid not in all_finding_ids:
                    errors.append(
                        f"{file_label}.{aid}: references finding '{fid}' "
                        "which does not exist in any specialist file"
                    )

            # Validate functional_group_id
            gid = asm.get("functional_group_id")
            if isinstance(gid, str) and gid not in functional_groups:
                if not (gid == "PACKAGE" and package_group_allowed):
                    errors.append(
                        f"{file_label}.{aid}: functional_group_id '{gid}' "
                        "does not exist in functional-jira-map.json"
                    )

            # Validate checks within assessments
            for check in asm.get("checks", []):
                if not isinstance(check, dict):
                    continue
                cid = check.get("check_id")
                if not isinstance(cid, str):
                    continue
                full_cid = f"{aid}/{cid}"
                if full_cid in all_check_ids:
                    errors.append(
                        f"{file_label}: duplicate check ID '{full_cid}' "
                        f"(first seen in {all_check_ids[full_cid]})"
                    )
                else:
                    all_check_ids[full_cid] = file_label

                for fid in check.get("finding_ids", []):
                    if isinstance(fid, str) and fid not in all_finding_ids:
                        errors.append(
                            f"{file_label}.{full_cid}: references finding '{fid}' "
                            "which does not exist in any specialist file"
                        )

        # --- Validate top-level checks ---
        for check in data.get("checks", []):
            if not isinstance(check, dict):
                continue
            cid = check.get("check_id", "<?>")
            for fid in check.get("finding_ids", []):
                if isinstance(fid, str) and fid not in all_finding_ids:
                    errors.append(
                        f"{file_label}.checks.{cid}: references finding '{fid}' "
                        "which does not exist in any specialist file"
                    )

    # --- Cross-dimensional consistency ---
    # Check that all functional groups have at least one assessment from each required dimension
    if functional_groups:
        dimension_assessments: dict[str, set[str]] = {}
        for dim in ("requirements", "design-and-logic", "architecture", "tests"):
            dimension_assessments[dim] = set()
            for finding_file in sorted(findings_dir.iterdir(), key=lambda f: f.name.lower()):
                if finding_file.suffix.lower() != ".json":
                    continue
                try:
                    data = read_object(finding_file)
                except (OSError, json.JSONDecodeError, CrossRefError):
                    continue
                if data.get("review_dimension") == dim:
                    for asm in data.get("assessments", []):
                        if isinstance(asm, dict) and isinstance(asm.get("functional_group_id"), str):
                            dimension_assessments[dim].add(asm["functional_group_id"])

        for gid in functional_groups:
            for dim in ("requirements", "design-and-logic", "architecture"):
                if gid not in dimension_assessments[dim]:
                    errors.append(
                        f"Functional group '{gid}' has no assessment from '{dim}' dimension"
                    )

    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, help="Evidence package directory")
    args = parser.parse_args(argv)

    evidence_root = Path(args.evidence).expanduser().resolve()
    if not evidence_root.is_dir():
        print(f"ERROR: {evidence_root} is not a directory")
        return 2

    errors = validate_cross_references(evidence_root)
    if errors:
        print(f"ERROR: {len(errors)} cross-reference violation(s):")
        for err in errors:
            print(f"  {err}")
        return 1

    print("OK: All cross-references validated successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))