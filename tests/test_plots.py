from dataclasses import replace
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.text import Annotation, Text

import figkit
from figkit.check import check


def test_line_labels_do_not_overlap() -> None:
    figure, ax = plt.subplots(figsize=(4, 3))
    ax.set_ylim(0, 1)
    labels = figkit.line_labels(ax, [(1, 0.50, "a"), (1, 0.51, "b"), (1, 0.9, "c")], figkit.LIGHT)

    def height(label: Annotation) -> float:
        return float(ax.transData.transform(label.xy)[1]) * 72 / figure.dpi + label.xyann[1]

    a, b = (height(label) for label in labels[:2])
    gap = figkit.tokens()["font"]["annotation"] * 1.35
    assert b - a == pytest.approx(gap)
    assert labels[2].xyann[1] == 0  # far enough away to stay at its line end
    assert {label.get_color() for label in labels} == {figkit.LIGHT.secondary}
    plt.close(figure)


def test_ink_on_picks_readable_text_for_a_fill() -> None:
    assert figkit.ink_on("#ffffff") == figkit.LIGHT.ink
    assert figkit.ink_on(figkit.LIGHT.ramp[-1]) == "#ffffff"
    assert figkit.hex_colour((1.0, 0.5, 0.0, 1.0)) == "#ff8000"


def test_reference_line_label_can_sit_left_of_a_vertical_line() -> None:
    figure, ax = plt.subplots()
    right = figkit.reference_line(ax, 0.5, "limit", figkit.LIGHT)
    left = figkit.reference_line(ax, 0.9, "limit", figkit.LIGHT, side="left")
    assert (right.get_horizontalalignment(), right.get_text()) == ("left", " limit")
    assert (left.get_horizontalalignment(), left.get_text()) == ("right", "limit ")
    plt.close(figure)


def test_helpers_take_the_type_of_their_theme() -> None:
    large = replace(figkit.LIGHT, type=replace(figkit.TYPE, annotation=12.0, mono="DejaVu Sans"))
    figure, ax = plt.subplots()
    text = figkit.value(ax, 0, 0, "1", large)
    [label] = figkit.line_labels(ax, [(1, 0.5, "a")], large)
    plt.close(figure)

    assert text.get_fontsize() == label.get_fontsize() == 12.0
    assert text.get_fontfamily() == ["DejaVu Sans"]
    assert figkit.mono(large) == "DejaVu Sans"
    assert figkit.mono() == figkit.TYPE.mono


def test_ramp_cmap_runs_from_the_first_to_the_last_ramp_colour() -> None:
    cmap = figkit.ramp_cmap(figkit.DARK)

    assert figkit.hex_colour(cmap(0.0)) == figkit.DARK.ramp[0]
    assert figkit.hex_colour(cmap(1.0)) == figkit.DARK.ramp[-1]


def test_band_lies_behind_its_line_in_the_series_colour() -> None:
    figure, ax = plt.subplots()
    (line,) = ax.plot([0, 1, 2], [1, 2, 3], color=figkit.LIGHT.series[1])
    shade = figkit.band(ax, [0, 1, 2], [0, 1, 2], [2, 3, 4], figkit.LIGHT, slot=1)

    assert (
        figkit.hex_colour(list(np.asarray(shade.get_facecolor())[0, :3])) == figkit.LIGHT.series[1]
    )
    assert shade.get_alpha() == 0.2
    assert shade.get_zorder() < line.get_zorder()
    plt.close(figure)


def test_error_bars_are_thin_lines_in_secondary_ink_without_caps() -> None:
    figure, ax = plt.subplots()
    bars = figkit.error_bars(ax, [0, 1], [1, 2], [[0.1, 0.2], [0.3, 0.4]], figkit.DARK, axis="x")

    data_line, caps, (lines,) = bars.lines
    assert data_line is None and not caps
    assert figkit.hex_colour(lines.get_colors()[0]) == figkit.DARK.secondary
    # Horizontal bars span x - lower to x + upper.
    ends = np.array([segment[:, 0] for segment in lines.get_segments()])
    assert ends == pytest.approx(np.array([[-0.1, 0.3], [0.8, 1.4]]))
    plt.close(figure)


