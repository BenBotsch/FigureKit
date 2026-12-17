import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

import figkit
from figkit.cli import main

NBSP = chr(0xA0)
ALT = f'Über 80{NBSP}% → "gut" & <besser>\n  als\n\nzuvor.'


def entry(name: str, codes: tuple[str, ...] = ("de",)) -> dict[str, Any]:
    return {
        "name": name,
        "title": dict.fromkeys(codes, "Titel"),
        "subtitle": {},
        "alt": {code: f"{name} in {code}" for code in codes},
        "files": {
            code: {"light": f"{name}.{code}.svg", "dark": f"{name}.{code}-dark.svg"}
            for code in codes
        },
    }


def publish(directory: Path, *entries: dict[str, Any]) -> None:
    figkit.write_manifest(directory, entries)
    for item in entries:
        for files in item["files"].values():
            for file in files.values():
                (directory / file).touch()


@pytest.fixture
def folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    return tmp_path / "docs" / "figs"


def test_embed_prints_a_picture_per_figure(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(folder, entry("a", ("de", "en")), entry("b", ("de", "en")))

    assert main(["embed", "docs/figs", "--language", "en"]) == 0
    both = capsys.readouterr().out
    assert main(["embed", str(folder), "b", "a", "--language", "en"]) == 0
    swapped = capsys.readouterr().out

    first, second = both.rstrip("\n").split("\n\n")
    assert first == (
        "<picture>\n"
        '  <source media="(prefers-color-scheme: dark)" srcset="docs/figs/a.en-dark.svg">\n'
        '  <img src="docs/figs/a.en.svg" alt="a in en">\n'
        "</picture>"
    )
    assert swapped == f"{second}\n\n{first}\n"


@pytest.mark.parametrize(
    ("title", "subtitle", "caption"),
    [
        ("A < B", {"de": "Test\n\n& mehr"}, "<strong>A &lt; B.</strong> Test &amp; mehr"),
        ("Warum?", {"de": "Daten"}, "<strong>Warum?</strong> Daten"),
        ("Titel", {}, "<strong>Titel</strong>"),
        ("Titel", {"de": " "}, "<strong>Titel</strong>"),
        ("Titel", None, "<strong>Titel</strong>"),
    ],
)
def test_caption_puts_title_and_subtitle_above_the_picture(
    folder: Path, capsys: pytest.CaptureFixture[str], title: str, subtitle: object, caption: str
) -> None:
    publish(folder, {**entry("a"), "title": {"de": title}, "subtitle": subtitle})

    assert main(["embed", "docs/figs"]) == 0
    picture = capsys.readouterr().out
    assert main(["embed", "docs/figs", "--caption"]) == 0

    assert picture.startswith("<picture>")
    assert capsys.readouterr().out == f"<p>{caption}</p>\n{picture}"


@pytest.mark.parametrize(
    ("base", "url"),
    [
        ("/images", "/images/a.de.svg"),
        ("https://example.org/x/", "https://example.org/x/a.de.svg"),
        ("/", "/a.de.svg"),
        ("", "a.de.svg"),
    ],
)
def test_base_replaces_the_folder(
    folder: Path, capsys: pytest.CaptureFixture[str], base: str, url: str
) -> None:
    publish(folder, entry("a"))

    assert main(["embed", "docs/figs", "--base", base]) == 0
    assert f'src="{url}"' in capsys.readouterr().out


def test_the_working_directory_itself_needs_no_prefix(
    folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(folder, entry("a b,c"))
    monkeypatch.chdir(folder)

    assert main(["embed", "."]) == 0
    assert 'src="a%20b%2Cc.de.svg"' in capsys.readouterr().out


def test_a_folder_outside_the_working_directory_needs_a_base(
    folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(folder, entry("a"))
    (folder.parent / "site").mkdir()
    monkeypatch.chdir(folder.parent / "site")

    assert main(["embed", str(folder)]) == 1
    assert "--base" in capsys.readouterr().err
    assert main(["embed", str(folder), "--base", "/images"]) == 0


def test_a_pipe_gets_utf8_and_escaped_alt_text_on_one_line(folder: Path) -> None:
    figure = entry("a")
    figure["alt"]["de"] = ALT
    publish(folder, figure)

    result = subprocess.run(
        [sys.executable, "-m", "figkit.cli", "embed", str(folder)],
        capture_output=True,
        check=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )

    expected = f'alt="Über 80{NBSP}% → &quot;gut&quot; &amp; &lt;besser&gt; als zuvor."'
    assert expected in result.stdout.decode("utf-8")


def test_the_style_decides_the_image_and_the_scheme(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    publish(folder, entry("a"))
    data = json.loads(json.dumps(figkit.tokens()))
    data["default"] = "dark"
    tokens = folder / "tokens.json"
    tokens.write_text(json.dumps(data), encoding="utf-8")

    assert main(["embed", "docs/figs", "--style", str(tokens)]) == 0
    out = capsys.readouterr().out
    assert '(prefers-color-scheme: light)" srcset="docs/figs/a.de.svg"' in out
    assert 'src="docs/figs/a.de-dark.svg"' in out

    for theme in data["themes"].values():
        theme.pop("pair")
    tokens.write_text(json.dumps(data), encoding="utf-8")

    assert main(["embed", "docs/figs", "--style", str(tokens)]) == 0
    assert "<source" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("arguments", "problem"),
    [
        ([], "choose one of its languages with --language: de, en"),
        (["--language", "fr"], "no language 'fr', only: de, en"),
        (["x", "--language", "de"], "no figure 'x'"),
        (["--language", "de", "--style", "absent.json"], "absent.json"),
    ],
)
def test_embed_rejects_unknown_arguments(
    folder: Path, capsys: pytest.CaptureFixture[str], arguments: list[str], problem: str
) -> None:
    publish(folder, entry("a", ("de", "en")))

    assert main(["embed", "docs/figs", *arguments]) == 1
    captured = capsys.readouterr()
    assert problem in captured.err
    assert captured.out == ""


def test_embed_reports_missing_files_and_alt_texts_of_the_chosen_figures(
    folder: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = entry("a")
    broken["alt"]["de"] = " "
    publish(folder, broken, entry("b"))
    (folder / "a.de-dark.svg").unlink()

    assert main(["embed", "docs/figs"]) == 1
    err = capsys.readouterr().err
    assert "a has no alt in de" in err
    assert "a lists a.de-dark.svg, which does not exist" in err
    assert main(["embed", "docs/figs", "b"]) == 0


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (None, "figures.json: missing"),
        ("{", "not valid JSON"),
        ("[]", "the top level is not an object"),
        ('{"languages": ["de"], "figures": []}', "lists no figures"),
        ('{"languages": ["de"], "figures": [3]}', "figure 1 is not an object"),
    ],
)
def test_embed_reports_a_broken_manifest(
    folder: Path, capsys: pytest.CaptureFixture[str], text: str | None, problem: str
) -> None:
    assert main(["embed", "docs/figs"]) == 1
    assert "not a directory" in capsys.readouterr().err

    folder.mkdir(parents=True)
    if text is not None:
        (folder / "figures.json").write_text(text, encoding="utf-8")

    assert main(["embed", "docs/figs"]) == 1
    assert problem in capsys.readouterr().err


START = "<!-- figkit:start -->"
END = "<!-- figkit:end -->"


def test_into_replaces_only_the_block(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    publish(folder, entry("a"))
    readme = Path("README.md")
    text = f"# Kopf\r\n\r\n{START}\r\nalt\r\n{END}\r\nFuß ohne Zeilenende"
    readme.write_bytes(text.encode())
    assert main(["embed", "docs/figs", "--into", "README.md"]) == 0
    first = readme.read_bytes()
    assert first.startswith(f"# Kopf\r\n\r\n{START}\r\n\r\n<picture>\r\n".encode())
    assert first.endswith(f"</picture>\r\n\r\n{END}\r\nFuß ohne Zeilenende".encode())
    assert b"alt\r\n" not in first
    assert b"\n" not in first.replace(b"\r\n", b"")
    assert capsys.readouterr().out == ""
    assert main(["embed", "docs/figs", "--into", "README.md"]) == 0
    assert readme.read_bytes() == first


def test_check_reports_a_stale_block(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    publish(folder, entry("a"))
    readme = Path("README.md")
    stale = f"{START}\nalt\n{END}\n"
    readme.write_text(stale, encoding="utf-8")
    assert main(["embed", "docs/figs", "--into", "README.md", "--check"]) == 1
    assert "out of date" in capsys.readouterr().err
    assert readme.read_text(encoding="utf-8") == stale
    assert main(["embed", "docs/figs", "--into", "README.md"]) == 0
    assert main(["embed", "docs/figs", "--into", "README.md", "--check"]) == 0


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("kein Block\n", "missing"),
        (f"{START}\n{END}\n{START}\n{END}\n", "2 times"),
        (f"{END}\n{START}\n", "comes before"),
        (f"Text {START}\n{END}\n", "alone"),
    ],
)
def test_into_refuses_bad_markers(
    folder: Path, capsys: pytest.CaptureFixture[str], text: str, error: str
) -> None:
    publish(folder, entry("a"))
    readme = Path("README.md")
    readme.write_text(text, encoding="utf-8")
    assert main(["embed", "docs/figs", "--into", "README.md"]) == 1
    assert error in capsys.readouterr().err
    assert readme.read_text(encoding="utf-8") == text


def test_into_fails_without_the_file(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    publish(folder, entry("a"))
    assert main(["embed", "docs/figs", "--into", "missing.md"]) == 1
    assert "missing.md" in capsys.readouterr().err


def test_check_needs_into(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    publish(folder, entry("a"))
    assert main(["embed", "docs/figs", "--check"]) == 1
    assert "--check needs --into" in capsys.readouterr().err


def test_into_reports_a_file_that_cannot_be_written(
    folder: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    publish(folder, entry("a"))
    Path("README.md").write_text(f"{START}\nalt\n{END}\n", encoding="utf-8")

    def refuse(path: Path, text: str) -> None:
        msg = "disk full"
        raise OSError(msg)

    monkeypatch.setattr("figkit.cli.cmd_embed.write_atomic", refuse)

    assert main(["embed", "docs/figs", "--into", "README.md"]) == 1
    assert "disk full" in capsys.readouterr().err
