from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

import figkit
from figkit.check import check
from figkit.language import speaking


def test_histogram_counts_every_finite_value_once() -> None:
    figure, ax = plt.subplots()
    values = [1, 2, 2, 3, 3, 3, np.nan, np.inf]

    bars = figkit.histogram(ax, values, figkit.LIGHT, bins=3)

    assert np.asarray(bars.datavalues).sum() == 6
    assert ax.get_ylim()[0] == 0
    assert {to_hex(patch.get_facecolor()) for patch in bars} == {figkit.LIGHT.series[0]}
    plt.close(figure)


def test_histogram_leaves_a_hairline_between_neighbouring_bars() -> None:
    figure, ax = plt.subplots()
    bars = figkit.histogram(ax, [1, 2, 3, 4], figkit.LIGHT, bins=[0, 2, 4, 6])

    first, second = bars.patches[:2]
    assert first.get_x() + first.get_width() < second.get_x()
    assert second.get_x() - first.get_x() == pytest.approx(2)
    plt.close(figure)


def test_histogram_takes_limits_and_the_density() -> None:
    figure, ax = plt.subplots()
    bars = figkit.histogram(ax, [0, 1, 1, 9], figkit.DARK, bins=2, limits=(0, 2), density=True)

    # Density integrates to one over the values that count: the 9 is outside the limits.
    heights = np.asarray(bars.datavalues)
    assert (heights * 1.0).sum() == pytest.approx(1.0)
    assert heights[1] == pytest.approx(2 / 3)
    plt.close(figure)


@pytest.mark.parametrize("values", [[], [np.nan, np.inf]])
def test_histogram_needs_a_finite_value(values: Any) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match="needs a finite value"):
        figkit.histogram(ax, values, figkit.LIGHT)
    plt.close(figure)


def test_stacked_bars_put_each_series_on_top_of_the_one_before() -> None:
    figure, ax = plt.subplots()
    parts = figkit.stacked_bars(
        ax, [[1, 2], [3, 0], [5, 5]], figkit.LIGHT, names=["a", "b"], series=["x", "y", "z"]
    )

    assert [[bar.get_y() for bar in part] for part in parts] == [[0, 0], [1, 2], [4, 2]]
    assert [[bar.get_height() for bar in part] for part in parts] == [[1, 2], [3, 0], [5, 5]]
    colours = [to_hex(part.patches[0].get_facecolor()) for part in parts]
    assert colours == list(figkit.LIGHT.series[:3])
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b"]
    handles, names = ax.get_legend_handles_labels()
    assert names == ["x", "y", "z"] and len(handles) == 3
    plt.close(figure)


def test_horizontal_stacked_bars_start_at_the_top_and_write_the_values() -> None:
    figure, ax = plt.subplots()
    with speaking("de"):
        parts = figkit.stacked_bars(
            ax, [[1.5, 2], [0, 3]], figkit.LIGHT, names=["a", "b"], horizontal=True, fmt="{:.1f}"
        )

    assert [bar.get_x() for bar in parts[1]] == [1.5, 2]
    assert ax.get_ylim()[0] > ax.get_ylim()[1]
    assert sorted(t.get_text() for t in ax.texts) == ["", "1,5", "2,0", "3,0"]
    plt.close(figure)


def test_stacked_bar_values_are_written_in_the_ink_that_reads_on_the_segment() -> None:
    figure, ax = plt.subplots()
    parts = figkit.stacked_bars(ax, [[1], [1]], figkit.LIGHT, fmt="{:.0f}")

    for part, text in zip(parts, ax.texts, strict=True):
        fill = to_hex(part.patches[0].get_facecolor())
        assert to_hex(text.get_color()) == figkit.ink_on(fill)
    plt.close(figure)


@pytest.mark.parametrize(
    ("values", "options", "message"),
    [
        ([], {}, "matrix of finite values"),
        ([[1, -1]], {}, "matrix of finite values"),
        ([[1, np.nan]], {}, "matrix of finite values"),
        ([1, 2], {}, "matrix of finite values"),
        ([[1]] * 30, {}, "30 series, but the theme has"),
        ([[1, 2]], {"names": ["a"]}, "1 names for 2"),
        ([[1, 2]], {"series": ["a", "b"]}, "2 series for 1"),
    ],
)
def test_stacked_bars_reject_what_does_not_fit(
    values: Any, options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.stacked_bars(ax, values, figkit.LIGHT, **options)
    plt.close(figure)


def test_line_labels_can_stand_left_of_the_line_start() -> None:
    figure, ax = plt.subplots()
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    (label,) = figkit.line_labels(ax, [(0, 0.5, "a")], figkit.LIGHT, offset=4, side="left")

    assert label.get_horizontalalignment() == "right"
    assert label.xyann[0] == -4
    plt.close(figure)


def slope(theme: figkit.Theme, **options: Any) -> tuple[Figure, Any, list[Any]]:
    figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 3))
    labels = figkit.slope_chart(
        ax, [0.5, 0.52, 0.9], [0.6, 0.5, 0.8], theme, names=["a", "b", "c"], **options
    )
    return figure, ax, labels


