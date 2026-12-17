import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

import figkit
from figkit.check import check
from figkit.cli import main
from figkit.project import init, migrate


def tokens_with_print(path: Path) -> Path:
    """The bundled tokens with a print theme that has no pair."""
    data = json.loads(json.dumps(figkit.tokens()))
    data["themes"]["print"] = {k: v for k, v in data["themes"]["light"].items() if k != "pair"}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def configure(root: Path, table: str) -> None:
    (root / "pyproject.toml").write_text(f"[project]\nname = 'x'\n\n{table}", encoding="utf-8")


def chart(theme: figkit.Theme) -> Figure:
    figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
    ax.plot([0, 1], [0, 1], color=theme.series[0])
    return figure


def test_without_a_table_the_bundled_style_applies(tmp_path: Path) -> None:
    configure(tmp_path, "")

    settings = figkit.project(tmp_path)

    assert settings == figkit.Project(None, None, tmp_path / "pyproject.toml")
    assert settings.style() is figkit.DEFAULT
    assert figkit.project_style(tmp_path) is figkit.DEFAULT


def test_the_table_is_found_from_a_subfolder(tmp_path: Path) -> None:
    tokens_with_print(tmp_path / "figures" / "tokens.json")
    configure(tmp_path, '[tool.figkit]\ntokens = "figures/tokens.json"\ncss = "site/tokens.css"\n')
    (tmp_path / "scripts").mkdir()

    settings = figkit.project(tmp_path / "scripts")

    assert settings.tokens == tmp_path / "figures" / "tokens.json"
    assert [t.name for t in settings.style().themes] == ["light", "dark", "print"]
    assert [t.name for t in figkit.project_style(tmp_path).themes] == ["light", "dark", "print"]
    assert settings.css == tmp_path / "site" / "tokens.css"


@pytest.mark.parametrize(
    ("table", "problem"),
    [
        ('[tool.figkit]\ntoken = "a.json"\n', "tool.figkit.token: unknown key"),
        ("[tool.figkit]\ncss = 3\n", "tool.figkit.css: must be a path"),
        ("[tool.figkit\n", "not TOML"),
        ("[tool]\nfigkit = 1\n", "tool.figkit: must be a table"),
    ],
)
def test_a_broken_table_fails(tmp_path: Path, table: str, problem: str) -> None:
    configure(tmp_path, table)

    with pytest.raises(figkit.StyleError, match=problem):
        figkit.project(tmp_path)


def test_check_uses_the_style_of_the_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    style = figkit.load_style(tokens_with_print(tmp_path / "tokens.json"))
    out = tmp_path / "figures"
    figkit.render(out, "f", chart, (figkit.SVG,), style=style)
    (out / "f-dark.svg").unlink()
    monkeypatch.chdir(tmp_path)

    # The bundled style reads f-print.svg as a light file and wants f-print-dark.svg.
    configure(tmp_path, "")
    assert main(["check", "figures"]) == 1
    assert "f-print.svg: missing its pair f-print-dark.svg" in capsys.readouterr().err

    configure(tmp_path, '[tool.figkit]\ntokens = "tokens.json"\n')
    assert main(["check", "figures"]) == 1
    assert capsys.readouterr().err.strip().endswith("f.svg: missing its pair f-dark.svg")

    figkit.render(out, "f", chart, (figkit.SVG,), style=style)
    assert main(["check", "figures"]) == 0
    configure(tmp_path, '[tool.figkit]\ntokens = "missing.json"\n')
    assert main(["check", "figures"]) == 1
    assert main(["check", "figures", "--style", "tokens.json"]) == 0


def test_check_compares_the_css_of_the_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "tokens.css").write_text(
        "--color-text: light-dark(#1d1e22, #ffffff);", encoding="utf-8"
    )
    configure(tmp_path, '[tool.figkit]\ncss = "tokens.css"\n')
    monkeypatch.chdir(tmp_path)

    assert main(["check"]) == 1
    assert "--color-text is #ffffff in dark" in capsys.readouterr().err

    (tmp_path / "other.css").write_text("", encoding="utf-8")
    assert main(["check", "--css", "other.css"]) == 1
    assert "--color-bg is missing" in capsys.readouterr().err

    configure(tmp_path, "")
    with pytest.raises(SystemExit):
        main(["check"])
    assert "css in [tool.figkit]" in capsys.readouterr().err


