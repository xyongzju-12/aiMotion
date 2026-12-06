#!/usr/bin/env python3
"""Validate the Code Review rule catalog, sources, regexes, and documentation."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


RULES_DIR = Path(__file__).resolve().parent
AGENT_DIR = RULES_DIR.parent
DEFAULT_REPOSITORY_ROOT = AGENT_DIR.parents[2]
DEFAULT_CATALOG = RULES_DIR / "rule-catalog.json"
SCHEMA_PATH = RULES_DIR / "rule-catalog.schema.json"

CATEGORY_CONTRACT = {
    "MODULARITY": ("MOD", RULES_DIR / "modularity.md"),
    "PROGRAMMING_STANDARD": ("STD", RULES_DIR / "programming-standard.md"),
    "SYNTAX_BOUNDARY": ("SYN", RULES_DIR / "syntax-boundaries.md"),
}
LEVELS = {"MUST", "SHOULD"}
MODES = {"TOOL", "CANDIDATE_SCAN", "REVIEW"}
RULE_ID_PATTERN = re.compile(r"^(MOD|STD|SYN)-[0-9]{3}$")


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def validate_relative_source(value: str) -> bool:
    path = PurePosixPath(value)
    return bool(value) and not path.is_absolute() and ".." not in path.parts and "\\" not in value


def validate_catalog(catalog_path: Path, repository_root: Path) -> list[str]:
    errors: list[str] = []
    try:
        catalog = read_json(catalog_path)
    except (OSError, json.JSONDecodeError) as error:
        return [f"cannot read catalog {catalog_path}: {error}"]
    try:
        schema = read_json(SCHEMA_PATH)
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"cannot read catalog schema {SCHEMA_PATH}: {error}")
        schema = None
    if not isinstance(schema, dict) or schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        errors.append("rule-catalog.schema.json is not the expected draft 2020-12 schema")

    if not isinstance(catalog, dict):
        return errors + ["catalog root must be an object"]
    if catalog.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    if not isinstance(catalog.get("catalog_id"), str) or not catalog["catalog_id"].strip():
        errors.append("catalog_id must be a non-blank string")
    policy = catalog.get("result_policy")
    if not isinstance(policy, dict):
        errors.append("result_policy must be an object")
    else:
        for key in ("candidate_scan_is_proof", "not_run_is_pass", "severity_from_rule_level_only"):
            if policy.get(key) is not False:
                errors.append(f"result_policy.{key} must be false")
        allowed = policy.get("allowed")
        if not isinstance(allowed, list) or "NOT_RUN" not in allowed or "NO_CANDIDATE" not in allowed:
            errors.append("result_policy.allowed must include NOT_RUN and NO_CANDIDATE")

    rules = catalog.get("rules")
    if not isinstance(rules, list) or not rules:
        return errors + ["rules must be a non-empty array"]

    documents: dict[str, str] = {}
    for category, (_prefix, document) in CATEGORY_CONTRACT.items():
        try:
            documents[category] = document.read_text(encoding="utf-8")
        except OSError as error:
            errors.append(f"cannot read category document {document}: {error}")
            documents[category] = ""

    seen: set[str] = set()
    for index, rule in enumerate(rules):
        label = f"rules[{index}]"
        if not isinstance(rule, dict):
            errors.append(f"{label} must be an object")
            continue
        required = {
            "id", "category", "level", "title", "applicability",
            "verification", "evidence_required", "source_refs",
        }
        missing = sorted(required - set(rule))
        unexpected = sorted(set(rule) - required)
        if missing:
            errors.append(f"{label} missing fields: {', '.join(missing)}")
        if unexpected:
            errors.append(f"{label} has unexpected fields: {', '.join(unexpected)}")

        rule_id = rule.get("id")
        category = rule.get("category")
        if not isinstance(rule_id, str) or not RULE_ID_PATTERN.fullmatch(rule_id):
            errors.append(f"{label}.id must match MOD|STD|SYN-NNN")
            continue
        if rule_id in seen:
            errors.append(f"duplicate rule id: {rule_id}")
        seen.add(rule_id)
        category_contract = CATEGORY_CONTRACT.get(category)
        if category_contract is None:
            errors.append(f"{rule_id}.category is invalid: {category!r}")
        else:
            prefix, _document = category_contract
            if not rule_id.startswith(prefix + "-"):
                errors.append(f"{rule_id} does not match category prefix {prefix}")
            if rule_id not in documents[category]:
                errors.append(f"{rule_id} is not documented in {category_contract[1].name}")
        if rule.get("level") not in LEVELS:
            errors.append(f"{rule_id}.level must be MUST or SHOULD")
        if not isinstance(rule.get("title"), str) or not rule["title"].strip():
            errors.append(f"{rule_id}.title must be non-blank")
        for field in ("applicability", "evidence_required", "source_refs"):
            value = rule.get(field)
            if not isinstance(value, list) or not value or any(not isinstance(item, str) or not item.strip() for item in value):
                errors.append(f"{rule_id}.{field} must be a non-empty string array")

        verification = rule.get("verification")
        if not isinstance(verification, dict):
            errors.append(f"{rule_id}.verification must be an object")
        else:
            allowed_fields = {"mode", "procedure", "command", "patterns"}
            extra = sorted(set(verification) - allowed_fields)
            if extra:
                errors.append(f"{rule_id}.verification has unexpected fields: {', '.join(extra)}")
            mode = verification.get("mode")
            if mode not in MODES:
                errors.append(f"{rule_id}.verification.mode is invalid")
            if not isinstance(verification.get("procedure"), str) or not verification["procedure"].strip():
                errors.append(f"{rule_id}.verification.procedure must be non-blank")
            patterns = verification.get("patterns")
            if mode == "CANDIDATE_SCAN" and (not isinstance(patterns, list) or not patterns):
                errors.append(f"{rule_id} CANDIDATE_SCAN requires patterns")
            if patterns is not None:
                if not isinstance(patterns, list) or any(not isinstance(item, str) or not item for item in patterns):
                    errors.append(f"{rule_id}.verification.patterns must be a non-empty string array")
                else:
                    for pattern in patterns:
                        try:
                            re.compile(pattern)
                        except re.error as error:
                            errors.append(f"{rule_id} invalid regex {pattern!r}: {error}")

        refs = rule.get("source_refs")
        if isinstance(refs, list):
            for source_ref in refs:
                if not isinstance(source_ref, str) or not validate_relative_source(source_ref):
                    errors.append(f"{rule_id} has unsafe source_ref: {source_ref!r}")
                    continue
                if not (repository_root / PurePosixPath(source_ref)).is_file():
                    errors.append(f"{rule_id} source_ref does not exist: {source_ref}")
    return errors


def atomic_write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=path.name + ".", suffix=".tmp", delete=False,
        ) as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            temporary = Path(handle.name)
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default=str(DEFAULT_CATALOG), help="rule catalog JSON")
    parser.add_argument("--repository-root", default=str(DEFAULT_REPOSITORY_ROOT), help="root used to resolve source_refs")
    parser.add_argument("--json", dest="json_path", help="write UTF-8 JSON validation evidence")
    parser.add_argument("--quiet", action="store_true", help="suppress the human-readable report")
    return parser.parse_args(list(argv))


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        catalog_path = Path(args.catalog).expanduser().resolve()
        repository_root = Path(args.repository_root).expanduser().resolve()
        errors = validate_catalog(catalog_path, repository_root)
        report = {
            "schema": "code-review-rule-catalog-validation/1.0",
            "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "catalog": str(catalog_path),
            "repository_root": str(repository_root),
            "verdict": "BLOCK" if errors else "PASS",
            "errors": errors,
        }
        if args.json_path:
            output = Path(args.json_path).expanduser().resolve()
            if output == catalog_path or output == SCHEMA_PATH.resolve():
                raise ValueError("--json must not overwrite the catalog or schema")
            atomic_write_json(output, report)
        if not args.quiet:
            try:
                sys.stdout.reconfigure(encoding="utf-8")
            except (AttributeError, OSError):
                pass
            print(f"Code Review rule catalog - verdict: {report['verdict']}")
            print(f"Catalog: {catalog_path}")
            if errors:
                for error in errors:
                    print(f"[FAIL] {error}")
            else:
                print("[OK] IDs, fields, regexes, source references, and documentation are valid")
        return 2 if errors else 0
    except Exception as error:
        print(f"SCRIPT ERROR: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())