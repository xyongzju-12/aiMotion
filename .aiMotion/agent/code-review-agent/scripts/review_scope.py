"""A literal, repository-root-relative exclusion policy shared by Review phases."""

from __future__ import annotations

import hashlib
import stat
from pathlib import Path


IGNORE_FILE = "review-ignore.txt"
DEFAULT_IGNORE_ENTRIES = (
    ".aiMotion", ".claude", ".github", ".venv", ".vscode", "Tools",
    "ReleaseFiles", "Test Report", "reference",
)
DEFAULT_IGNORE_PATH = Path(__file__).resolve().parents[1] / "references" / IGNORE_FILE


class ReviewScopeError(Exception):
    """The exclusion policy is unreadable, unsafe, or ambiguous."""


def _regular_bytes(path: Path) -> bytes | None:
    for candidate in (path, *path.parents):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
        ):
            raise ReviewScopeError(f"Review ignore paths must not contain links or junctions: {candidate}")
    try:
        if not path.exists():
            return None
        if not path.is_file():
            raise ReviewScopeError(f"Review ignore policy is not a regular file: {path}")
        return path.read_bytes()
    except OSError as error:
        raise ReviewScopeError(f"Cannot read Review ignore policy {path}: {error}") from error


def _normalize_entry(value: str) -> str:
    if not isinstance(value, str):
        raise ReviewScopeError("Review ignore entries must be strings")
    entry = value.strip().replace("\\", "/")
    if (not entry or entry.startswith(("/", "!")) or ":" in entry
            or any(char in entry for char in "*?[]{}")
            or any(ord(char) < 32 for char in entry)):
        raise ReviewScopeError(f"Ignore entry must be a literal root-relative path without glob syntax: {value!r}")
    entry = entry.rstrip("/")
    if not entry or any(part in {"", ".", ".."} for part in entry.split("/")):
        raise ReviewScopeError(f"Ignore entry must not contain empty, '.' or '..' path components: {value!r}")
    return entry


def parse_ignore_text(text: str) -> list[str]:
    """Parse one literal path per line; blank lines and full-line comments are allowed."""
    entries: list[str] = []
    seen: set[str] = set()
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        entry = _normalize_entry(line)
        if entry.casefold() not in seen:
            seen.add(entry.casefold())
            entries.append(entry)
    return entries


def _decode(raw: bytes, path: Path) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ReviewScopeError(f"Review ignore policy must be UTF-8: {path}") from error


def default_ignore_entries() -> list[str]:
    raw = _regular_bytes(DEFAULT_IGNORE_PATH)
    return list(DEFAULT_IGNORE_ENTRIES) if raw is None else parse_ignore_text(_decode(raw, DEFAULT_IGNORE_PATH))


def load_ignore_entries(review_root: Path) -> list[str]:
    path = review_root / IGNORE_FILE
    raw = _regular_bytes(path)
    return default_ignore_entries() if raw is None else parse_ignore_text(_decode(raw, path))


def ignore_file_sha256(review_root: Path) -> str | None:
    raw = _regular_bytes(review_root / IGNORE_FILE)
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def write_default_ignore_file(review_root: Path) -> None:
    path = review_root / IGNORE_FILE
    # Tier 0 owns the new root; refusing an existing file makes this unsuitable
    # for accidental use by later phases which must preserve local edits.
    entries = default_ignore_entries()
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write("# Literal paths relative to the source repository root; one entry per line.\n")
        handle.write("\n".join(entries) + ("\n" if entries else ""))


def is_ignored(path: str, entries: list[str] | tuple[str, ...]) -> bool:
    normalized = path.replace("\\", "/")
    if normalized.startswith("/") or any(part in {"", ".", ".."} for part in normalized.split("/")):
        return False
    candidate = normalized.casefold()
    for value in entries:
        prefix = _normalize_entry(value).casefold()
        if candidate == prefix or candidate.startswith(prefix + "/"):
            return True
    return False


def git_pathspecs(entries: list[str] | tuple[str, ...]) -> list[str]:
    return ["--", ".", *(f":(top,exclude,icase,literal){_normalize_entry(entry)}" for entry in entries)]