def test_callout_points_at_its_target_from_an_offset() -> None:
    figure, ax = plt.subplots()
    note = figkit.callout(ax, "outlier", (2, 3), (-20, 15), figkit.LIGHT)

    assert note.xy == (2, 3)
    assert note.xyann == (-20, 15)
    assert (note.get_horizontalalignment(), note.get_verticalalignment()) == ("right", "bottom")
    assert note.get_color() == figkit.LIGHT.secondary
    assert note.get_fontsize() == figkit.LIGHT.type.annotation
    assert note.arrow_patch is not None
    plt.close(figure)


def test_small_multiples_share_axes_and_label_only_the_outer_panels() -> None:
    figure, panels = figkit.small_multiples(5, columns=3, height=1.5)

    assert len(panels) == 5 and len(figure.axes) == 5
    assert tuple(figure.get_size_inches()) == pytest.approx((figkit.WEB_WIDTH, 3.0))
    panels[0].set_ylim(0, 7)
    assert panels[4].get_ylim() == (0, 7)

    # Panel 2 has no panel below it, so it keeps its x labels.
    x_labels = [ax.xaxis.get_major_ticks()[0].label1.get_visible() for ax in panels]
    y_labels = [ax.yaxis.get_major_ticks()[0].label1.get_visible() for ax in panels]
    assert x_labels == [False, False, True, True, True]
    assert y_labels == [True, False, False, True, False]
    plt.close(figure)


def test_small_multiples_need_a_panel() -> None:
    with pytest.raises(ValueError, match="at least one panel"):
        figkit.small_multiples(0)


