"""Record coverage preserves all commits while excluding configured source paths."""

from test_review_records import commit, git, history, interpretation, manifest, message, records


def test_range_record_does_not_need_to_cover_ignored_followup(history):
    repo, before, first, second = history
    carrier = commit(repo, message(before, second, scope="a.c,b.c"), {"Tools/build.py": "ignored\n"})
    followup = commit(repo, "Update generated artifacts", {"ReleaseFiles/output.bin": "artifact"})
    result = records.build_review_record_coverage(manifest(repo, before, followup))
    assert result["status"] == "PASS"
    assert [item["commit_sha"] for item in result["commits"]] == [first, second, carrier, followup]
    assert result["commits"][2]["changed_paths"] == ["Tools/build.py"]
    assert result["commits"][2]["ignored_paths"] == ["Tools/build.py"]
    assert result["commits"][2]["reviewable_paths"] == []
    assert result["commits"][2]["status"] == "NOT_APPLICABLE"
    assert result["commits"][3]["uncovered_paths"] == []


def test_all_nine_ignored_entries_need_no_review_record(history):
    repo, _, _, before = history
    paths = [".aiMotion/agent.md", ".claude/settings.json", ".github/workflows/build.yml",
             ".venv/python.exe", ".vscode/settings.json", "Tools/build.py", "ReleaseFiles/fw.bin",
             "Test Report/report.md", "reference/design.md"]
    after = commit(repo, "Only excluded files", {path: "data" for path in paths})
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "NOT_APPLICABLE"
    assert result["gaps"] == []
    assert result["commits"][0]["changed_paths"] == sorted(paths)
    assert result["commits"][0]["ignored_paths"] == sorted(paths)
    assert len(result["checks"]) == 6
    assert all(item["status"] == "NOT_APPLICABLE" for item in result["checks"])


def test_mixed_commit_preserves_ignored_paths_but_only_reports_real_gap(history):
    repo, _, _, before = history
    after = commit(repo, "Mixed source and helper changes", {
        "a.c": "production\n", "tools/build.py": "helper\n", "Test Report": "report\n",
        "ToolsExtra/build.py": "included\n", "src/Tools/config.h": "included\n"})
    result = records.build_review_record_coverage(manifest(repo, before, after))
    ledger = result["commits"][0]
    assert result["status"] == "GAP"
    assert ledger["ignored_paths"] == ["Test Report", "tools/build.py"]
    assert ledger["uncovered_paths"] == ["ToolsExtra/build.py", "a.c", "src/Tools/config.h"]
    assert ledger["reviewable_paths"] == ledger["uncovered_paths"]
    assert len(ledger["changed_paths"]) == 5


def test_record_can_explicitly_declare_ignored_paths_without_invalidating_scope(history):
    repo, _, _, before = history
    code = commit(repo, "Change source with artifacts", {"a.c": "new\n", "Tools/generated.c": "generated\n"})
    after = commit(repo, message(before, code, scope="a.c,Tools/generated.c"))
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "PASS"
    assert result["commits"][0]["covered_paths"] == ["a.c"]


def test_ignored_only_record_cannot_block_included_source_review(history):
    repo, before, _, second = history
    ignored = commit(repo, "Tools change", {"Tools/build.py": "helper\n"})
    commit(repo, message(second, ignored, scope="Tools/build.py", result="FAIL"))
    after = commit(repo, message(before, second, scope="a.c,b.c"))
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "PASS"
    assert result["records"][0]["scope_status"] == "NOT_APPLICABLE"
    assert result["gaps"] == []


def test_reverted_source_changes_still_need_per_commit_record(history):
    repo, _, _, before = history
    original = (repo / "a.c").read_text(encoding="utf-8")
    changed = commit(repo, "Temporary source change", {"a.c": "temporary\n"})
    after = commit(repo, "Restore source", {"a.c": original, "Tools/result": "ignored"})
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "GAP"
    assert [item["commit_sha"] for item in result["commits"]] == [changed, after]
    assert all(item["uncovered_paths"] == ["a.c"] for item in result["commits"])


