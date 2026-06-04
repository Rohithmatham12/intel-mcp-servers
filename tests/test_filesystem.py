from pathlib import Path

import pytest

from intel_mcp_servers.filesystem import resolve_safe_path


def test_resolve_relative_path_inside_first_root(tmp_path: Path) -> None:
    resolved = resolve_safe_path("notes.txt", [tmp_path])
    assert resolved == tmp_path / "notes.txt"


def test_resolve_rejects_parent_escape(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="outside configured roots"):
        resolve_safe_path("../outside.txt", [tmp_path])


def test_resolve_rejects_absolute_path_outside_root(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.txt"
    with pytest.raises(ValueError, match="outside configured roots"):
        resolve_safe_path(str(outside), [tmp_path])


def test_resolve_allows_nested_existing_file(tmp_path: Path) -> None:
    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    file_path = nested / "file.txt"
    file_path.write_text("hello", encoding="utf-8")

    assert resolve_safe_path("a/b/file.txt", [tmp_path]) == file_path