def test_init_copies_the_style_and_names_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "pyproject.toml").write_bytes(b"[project]\r\nname = 'x'")
    monkeypatch.chdir(tmp_path)

    assert main(["init", "--css", "site/tokens.css"]) == 0

    settings = figkit.project(tmp_path)
    assert settings.tokens == tmp_path / "figures" / "tokens.json"
    assert settings.css == tmp_path / "site" / "tokens.css"
    assert settings.style().themes == figkit.DEFAULT.themes
    assert (tmp_path / "figures" / "tokens.schema.json").is_file()
    # The table keeps the line ends of the file.
    assert (
        (tmp_path / "pyproject.toml")
        .read_bytes()
        .endswith(
            b"name = 'x'\r\n\r\n[tool.figkit]\r\n"
            b'tokens = "figures/tokens.json"\r\ncss = "site/tokens.css"\r\n'
        )
    )
    assert "pyproject.toml: written" in capsys.readouterr().out

    before = (tmp_path / "pyproject.toml").read_bytes()
    assert main(["init"]) == 1
    assert "[tool.figkit] exists already" in capsys.readouterr().err
    assert (tmp_path / "pyproject.toml").read_bytes() == before


def test_init_keeps_an_existing_tokens_file(tmp_path: Path) -> None:
    tokens = tokens_with_print(tmp_path / "style" / "tokens.json")
    before = tokens.read_bytes()
    configure(tmp_path, "")

    written = init(tmp_path, Path("style/tokens.json"))

    assert written == [tmp_path / "pyproject.toml"]
    assert tokens.read_bytes() == before
    assert [t.name for t in figkit.project_style(tmp_path).themes] == ["light", "dark", "print"]


def test_init_refuses_a_broken_tokens_file_and_a_missing_project(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"pyproject\.toml"):
        init(tmp_path, Path("tokens.json"))
    configure(tmp_path, "")
    (tmp_path / "tokens.json").write_text("{", encoding="utf-8")
    before = (tmp_path / "pyproject.toml").read_bytes()

    with pytest.raises(figkit.StyleError, match="not JSON"):
        init(tmp_path, Path("tokens.json"))
    assert (tmp_path / "pyproject.toml").read_bytes() == before


def test_style_preview_draws_every_theme_of_the_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    tokens_with_print(tmp_path / "tokens.json")
    configure(tmp_path, '[tool.figkit]\ntokens = "tokens.json"\n')
    monkeypatch.chdir(tmp_path)

    assert main(["style", "preview", "out"]) == 0

    names = {p.name for p in (tmp_path / "out").iterdir()}
    assert names == {f"style{s}.{f}" for s in ("", "-dark", "-print") for f in ("png", "svg")}
    assert check(tmp_path / "out", style=figkit.project_style(tmp_path)) == []
    assert "style-print.svg" in capsys.readouterr().out