def test_rename_out_of_ignored_directory_requires_new_path_coverage(history):
    repo, _, _, _ = history
    before = commit(repo, "Helper baseline", {"Tools/module.c": "int module;\n"})
    (repo / "src").mkdir()
    git(repo, "mv", "Tools/module.c", "src/module.c")
    after = commit(repo, "Move helper into product")
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "GAP"
    assert result["commits"][0]["ignored_paths"] == ["Tools/module.c"]
    assert result["commits"][0]["uncovered_paths"] == ["src/module.c"]


def test_active_review_directory_ignore_file_is_used(history, tmp_path):
    repo, before, _, after = history
    root = tmp_path / "source-review"
    root.mkdir()
    (root / "review-ignore.txt").write_text("a.c\nb.c\n", encoding="utf-8")
    identity = {**manifest(repo, before, after), "review_root": str(root)}
    result = records.build_review_record_coverage(identity)
    assert result["status"] == "NOT_APPLICABLE"
    assert result["ignore_entries"] == ["a.c", "b.c"]


def test_explicit_empty_policy_does_not_exempt_default_directories(history):
    repo, _, _, before = history
    after = commit(repo, "Tools change", {"Tools/build.py": "helper\n"})
    result = records.build_review_record_coverage(manifest(repo, before, after), ignore_entries=[])
    assert result["status"] == "GAP"
    assert result["commits"][0]["uncovered_paths"] == ["Tools/build.py"]


def test_ignored_path_declaration_still_must_exist_in_recorded_range(history):
    repo, before, _, second = history
    after = commit(repo, message(before, second, scope="Tools/invented.c", result="FAIL"))
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] != "PASS"
    assert result["records"][0]["valid"] is False
    assert "scope_status" not in result["records"][0]


def test_reconciliation_needs_only_included_paths_from_historical_scope(history):
    repo, before, _, _ = history
    changed = commit(repo, "Add helper", {"Tools/build.py": "helper\n"})
    rejected = commit(repo, message(before, changed, result="FAIL"))
    fixed = commit(repo, "Correct source", {"a.c": "corrected\n"})
    quote = f"Resolved historical review {rejected}: verified corrections within the included source scope."
    carrier = commit(repo, message(before, fixed, scope="a.c,b.c") + "\n\n" + quote)
    semantic = interpretation(repo, before, carrier, carrier, fixed)
    semantic["records"][0].update(covered_paths=["a.c", "b.c"], resolved_record_shas=[rejected], closure_quote=quote)
    result = records.build_review_record_coverage(manifest(repo, before, carrier), semantic)
    assert result["status"] == "PASS"
    assert result["records"][0]["resolved_by"] == result["records"][1]["id"]


def test_uncertain_interpretation_cannot_hide_an_adverse_record_as_ignored(history):
    repo, before, _, second = history
    tools_change = commit(repo, "Tools change", {"Tools/build.py": "helper\n"})
    adverse = commit(repo, "Code Review: FAIL; earlier result is withdrawn")
    after = commit(repo, message(before, second, scope="a.c,b.c"))
    semantic = interpretation(repo, before, after, adverse, tools_change)
    semantic["records"][0].update(covered_paths=["Tools/build.py"], verification_status="UNKNOWN")
    result = records.build_review_record_coverage(manifest(repo, before, after), semantic)
    assert result["status"] == "UNKNOWN"
    interpreted = next(item for item in result["records"] if item["record_commit_sha"] == adverse)
    assert "scope_status" not in interpreted


def test_superset_record_applicability_uses_only_current_range_intersection(history):
    repo, historical_before, _, before = history
    ignored = commit(repo, "Update helper", {"Tools/build.py": "helper\n"})
    current = commit(repo, "Current source change", {"a.c": "current implementation\n"})
    old_review = commit(repo, message(historical_before, ignored, result="FAIL"))
    after = commit(repo, message(before, current, scope="a.c"))
    result = records.build_review_record_coverage(manifest(repo, before, after))
    assert result["status"] == "PASS"
    old_record = next(item for item in result["records"] if item["record_commit_sha"] == old_review)
    assert old_record["valid"] is True
    assert old_record["scope_status"] == "NOT_APPLICABLE"
    assert result["commits"][1]["covered_paths"] == ["a.c"]
