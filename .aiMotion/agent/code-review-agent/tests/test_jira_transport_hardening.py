"""Security and completeness tests for Jira REST and attachment transport."""

from __future__ import annotations

import base64
import importlib
import importlib.util
import sys
import urllib.request
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest


AGENT_SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(AGENT_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_SCRIPT_DIR))

collector: ModuleType = importlib.import_module("collect_jira_requirements")
QUERY_PATH = (
    Path(__file__).resolve().parents[3]
    / "skill"
    / "Jira_mcp"
    / "scripts"
    / "jira_query.py"
)
query_spec = importlib.util.spec_from_file_location("jira_query_transport_test", QUERY_PATH)
assert query_spec is not None and query_spec.loader is not None
jira_query: ModuleType = importlib.util.module_from_spec(query_spec)
query_spec.loader.exec_module(jira_query)

JIRA_KEY = "MLXM1X-9716"
JIRA_URL = "https://jira.se.com"


def test_collector_refuses_cross_origin_pat_target(monkeypatch: pytest.MonkeyPatch) -> None:
    client = collector.JiraClient(JIRA_URL, "secret-pat")
    called = False

    def unexpected_open(*_args: Any, **_kwargs: Any) -> None:
        nonlocal called
        called = True
        raise AssertionError("network must not be reached")

    monkeypatch.setattr(client.opener, "open", unexpected_open)

    with pytest.raises(collector.JiraHttpError, match="cross-origin"):
        client.get_bytes("https://attacker.invalid/steal")

    assert called is False


def test_collector_accepts_same_origin_with_explicit_default_port() -> None:
    assert collector.jira_request_url(
        "https://jira.se.com:443/secure/attachment/1/file.bin",
        JIRA_URL,
    ) == "https://jira.se.com:443/secure/attachment/1/file.bin"


def test_collector_routes_relative_requests_to_rest_api_and_preserves_attachment_urls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = collector.JiraClient(JIRA_URL, "secret-pat")
    requested_urls: list[str] = []

    class FakeResponse:
        def __enter__(self) -> "FakeResponse":
            return self

        def __exit__(self, *_args: Any) -> None:
            return None

        def read(self) -> bytes:
            return b"{}"

    def fake_open(request: urllib.request.Request, **_kwargs: Any) -> FakeResponse:
        requested_urls.append(request.full_url)
        return FakeResponse()

    monkeypatch.setattr(client.opener, "open", fake_open)

    assert client.get_json(f"/issue/{JIRA_KEY}?fields=*all") == {}
    assert client.get_bytes(
        "https://jira.se.com/secure/attachment/7016029/README.md"
    ) == b"{}"
    assert requested_urls == [
        f"https://jira.se.com/rest/api/2/issue/{JIRA_KEY}?fields=*all",
        "https://jira.se.com/secure/attachment/7016029/README.md",
    ]


def test_collector_rejects_api_path_in_configured_jira_origin() -> None:
    with pytest.raises(collector.JiraHttpError, match="origin without a path"):
        collector.JiraClient("https://jira.se.com/rest/api/2", "secret-pat")


def test_pat_transport_requires_https_and_redacts_error_query() -> None:
    with pytest.raises(collector.JiraHttpError, match="HTTPS"):
        collector.JiraClient("http://jira.se.com", "secret-pat")
    with pytest.raises(jira_query.UnsafeJiraUrlError, match="HTTPS"):
        jira_query.normalized_http_origin("http://jira.se.com")
    assert collector.safe_url("https://jira.se.com/file?signature=secret") == (
        "https://jira.se.com/file"
    )


def test_collector_blocks_cross_origin_redirect() -> None:
    handler = collector.SameOriginRedirectHandler(JIRA_URL)
    request = urllib.request.Request(
        "https://jira.se.com/secure/attachment/1/file.bin",
        headers={"Authorization": "Bearer secret-pat"},
    )

    with pytest.raises(collector.JiraHttpError, match="cross-origin"):
        handler.redirect_request(
            request,
            None,
            302,
            "Found",
            {},
            "https://attacker.invalid/steal",
        )


