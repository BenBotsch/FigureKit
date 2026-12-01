"""The documented public API and ``figkit.__all__`` agree."""

import re
from pathlib import Path

import figkit

API = Path(__file__).resolve().parents[1] / "docs" / "api.md"


def documented_names() -> list[str]:
    """Names in the table of ``docs/api.md``, from its rows below ``## Python names``."""
    section = API.read_text(encoding="utf-8").split("## Python names", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| ") and "`" in line]
    return [name for row in rows for name in re.findall(r"`([A-Za-z_]\w*)`", row.split("|")[2])]


def test_the_api_page_lists_every_public_name_once() -> None:
    names = documented_names()
    assert len(names) == len(set(names)), "a name is listed twice"
    assert sorted(names) == sorted(figkit.__all__)


def test_every_public_name_exists() -> None:
    missing = [name for name in figkit.__all__ if not hasattr(figkit, name)]
    assert missing == []
