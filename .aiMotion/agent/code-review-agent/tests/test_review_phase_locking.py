"""Cross-phase identity, overwrite exclusion, and in-root Jira staging."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

from test_review_layout import review, snapshot, evidence
from test_jira_evidence_mapping_contract import issue_record, mcp_export


extractor = importlib.import_module("extract_commit_jira_refs")
collector = importlib.import_module("collect_jira_requirements")


def prepare(review):
    _source, root, args = review
    args.role = "Reviewer"
    _, metadata = snapshot.run(args)
    input_path = root / "review-input.json"
    index_path = root / "review_input" / "commit-jira-index.json"
    index = extractor.write_index(metadata, input_path, index_path)
    collected_review = collector.load_review_input(input_path)
    return root, args, metadata, index_path, index, collected_review


def test_jira_phases_keep_run_role_original_index_bytes_and_all_staging_inside_root(review, monkeypatch):
    root, _args, metadata, index_path, index, collected_review = prepare(review)
    original = index_path.read_bytes()
    assert extractor.write_index(metadata, root / "review-input.json", index_path) == index
    assert index_path.read_bytes() == original
    assert index["review_role"] == "Reviewer"
    assert index["run_id"] == metadata["run_id"]
    export_path = root / "tmp" / "issues-export.json"
    export_path.write_text(json.dumps(mcp_export([issue_record("TEST-1", "Test behavior")])) , encoding="utf-8")
    marker = root / "product-review-out" / "notes.txt"
    marker.write_text("preserve", encoding="utf-8")
    staging_parents = []
    make_temp = collector.tempfile.mkdtemp
    def capture_stage(*args, **kwargs):
        staging_parents.append(Path(kwargs["dir"]))
        return make_temp(*args, **kwargs)
    monkeypatch.setattr(collector.tempfile, "mkdtemp", capture_stage)
    manifest = collector.collect(collected_review, index, index_path, export_path, None, "https://jira.se.com", "")
    assert manifest["review_role"] == "Reviewer"
    assert manifest["run_id"] == metadata["run_id"]
    assert index_path.read_bytes() == original
    assert marker.read_text(encoding="utf-8") == "preserve"
    assert staging_parents == [root / "tmp"]
    package = evidence.create_package(metadata, root / "review-input.json", evidence.default_output(root), False)
    assert package["jira_source_digest"]
    assert package["review_role"] == "Reviewer"
    assert not Path(str(root) + ".lock").exists()


def test_shared_lock_excludes_extractor_and_collector(review):
    root, _args, metadata, index_path, index, collected_review = prepare(review)
    original = index_path.read_bytes()
    with snapshot.review_operation_lock(root):
        with pytest.raises(extractor.CommitJiraError, match="holds the lock"):
            extractor.write_index(metadata, root / "review-input.json", index_path)
        with pytest.raises(collector.RequirementsError, match="holds the lock"):
            collector.collect(collected_review, index, index_path, None, None, "https://jira.se.com", "")
    assert index_path.read_bytes() == original
    assert not (root / "review_input" / "jira-manifest.json").exists()


def test_old_phase_arguments_cannot_publish_into_new_run(review):
    root, args, metadata, index_path, index, collected_review = prepare(review)
    _, new_metadata = snapshot.run(args)
    with pytest.raises(extractor.CommitJiraError, match="changed before"):
        extractor.write_index(metadata, root / "review-input.json", index_path)
    with pytest.raises(collector.RequirementsError, match="changed before"):
        collector.collect(collected_review, index, index_path, None, None, "https://jira.se.com", "")
    assert not index_path.exists()
    assert json.loads((root / "review-input.json").read_text())["run_id"] == new_metadata["run_id"]


@pytest.mark.parametrize("field,value", [("review_role", "Developer"), ("run_id", "0" * 32)])
def test_index_cannot_change_role_or_run_after_validation(review, field, value):
    _root, _args, _metadata, index_path, index, collected_review = prepare(review)
    index[field] = value
    index_path.write_text(json.dumps(index), encoding="utf-8")
    with pytest.raises(collector.RequirementsError, match=field):
        collector.load_commit_index(index_path, collected_review)