def test_jira_query_refuses_cross_origin_pat_target() -> None:
    with pytest.raises(jira_query.UnsafeJiraUrlError, match="cross-origin"):
        jira_query.jira_request_url("https://attacker.invalid/steal")


def test_jira_query_rejects_changed_comment_total(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_jget(path: str, _token: str) -> dict[str, Any]:
        if path == f"/issue/{JIRA_KEY}?fields=*all":
            return {"key": JIRA_KEY, "fields": {"summary": "Issue"}}
        if "startAt=0" in path:
            return {"comments": [{"id": "1"}], "total": 2}
        return {"comments": [{"id": "2"}], "total": 3}

    monkeypatch.setattr(jira_query, "jget", fake_jget)

    with pytest.raises(SystemExit) as error:
        jira_query.get_issue_with_all_comments(JIRA_KEY, "secret-pat")

    assert error.value.code == 2


def test_jira_query_rejects_non_object_comment(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_jget(path: str, _token: str) -> dict[str, Any]:
        if path == f"/issue/{JIRA_KEY}?fields=*all":
            return {"key": JIRA_KEY, "fields": {"summary": "Issue"}}
        return {"comments": ["not-an-object"], "total": 1}

    monkeypatch.setattr(jira_query, "jget", fake_jget)

    with pytest.raises(SystemExit) as error:
        jira_query.get_issue_with_all_comments(JIRA_KEY, "secret-pat")

    assert error.value.code == 2


@pytest.mark.parametrize("name", ["../escape.bin", "..\\escape.bin", "C:\\escape.bin", "NUL.txt"])
def test_attachment_filenames_reject_traversal_and_reserved_names(name: str) -> None:
    with pytest.raises(collector.RequirementsError):
        collector.safe_attachment_name(name)
    with pytest.raises(ValueError):
        jira_query.safe_attachment_name(name)


def test_collector_duplicate_names_and_text_sidecars_never_overwrite(tmp_path: Path) -> None:
    stage = tmp_path / "stage"
    stage.mkdir()
    used_names: set[str] = set()
    records = []
    for filename, raw in (
        ("report.txt", b"first"),
        ("report.txt", b"second"),
        ("report-2.txt", b"third"),
    ):
        records.append(
            collector.collect_attachment(
                {
                    "id": str(len(records) + 1),
                    "filename": filename,
                    "mimeType": "text/plain",
                    "content_base64": base64.b64encode(raw).decode("ascii"),
                },
                JIRA_KEY,
                stage,
                None,
                None,
                used_names,
            )
        )

    assert [record["filename"] for record in records] == [
        "report.txt",
        "report-2.txt",
        "report-2-2.txt",
    ]
    for record, expected in zip(records, (b"first", b"second", b"third")):
        assert (stage / record["local_path"]).read_bytes() == expected
        extracted = stage / record["extracted_text_path"]
        assert extracted.read_bytes() == expected
        assert record["extracted_text_sha256"] == collector.sha256_bytes(expected)


def test_jira_query_download_preserves_existing_and_duplicate_files(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    existing = tmp_path / "report.bin"
    existing.write_bytes(b"existing")
    attachments = [
        {"filename": "report.bin", "content": f"{JIRA_URL}/attachment/1"},
        {"filename": "report.bin", "content": f"{JIRA_URL}/attachment/2"},
    ]
    monkeypatch.setattr(jira_query, "get_token", lambda _args: "secret-pat")
    monkeypatch.setattr(
        jira_query,
        "jget",
        lambda _path, _token: {"key": JIRA_KEY, "fields": {"attachment": attachments}},
    )
    monkeypatch.setattr(
        jira_query,
        "api_get",
        lambda url, _token, timeout=120: b"one" if url.endswith("/1") else b"two",
    )

    jira_query.cmd_download(
        SimpleNamespace(
            key=JIRA_KEY,
            dir=str(tmp_path),
            extract_text=False,
            token=None,
        )
    )

    assert existing.read_bytes() == b"existing"
    assert (tmp_path / "report-2.bin").read_bytes() == b"one"
    assert (tmp_path / "report-3.bin").read_bytes() == b"two"