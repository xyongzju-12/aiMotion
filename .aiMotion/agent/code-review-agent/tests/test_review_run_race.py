"""Synthesis must not silently switch to a replacement run at lock acquisition."""

from contextlib import nullcontext
import importlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
validator = importlib.import_module("validate_review_findings")


def test_replaced_run_is_rejected_without_writing_new_run_state(monkeypatch, tmp_path, capsys):
    root = tmp_path / "product-review"
    initial = {"review_root": str(root), "run_id": "a" * 32}
    current = {"review_root": str(root), "run_id": "b" * 32}
    monkeypatch.setattr(validator, "read_object", lambda path: initial if path.name == "evidence-manifest.json" else current)
    monkeypatch.setattr(validator, "final_output_root", lambda value: root / "product-review-out")
    runtime = validator.evidence.snapshot_runtime
    monkeypatch.setattr(runtime, "review_operation_lock", lambda path: nullcontext())
    monkeypatch.setattr(runtime, "validate_metadata", lambda value: None)
    def forbidden(*args, **kwargs):
        raise AssertionError("A stale invocation cannot synthesize or update the new run")
    monkeypatch.setattr(validator, "run_synthesis", forbidden)
    monkeypatch.setattr(runtime, "update_run_state", forbidden)
    assert validator.main(["--evidence", str(root / "review-evidence"), "--synthesize"]) == 2
    assert "run changed" in capsys.readouterr().out
