"""Accessibility of the colours of a style."""

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_hex, to_rgb, to_rgba
from matplotlib.figure import Figure

import figkit
from figkit.access import check_figure, check_style, contrast, distance
from figkit.check import check
from figkit.cli import main

ROOT = Path(__file__).resolve().parents[1]


def style_with(change: dict[str, Any]) -> figkit.Style:
    """The bundled style with the keys of ``change`` replaced in its light theme."""
    data = json.loads(json.dumps(figkit.tokens()))
    data["themes"]["light"].update(change)
    return figkit.parse_style(data)


def test_the_bundled_and_the_example_style_pass() -> None:
    assert check_style() == []
    assert check_style(figkit.load_style(ROOT / "docs/examples/style/tokens.json")) == []


def test_contrast_and_distance_match_known_values() -> None:
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#777777", "#ffffff") == pytest.approx(4.48, abs=0.01)
    assert distance("#000000", "#ffffff") == pytest.approx(100, abs=0.01)
    # Red and green, far apart in normal vision, nearly merge without red cones.
    assert distance("#d03b3b", "#3b8f3b") > 15
    assert distance("#d03b3b", "#3b8f3b", "protanopia") < distance("#d03b3b", "#3b8f3b") / 2


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"ink": "#999999"}, "light: ink #999999 has 2.69:1 on #faf8f4, needs 4.5:1"),
        ({"secondary": "#8a8a8a"}, "light: secondary #8a8a8a has"),
        ({"muted": "#c0c0c0"}, "light: muted #c0c0c0 has"),
        (
            {"series": ["#0f766e", "#b4387a", "#1baf7a", "#eda100"]},
            "light: series 1 #0f766e and 2 #b4387a are 4.0 apart with deuteranopia, need 6",
        ),
        (
            {"series": ["#2f5bd3", "#3060d8", "#1baf7a", "#eda100"]},
            "light: series 1 #2f5bd3 and 2 #3060d8 are",
        ),
        ({"ramp": ["#f4f8fd", "#9ec5f4", "#cde2fb"]}, "light: ramp lightness does not change"),
        ({"ramp": ["#f4f8fd", "#eef4fc"]}, "light: ramp #f4f8fd and #eef4fc differ by"),
    ],
)
def test_each_rule_reports_its_problem(change: dict[str, Any], problem: str) -> None:
    problems = check_style(style_with(change))

    assert any(p.startswith(problem) for p in problems), problems
    assert all(p.startswith("light:") for p in problems)


def test_close_series_fail_in_normal_vision_too() -> None:
    problems = check_style(style_with({"series": ["#2f5bd3", "#3060d8", "#1baf7a", "#eda100"]}))

    assert any(p.endswith("need 15") for p in problems)


def test_cli_checks_the_style_only_with_a11y(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    data = json.loads(json.dumps(figkit.tokens()))
    data["themes"]["dark"]["secondary"] = "#3d4250"
    (tmp_path / "tokens.json").write_text(json.dumps(data), encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.figkit]\ntokens = "tokens.json"\n', encoding="utf-8"
    )
    (tmp_path / "figures").mkdir()
    monkeypatch.chdir(tmp_path)

    assert main(["check", "figures"]) == 0
    assert main(["check", "--a11y"]) == 1
    assert "tokens.json: dark: secondary #3d4250 has" in capsys.readouterr().err
    assert main(["check", "--a11y", "--style", str(ROOT / "src/figkit/tokens.json")]) == 0
    assert "tokens.json: accessible" in capsys.readouterr().out


def svg(tmp_path: Path, draw: Any, theme: figkit.Theme = figkit.LIGHT) -> Path:
    """Render ``draw`` as a light SVG and return it."""
    return figkit.render(tmp_path, "figure", draw, outputs=(figkit.SVG,), themes=(theme,))[0]