def test_slope_chart_draws_a_line_per_item_with_both_ends_labelled() -> None:
    figure, ax, labels = slope(figkit.LIGHT, columns=("2024", "2025"), fmt="{:.1f}")

    assert [line.get_xdata().tolist() for line in ax.lines] == [[0, 1]] * 3
    assert ax.lines[0].get_ydata().tolist() == [0.5, 0.6]
    assert [label.get_text() for label in labels] == [
        "a  0.5",
        "b  0.5",
        "c  0.9",
        "0.6  a",
        "0.5  b",
        "0.8  c",
    ]
    assert {label.get_horizontalalignment() for label in labels[:3]} == {"right"}
    assert {label.get_horizontalalignment() for label in labels[3:]} == {"left"}
    assert [t.get_text() for t in ax.get_xticklabels()] == ["2024", "2025"]
    assert not ax.get_yticks().size
    plt.close(figure)


def test_slope_chart_keeps_close_labels_apart() -> None:
    figure, _, labels = slope(figkit.LIGHT)
    figure.canvas.draw()

    for column in (labels[:3], labels[3:]):
        boxes = [label.get_window_extent() for label in column]
        for i, first in enumerate(boxes):
            assert not any(first.overlaps(other) for other in boxes[i + 1 :])
    plt.close(figure)


def test_slope_chart_mutes_the_lines_that_are_not_highlighted() -> None:
    figure, ax, _ = slope(figkit.DARK, highlight=[2])

    colours = [to_hex(line.get_color()) for line in ax.lines]
    assert colours == [figkit.DARK.muted, figkit.DARK.muted, figkit.DARK.series[0]]
    plt.close(figure)


def test_slope_chart_values_follow_the_language() -> None:
    with speaking("de"):
        figure, _, labels = slope(figkit.LIGHT)

    assert labels[0].get_text() == "a  0,50"
    plt.close(figure)


@pytest.mark.parametrize(
    ("before", "after", "names", "options", "message"),
    [
        ([], [], [], {}, "same number of items"),
        ([1, 2], [1], ["a", "b"], {}, "same number of items"),
        ([1], [1], ["a", "b"], {}, "same number of items"),
        ([1], [np.nan], ["a"], {}, "finite values"),
        ([1], [1], ["a"], {"highlight": [1]}, r"highlight \[1\] is not an item of 1"),
    ],
)
def test_slope_chart_rejects_what_does_not_fit(
    before: Any, after: Any, names: Any, options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.slope_chart(ax, before, after, figkit.LIGHT, names=names, **options)
    plt.close(figure)


def scatter(theme: figkit.Theme, x: Any, y: Any, names: Any) -> tuple[Figure, Any, list[Any]]:
    figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 3))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    return figure, ax, figkit.labelled_scatter(ax, x, y, names, theme)


def test_scatter_labels_stand_right_of_points_that_have_room() -> None:
    figure, ax, labels = scatter(figkit.LIGHT, [2, 6], [3, 7], ["a", "b"])

    assert [label.get_text() for label in labels] == ["a", "b"]
    assert {label.get_horizontalalignment() for label in labels} == {"left"}
    assert len(ax.collections) == 1
    plt.close(figure)


def test_scatter_labels_do_not_cover_each_other_or_the_points() -> None:
    x = [4.0, 4.1, 4.2, 4.0, 4.15, 9.9]
    y = [5.0, 5.0, 5.05, 5.1, 4.95, 5.0]
    names = ["alpha", "beta", "gamma", "delta", "epsilon", "edge"]
    figure, _, labels = scatter(figkit.LIGHT, x, y, names)
    figure.canvas.draw()

    boxes = [label.get_window_extent() for label in labels]
    for i, first in enumerate(boxes):
        assert not any(first.overlaps(other) for other in boxes[i + 1 :]), names[i]
    assert (
        len({(label.get_horizontalalignment(), label.get_verticalalignment()) for label in labels})
        > 1
    )
    # A label at the right edge turns to the left, to stay within the axes.
    assert labels[-1].get_horizontalalignment() == "right"
    plt.close(figure)


def test_scatter_leaves_out_points_without_a_position() -> None:
    figure, ax, labels = scatter(figkit.DARK, [1, np.nan, 3], [1, 2, np.nan], ["a", "b", "c"])

    assert [label.get_text() for label in labels] == ["a"]
    assert len(ax.collections[0].get_offsets()) == 1
    plt.close(figure)


@pytest.mark.parametrize(
    ("x", "y", "names", "message"),
    [
        ([1, 2], [1], ["a", "b"], "do not fit"),
        ([1], [1], ["a", "b"], "do not fit"),
        ([np.nan], [1], ["a"], "finite position"),
    ],
)
def test_scatter_rejects_what_does_not_fit(x: Any, y: Any, names: Any, message: str) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.labelled_scatter(ax, x, y, names, figkit.LIGHT)
    plt.close(figure)


def test_new_charts_render_and_pass_the_checks(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, axes = plt.subplots(2, 2, figsize=(figkit.WEB_WIDTH, 6))
        figkit.histogram(axes[0, 0], np.arange(30) % 7, theme, bins=7)
        figkit.stacked_bars(axes[0, 1], [[1, 2], [2, 1]], theme, names=["a", "b"], fmt="{:.0f}")
        figkit.slope_chart(axes[1, 0], [1, 2], [2, 1], theme, names=["a", "b"])
        figkit.labelled_scatter(axes[1, 1], [1, 2], [1, 2], ["a", "b"], theme)
        return figure

    figkit.render(tmp_path, "new", draw, outputs=(figkit.SVG,))

    assert check(tmp_path) == []
