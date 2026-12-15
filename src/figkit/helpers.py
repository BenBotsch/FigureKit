"""Small building blocks that keep figures of different projects alike."""

from collections.abc import Iterable, Sequence
from string import ascii_lowercase
from typing import Any, Literal

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes
from matplotlib.collections import PolyCollection
from matplotlib.colorbar import Colorbar
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.container import BarContainer, ErrorbarContainer
from matplotlib.figure import Figure
from matplotlib.image import AxesImage
from matplotlib.legend import Legend
from matplotlib.text import Annotation, Text
from matplotlib.ticker import PercentFormatter
from mpl_toolkits.axes_grid1 import make_axes_locatable

from figkit.export import WEB_WIDTH
from figkit.language import headless, localize
from figkit.theme import DEFAULT, TYPE, Style, Theme

Axis = Literal["x", "y"]


def mono(theme: Theme | None = None) -> str:
    """Family of numbers and identifiers: values, feature names, code.

    Without a theme it is the family of the bundled style.
    """
    return (theme.type if theme is not None else TYPE).mono


def hex_colour(rgba: Sequence[float]) -> str:
    """``#rrggbb`` of an RGB(A) tuple in 0..1, as a colormap returns it."""
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgba[:3])


def _luminance(colour: str) -> float:
    r, g, b = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ink_on(colour: str, style: Style | None = None) -> str:
    """Dark or white text, whichever reads better on a fill of ``colour``.

    The dark text is the darkest ink of ``style``, by default of the bundled style.
    """
    if _luminance(colour) <= 0.5:
        return "#ffffff"
    return min(((style or DEFAULT).themes), key=lambda t: _luminance(t.ink)).ink


def title(ax: Axes, text: str, theme: Theme, subtitle: str | None = None) -> None:
    """Title at the top left of the axes, with an optional line of explanation below it.

    The subtitle takes the space where :func:`legend_top` would go; with a subtitle, put the
    legend inside the axes. In a headless figure (see :func:`figkit.render`) both are left out,
    because the page shows them.
    """
    if headless():
        return
    size = theme.type
    if subtitle is None:
        ax.set_title(text)
        return
    gap = 6
    ax.set_title(text, pad=gap + size.label * 1.25 + 4)
    ax.annotate(
        subtitle,
        xy=(0, 1),
        xycoords="axes fraction",
        xytext=(0, gap),
        textcoords="offset points",
        va="bottom",
        ha="left",
        fontsize=size.label,
        color=theme.secondary,
    )


def legend_top(ax: Axes, ncols: int | None = None, **kwargs: Any) -> Legend:
    """Legend in one row at the top right, on the line of the title."""
    handles, _ = ax.get_legend_handles_labels()
    return ax.legend(
        loc="lower right",
        bbox_to_anchor=(1.0, 1.0),
        ncols=ncols or len(handles),
        borderaxespad=0.3,
        columnspacing=1.2,
        **kwargs,
    )


def grid(ax: Axes, axis: Axis | Literal["both"] = "y") -> None:
    """Hairline grid along one axis, behind the data."""
    ax.grid(True, axis=axis)
    ax.set_axisbelow(True)


def percent(ax: Axes, axis: Axis = "y", decimals: int = 0) -> None:
    """Show the axis from 0 to 1 as 0 % to 100 %."""
    target = ax.yaxis if axis == "y" else ax.xaxis
    # PercentFormatter puts the sign right after the number; render adds the space of German.
    target.set_major_formatter(PercentFormatter(xmax=1, decimals=decimals))


def category_axis(ax: Axes, axis: Axis = "y") -> None:
    """Axis of category names: no spine and no tick marks, the names stand on their own."""
    ax.tick_params(axis=axis, length=0, pad=6)
    ax.spines["left" if axis == "y" else "bottom"].set_visible(False)


def mono_ticks(ax: Axes, axis: Axis = "y", theme: Theme | None = None) -> None:
    """Set the tick labels of an axis in the mono font, for identifiers such as column names."""
    labels = ax.get_yticklabels() if axis == "y" else ax.get_xticklabels()
    for label in labels:
        label.set_fontfamily(mono(theme))


def value(ax: Axes, x: float, y: float, text: str, theme: Theme, **kwargs: Any) -> Text:
    """A number on the plot, in mono and ink."""
    options: dict[str, Any] = {
        "fontfamily": mono(theme),
        "fontsize": theme.type.annotation,
        "color": theme.ink,
    }
    return ax.text(x, y, text, **(options | kwargs))