def test_style_preview_reports_a_style_that_cannot_draw(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = json.loads(json.dumps(figkit.tokens()))
    data["font"]["tick"] = 6
    (tmp_path / "tokens.json").write_text(json.dumps(data), encoding="utf-8")

    assert (
        main(["style", "preview", str(tmp_path / "out"), "--style", str(tmp_path / "tokens.json")])
        == 1
    )
    assert "below" in capsys.readouterr().err


def version_1(path: Path) -> Path:
    """The bundled tokens in the format before 0.4: no version, pairs, default or css."""
    data = json.loads(json.dumps(figkit.tokens()))
    for key in ("version", "default", "css"):
        data.pop(key)
    for theme in data["themes"].values():
        theme.pop("pair")
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


@pytest.mark.parametrize("version", [None, 1])
def test_migrate_turns_version_1_into_the_bundled_style(
    tmp_path: Path, version: int | None, capsys: pytest.CaptureFixture[str]
) -> None:
    tokens = version_1(tmp_path / "tokens.json")
    if version is not None:
        tokens.write_text(
            json.dumps({"version": version, **json.loads(tokens.read_text(encoding="utf-8"))}),
            encoding="utf-8",
        )
    before = tokens.read_bytes()

    assert main(["style", "migrate", str(tokens)]) == 0

    style = figkit.load_style(tokens)
    assert style == figkit.parse_style(figkit.tokens(), source=tokens)
    assert (tmp_path / "tokens.json.bak").read_bytes() == before
    assert list(json.loads(tokens.read_text(encoding="utf-8")))[:4] == [
        "$schema",
        "$comment",
        "version",
        "default",
    ]
    assert b"\r\n" not in tokens.read_bytes()
    assert "tokens.json.bak" in capsys.readouterr().out
    assert sorted(p.name for p in tmp_path.iterdir()) == ["tokens.json", "tokens.json.bak"]


def test_migrate_writes_to_output_and_keeps_the_file(tmp_path: Path) -> None:
    tokens = version_1(tmp_path / "tokens.json")
    before = tokens.read_bytes()

    assert main(["style", "migrate", str(tokens), "--output", str(tmp_path / "new.json")]) == 0

    assert tokens.read_bytes() == before
    assert figkit.load_style(tmp_path / "new.json").pairs == {"light": "dark", "dark": "light"}
    assert not (tmp_path / "tokens.json.bak").exists()


def test_migrate_leaves_version_2_as_it_is(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tokens = tokens_with_print(tmp_path / "tokens.json")
    before = tokens.read_bytes()

    assert main(["style", "migrate", str(tokens)]) == 0

    assert tokens.read_bytes() == before
    assert "version 2 already" in capsys.readouterr().out
    assert [p.name for p in tmp_path.iterdir()] == ["tokens.json"]


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (lambda d: "{", "not JSON"),
        (lambda d: json.dumps({**d, "colour": "red"}), "colour: unknown key"),
        (lambda d: json.dumps({**d, "version": 3}), "neither 1 nor 2"),
        (lambda d: json.dumps({**d, "version": True}), "neither 1 nor 2"),
        (
            lambda d: json.dumps({**d, "themes": {"light": d["themes"]["light"]}}),
            "light and a dark",
        ),
        (lambda d: json.dumps([d]), "JSON object"),
    ],
)
def test_migrate_fails_and_leaves_the_file(
    tmp_path: Path, change: Any, problem: str, capsys: pytest.CaptureFixture[str]
) -> None:
    tokens = version_1(tmp_path / "tokens.json")
    tokens.write_text(change(json.loads(tokens.read_text(encoding="utf-8"))), encoding="utf-8")
    before = tokens.read_bytes()

    assert main(["style", "migrate", str(tokens)]) == 1

    assert problem in capsys.readouterr().err
    assert tokens.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["tokens.json"]


def test_migrate_does_not_overwrite_a_backup_or_an_output(tmp_path: Path) -> None:
    tokens = version_1(tmp_path / "tokens.json")
    before = tokens.read_bytes()
    (tmp_path / "tokens.json.bak").write_text("old", encoding="utf-8")
    (tmp_path / "new.json").write_text("other", encoding="utf-8")

    with pytest.raises(FileExistsError, match=r"tokens\.json\.bak"):
        migrate(tokens)
    with pytest.raises(FileExistsError, match=r"new\.json"):
        migrate(tokens, tmp_path / "new.json")

    assert tokens.read_bytes() == before
    assert (tmp_path / "tokens.json.bak").read_text(encoding="utf-8") == "old"
    assert (tmp_path / "new.json").read_text(encoding="utf-8") == "other"


def test_init_refuses_a_pyproject_that_is_not_toml(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.figkit", encoding="utf-8")

    with pytest.raises(figkit.StyleError, match="not TOML"):
        init(tmp_path, Path("tokens.json"))
