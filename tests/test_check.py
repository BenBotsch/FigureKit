from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.figure import Figure
from PIL import Image
from support import chart, narrow

import figkit
from figkit.check import BUDGET, PHOTO_PNG_BUDGET, check
from figkit.cli import main


def test_check_reports_a_pdf_off_the_canvas(tmp_path: Path) -> None:
    column = figkit.Output("pdf", width=3.5)
    figkit.render(tmp_path, "column", lambda theme: chart(theme, 3.0), outputs=(column,))

    assert any("pt wide, the canvas is 460.8 pt" in p for p in check(tmp_path))
    assert check(tmp_path, width=3.5) == []
    assert check(tmp_path, width=None) == []


def test_check_width_checks_paper_columns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figkit.render(tmp_path, "column", chart, outputs=figkit.COLUMN)

    assert main(["check", str(tmp_path), "--width", "3.5"]) == 0
    assert main(["check", str(tmp_path), "--width", "7.16"]) == 1
    assert "252 pt wide, the canvas is 515.52 pt" in capsys.readouterr().err
    assert main(["check", str(tmp_path)]) == 1


@pytest.mark.parametrize("value", ["0", "-3.5", "wide", "nan", "inf"])
def test_check_width_must_be_a_positive_number(
    value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_:
        main(["check", "--a11y", "--width", value])

    assert exit_.value.code == 2
    assert "not a positive width in inches" in capsys.readouterr().err


def test_check_width_and_any_width_exclude_each_other(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        main(["check", str(tmp_path), "--any-width", "--width", "3.5"])

    assert "not allowed with argument" in capsys.readouterr().err


def test_check_reports_a_figure_off_the_canvas(tmp_path: Path) -> None:
    free = figkit.Output("svg")
    figkit.render(tmp_path, "free", narrow, outputs=(free,))

    assert any("pt wide, the canvas is 460.8 pt" in p for p in check(tmp_path))
    assert check(tmp_path, width=None) == []


def test_opaque_names_cover_every_language(tmp_path: Path) -> None:
    def card(theme: figkit.Theme) -> Figure:
        figure = plt.figure(figsize=figkit.CARD_INCHES)
        figure.text(0.1, 0.5, "card")
        return figure

    for code in ("de", "en"):
        figkit.render(tmp_path, "card", card, outputs=figkit.CARD, language=code)

    assert check(tmp_path) == []


def test_check_allows_a_larger_png_next_to_a_photo(tmp_path: Path) -> None:
    for suffix in ("", "-dark"):
        noise = np.random.default_rng(0).integers(0, 255, (300, 400, 4), dtype=np.uint8)
        noise[..., 3] = 255
        noise[0, 0, 3] = noise[-1, -1, 3] = noise[0, -1, 3] = noise[-1, 0, 3] = 0
        Image.fromarray(noise, "RGBA").save(tmp_path / f"photo{suffix}.png")
    size = (tmp_path / "photo.png").stat().st_size
    assert BUDGET[".png"] < size < PHOTO_PNG_BUDGET

    assert any("budget" in p for p in check(tmp_path, width=None))
    for suffix in ("", "-dark"):
        with Image.open(tmp_path / f"photo{suffix}.png") as image:
            image.save(tmp_path / f"photo{suffix}.webp", quality=50)
    assert check(tmp_path, width=None) == []


def test_check_reports_missing_pairs_and_opaque_backgrounds(tmp_path: Path) -> None:
    figkit.render(tmp_path, "solid", chart, outputs=(figkit.Output("svg", transparent=False),))
    figkit.render(tmp_path, "single", chart, outputs=(figkit.SVG,), themes=(figkit.LIGHT,))

    problems = check(tmp_path)

    assert "single.svg: missing its pair single-dark.svg" in problems
    assert any(p.startswith("solid.svg: opaque background") for p in problems)


def test_cli_returns_non_zero_on_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figkit.render(tmp_path, "single", chart, outputs=(figkit.SVG,), themes=(figkit.LIGHT,))

    assert main(["check", str(tmp_path)]) == 1
    assert "missing its pair" in capsys.readouterr().err
    (tmp_path / "single.svg").unlink()
    assert main(["check", str(tmp_path)]) == 0
    assert main(["check", str(tmp_path / "absent")]) == 1
