"""Contract tests for the deterministic Code Review rule catalog."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path


AGENT_DIR = Path(__file__).resolve().parents[1]
RULES_DIR = AGENT_DIR / "rules"
SPEC = importlib.util.spec_from_file_location(
    "validate_rule_catalog", RULES_DIR / "validate_rule_catalog.py"
)
assert SPEC is not None and SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)

SCRIPT_DIR = AGENT_DIR / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
import create_review_evidence as evidence


def test_rule_catalog_is_valid_against_repository_sources() -> None:
    # Standalone tooling checkouts do not include the product's .github policies.
    # An explicit integration-test root verifies actual sources without copying,
    # inventing or skipping those mandatory upstream requirements.
    repository_root = Path(os.environ.get("CODE_REVIEW_TEST_SOURCE_ROOT", str(AGENT_DIR.parents[2])))

    errors = validator.validate_catalog(RULES_DIR / "rule-catalog.json", repository_root)

    assert errors == []


def test_rule_ids_are_unique_and_all_categories_are_present() -> None:
    catalog = json.loads((RULES_DIR / "rule-catalog.json").read_text(encoding="utf-8"))
    rules = catalog["rules"]
    ids = [rule["id"] for rule in rules]

    assert len(ids) == len(set(ids))
    assert {rule["category"] for rule in rules} == {
        "MODULARITY", "PROGRAMMING_STANDARD", "SYNTAX_BOUNDARY"
    }
    assert catalog["result_policy"]["candidate_scan_is_proof"] is False
    assert catalog["result_policy"]["not_run_is_pass"] is False


def test_candidate_scans_always_declare_regex_patterns() -> None:
    catalog = json.loads((RULES_DIR / "rule-catalog.json").read_text(encoding="utf-8"))

    candidates = [
        rule for rule in catalog["rules"]
        if rule["verification"]["mode"] == "CANDIDATE_SCAN"
    ]

    assert candidates
    assert all(rule["verification"].get("patterns") for rule in candidates)


def test_standards_facts_embed_catalog_and_keep_scan_non_authoritative(tmp_path: Path) -> None:
    after = tmp_path / "after"
    after.mkdir()
    (after / ".clang-format").write_text("BasedOnStyle: Google\n", encoding="utf-8")
    patch = """diff --git a/example.cpp b/example.cpp
--- a/example.cpp
+++ b/example.cpp
@@ -0,0 +1,2 @@
+auto pointer = NULL;
+auto memory = new int;
"""

    facts = evidence.build_standards_facts(
        after,
        patch,
        [{"old_path": "example.cpp", "new_path": "example.cpp", "categories": ["source"]}],
    )

    assert facts["review_rule_catalog"]["status"] == "READY"
    assert len(facts["review_rule_catalog"]["sha256"]) == 64
    hits = {item["rule_id"]: item for item in facts["candidate_rule_hits"]}
    assert hits["STD-005"]["status"] == "CANDIDATE_FOUND"
    assert hits["SYN-003"]["status"] == "CANDIDATE_FOUND"
    assert all(item["status"] != "PASS" for item in facts["candidate_rule_hits"])
