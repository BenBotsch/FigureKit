from dataclasses import replace
from functools import partial
from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from matplotlib.colors import to_hex
from matplotlib.patches import FancyBboxPatch

import figkit
from figkit.check import check

STEPS = [("Draw", "a function of\nthe theme"), ("Check", "pairs, text,\ncontrast")]


def test_step_banner_draws_the_steps_side_by_side_in_reading_order() -> None:
    with figkit.styled(figkit.LIGHT):
        figure = figkit.step_banner(STEPS, figkit.LIGHT)
    axes = figure.axes[0]
    boxes = [patch for patch in axes.patches if isinstance(patch, FancyBboxPatch)]

    assert [text.get_text() for text in axes.texts] == ["1", *STEPS[0], "2", *STEPS[1]]
    assert boxes[0].get_x() + boxes[0].get_width() < boxes[1].get_x()
    assert {to_hex(box.get_edgecolor()) for box in boxes} == {figkit.LIGHT.axis}
    number_name_detail = [to_hex(text.get_color()) for text in axes.texts[:3]]
    assert number_name_detail == [
        figkit.LIGHT.series[0],
        figkit.LIGHT.ink,
        figkit.LIGHT.secondary,
    ]
    plt.close(figure)


def test_step_banner_takes_its_text_sizes_from_the_style() -> None:
    larger = replace(figkit.LIGHT, type=replace(figkit.LIGHT.type, label=10, title=12, tick=9))
    with figkit.styled(larger):
        figure = figkit.step_banner(STEPS[:1], larger)

    assert [text.get_fontsize() for text in figure.axes[0].texts] == [10, 12.5, 9]
    plt.close(figure)


def test_step_banner_renders_in_both_themes_and_passes_the_check(tmp_path: Path) -> None:
    draw = partial(figkit.step_banner, STEPS)

    written = figkit.render(tmp_path, "banner", draw, outputs=(figkit.SVG,))

    assert [path.name for path in written] == ["banner.svg", "banner-dark.svg"]
    assert check(tmp_path) == []


def test_step_banner_needs_a_step() -> None:
    with pytest.raises(ValueError, match="needs at least one step"):
        figkit.step_banner([], figkit.LIGHT)


@pytest.mark.parametrize(
    "steps",
    [
        [("Reproducibility", "x")] * 5,
        [("Check", "pairs, text and contrast")] * 5,
        [("Check", "pairs")] * 12,
        [("Check", "one\ntwo\nthree\nfour\nfive\nsix")],
        [("one\ntwo\nthree", "x")],
    ],
    ids=["wide-name", "wide-detail", "too-many-steps", "tall-detail", "tall-name"],
)
def test_step_banner_refuses_a_text_that_does_not_fit_its_box(
    steps: list[tuple[str, str]],
) -> None:
    open_before = plt.get_fignums()

    with figkit.styled(figkit.LIGHT), pytest.raises(ValueError, match="does not fit the box"):
        figkit.step_banner(steps, figkit.LIGHT)

    assert plt.get_fignums() == open_before


# With hinting, the measured width of one line varies by up to 11 pt across resolutions.
@pytest.mark.parametrize("dpi", [50, 100, 200])
def test_step_banner_judges_a_line_alike_at_every_resolution(dpi: int) -> None:
    others = [("Check", "pairs")] * 4

    with figkit.styled(figkit.LIGHT), plt.rc_context({"figure.dpi": dpi}):
        # 69 pt wide in a box with room for 73 pt.
        plt.close(figkit.step_banner([("Draw", "data rules deploy"), *others], figkit.LIGHT))
        # 74 pt wide.
        with pytest.raises(ValueError, match="does not fit the box"):
            figkit.step_banner([("Draw", "light and dark, two"), *others], figkit.LIGHT)


# Only the top edge of the box catches this number with matplotlib 3.9.
def test_step_banner_refuses_a_number_that_leaves_the_top_of_its_box() -> None:
    tall = replace(figkit.LIGHT, type=replace(figkit.LIGHT.type, label=32, title=8))

    with figkit.styled(tall), pytest.raises(ValueError, match="text '1' does not fit"):
        figkit.step_banner([("a", "b")], tall)


def test_step_banner_closes_its_figure_after_a_malformed_step() -> None:
    open_before = plt.get_fignums()

    with pytest.raises(ValueError, match="unpack"):
        figkit.step_banner([("Draw", "a", "b")], figkit.LIGHT)  # type: ignore[list-item]

    assert plt.get_fignums() == open_before


# Matplotlib reports a formula only when it lays it out for the first time, so every test that
# expects the report has its own formula.
@pytest.mark.parametrize("detail", ["丑", "$丙$"], ids=["text", "formula"])
def test_step_banner_refuses_a_character_that_no_font_has(tmp_path: Path, detail: str) -> None:
    open_before = plt.get_fignums()
    draw = partial(figkit.step_banner, [("Draw", detail)])

    with pytest.raises(ValueError, match="missing glyphs"):
        figkit.render(tmp_path, "banner", draw, outputs=(figkit.SVG,))

    assert not list(tmp_path.iterdir())
    assert plt.get_fignums() == open_before
