"""Writing files without leaving half of one behind."""

import os
from pathlib import Path

import pytest

from figkit.fsutil import write_atomic


def test_write_atomic_writes_utf8_with_lf_and_leaves_no_temporary_file(tmp_path: Path) -> None:
    path = tmp_path / "deep" / "tokens.json"

    write_atomic(path, "ä\nb\n")

    assert path.read_bytes() == "ä\nb\n".encode()
    assert [p.name for p in path.parent.iterdir()] == ["tokens.json"]


def test_write_atomic_keeps_the_old_file_and_cleans_up_when_the_write_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "tokens.json"
    path.write_text("old", encoding="utf-8")

    def fail(source: str, target: Path) -> None:
        msg = "disk full"
        raise OSError(msg)

    monkeypatch.setattr(os, "replace", fail)

    with pytest.raises(OSError, match="disk full"):
        write_atomic(path, "new")

    assert path.read_text(encoding="utf-8") == "old"
    assert [p.name for p in tmp_path.iterdir()] == ["tokens.json"]
