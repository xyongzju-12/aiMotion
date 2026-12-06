"""Tests for team distribution checks and personal repository mappings."""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType


SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

environment: ModuleType = importlib.import_module("review_env_check")
snapshot: ModuleType = importlib.import_module("create_review_snapshot")


def git(repository: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def make_repository(path: Path) -> None:
    path.mkdir()
    git(path, "init")


def write_mapping(path: Path, source: Path, review_root: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "repositories": {
                    "TEST": {
                        "repository_path": str(source),
                        "review_root": str(review_root),
                        "remote": "origin",
                    }
                },
            }
        ),
        encoding="utf-8",
    )


def status_by_id(checks: list[dict[str, object]]) -> dict[str, str]:
    return {str(item["id"]): str(item["status"]) for item in checks}


def test_distribution_blocks_partial_agent_and_jira_skill(tmp_path: Path) -> None:
    aimotion = tmp_path / ".aiMotion"
    (aimotion / "agent" / "code-review-agent").mkdir(parents=True)
    (aimotion / "skill" / "Jira_mcp").mkdir(parents=True)

    statuses = status_by_id(environment.check_distribution(aimotion))

    assert statuses["distribution.agent"] == environment.FAIL
    assert statuses["distribution.jira_skill"] == environment.FAIL
    assert statuses["distribution.evidence_skill"] == environment.FAIL
    assert statuses["distribution.review_prompts"] == environment.FAIL


def test_distribution_checks_all_review_prompts(tmp_path: Path) -> None:
    aimotion = tmp_path / ".aiMotion"
    prompts = aimotion / "prompt"
    prompts.mkdir(parents=True)
    for name in environment.REVIEW_PROMPTS:
        (prompts / name).write_text("fixture", encoding="utf-8")
    assert status_by_id(environment.check_distribution(aimotion))["distribution.review_prompts"] == environment.PASS
    (prompts / environment.REVIEW_PROMPTS[0]).unlink()
    assert status_by_id(environment.check_distribution(aimotion))["distribution.review_prompts"] == environment.FAIL


def test_repository_mapping_accepts_exact_sibling_review_root(tmp_path: Path) -> None:
    source = tmp_path / "source"
    make_repository(source)
    config = tmp_path / "repositories.json"
    write_mapping(config, source, tmp_path / "source-review")

    checks = environment.check_repository_config(config, "TEST")

    assert status_by_id(checks)["repository.TEST"] == environment.PASS
    assert snapshot.load_repository_config("TEST", config)["repository_path"] == str(source)
    assert environment.configured_repository_root(config, "TEST") == source.resolve()


def test_repository_mapping_blocks_arbitrary_external_root(tmp_path: Path) -> None:
    source = tmp_path / "source"
    make_repository(source)
    config = tmp_path / "repositories.json"
    write_mapping(config, source, tmp_path / "unrelated")
    assert status_by_id(environment.check_repository_config(config, "TEST"))["repository.TEST"] == environment.FAIL


def test_repository_mapping_blocks_review_root_inside_source(tmp_path: Path) -> None:
    source = tmp_path / "source"
    make_repository(source)
    config = tmp_path / "repositories.json"
    write_mapping(config, source, source / "review-output")

    checks = environment.check_repository_config(config, "TEST")

    assert status_by_id(checks)["repository.TEST"] == environment.FAIL
    try:
        snapshot.validate_source_repository(source, source / "review-output")
    except snapshot.SnapshotError as error:
        assert "outside" in str(error)
    else:
        raise AssertionError("review_root inside the source repository was accepted")


def test_snapshot_config_can_come_from_environment(monkeypatch, tmp_path: Path) -> None:
    config = tmp_path / "personal-repositories.json"
    monkeypatch.setenv(snapshot.CONFIG_ENV_VAR, str(config))

    args = snapshot.parse_arguments(
        ["--repository", "TEST", "--before", "main", "--after", "feature"]
    )

    assert Path(args.config) == config


def test_env_report_schema_contains_machine_actionable_ids(tmp_path: Path) -> None:
    missing_config = tmp_path / "missing.json"
    args = environment.parse_arguments(["--config", str(missing_config), "--repository", "TEST"])

    report = environment.make_report(args)

    assert report["schema"] == "code-review-env-check/1.0"
    assert report["profile"] == "offline"
    assert report["verdict"] == "BLOCK"
    assert "config.readable" in report["blocking"]
    assert report["jira_report"] is None


def test_rule_catalog_checks_selected_product_sources_without_bypassing_failures(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "source"
    make_repository(source)
    config = tmp_path / "repositories.json"
    write_mapping(config, source, tmp_path / "source-review")
    checked_roots = []
    def check_rules(root):
        checked_roots.append(root)
        return environment.check("rules.catalog", "Rule source validation", environment.FAIL, "missing rule source")
    monkeypatch.setattr(environment, "check_rule_catalog", check_rules)
    args = environment.parse_arguments(["--config", str(config), "--repository", "TEST"])
    report = environment.make_report(args)
    assert checked_roots == [source.resolve()]
    assert "rules.catalog" in report["blocking"]
    assert report["verdict"] == "BLOCK"


def test_missing_mapping_keeps_tool_root_fallback_rule_failure(tmp_path: Path, monkeypatch) -> None:
    checked_roots = []
    def check_rules(root):
        checked_roots.append(root)
        return environment.check("rules.catalog", "Rule source validation", environment.FAIL, "missing rule source")
    monkeypatch.setattr(environment, "check_rule_catalog", check_rules)
    args = environment.parse_arguments(["--config", str(tmp_path / "missing.json")])
    report = environment.make_report(args)
    assert checked_roots == [environment.REPOSITORY_ROOT]
    assert "rules.catalog" in report["blocking"]
    assert "config.readable" in report["blocking"]