def bar_labels(
    ax: Axes,
    bars: BarContainer,
    theme: Theme,
    *,
    labels: Iterable[str] | None = None,
    fmt: str = "{:.2f}",
    padding: float = 3,
) -> list[Annotation]:
    """Values at the ends of bars, in mono and in the secondary ink.

    Values formatted with ``fmt`` follow the language of the figure, ``0,93`` in German; texts
    passed as ``labels`` stay as given.
    """
    texts = (
        list(labels)
        if labels is not None
        else [localize(fmt.format(v)) for v in np.asarray(bars.datavalues)]
    )
    result: list[Annotation] = ax.bar_label(
        bars,
        labels=texts,
        padding=padding,
        fontfamily=mono(theme),
        fontsize=theme.type.annotation,
        color=theme.secondary,
    )
    return result


def reference_line(
    ax: Axes,
    position: float,
    label: str,
    theme: Theme,
    *,
    axis: Axis = "x",
    colour: str | None = None,
    where: float = 1.0,
    side: Literal["left", "right"] = "right",
) -> Text:
    """A thin line at a fixed value (threshold, chance level, alert limit) with its label.

    ``where`` is the position of the label along the line in axes coordinates. The label sits
    above a horizontal line, and on ``side`` of a vertical one; use ``left`` near the right edge.
    """
    line_colour = colour or theme.muted
    small: dict[str, Any] = {"fontsize": theme.type.annotation, "color": theme.secondary}
    if axis == "x":
        ax.axvline(position, color=line_colour, linewidth=1, zorder=1)
        return ax.text(
            position,
            where,
            f" {label}" if side == "right" else f"{label} ",
            transform=ax.get_xaxis_transform(),
            ha="left" if side == "right" else "right",
            va="top",
            **small,
        )
    ax.axhline(position, color=line_colour, linewidth=1, zorder=1)
    return ax.text(
        where,
        position,
        label,
        transform=ax.get_yaxis_transform(),
        ha="right" if where >= 0.5 else "left",
        va="bottom",
        **small,
    )


def zone(
    ax: Axes,
    low: float,
    high: float,
    label: str,
    theme: Theme,
    *,
    status: str = "warning",
    axis: Axis = "x",
    where: float = 1.0,
) -> Annotation:
    """A shaded range of values with its label, such as the warning or alert range of a metric.

    The zone lies behind everything else in a light tint of the status colour. The label names it,
    because a status colour never stands alone.

    Args:
        ax: Axes to draw on; the zone widens their limits if it reaches beyond the data.
        low: Lower end of the range; on a log axis above 0.
        high: Upper end of the range.
        label: Name of the zone, inside it at its lower end for ``axis="x"`` and below its upper
            end for ``axis="y"``.
        theme: Theme of the figure.
        status: ``good``, ``warning``, ``serious`` or ``critical``.
        axis: Axis of the values; ``x`` gives an upright zone, ``y`` a level one.
        where: Position of the label along the zone, in axes coordinates.

    Returns:
        The label.

    Raises:
        ValueError: If the range is empty or not finite or the theme has no such status.
    """
    if not (np.isfinite(low) and np.isfinite(high) and low < high):
        msg = f"a zone needs finite ends with low < high, got {low} and {high}"
        raise ValueError(msg)
    if status not in theme.status:
        msg = f"no status {status!r}, the theme has {', '.join(theme.status)}"
        raise ValueError(msg)
    tint: dict[str, Any] = {
        "color": theme.status[status],
        "alpha": 0.14,  # Stronger tints cost the text on them its contrast.
        "linewidth": 0,
        "zorder": 0,
    }
    right = axis == "y" and where >= 0.5
    if axis == "x":
        ax.axvspan(low, high, **tint)
    else:
        ax.axhspan(low, high, **tint)
    return ax.annotate(
        label,
        xy=(low, where) if axis == "x" else (where, high),
        xycoords=ax.get_xaxis_transform() if axis == "x" else ax.get_yaxis_transform(),
        xytext=(-4 if right else 4, -2),
        textcoords="offset points",
        ha="right" if right else "left",
        va="top",
        fontsize=theme.type.annotation,
        color=theme.ink,
        annotation_clip=False,
    )


