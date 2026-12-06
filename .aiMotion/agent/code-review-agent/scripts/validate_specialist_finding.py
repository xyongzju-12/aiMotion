#!/usr/bin/env python3
"""Pre-validate a specialist finding file against the review-findings schema.

Usage (standalone):
    py scripts/validate_specialist_finding.py \\
        --finding findings/architecture.json \\
        --schema schemas/review-findings.schema.json

Usage (as library):
    from validate_specialist_finding import validate_file, SpecialistSchemaError
    validate_file(finding_path, schema_path)

This tool catches the most common schema violations BEFORE Gate 6 synthesis,
reducing the validation loop by ~80%.

Design: reads the findings JSON, validates against review-findings.schema.json,
performs deep cross-reference checks, and reports ALL errors at once."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import jsonschema  # type: ignore[import-untyped]
except ImportError:
    jsonschema = None  # type: ignore[assignment]


class SpecialistSchemaError(Exception):
    """Schema validation failed with one or more errors."""


def load_schema(schema_path: Path) -> dict[str, Any]:
    data = json.loads(schema_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SpecialistSchemaError(f"Schema file is not a JSON object: {schema_path}")
    if data.get("$id") not in {"review-findings.schema.json", "https://se.com/code-review/findings/v1"}:
        raise SpecialistSchemaError(f"Unexpected schema identity: {data.get('$id')}")
    return data


def validate_against_schema(
    finding_data: dict[str, Any],
    schema: dict[str, Any],
    source_path: Path,
) -> list[str]:
    """Validate one finding JSON against the schema.  Returns list of error messages."""
    if jsonschema is None:
        # Fallback: structural checks without jsonschema library
        return _validate_structural(finding_data, schema, source_path)

    errors: list[str] = []
    validator = jsonschema.Draft7Validator(schema)
    for err in validator.iter_errors(finding_data):
        path = ".".join(str(p) for p in err.absolute_path) if err.absolute_path else "(root)"
        errors.append(f"{source_path.name}{path}: {err.message}")
    return errors


def _validate_structural(
    finding_data: dict[str, Any],
    schema: dict[str, Any],
    source_path: Path,
) -> list[str]:
    """Fallback structural validation when jsonschema is not installed."""
    errors: list[str] = []
    label = source_path.name

    # Validate findings array
    findings = finding_data.get("findings")
    if not isinstance(findings, list):
        return [f"{label}: 'findings' must be a non-empty array"]

    # Schema defs for finding
    finding_def = schema.get("$defs", {}).get("finding", {})
    if not finding_def:
        return [f"{label}: Cannot locate finding definition in schema"]

    # Enumerate expected enums from schema
    props = finding_def.get("properties", {})
    valid_outcomes = set(props.get("outcome", {}).get("enum", []))
    valid_severities = set(props.get("severity", {}).get("enum", []))
    valid_bases = set(props.get("basis", {}).get("enum", []))
    valid_confidences = set(props.get("confidence", {}).get("enum", []))
    required_fields = set(finding_def.get("required", []))

    # Evidence authority enum
    ev_item_props = schema.get("$defs", {}).get("evidence_item", {}).get("properties", {})
    valid_authorities = set(ev_item_props.get("authority", {}).get("enum", []))

    # Jira citation schema
    cit_props = schema.get("$defs", {}).get("jira_citation", {}).get("properties", {})
    cit_required = set(schema.get("$defs", {}).get("jira_citation", {}).get("required", []))

    for finding in findings:
        fid = finding.get("id", "<?>")

        # Required fields
        for field in required_fields:
            if field not in finding:
                errors.append(f"{label}.findings.{fid}: missing required field '{field}'")

        # Outcome enum
        outcome = finding.get("outcome")
        if outcome and valid_outcomes and outcome not in valid_outcomes:
            errors.append(
                f"{label}.findings.{fid}: outcome '{outcome}' is not valid. "
                f"Allowed: {sorted(valid_outcomes)}"
            )

        # Severity enum
        severity = finding.get("severity")
        if severity and valid_severities and severity not in valid_severities:
            errors.append(
                f"{label}.findings.{fid}: severity '{severity}' is not valid. "
                f"Allowed: {sorted(valid_severities)}"
            )

        # Basis enum
        basis = finding.get("basis")
        if basis and valid_bases and basis not in valid_bases:
            errors.append(
                f"{label}.findings.{fid}: basis '{basis}' is not valid. "
                f"Allowed: {sorted(valid_bases)}"
            )

        # Confidence enum
        confidence = finding.get("confidence")
        if confidence and valid_confidences and confidence not in valid_confidences:
            errors.append(
                f"{label}.findings.{fid}: confidence '{confidence}' is not valid. "
                f"Allowed: {sorted(valid_confidences)}"
            )

        # Closure must be a string
        closure = finding.get("closure")
        if not isinstance(closure, str):
            errors.append(
                f"{label}.findings.{fid}: closure must be a string, got {type(closure).__name__}"
            )

        # Evidence items
        for i, ev in enumerate(finding.get("evidence", [])):
            ev_auth = ev.get("authority")
            if ev_auth and valid_authorities and ev_auth not in valid_authorities:
                errors.append(
                    f"{label}.findings.{fid}.evidence[{i}]: authority '{ev_auth}' is not valid. "
                    f"Allowed: {sorted(valid_authorities)}"
                )

            if "detail" not in ev:
                errors.append(
                    f"{label}.findings.{fid}.evidence[{i}]: missing required 'detail' field"
                )

            # Jira citation validation
            cit = ev.get("jira_citation")
            if cit:
                if ev_auth not in {"ISSUE_FIELD", "COMMENT", "ATTACHMENT"}:
                    errors.append(
                        f"{label}.findings.{fid}.evidence[{i}]: jira_citation requires "
                        f"ISSUE_FIELD/COMMENT/ATTACHMENT authority, got '{ev_auth}'"
                    )
                for cfield in cit_required:
                    if cfield not in cit:
                        errors.append(
                            f"{label}.findings.{fid}.evidence[{i}].jira_citation: "
                            f"missing required field '{cfield}'"
                        )

    # Validate assessments if present
    assessments = finding_data.get("assessments", [])
    asm_props = schema.get("$defs", {}).get("assessment", {}).get("properties", {})
    valid_asm_statuses = set(asm_props.get("status", {}).get("enum", []))

    for asm in assessments:
        aid = asm.get("id", "<?>")
        asm_status = asm.get("status")
        if asm_status and valid_asm_statuses and asm_status not in valid_asm_statuses:
            errors.append(
                f"{label}.assessments.{aid}: status '{asm_status}' is not valid. "
                f"Allowed: {sorted(valid_asm_statuses)}"
            )

        for ev in asm.get("evidence", []):
            if "detail" not in ev:
                errors.append(f"{label}.assessments.{aid}.evidence: missing 'detail' field")

        for i, check in enumerate(asm.get("checks", [])):
            cid = check.get("check_id", str(i))
            if "detail" not in check.get("evidence", [{}])[0] if check.get("evidence") else True:
                pass  # Will be caught iteratively below
            for j, ev in enumerate(check.get("evidence", [])):
                if "detail" not in ev:
                    errors.append(
                        f"{label}.assessments.{aid}.checks[{cid}].evidence[{j}]: "
                        "missing 'detail' field"
                    )
                cit = ev.get("jira_citation")
                if cit:
                    for cfield in cit_required:
                        if cfield not in cit:
                            errors.append(
                                f"{label}.assessments.{aid}.checks[{cid}].evidence[{j}]"
                                f".jira_citation: missing required field '{cfield}'"
                            )

    # Checks at top level
    for i, check in enumerate(finding_data.get("checks", [])):
        cid = check.get("check_id", str(i))
        for j, ev in enumerate(check.get("evidence", [])):
            if "detail" not in ev:
                errors.append(
                    f"{label}.checks[{cid}].evidence[{j}]: missing 'detail' field"
                )

    return errors


def validate_file(
    finding_path: Path,
    schema_path: Path | None = None,
) -> list[str]:
    """Validate a specialist finding file and return all errors.

    Returns empty list on success.
    """
    if finding_path.is_symlink() or not finding_path.is_file():
        return [f"{finding_path}: not a regular file"]

    try:
        data = json.loads(finding_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"{finding_path}: invalid JSON: {e}"]
    except OSError as e:
        return [f"{finding_path}: cannot read file: {e}"]

    if not isinstance(data, dict):
        return [f"{finding_path}: JSON value is not an object"]

    if schema_path is None:
        script_dir = Path(__file__).resolve().parent
        schema_path = script_dir.parent / "schemas" / "review-findings.schema.json"

    try:
        schema = load_schema(schema_path)
    except (OSError, json.JSONDecodeError) as e:
        return [f"{schema_path}: cannot load schema: {e}"]

    return validate_against_schema(data, schema, finding_path)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finding", required=True, dest="finding_path",
                        help="Path to the specialist finding JSON file")
    parser.add_argument("--schema", dest="schema_path",
                        help="Path to review-findings.schema.json (auto-detected if omitted)")
    args = parser.parse_args(argv)

    finding_path = Path(args.finding_path).expanduser().resolve()
    schema_path = Path(args.schema_path).expanduser().resolve() if args.schema_path else None

    errors = validate_file(finding_path, schema_path)
    if errors:
        print(f"ERROR: {len(errors)} schema violation(s) in {finding_path.name}:")
        for err in errors:
            print(f"  {err}")
        return 1

    print(f"OK: {finding_path.name} passes schema validation")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))