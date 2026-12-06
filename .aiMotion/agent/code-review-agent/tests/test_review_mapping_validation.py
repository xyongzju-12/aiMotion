"""Validation tests for review-time Jira mapping and impacted unchanged locations."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

validator: ModuleType = importlib.import_module("validate_review_findings")

BEFORE_SHA = "a" * 40
AFTER_SHA = "b" * 40
JIRA_KEY = "MLXM1X-9716"


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def mapping(group_key: str = JIRA_KEY) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "status": "READY",
        "generated_at_utc": "2026-09-02T00:00:00Z",
        "derived_at_utc": "2026-09-02T01:00:00Z",
        "derived_by": "functional-jira-mapper",
        "repository": "LXM18H",
        "before_sha": BEFORE_SHA,
        "after_sha": AFTER_SHA,
        "derivation_stage": "BEFORE_SPECIALIST_DISPATCH",
        "source_artifacts": [
            "diff.patch",
            "changed-files.json",
            "facts/jira-requirements.json",
            "jira-requirements/",
        ],
        "allowed_jira_keys": [JIRA_KEY],
        "derivation_rules": ["Map only with explicit evidence."],
        "groups": [
            {
                "functional_group": {
                    "id": "FG-CONTROL",
                    "name": "Control behavior",
                    "description": "Changes the control calculation.",
                },
                "mapping_status": "MAPPED",
                "code_scope": {
                    "files": ["src/control.cpp"],
                    "symbols": ["Control::Run"],
                    "logic_summary": "Updates the calculation.",
                    "evidence": [
                        {
                            "artifact": "diff.patch",
                            "locator": "src/control.cpp",
                            "detail": "The calculation changes in the diff.",
                        }
                    ],
                },
                "jira_links": [
                    {
                        "key": group_key,
                        "relationship": "IMPLEMENTS",
                        "authority": "ISSUE_FIELD",
                        "citation": {
                            "artifact": f"jira-requirements/{JIRA_KEY}.md",
                            "locator": "Description (Source Evidence)",
                            "detail": "The issue describes this calculation.",
                        },
                    }
                ],
                "rationale": "The code behavior and issue description refer to the same calculation.",
                "confidence": {
                    "level": "HIGH",
                    "basis": "Direct behavior match.",
                    "limitations": [],
                },
            }
        ],
        "file_coverage": [
            {
                "path": "src/control.cpp",
                "status": "GROUPED",
                "group_ids": ["FG-CONTROL"],
                "rationale": "Covered by the control group.",
            }
        ],
        "blocking_reasons": [],
    }


def mapping_fixture(tmp_path: Path, value: dict[str, Any]) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    evidence_root = tmp_path / "evidence"
    write_json(evidence_root / "mappings" / "functional-jira-map.json", value)
    write_json(
        evidence_root / "changed-files.json",
        {
            "files": [
                {"status": "M", "old_path": "src/control.cpp", "new_path": "src/control.cpp"}
            ]
        },
    )
    (evidence_root / "diff.patch").write_text("diff --git a/src/control.cpp b/src/control.cpp\n", encoding="utf-8")
    (evidence_root / "jira-requirements").mkdir()
    (evidence_root / "jira-requirements" / f"{JIRA_KEY}.md").write_text(
        "## Description (Source Evidence)\n",
        encoding="utf-8",
    )
    manifest = {"repository": "LXM18H", "before_sha": BEFORE_SHA, "after_sha": AFTER_SHA}
    jira_facts = {"status": "READY", "jira_keys": [JIRA_KEY]}
    return evidence_root, manifest, jira_facts


def test_ready_functional_map_validates_exact_changed_scope(tmp_path: Path) -> None:
    value = mapping()
    evidence_root, manifest, jira_facts = mapping_fixture(tmp_path, value)

    actual = validator.validate_functional_jira_map(
        evidence_root,
        manifest,
        jira_facts,
        {"src/control.cpp"},
    )

    assert actual["groups"][0]["functional_group"]["id"] == "FG-CONTROL"


def test_functional_map_rejects_jira_outside_collected_keys(tmp_path: Path) -> None:
    value = mapping("MLXM1X-9999")
    evidence_root, manifest, jira_facts = mapping_fixture(tmp_path, value)

    with pytest.raises(validator.FindingsError, match="outside the evidence package"):
        validator.validate_functional_jira_map(
            evidence_root,
            manifest,
            jira_facts,
            {"src/control.cpp"},
        )


def test_impacted_unchanged_location_requires_an_impact_chain(tmp_path: Path) -> None:
    before = tmp_path / "before"
    after = tmp_path / "after"
    (before / "src").mkdir(parents=True)
    (after / "src").mkdir(parents=True)
    (after / "src" / "caller.cpp").write_text("void Caller();\n", encoding="utf-8")
    manifest = {"before_snapshot": str(before), "after_snapshot": str(after)}
    source = tmp_path / "finding.json"

    with pytest.raises(validator.FindingsError, match="impact_chain"):
        validator.validate_location(
            {
                "location": {
                    "file": "src/caller.cpp",
                    "scope": "IMPACTED_UNCHANGED",
                }
            },
            {"src/control.cpp"},
            source,
            manifest,
        )

    validator.validate_location(
        {
            "location": {
                "file": "src/caller.cpp",
                "scope": "IMPACTED_UNCHANGED",
                "impact_chain": ["Changed Control::Run contract is consumed by Caller."],
            }
        },
        {"src/control.cpp"},
        source,
        manifest,
    )