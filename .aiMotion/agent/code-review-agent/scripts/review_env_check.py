#!/usr/bin/env python3
"""Check that a distributed Code Review Agent installation is ready to use."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable

from create_review_snapshot import SnapshotError, absolute_path, validate_review_layout


SCRIPT_DIR = Path(__file__).resolve().parent
AGENT_DIR = SCRIPT_DIR.parent
AIMOTION_DIR = AGENT_DIR.parents[1]
REPOSITORY_ROOT = AIMOTION_DIR.parent
DEFAULT_CONFIG_PATH = AGENT_DIR / "config" / "repositories.json"
CONFIG_ENV_VAR = "CODE_REVIEW_REPOSITORIES_CONFIG"

PASS, WARN, FAIL, INFO = "PASS", "WARN", "FAIL", "INFO"

AGENT_REQUIRED = (
    "README.md",
    "code-review-agent.agent.md",
    "config/repositories.json",
    "references/team-onboarding.md",
    "references/review-checklist.md",
    "references/review-ignore.txt",
    "rules/README.md",
    "rules/modularity.md",
    "rules/programming-standard.md",
    "rules/syntax-boundaries.md",
    "rules/rule-catalog.json",
    "rules/rule-catalog.schema.json",
    "rules/validate_rule_catalog.py",
    "scripts/review_env_check.py",
    "scripts/create_review_snapshot.py",
    "scripts/extract_commit_jira_refs.py",
    "scripts/collect_jira_requirements.py",
    "scripts/create_review_evidence.py",
    "scripts/validate_review_findings.py",
    "scripts/review_records.py",
    "scripts/review_scope.py",
    "schemas/review-record-interpretation.schema.json",
    "schemas/review-input.schema.json",
    "schemas/jira-source-export.schema.json",
    "schemas/review-evidence.schema.json",
    "schemas/functional-jira-map.schema.json",
    "schemas/review-findings.schema.json",
    "schemas/review-synthesis.schema.json",
)

REVIEW_PROMPTS = (
    "review-functional-jira-mapping.prompt.md",
    "review-requirements.prompt.md",
    "review-design-and-logic.prompt.md",
    "review-architecture.prompt.md",
    "review-standards.prompt.md",
    "review-tests.prompt.md",
    "review-safety-routing.prompt.md",
)

JIRA_REQUIRED = (
    "SKILL.md",
    "scripts/jira_env_check.py",
    "scripts/windows_credential_store.py",
    "scripts/jira_credential.py",
    "scripts/jira_mcp_launcher.py",
    "scripts/collect_review_with_pat.py",
    "scripts/setup_mcp.py",
    "scripts/jira_query.py",
    "references/jira-rest-api.md",
    "references/troubleshooting.md",
)


def check(check_id: str, title: str, status: str, detail: str, action: str | None = None) -> dict[str, Any]:
    return {
        "id": check_id,
        "title": title,
        "status": status,
        "detail": detail,
        "action": action,
    }


def command_version(command: str) -> tuple[str | None, str | None]:
    executable = shutil.which(command)
    if not executable:
        return None, None
    try:
        result = subprocess.run(
            [executable, "--version"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        lines = result.stdout.strip().splitlines()
        version = lines[0][:160] if lines else None
    except (OSError, subprocess.SubprocessError):
        version = None
    return executable, version


def check_toolchain() -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    version = sys.version_info
    detail = f"{version.major}.{version.minor}.{version.micro} at {sys.executable}"
    if (version.major, version.minor) >= (3, 11):
        checks.append(check("python.version", "Python >= 3.11", PASS, detail))
    else:
        checks.append(check(
            "python.version",
            "Python >= 3.11",
            FAIL,
            detail,
            "Install Python 3.11+ and rerun this command from a new terminal",
        ))

    for command, required, title, action in (
        ("git", True, "Git CLI", "Install Git for Windows and open a new terminal"),
        ("uvx", False, "uvx (Jira MCP package runner)", "winget install --id=astral-sh.uv -e"),
        ("curl", False, "curl (Jira diagnostics)", "Install cURL or enable the Windows inbox curl.exe"),
    ):
        executable, command_detail = command_version(command)
        if executable:
            checks.append(check(
                f"tool.{command}", title, PASS,
                f"{executable}" + (f" | {command_detail}" if command_detail else ""),
            ))
        else:
            checks.append(check(
                f"tool.{command}", title, FAIL if required else WARN,
                f"'{command}' was not found on PATH", action,
            ))
    return checks


def missing_files(root: Path, relative_paths: Iterable[str]) -> list[str]:
    return [relative for relative in relative_paths if not (root / relative).is_file()]


def check_distribution(aimotion_dir: Path = AIMOTION_DIR) -> list[dict[str, Any]]:
    agent_dir = aimotion_dir / "agent" / "code-review-agent"
    jira_dir = aimotion_dir / "skill" / "Jira_mcp"
    evidence_skill = aimotion_dir / "skill" / "code-review-evidence" / "SKILL.md"
    checks: list[dict[str, Any]] = []

    missing_agent = missing_files(agent_dir, AGENT_REQUIRED)
    checks.append(check(
        "distribution.agent",
        "Code Review Agent package is complete",
        FAIL if missing_agent else PASS,
        "missing: " + ", ".join(missing_agent) if missing_agent else f"{len(AGENT_REQUIRED)} required files present",
        "Re-copy the complete .aiMotion/agent/code-review-agent directory" if missing_agent else None,
    ))

    missing_prompts = missing_files(aimotion_dir / "prompt", REVIEW_PROMPTS)
    checks.append(check(
        "distribution.review_prompts",
        "Review specialist and mapping prompts are co-installed",
        FAIL if missing_prompts else PASS,
        "missing: " + ", ".join(missing_prompts) if missing_prompts else f"{len(REVIEW_PROMPTS)} required prompts present",
        "Copy the Review prompts under .aiMotion/prompt" if missing_prompts else None,
    ))

    missing_jira = missing_files(jira_dir, JIRA_REQUIRED)
    checks.append(check(
        "distribution.jira_skill",
        "Jira MCP Skill is co-installed",
        FAIL if missing_jira else PASS,
        "missing: " + ", ".join(missing_jira) if missing_jira else f"{len(JIRA_REQUIRED)} required files present",
        "Copy .aiMotion/skill/Jira_mcp beside the Agent; do not publish the Agent alone" if missing_jira else None,
    ))

    checks.append(check(
        "distribution.evidence_skill",
        "Code Review Evidence Skill is co-installed",
        PASS if evidence_skill.is_file() else FAIL,
        str(evidence_skill) if evidence_skill.is_file() else "SKILL.md is missing",
        "Copy .aiMotion/skill/code-review-evidence beside the Agent" if not evidence_skill.is_file() else None,
    ))
    return checks


def check_rule_catalog(repository_root: Path = REPOSITORY_ROOT) -> dict[str, Any]:
    validator = AGENT_DIR / "rules" / "validate_rule_catalog.py"
    if not validator.is_file():
        return check(
            "rules.catalog", "Review rule catalog is valid", FAIL,
            f"validator is missing: {validator}",
            "Re-copy the complete rules directory",
        )
    try:
        result = subprocess.run(
            [sys.executable, str(validator), "--repository-root", str(repository_root), "--quiet"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return check(
            "rules.catalog", "Review rule catalog is valid", FAIL, str(error),
            f"Run manually: py {validator}",
        )
    if result.returncode == 0:
        return check(
            "rules.catalog", "Review rule catalog is valid", PASS,
            "IDs, fields, regexes, sources, and category documents are consistent",
        )
    return check(
        "rules.catalog", "Review rule catalog is valid", FAIL,
        f"validator exited {result.returncode}",
        f"Run for details: py {validator}",
    )


def normalize_path(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def git_top_level(repository_path: Path) -> tuple[Path | None, str | None]:
    try:
        result = subprocess.run(
            ["git", "-C", str(repository_path), "rev-parse", "--show-toplevel"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError) as error:
        return None, str(error)
    if result.returncode != 0:
        return None, result.stdout.strip() or f"git exited {result.returncode}"
    return Path(result.stdout.strip()).resolve(), None


def check_repository_config(config_path: Path, repository_name: str | None) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    try:
        with config_path.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError) as error:
        return [check(
            "config.readable", "Repository mapping is readable", FAIL, str(error),
            "Create a valid mapping file or pass --config <path>",
        )]

    repositories = data.get("repositories") if isinstance(data, dict) else None
    if not isinstance(repositories, dict) or not repositories:
        return [check(
            "config.readable", "Repository mapping is readable", FAIL,
            "top-level 'repositories' must be a non-empty object",
            "Use config/repositories.json as the template",
        )]

    checks.append(check(
        "config.readable", "Repository mapping is readable", PASS,
        f"{config_path} | {len(repositories)} mapping(s)",
    ))
    selected = [repository_name] if repository_name else sorted(repositories)
    for name in selected:
        entry = repositories.get(name)
        prefix = f"repository.{name}"
        if not isinstance(entry, dict):
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL, "mapping not found",
                f"Add '{name}' to {config_path}",
            ))
            continue
        missing = [key for key in ("repository_path", "review_root", "remote") if not isinstance(entry.get(key), str) or not entry[key].strip()]
        if missing:
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL,
                "missing non-blank values: " + ", ".join(missing),
                f"Fix {config_path}",
            ))
            continue

        source = absolute_path(entry["repository_path"])
        review_root = absolute_path(entry["review_root"])
        try:
            validate_review_layout(source, review_root)
        except SnapshotError as error:
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL, str(error),
                "Use the exact sibling <source-directory-name>-review without links or junctions",
            ))
            continue
        if not source.is_dir():
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL,
                f"source directory does not exist: {source}",
                "Create a personal mapping file and pass --config <path>",
            ))
            continue
        top_level, error = git_top_level(source)
        if error or top_level is None or normalize_path(top_level) != normalize_path(source):
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL,
                error or f"Git top-level is {top_level}, expected {source}",
                "Point repository_path at the Git worktree top-level",
            ))
            continue
        if normalize_path(source) == normalize_path(review_root) or is_within(review_root, source):
            checks.append(check(
                prefix, f"Repository mapping '{name}'", FAIL,
                f"review_root must be outside the source worktree: {review_root}",
                "Choose a sibling review directory",
            ))
            continue
        checks.append(check(
            prefix, f"Repository mapping '{name}'", PASS,
            f"source={source}; review_root={review_root}; remote={entry['remote']}",
        ))
    return checks


def configured_repository_root(config_path: Path, repository_name: str | None) -> Path | None:
    """Return the unambiguous product root for rule-source and MCP checks."""
    try:
        with config_path.open("r", encoding="utf-8-sig") as handle:
            data = json.load(handle)
        repositories = data.get("repositories") if isinstance(data, dict) else None
        if not isinstance(repositories, dict):
            return None
        if repository_name:
            entry = repositories.get(repository_name)
        elif len(repositories) == 1:
            entry = next(iter(repositories.values()))
        else:
            return None
        value = entry.get("repository_path") if isinstance(entry, dict) else None
        if not isinstance(value, str) or not value.strip():
            return None
        path = Path(os.path.expandvars(value)).expanduser().resolve()
        return path if path.is_dir() else None
    except (OSError, json.JSONDecodeError):
        return None


def run_jira_check(repository_root: Path, deep: bool) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    script = AIMOTION_DIR / "skill" / "Jira_mcp" / "scripts" / "jira_env_check.py"
    if not script.is_file():
        return None, check(
            "jira.environment", "Jira environment", FAIL, f"checker is missing: {script}",
            "Install the complete Jira_mcp Skill",
        )
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix="review-jira-env-", suffix=".json", delete=False) as handle:
            temporary_path = Path(handle.name)
        command = [sys.executable, str(script), "--repo", str(repository_root), "--json", str(temporary_path), "--quiet"]
        if deep:
            command.append("--deep")
        result = subprocess.run(
            command,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=420 if deep else 90,
        )
        with temporary_path.open("r", encoding="utf-8") as handle:
            report = json.load(handle)
        verdict = report.get("verdict")
        status = FAIL if verdict == "BLOCK" else (WARN if verdict == "WARN" else PASS)
        return report, check(
            "jira.environment", "Jira environment", status,
            f"Jira checker verdict={verdict}; exit={result.returncode}",
            "Review the nested jira_report checks and apply their actions" if status != PASS else None,
        )
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        return None, check(
            "jira.environment", "Jira environment", FAIL, str(error),
            f"Run manually: py {script}",
        )
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def make_report(args: argparse.Namespace) -> dict[str, Any]:
    config_path = Path(args.config).expanduser().resolve()
    source_root = configured_repository_root(config_path, args.repository) or REPOSITORY_ROOT
    checks = check_toolchain()
    checks.extend(check_distribution())
    checks.append(check_rule_catalog(source_root))
    checks.extend(check_repository_config(config_path, args.repository))
    jira_report = None
    if args.jira or args.deep:
        jira_report, jira_summary = run_jira_check(source_root, args.deep)
        checks.append(jira_summary)
    else:
        checks.append(check(
            "jira.environment", "Jira live environment", INFO,
            "not requested (offline distribution check only)",
            "Rerun with --jira; add --deep to verify the pinned MCP package",
        ))

    blocking = [item["id"] for item in checks if item["status"] == FAIL]
    warnings = [item["id"] for item in checks if item["status"] == WARN]
    verdict = "BLOCK" if blocking else ("WARN" if warnings else "PASS")
    return {
        "schema": "code-review-env-check/1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "profile": "jira-deep" if args.deep else ("jira" if args.jira else "offline"),
        "agent_dir": str(AGENT_DIR),
        "config": str(config_path),
        "repository": args.repository,
        "verdict": verdict,
        "blocking": blocking,
        "warnings": warnings,
        "checks": checks,
        "jira_report": jira_report,
    }


def parse_arguments(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", help="check only this configured repository (default: all)")
    parser.add_argument(
        "--config",
        default=os.environ.get(CONFIG_ENV_VAR, str(DEFAULT_CONFIG_PATH)),
        help=f"repository mapping JSON (default: bundled config or {CONFIG_ENV_VAR})",
    )
    parser.add_argument("--jira", action="store_true", help="also run live Jira/PAT/MCP configuration checks")
    parser.add_argument("--deep", action="store_true", help="with Jira checks, also run the pinned MCP package through uvx")
    parser.add_argument("--json", dest="json_path", help="write the complete UTF-8 JSON report")
    parser.add_argument("--quiet", action="store_true", help="suppress the human-readable report")
    return parser.parse_args(list(argv))


def print_report(report: dict[str, Any]) -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass
    icons = {PASS: "[OK]  ", WARN: "[WARN]", FAIL: "[FAIL]", INFO: "[info]"}
    print("=" * 78)
    print(f"Code Review environment check - {report['profile']} - verdict: {report['verdict']}")
    print("=" * 78)
    for item in report["checks"]:
        print(f"{icons[item['status']]} {item['id']:<28} {item['detail']}")
        if item["status"] in (WARN, FAIL) and item["action"]:
            print(f"        -> {item['action']}")


def atomic_write_text(output: Path, content: str) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=output.name + ".",
            suffix=".tmp",
            dir=output.parent,
            delete=False,
        ) as handle:
            handle.write(content)
            temporary = Path(handle.name)
        os.replace(temporary, output)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        report = make_report(args)
        text = json.dumps(report, ensure_ascii=False, indent=2)
        if args.json_path:
            output = Path(args.json_path).expanduser().resolve()
            if normalize_path(output) == normalize_path(Path(args.config).expanduser().resolve()):
                raise ValueError("--json must not overwrite the repository mapping file")
            atomic_write_text(output, text + "\n")
        if not args.quiet:
            print_report(report)
        return 2 if report["verdict"] == "BLOCK" else (1 if report["verdict"] == "WARN" else 0)
    except Exception as error:
        print(f"SCRIPT ERROR: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