def line_labels(
    ax: Axes,
    items: Sequence[tuple[float, float, str]],
    theme: Theme,
    *,
    offset: float = 5,
) -> list[Annotation]:
    """Names at the ends of lines, pushed apart vertically so that they do not overlap.

    Direct labels make a legend unnecessary and carry the identity of series whose colour has
    little contrast against the page. The text is in the secondary ink; the line next to it
    carries the colour. Call this after the limits and the figure size are final.

    Args:
        ax: Axes of the lines.
        items: ``(x, y, text)`` of each line end, in data coordinates.
        theme: Theme of the figure.
        offset: Distance from the line end to the text, in points.
    """
    size = theme.type.annotation
    spacing = size * 1.35
    figure = ax.get_figure()
    dpi = figure.dpi if figure is not None else 72
    wanted = [float(ax.transData.transform((x, y))[1]) * 72 / dpi for x, y, _ in items]
    placed = _spread(wanted, spacing)
    return [
        ax.annotate(
            text,
            xy=(x, y),
            xytext=(offset, placed[i] - wanted[i]),
            textcoords="offset points",
            ha="left",
            va="center",
            fontsize=size,
            color=theme.secondary,
            annotation_clip=False,
        )
        for i, (x, y, text) in enumerate(items)
    ]


def _spread(wanted: Sequence[float], spacing: float) -> list[float]:
    """Positions at least ``spacing`` apart, each group of crowded labels centred on its targets."""
    order = sorted(range(len(wanted)), key=lambda i: wanted[i])
    groups: list[list[int]] = []
    for i in order:
        groups.append([i])
        # Merge with the group below while the two overlap, and centre the merged group again.
        while len(groups) > 1:
            low, high = groups[-2], groups[-1]
            if _start(low, wanted, spacing) + len(low) * spacing <= _start(high, wanted, spacing):
                break
            groups[-2:] = [low + high]
    placed = [0.0] * len(wanted)
    for group in groups:
        start = _start(group, wanted, spacing)
        for k, i in enumerate(group):
            placed[i] = start + k * spacing
    return placed


def _start(group: Sequence[int], wanted: Sequence[float], spacing: float) -> float:
    centre = sum(wanted[i] for i in group) / len(group)
    return centre - (len(group) - 1) * spacing / 2


def ramp_cmap(theme: Theme) -> LinearSegmentedColormap:
    """Colormap of the sequential ramp of ``theme``, from low to high, for heatmaps.

    :func:`heatmap` draws with it. Pair it with :func:`ink_on` and :func:`hex_colour` for values
    on the cells of other drawings.
    """
    return LinearSegmentedColormap.from_list(f"ramp-{theme.name}", theme.ramp)


def heatmap(
    ax: Axes,
    values: Any,
    theme: Theme,
    *,
    rows: Sequence[str] | None = None,
    columns: Sequence[str] | None = None,
    labels: Any = None,
    fmt: str | None = "{:.2f}",
    limits: tuple[float, float] | None = None,
) -> AxesImage:
    """Matrix on the sequential ramp with a value in every cell, such as a confusion matrix.

    Values formatted with ``fmt`` follow the language of the figure, ``0,93`` in German. The text
    of a cell is dark or white, whichever reads better on its colour. Cells that are not finite,
    such as NaN, stay empty.

    Args:
        ax: Axes to draw on; the cells are square unless ``ax.set_aspect("auto")`` follows.
        values: Matrix that the colours show, the first row at the top.
        theme: Theme of the figure.
        rows: Names of the rows; without them the axis has no ticks.
        columns: Names of the columns; without them the axis has no ticks.
        labels: Matrix of texts for the cells instead of the values, such as counts on a matrix
            of rates. They stay as given.
        fmt: Format of the values, ``None`` for cells without text.
        limits: Values at the two ends of the ramp, by default the lowest and the highest value.
            Figures that are compared need the same limits.

    Returns:
        The image, for :func:`colour_bar`.

    Raises:
        ValueError: If ``values`` is not a matrix with a finite value, or if ``labels``, ``rows``
            or ``columns`` do not fit its shape.
    """
    matrix = np.ma.masked_invalid(np.asarray(values, dtype=float))
    if matrix.ndim != 2 or matrix.count() == 0:
        msg = f"a heatmap needs a matrix with a finite value, got the shape {matrix.shape}"
        raise ValueError(msg)
    texts = None if labels is None else np.asarray(labels, dtype=object)
    if texts is not None and texts.shape != matrix.shape:
        msg = f"labels have the shape {texts.shape}, the values {matrix.shape}"
        raise ValueError(msg)
    for kind, names, count in (
        ("rows", rows, matrix.shape[0]),
        ("columns", columns, matrix.shape[1]),
    ):
        if names is not None and len(names) != count:
            msg = f"{len(names)} names for {count} {kind}"
            raise ValueError(msg)

    low, high = limits if limits is not None else (float(matrix.min()), float(matrix.max()))
    cmap = ramp_cmap(theme)
    image = ax.imshow(matrix, cmap=cmap, vmin=low, vmax=high)
    for (i, j), number in np.ndenumerate(matrix.filled(np.nan)):
        if np.isnan(number) or (texts is None and fmt is None):
            continue
        text = str(texts[i, j]) if texts is not None else localize(str(fmt).format(number))
        ink = ink_on(hex_colour(tuple(cmap(image.norm(number)))))
        value(ax, j, i, text, theme, ha="center", va="center", color=ink)
    # Names may come as an array or a pandas index, which have no truth value.
    across, down = (list(names) if names is not None else [] for names in (columns, rows))
    ax.set_xticks(range(len(across)), across)
    ax.set_yticks(range(len(down)), down)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    return image