def text_figure(colour: str, bar: str | None = None) -> Any:
    def draw(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        if bar is not None:
            ax.bar([0], [1], color=bar)
        ax.text(0, 0.5, "label", color=colour)
        return figure

    return draw


def lines_figure(colours: list[str]) -> Any:
    def draw(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        for i, colour in enumerate(colours):
            ax.plot([0, 1], [i, i + 1], color=colour)
        return figure

    return draw


def test_the_svgs_of_the_gallery_pass() -> None:
    example = figkit.load_style(ROOT / "docs/examples/style/tokens.json")
    for path in sorted((ROOT / "docs/examples").rglob("*.svg")):
        style = example if path.parent.name == "style" else figkit.DEFAULT
        assert check_figure(path, style.theme(style.split(path.stem)[1])) == [], path


def test_muted_text_on_the_page_fails(tmp_path: Path) -> None:
    theme = figkit.LIGHT
    assert contrast(theme.muted, theme.pages[0]) < 4.5

    found = check_figure(svg(tmp_path, text_figure(theme.muted)), theme)

    assert len(found) == 1
    assert f"text {theme.muted}" in found[0]
    assert "needs 4.5:1" in found[0]


def test_white_text_passes_on_a_dark_fill_only(tmp_path: Path) -> None:
    on_bar = check_figure(svg(tmp_path / "a", text_figure("#ffffff", "#1d1e22")), figkit.LIGHT)
    alone = check_figure(svg(tmp_path / "b", text_figure("#ffffff")), figkit.LIGHT)

    assert on_bar == []
    assert any("text #ffffff" in p for p in alone)


def test_white_text_passes_on_the_pixels_of_a_heatmap(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        ax.imshow(np.full((3, 3), 0.9), cmap=figkit.ramp_cmap(theme), vmin=0, vmax=1)
        ax.text(1, 1, "0.9", color="#ffffff", ha="center")
        return figure

    assert check_figure(svg(tmp_path, draw), figkit.LIGHT) == []


def test_close_series_drawn_together_fail_also_when_not_neighbours(tmp_path: Path) -> None:
    series = list(figkit.LIGHT.series)
    series[:3] = ["#2f5bd3", "#c0392b", "#3060d0"]
    style = style_with({"series": series})
    theme = style.theme("light")

    together = check_figure(svg(tmp_path / "a", lines_figure(["#2f5bd3", "#3060d0"])), theme)
    apart = check_figure(svg(tmp_path / "b", lines_figure(["#2f5bd3", "#c0392b"])), theme)

    assert any("series #2f5bd3 and #3060d0" in p and "deuteranopia" in p for p in together)
    assert any("apart, need 15" in p for p in together)
    assert apart == []


def test_check_figure_rejects_a_file_that_is_not_svg(tmp_path: Path) -> None:
    path = tmp_path / "figure.svg"
    path.write_text("<svg", encoding="utf-8")

    with pytest.raises(ValueError, match="not an SVG"):
        check_figure(path, figkit.LIGHT)


def test_cli_checks_the_svgs_with_a11y_only(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figkit.render(
        tmp_path / "figs", "label", text_figure(figkit.LIGHT.muted), outputs=(figkit.SVG,)
    )
    figkit.render(tmp_path / "paper", "label", text_figure("#1d1e22"), outputs=figkit.COLUMN)

    assert main(["check", str(tmp_path / "figs")]) == 0
    assert main(["check", str(tmp_path / "figs"), "--a11y"]) == 1
    assert f"label.svg: text {figkit.LIGHT.muted}" in capsys.readouterr().err
    assert main(["check", str(tmp_path / "paper"), "--width", "3.5", "--a11y"]) == 1
    assert "label.pdf: no label.svg, so --a11y cannot check its colours" in capsys.readouterr().err


def test_cli_reports_a_broken_svg_with_a11y_instead_of_crashing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "label.svg").write_text("<svg", encoding="utf-8")

    assert main(["check", str(tmp_path), "--any-width", "--a11y"]) == 1
    assert "label.svg: not an SVG" in capsys.readouterr().err


def test_a11y_needs_an_svg_for_each_png_of_a_chart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def ink(theme: figkit.Theme) -> Figure:
        figure: Figure = text_figure(theme.ink)(theme)
        return figure

    figkit.render(tmp_path / "web", "label", ink, outputs=figkit.WEB)
    figkit.render(tmp_path / "web", "photo", ink, outputs=figkit.PHOTO)
    figkit.render(tmp_path / "web", "card", ink, outputs=figkit.CARD)
    assert main(["check", str(tmp_path / "web"), "--a11y"]) == 0

    figkit.render(tmp_path / "web", "raster", ink, outputs=(figkit.PNG,))
    assert main(["check", str(tmp_path / "web")]) == 0
    capsys.readouterr()
    assert main(["check", str(tmp_path / "web"), "--a11y"]) == 1
    err = capsys.readouterr().err
    assert "raster.png: no raster.svg, so --a11y cannot check its colours" in err
    assert "label.png" not in err
    assert "photo.png" not in err


def test_a11y_passes_a_directory_of_photos_or_opaque_figures(tmp_path: Path) -> None:
    draw = text_figure("#1d1e22")
    figkit.render(tmp_path / "photos", "photo", draw, outputs=figkit.PHOTO)
    figkit.render(tmp_path / "cards", "card", draw, outputs=figkit.CARD)

    assert main(["check", str(tmp_path / "photos"), "--a11y"]) == 0
    assert main(["check", str(tmp_path / "cards"), "--a11y"]) == 0


def test_a11y_checks_the_svg_next_to_a_pdf_and_needs_one_per_pdf(tmp_path: Path) -> None:
    def ink(theme: figkit.Theme) -> Figure:
        figure: Figure = text_figure(theme.ink)(theme)
        return figure

    figkit.render(tmp_path, "both", ink, outputs=(figkit.SVG, figkit.PDF))
    assert check(tmp_path, a11y=True) == []

    figkit.render(tmp_path, "paper", ink, outputs=(figkit.PDF,))
    assert check(tmp_path) == []
    assert [p.split(":")[0] for p in check(tmp_path, a11y=True)] == ["paper-dark.pdf", "paper.pdf"]


def test_a11y_fails_on_a_directory_without_figures(tmp_path: Path) -> None:
    assert check(tmp_path, a11y=True) == ["no figures, so --a11y has no colours to check"]


@pytest.mark.parametrize("theme", figkit.THEMES, ids=lambda theme: theme.name)
def test_zone_labels_keep_their_contrast_on_every_tint(theme: figkit.Theme) -> None:
    for status in theme.status:
        figure, ax = plt.subplots()
        label = figkit.zone(ax, 0, 1, "zone", theme, status=status)
        red, green, blue, alpha = to_rgba(ax.patches[0].get_facecolor())
        for page in theme.pages:
            mixed = alpha * np.array([red, green, blue]) + (1 - alpha) * np.array(to_rgb(page))
            tint = to_hex((float(mixed[0]), float(mixed[1]), float(mixed[2])))
            assert contrast(str(label.get_color()), tint) >= 4.5, (status, page)
        plt.close(figure)
