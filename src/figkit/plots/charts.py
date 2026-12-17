"""Drawings that fill an axes: heatmap, bands, error bars, intervals and box plots."""

from collections.abc import Sequence
from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.collections import PolyCollection
from matplotlib.colorbar import Colorbar
from matplotlib.colors import to_rgba
from matplotlib.container import ErrorbarContainer
from matplotlib.image import AxesImage
from matplotlib.text import Annotation
from mpl_toolkits.axes_grid1 import make_axes_locatable

from figkit.language import localize
from figkit.plots.annotate import value
from figkit.plots.axes import Axis, category_axis, mono
from figkit.plots.colour import hex_colour, ink_on, ramp_cmap
from figkit.theme import Theme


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