def colour_bar(image: AxesImage, theme: Theme, label: str | None = None) -> Colorbar:
    """Scale of the colours of a :func:`heatmap`, right of its axes and as high as the cells.

    The ticks are numbers in mono; ``figkit.percent(bar.ax)`` writes them as percentages.

    Raises:
        ValueError: If the image is not on axes of a figure.
    """
    ax = image.axes
    if ax is None or ax.figure is None:
        msg = "the image of a colour bar must be on axes of a figure"
        raise ValueError(msg)
    # Axes of the divider follow the square cells, which axes cut from the figure would not.
    side = make_axes_locatable(ax).append_axes("right", size=0.12, pad=0.12)
    bar = ax.figure.colorbar(image, cax=side)
    # One image instead of 256 vector strips, between which viewers show hairlines.
    if bar.solids is not None:
        bar.solids.set_rasterized(True)
    bar.outline.set_visible(False)
    side.tick_params(length=0, labelfontfamily=mono(theme))
    if label is not None:
        bar.set_label(label)
    return bar


def band(
    ax: Axes,
    x: Sequence[float] | np.ndarray[Any, Any],
    low: Sequence[float] | np.ndarray[Any, Any],
    high: Sequence[float] | np.ndarray[Any, Any],
    theme: Theme,
    *,
    slot: int = 0,
    opacity: float = 0.2,
) -> PolyCollection:
    """Shaded interval around a line, such as a confidence band, in the colour of series ``slot``.

    The band has no edge and lies behind the lines, so the line of the same series stays on top.
    """
    return ax.fill_between(
        x, low, high, color=theme.series[slot], alpha=opacity, linewidth=0, zorder=1
    )


def error_bars(
    ax: Axes,
    x: Sequence[float] | np.ndarray[Any, Any],
    y: Sequence[float] | np.ndarray[Any, Any],
    error: Any,
    theme: Theme,
    *,
    axis: Axis = "y",
    colour: str | None = None,
) -> ErrorbarContainer:
    """Thin error bars without caps at the points ``(x, y)``, without markers or a line.

    ``error`` is what :meth:`~matplotlib.axes.Axes.errorbar` takes: one value, one per point or
    a ``(2, n)`` pair of lower and upper distances. ``axis`` is the direction of the bars. The
    colour is the secondary ink, so the bars read as a measure of the marks and not as marks.
    """
    spread = {"yerr" if axis == "y" else "xerr": error}
    return ax.errorbar(
        x,
        y,
        **spread,
        fmt="none",
        ecolor=colour or theme.secondary,
        elinewidth=1,
        capsize=0,
        zorder=3,
    )