def test_new_helpers_render_within_the_canvas(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, panels = figkit.small_multiples(3)
        x = np.arange(5)
        for slot, ax in enumerate(panels):
            ax.plot(x, x * 0.1, color=theme.series[slot])
            figkit.band(ax, x, x * 0.1 - 0.05, x * 0.1 + 0.05, theme, slot=slot)
            figkit.error_bars(ax, x, x * 0.1, 0.03, theme)
        figkit.callout(panels[0], "start", (0, 0), (15, 15), theme)
        return figure

    paths = figkit.render(tmp_path, "multiples", draw)
    assert len(paths) == 4
    assert check(tmp_path) == []


def test_heatmap_writes_readable_values_and_names() -> None:
    figure, ax = plt.subplots()
    image = figkit.heatmap(
        ax, [[0.0, 0.25], [0.5, 1.0]], figkit.LIGHT, rows=["a", "b"], columns=["c", "d"]
    )

    assert [t.get_text() for t in ax.texts] == ["0.00", "0.25", "0.50", "1.00"]
    assert [t.get_position() for t in ax.texts] == [(0, 0), (1, 0), (0, 1), (1, 1)]
    assert (ax.texts[0].get_color(), ax.texts[3].get_color()) == (figkit.LIGHT.ink, "#ffffff")
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["c", "d"]
    assert image.get_clim() == (0, 1)
    plt.close(figure)


def test_heatmap_takes_labels_and_limits_and_leaves_nan_empty() -> None:
    figure, (left, right) = plt.subplots(1, 2)
    image = figkit.heatmap(
        left, [[0.2, np.nan]], figkit.DARK, labels=[[12, 0]], limits=(0, 1), fmt=None
    )
    figkit.heatmap(right, [[3, 3]], figkit.DARK, fmt=None)

    assert [t.get_text() for t in left.texts] == ["12"]
    assert image.get_clim() == (0, 1)
    assert not right.texts
    assert len(left.get_xticks()) == len(left.get_yticks()) == 0
    plt.close(figure)


def test_heatmap_takes_names_as_an_array() -> None:
    figure, ax = plt.subplots()
    names: Any = np.array(["a", "b"])
    figkit.heatmap(ax, np.eye(2), figkit.LIGHT, rows=names, columns=names)

    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b"]
    plt.close(figure)


@pytest.mark.parametrize(
    ("values", "options", "message"),
    [
        ([1, 2], {}, "needs a matrix"),
        ([[np.nan]], {}, "finite value"),
        ([[1, 2]], {"labels": [["a"]]}, "labels have the shape"),
        ([[1, 2]], {"rows": ["a", "b"]}, "2 names for 1 rows"),
        ([[1, 2]], {"columns": ["a"]}, "1 names for 2 columns"),
    ],
)
def test_heatmap_rejects_what_does_not_fit(
    values: Any, options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.heatmap(ax, values, figkit.LIGHT, **options)
    plt.close(figure)


def test_colour_bar_is_as_high_as_the_cells() -> None:
    figure, ax = plt.subplots(figsize=(3, 5))
    image = figkit.heatmap(ax, np.eye(3), figkit.LIGHT)
    bar = figkit.colour_bar(image, figkit.LIGHT, "share")
    figure.draw_without_rendering()

    cells, scale = ax.get_window_extent(), bar.ax.get_window_extent()
    assert (scale.y0, scale.y1) == pytest.approx((cells.y0, cells.y1))
    assert scale.x0 > cells.x1
    assert bar.ax.get_ylabel() == "share"
    plt.close(figure)


def test_heatmap_with_colour_bar_renders_in_german(tmp_path: Path) -> None:
    drawn: list[Figure] = []

    def draw(code: str, theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        figkit.colour_bar(figkit.heatmap(ax, [[0.0, 0.5], [0.5, 1.0]], theme), theme)
        drawn.append(figure)
        return figure

    text = {code: figkit.Caption("Matrix", "A matrix.") for code in ("de", "en")}
    figkit.write_manifest(tmp_path, [figkit.page(tmp_path, "m", draw, text)])

    assert check(tmp_path) == []
    labels = [{t.get_text() for ax in f.axes for t in ax.findobj(Text)} for f in drawn]
    assert any("0,50" in found and "0,2" in found for found in labels)
    assert any("0.50" in found and "0.2" in found for found in labels)


def test_panel_labels_stand_left_of_the_axes_on_the_line_of_the_title() -> None:
    figure, panels = figkit.small_multiples(2)
    figkit.title(panels[0], "One", figkit.LIGHT, subtitle="moves the title up")
    figkit.title(panels[1], "Two", figkit.LIGHT)
    labels = figkit.panel_labels(panels, figkit.LIGHT)
    figure.draw_without_rendering()

    assert [label.get_text() for label in labels] == ["(a)", "(b)"]
    for ax, label in zip(panels, labels, strict=True):
        assert label.get_window_extent().x1 < ax.get_window_extent().x0
        (heading,) = (t for t in ax.findobj(Text) if t.get_text() in {"One", "Two"})
        baselines = [t.get_transform().transform(t.get_position())[1] for t in (heading, label)]
        assert baselines[0] == pytest.approx(baselines[1])
    plt.close(figure)


def test_panel_labels_take_the_form_of_a_journal() -> None:
    figure, panels = figkit.small_multiples(3)
    labels = figkit.panel_labels(panels, figkit.LIGHT, labels="ABC", fmt="{}")

    assert [label.get_text() for label in labels] == ["A", "B", "C"]
    with pytest.raises(ValueError, match="2 labels for 3 panels"):
        figkit.panel_labels(panels, figkit.LIGHT, labels="AB")
    with pytest.raises(ValueError, match="26 labels for 27 panels"):
        figkit.panel_labels(panels * 9, figkit.LIGHT)
    plt.close(figure)


def test_panel_labels_stay_in_a_headless_paper_figure(tmp_path: Path) -> None:
    drawn: list[str] = []

    def draw(theme: figkit.Theme) -> Figure:
        figure, panels = figkit.small_multiples(3)
        figkit.title(panels[0], "Title", theme)
        figkit.panel_labels(panels, theme)
        drawn.extend(t.get_text() for t in figure.findobj(Text))
        return figure

    figkit.render(tmp_path, "p", draw, figkit.TWO_COLUMNS, headless=True)

    assert {"(a)", "(b)", "(c)"} <= set(drawn)
    assert "Title" not in drawn
    assert check(tmp_path, width=figkit.TWO_COLUMNS_WIDTH) == []


def test_box_plot_draws_groups_in_the_series_colour() -> None:
    figure, ax = plt.subplots()
    parts = figkit.box_plot(
        ax, [[1, 2, 3, 4, 40], [2, 3, np.nan, 4]], figkit.DARK, names=["a", "b"], slot=1
    )

    colour = figkit.DARK.series[1]
    assert len(parts["boxes"]) == 2
    assert parts["boxes"][0].get_edgecolor()[:3] == pytest.approx(to_rgb(colour))
    assert parts["boxes"][0].get_facecolor()[3] == pytest.approx(0.25)
    assert [list(m.get_ydata()) for m in parts["medians"]] == [[3, 3], [3, 3]]
    assert list(parts["fliers"][0].get_ydata()) == [40]
    assert not parts["caps"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b"]
    plt.close(figure)


def test_box_plot_with_points_keeps_empty_and_single_groups() -> None:
    figure, ax = plt.subplots()
    parts = figkit.box_plot(ax, [[5.0], [np.nan], [1, 2, 3]], figkit.LIGHT, points=True)

    assert len(parts["boxes"]) == 2
    assert not any(len(f.get_ydata()) for f in parts["fliers"])
    offsets = [np.asarray(c.get_offsets()) for c in ax.collections]
    assert [len(o) for o in offsets] == [1, 3]
    assert abs(offsets[1][:, 0] - 2).max() <= 0.12
    assert ax.get_xlim() == pytest.approx((-0.6, 2.6))
    assert len(ax.get_xticks()) == 0
    again, other = plt.subplots()
    figkit.box_plot(other, [[5.0], [np.nan], [1, 2, 3]], figkit.LIGHT, points=True)
    assert np.array_equal(np.asarray(other.collections[1].get_offsets()), offsets[1])
    plt.close(figure)
    plt.close(again)


@pytest.mark.parametrize(
    ("groups", "options", "message"),
    [
        ([[np.nan], []], {}, "finite value"),
        ([[1, 2]], {"names": ["a", "b"]}, "2 names for 1 groups"),
    ],
)
def test_box_plot_rejects_what_does_not_fit(
    groups: list[list[float]], options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.box_plot(ax, groups, figkit.LIGHT, **options)
    plt.close(figure)


def test_box_plot_renders_and_passes_the_checks(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 3))
        groups = [np.linspace(0, 1, 20) + i for i in range(3)]
        figkit.box_plot(ax, groups, theme, names=["a", "b", "c"], points=True)
        return figure

    paths = figkit.render(tmp_path, "boxes", draw)
    assert len(paths) == 4
    assert check(tmp_path, a11y=True) == []


def test_interval_plot_draws_rows_from_the_top_and_keeps_empty_ones() -> None:
    figure, ax = plt.subplots()
    labels = figkit.interval_plot(
        ax,
        [0.5, np.nan, 0.8],
        [(0.4, 0.6), (0.1, 0.2), (0.7, 0.95)],
        figkit.DARK,
        names=["a", "b", "c"],
        slot=1,
    )

    assert [t.get_text() for t in labels] == ["0.50", "0.80"]
    assert [t.xy for t in labels] == [(0.6, 0), (0.95, 2)]
    segments = ax.collections[0].get_segments()  # type: ignore[attr-defined]
    assert [s.tolist() for s in segments] == [[[0.4, 0], [0.6, 0]], [[0.7, 2], [0.95, 2]]]
    assert list(np.asarray(ax.lines[0].get_xdata())) == [0.5, 0.8]
    assert ax.lines[0].get_color() == figkit.DARK.series[1]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b", "c"]
    assert ax.get_ylim() == pytest.approx((2.6, -0.6))
    plt.close(figure)


def test_interval_plot_takes_texts_as_labels() -> None:
    figure, ax = plt.subplots()
    labels = figkit.interval_plot(
        ax, [np.nan, 2], [(1, 3), (1, 3)], figkit.LIGHT, labels=["none", "2 of 3"]
    )
    assert [t.get_text() for t in labels] == ["2 of 3"]
    assert len(ax.get_yticks()) == 0
    plt.close(figure)


@pytest.mark.parametrize(
    ("values", "intervals", "options", "message"),
    [
        ([], [], {}, "needs a finite row, got 0 rows"),
        ([np.nan], [(0, 1)], {}, "needs a finite row"),
        ([1, 2], [(0, 3)], {}, "1 intervals for 2 values"),
        ([1], [(0, 2)], {"names": ["a", "b"]}, "2 names for 1 values"),
        ([1], [(0, 2)], {"labels": []}, "0 labels for 1 values"),
        ([5], [(0.2, 0.3)], {}, "row 0: 5 is outside its interval 0.2 to 0.3"),
    ],
)
def test_interval_plot_rejects_what_does_not_fit(
    values: list[float], intervals: list[tuple[float, float]], options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.interval_plot(ax, values, intervals, figkit.LIGHT, **options)
    plt.close(figure)


def test_zone_shades_a_range_of_either_axis_behind_the_marks() -> None:
    figure, (left, right) = plt.subplots(1, 2)
    upright = figkit.zone(left, 2, 3, "warning", figkit.LIGHT)
    level = figkit.zone(right, 2, 3, "alert", figkit.LIGHT, status="critical", axis="y")

    for ax, status in ((left, "warning"), (right, "critical")):
        patch = ax.patches[0]
        assert patch.get_facecolor()[:3] == pytest.approx(to_rgb(figkit.LIGHT.status[status]))
        assert patch.get_zorder() == 0
    figure.canvas.draw()
    for ax, label in ((left, upright), (right, level)):
        zone, text = ax.patches[0].get_window_extent(), label.get_window_extent()
        assert zone.x0 < text.x0
        assert text.y1 < zone.y1
    assert upright.get_horizontalalignment() == "left"
    assert level.get_horizontalalignment() == "right"
    plt.close(figure)


@pytest.mark.parametrize(
    ("low", "high", "status", "message"),
    [
        (2, 2, "warning", "low < high"),
        (3, 2, "warning", "low < high"),
        (0, float("inf"), "warning", "finite ends"),
        (0, 1, "bad", "no status 'bad', the theme has good"),
    ],
)
def test_zone_rejects_empty_ranges_and_unknown_status(
    low: float, high: float, status: str, message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.zone(ax, low, high, "zone", figkit.LIGHT, status=status)
    plt.close(figure)


def test_interval_plot_values_follow_the_language(tmp_path: Path) -> None:
    found: list[str] = []

    def draw(language: str, theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        figkit.zone(ax, 0.8, 1, "good", theme, status="good")
        labels = figkit.interval_plot(ax, [0.5], [(0.4, 0.6)], theme, names=["a"])
        found.append(f"{language} {labels[0].get_text()}")
        return figure

    text = {
        "en": figkit.Caption(
            "Latency", "One model at 0.50, between 0.40 and 0.60, in the good zone."
        ),
        "de": figkit.Caption(
            "Latenz", "Ein Modell bei 0,50, zwischen 0,40 und 0,60, in der guten Zone."
        ),
    }
    figkit.write_manifest(tmp_path, [figkit.page(tmp_path, "intervals", draw, text)])

    assert set(found) == {"en 0.50", "de 0,50"}
    assert check(tmp_path, a11y=True) == []


def test_legend_top_puts_all_entries_in_one_row_above_the_axes() -> None:
    figure, ax = plt.subplots()
    ax.plot([0, 1], label="a")
    ax.plot([1, 0], label="b")
    ax.plot([1, 1], label="c")

    def rows(legend: Any) -> int:
        figure.canvas.draw()
        return len({round(text.get_window_extent().y0) for text in legend.get_texts()})

    assert rows(figkit.legend_top(ax)) == 1
    assert rows(figkit.legend_top(ax, ncols=2)) == 2
    plt.close(figure)


def test_mono_ticks_set_the_mono_font_on_the_chosen_axis() -> None:
    figure, ax = plt.subplots()
    ax.set_xticks([0, 1], ["id", "name"])
    ax.set_yticks([0, 1], ["a", "b"])
    figure.canvas.draw()

    figkit.mono_ticks(ax, "x")
    mono = figkit.mono(None)
    assert {label.get_fontfamily()[0] for label in ax.get_xticklabels()} == {mono}
    assert {label.get_fontfamily()[0] for label in ax.get_yticklabels()} != {mono}

    figkit.mono_ticks(ax)
    assert {label.get_fontfamily()[0] for label in ax.get_yticklabels()} == {mono}
    plt.close(figure)


def test_colour_bar_needs_an_image_on_axes_of_a_figure() -> None:
    image = plt.imshow([[0, 1]])
    image.remove()

    with pytest.raises(ValueError, match="must be on axes of a figure"):
        figkit.colour_bar(image, figkit.LIGHT)
    plt.close("all")