def interval_plot(
    ax: Axes,
    values: Sequence[float] | np.ndarray[Any, Any],
    intervals: Sequence[tuple[float, float]] | np.ndarray[Any, Any],
    theme: Theme,
    *,
    names: Sequence[str] | None = None,
    slot: int = 0,
    labels: Sequence[str] | None = None,
    fmt: str = "{:.2f}",
) -> list[Annotation]:
    """Values with their uncertainty, one row each: a dot on the line of its interval.

    The first row is at the top. The value stands right of its interval in ink,
    which also reads on a :func:`zone`: formatted with ``fmt`` in the language of the figure, or
    the text from ``labels``. A row with a NaN keeps its place and name but stays empty.

    Args:
        ax: Axes to draw on; the rows stand at 0, 1, 2 … on the y axis.
        values: Value of each row, such as a mean.
        intervals: ``(low, high)`` of each row, the ends and not the distances from the value.
        theme: Theme of the figure.
        names: Names of the rows; without them the axis has no ticks.
        slot: Series colour of the dots and lines.
        labels: Texts instead of the formatted values, one per row.
        fmt: Format of the values.

    Returns:
        The value labels of the rows that are not empty.

    Raises:
        ValueError: If the lengths differ, no row is finite or a value is outside its interval.
    """
    middle = np.asarray(values, dtype=float).ravel()
    rows = middle.size
    for what, given in (("intervals", intervals), ("names", names), ("labels", labels)):
        if given is not None and len(given) != rows:
            msg = f"{len(given)} {what} for {rows} values"
            raise ValueError(msg)
    ends = np.asarray(intervals, dtype=float).reshape(rows, 2)
    start, end = ends[:, 0], ends[:, 1]
    finite = np.isfinite(middle) & np.isfinite(ends).all(axis=1)
    filled = [i for i in range(rows) if finite[i]]
    if not filled:
        msg = f"an interval plot needs a finite row, got {rows} rows"
        raise ValueError(msg)
    for i in filled:
        if not start[i] <= middle[i] <= end[i]:
            msg = f"row {i}: {middle[i]:g} is outside its interval {start[i]:g} to {end[i]:g}"
            raise ValueError(msg)

    colour = theme.series[slot]
    ax.hlines(filled, start[filled], end[filled], color=colour, linewidth=3, alpha=0.35, zorder=2)
    ax.plot(middle[filled], filled, "o", color=colour, markersize=7, zorder=3)
    ticks = list(names) if names is not None else []
    ax.set_yticks(range(len(ticks)), ticks)
    ax.set_ylim(rows - 0.4, -0.6)
    category_axis(ax, "y")
    return [
        ax.annotate(
            labels[i] if labels is not None else localize(fmt.format(middle[i])),
            xy=(end[i], i),
            xytext=(6, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontfamily=mono(theme),
            fontsize=theme.type.annotation,
            color=theme.ink,
            annotation_clip=False,
        )
        for i in filled
    ]


def box_plot(
    ax: Axes,
    groups: Sequence[Any],
    theme: Theme,
    *,
    names: Sequence[str] | None = None,
    slot: int = 0,
    points: bool = False,
    seed: int = 0,
) -> dict[str, list[Any]]:
    """Box plots of several groups side by side, in the colour of series ``slot``.

    Each box spans the middle half of a group, its line the median and its whiskers the values
    within 1.5 box lengths; values beyond are dots. With ``points`` every value is a dot instead,
    spread a little sideways by a fixed ``seed``, which shows small groups honestly. NaN values are
    left out, and a group without values keeps its place and name but has no box.

    Args:
        ax: Axes to draw on; the groups stand at 0, 1, 2 … on the x axis.
        groups: Values of each group, such as lists or arrays.
        theme: Theme of the figure.
        names: Names of the groups below the boxes; without them the axis has no ticks.
        slot: Series colour of the boxes.
        points: Draw every value as a dot, instead of only the values beyond the whiskers.
        seed: Seed of the sideways spread of the dots, so a figure renders the same each time.

    Returns:
        The artists of :meth:`~matplotlib.axes.Axes.boxplot`, by kind.

    Raises:
        ValueError: If no group has a finite value or ``names`` does not fit the groups.
    """
    values = [np.asarray(group, dtype=float).ravel() for group in groups]
    values = [group[np.isfinite(group)] for group in values]
    if not any(group.size for group in values):
        msg = f"a box plot needs a group with a finite value, got {len(values)} groups"
        raise ValueError(msg)
    if names is not None and len(names) != len(values):
        msg = f"{len(names)} names for {len(values)} groups"
        raise ValueError(msg)

    colour = theme.series[slot]
    filled = [i for i, group in enumerate(values) if group.size]
    line = {"color": colour, "linewidth": 1}
    parts = ax.boxplot(
        [values[i] for i in filled],
        positions=filled,
        widths=0.5,
        patch_artist=True,
        showcaps=False,
        showfliers=not points,
        # A see-through fill with a solid edge, so the box reads on every page.
        boxprops={"facecolor": to_rgba(colour, 0.25), "edgecolor": colour, "linewidth": 1},
        whiskerprops=line,
        medianprops={"color": colour, "linewidth": 2},
        flierprops={
            "marker": "o",
            "markersize": 3,
            "markerfacecolor": "none",
            "markeredgecolor": colour,
        },
        zorder=2,
    )
    if points:
        rng = np.random.default_rng(seed)
        for i in filled:
            spread = rng.uniform(-0.12, 0.12, values[i].size)
            ax.scatter(i + spread, values[i], s=8, color=colour, linewidths=0, zorder=3)
    labels = list(names) if names is not None else []
    ax.set_xticks(range(len(labels)), labels)
    ax.set_xlim(-0.6, len(values) - 0.4)
    category_axis(ax, "x")
    return parts


def callout(
    ax: Axes,
    text: str,
    xy: tuple[float, float],
    offset: tuple[float, float],
    theme: Theme,
    **kwargs: Any,
) -> Annotation:
    """A note that points at ``xy`` with a thin arrow, for an outlier or an event.

    ``offset`` places the text relative to the point in points, such as ``(30, 20)`` for up and
    to the right, so the note keeps its distance whatever the axis limits are.
    """
    dx, dy = offset
    options: dict[str, Any] = {
        "xytext": offset,
        "textcoords": "offset points",
        "ha": "left" if dx >= 0 else "right",
        "va": "bottom" if dy >= 0 else "top",
        "fontsize": theme.type.annotation,
        "color": theme.secondary,
        "arrowprops": {
            "arrowstyle": "-|>",
            "color": theme.muted,
            "linewidth": 0.8,
            "shrinkA": 2,
            "shrinkB": 3,
            "mutation_scale": 7,
        },
        "annotation_clip": False,
    }
    return ax.annotate(text, xy, **(options | kwargs))


def small_multiples(
    count: int,
    *,
    columns: int = 3,
    height: float = 1.8,
    sharex: bool = True,
    sharey: bool = True,
) -> tuple[Figure, list[Axes]]:
    """A grid of ``count`` small charts on the full canvas width that share their axes.

    Shared axes make the panels comparable at a glance. Inner panels keep their ticks but not
    their tick labels, and cells beyond ``count`` are removed.

    Args:
        count: Number of panels.
        columns: Panels per row, fewer when ``count`` is smaller.
        height: Height of one row in inches.
        sharex: Share the x axis between all panels.
        sharey: Share the y axis between all panels.

    Returns:
        The figure and its ``count`` axes, row by row.

    Raises:
        ValueError: If ``count`` or ``columns`` is less than 1.
    """
    if count < 1 or columns < 1:
        msg = f"small_multiples needs at least one panel and column, got {count} and {columns}"
        raise ValueError(msg)
    columns = min(columns, count)
    rows = -(-count // columns)
    figure, grid_ = plt.subplots(
        rows,
        columns,
        figsize=(WEB_WIDTH, height * rows),
        sharex=sharex,
        sharey=sharey,
        squeeze=False,
    )
    cells = list(grid_.flat)
    for spare in cells[count:]:
        spare.remove()
    panels = cells[:count]
    for index, ax in enumerate(panels):
        # Set both sides explicitly: subplots hides the x labels of every row but the last,
        # yet the last panel of a column keeps them when the row below it is short.
        ax.tick_params(axis="x", labelbottom=not (sharex and index + columns < count))
        ax.tick_params(axis="y", labelleft=not (sharey and index % columns))
    return figure, panels


def panel_labels(
    panels: Iterable[Axes],
    theme: Theme,
    *,
    labels: Sequence[str] | None = None,
    fmt: str = "({})",
) -> list[Annotation]:
    """Letters (a), (b), (c) at the panels of a figure, for references in a paper.

    Each letter stands left of the axes on the line of the title, so the titles stay aligned
    with their axes. Call it after the titles are set, since a subtitle moves that line. A
    headless figure keeps the letters, because its text refers to them.

    Args:
        panels: Axes in reading order, such as those of :func:`small_multiples`.
        theme: Theme of the figure.
        labels: One label per panel instead of the letters from ``a``, such as ``"ABC"``.
        fmt: Format of a label; ``"{}"`` leaves out the parentheses.

    Raises:
        ValueError: If there is not one label per panel, or no letter left after ``z``.
    """
    axes = list(panels)
    names = ascii_lowercase[: len(axes)] if labels is None else labels
    if len(names) != len(axes):
        msg = f"{len(names)} labels for {len(axes)} panels"
        raise ValueError(msg)
    return [
        ax.annotate(
            fmt.format(name),
            xy=(0, 1),
            xycoords=ax.title.get_transform(),
            xytext=(-4, 0),
            textcoords="offset points",
            ha="right",
            va="baseline",
            fontsize=theme.type.label,
            fontweight="semibold",
            color=theme.ink,
            annotation_clip=False,
        )
        for ax, name in zip(axes, names, strict=True)
    ]
