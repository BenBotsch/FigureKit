"""Everyday charts: histogram, stacked bars, slope chart and scatter plot with labels."""

from collections.abc import Sequence
from typing import Any, Literal

import numpy as np
from matplotlib.axes import Axes
from matplotlib.container import BarContainer
from matplotlib.text import Annotation
from matplotlib.transforms import Bbox

from figkit.language import localize
from figkit.plots.annotate import line_labels
from figkit.plots.axes import category_axis, mono
from figkit.plots.colour import ink_on
from figkit.theme import Theme

_Rule = Literal["auto", "fd", "doane", "scott", "stone", "rice", "sturges", "sqrt"]


def histogram(
    ax: Axes,
    values: Sequence[float] | np.ndarray[Any, Any],
    theme: Theme,
    *,
    bins: int | Sequence[float] | _Rule = "auto",
    limits: tuple[float, float] | None = None,
    density: bool = False,
    slot: int = 0,
) -> BarContainer:
    """Distribution of one measure as bars without gaps in value, in the colour of series ``slot``.

    A hairline of space between the bars keeps them apart in one colour. NaN values are left out.
    Compare groups with :func:`box_plot` or with small multiples that share their axes; stacked
    histograms hide the shape of every group but the lowest.

    Args:
        ax: Axes to draw on; the y axis starts at zero.
        values: The sample.
        theme: Theme of the figure.
        bins: Number of bins, their edges or a rule of :func:`numpy.histogram_bin_edges`.
        limits: Lowest and highest value that counts, by default those of the sample.
        density: Show the share of the sample per unit instead of the count.
        slot: Series colour of the bars.

    Returns:
        The bars, for :func:`bar_labels`.

    Raises:
        ValueError: If the sample has no finite value.
    """
    data = np.asarray(values, dtype=float).ravel()
    data = data[np.isfinite(data)]
    if data.size == 0:
        msg = "a histogram needs a finite value, got none"
        raise ValueError(msg)
    counts, edges = (
        np.histogram(data, bins, limits, density=True)
        if density
        else np.histogram(data, bins, limits)
    )
    widths = np.diff(edges)
    bars = ax.bar(
        edges[:-1] + 0.03 * widths,
        counts,
        width=0.94 * widths,
        align="edge",
        color=theme.series[slot],
        linewidth=0,
        zorder=2,
    )
    ax.set_ylim(bottom=0)
    return bars


def stacked_bars(
    ax: Axes,
    values: Sequence[Sequence[float]] | np.ndarray[Any, Any],
    theme: Theme,
    *,
    names: Sequence[str] | None = None,
    series: Sequence[str] | None = None,
    horizontal: bool = False,
    fmt: str | None = None,
    width: float = 0.6,
) -> list[BarContainer]:
    """Parts of a whole per category, one segment per series, in the series colours in order.

    Stacking suits parts of a total, such as errors by kind or time by stage. Only the lowest
    segment has a common baseline, so use it for few series and read the others by their labels.

    Args:
        ax: Axes to draw on; the categories stand at 0, 1, 2 … and the first one is at the top of
            horizontal bars.
        values: One row per series, one column per category; not negative.
        theme: Theme of the figure.
        names: Names of the categories; without them the axis has no ticks.
        series: Names of the series, which :func:`legend_top` shows.
        horizontal: Draw bars to the right instead of upwards.
        fmt: Format of the value written in each segment, in the language of the figure; segments
            of 0 stay empty. Without it, the segments have no text.
        width: Thickness of the bars, as a share of the distance between them.

    Returns:
        One container of bars per series.

    Raises:
        ValueError: If ``values`` is not a matrix of finite, non-negative values, has more rows than
            the theme has series colours, or if ``names`` or ``series`` do not fit its shape.
    """
    data = np.asarray(values, dtype=float)
    if data.ndim != 2 or data.size == 0 or not np.isfinite(data).all() or (data < 0).any():
        msg = "stacked bars need a matrix of finite values that are not negative"
        raise ValueError(msg)
    rows, columns = data.shape
    if rows > len(theme.series):
        msg = f"{rows} series, but the theme has {len(theme.series)} colours"
        raise ValueError(msg)
    for what, given, expected in (("names", names, columns), ("series", series, rows)):
        if given is not None and len(given) != expected:
            msg = f"{len(given)} {what} for {expected}"
            raise ValueError(msg)

    positions = np.arange(columns)
    base = np.zeros(columns)
    containers: list[BarContainer] = []
    for i, row in enumerate(data):
        colour = theme.series[i]
        label = series[i] if series is not None else None
        if horizontal:
            container = ax.barh(
                positions, row, width, left=base, color=colour, linewidth=0, label=label, zorder=2
            )
        else:
            container = ax.bar(
                positions, row, width, bottom=base, color=colour, linewidth=0, label=label, zorder=2
            )
        if fmt is not None:
            ax.bar_label(
                container,
                labels=[localize(fmt.format(v)) if v else "" for v in row],
                label_type="center",
                fontfamily=mono(theme),
                fontsize=theme.type.annotation,
                color=ink_on(colour),
            )
        containers.append(container)
        base = base + row

    ticks = list(names) if names is not None else []
    if horizontal:
        ax.set_yticks(range(len(ticks)), ticks)
        ax.set_ylim(columns - 0.4, -0.6)
        category_axis(ax, "y")
    else:
        ax.set_xticks(range(len(ticks)), ticks)
        ax.set_xlim(-0.6, columns - 0.4)
        category_axis(ax, "x")
    return containers


def slope_chart(
    ax: Axes,
    before: Sequence[float] | np.ndarray[Any, Any],
    after: Sequence[float] | np.ndarray[Any, Any],
    theme: Theme,
    *,
    names: Sequence[str],
    columns: tuple[str, str] = ("before", "after"),
    fmt: str = "{:.2f}",
    highlight: Sequence[int] | None = None,
) -> list[Annotation]:
    """Change of several items between two points: a line from the first value to the second.

    Every line has its name and values at both ends, so no legend is needed and the labels are
    pushed apart where lines run close. With ``highlight`` the other lines are muted, which shows
    the few that the figure is about. Call this after the figure size is final, as with
    :func:`line_labels`.

    Args:
        ax: Axes to draw on; the two columns stand at 0 and 1 on the x axis, the y axis is hidden.
        before: Value of each item at the first point.
        after: Value of each item at the second point.
        theme: Theme of the figure.
        names: Name of each item.
        columns: Names of the two points, below the columns.
        fmt: Format of the values, in the language of the figure.
        highlight: Indices of the items in the first series colour; the rest is muted.

    Returns:
        The labels, the ones of the first column first.

    Raises:
        ValueError: If the lengths differ, a value is not finite, there is no item or an index of
            ``highlight`` does not exist.
    """
    start = np.asarray(before, dtype=float).ravel()
    end = np.asarray(after, dtype=float).ravel()
    count = start.size
    if count == 0 or end.size != count or len(names) != count:
        msg = (
            f"a slope chart needs the same number of items, "
            f"got {count} before, {end.size} after and {len(names)} names"
        )
        raise ValueError(msg)
    if not (np.isfinite(start).all() and np.isfinite(end).all()):
        msg = "a slope chart needs finite values"
        raise ValueError(msg)
    marked = set(range(count)) if highlight is None else set(highlight)
    if not marked <= set(range(count)):
        msg = f"highlight {sorted(marked - set(range(count)))} is not an item of {count}"
        raise ValueError(msg)

    for i in range(count):
        colour = theme.series[0] if i in marked else theme.muted
        ax.plot(
            [0, 1],
            [start[i], end[i]],
            "-o",
            color=colour,
            linewidth=1.5,
            markersize=5,
            zorder=3 if i in marked else 2,
        )
    ax.set_xticks([0, 1], list(columns))
    ax.set_xlim(-0.6, 1.6)
    category_axis(ax, "x")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)

    shown = [
        (localize(fmt.format(a)), localize(fmt.format(b))) for a, b in zip(start, end, strict=True)
    ]
    left = [(0.0, start[i], f"{names[i]}  {shown[i][0]}") for i in range(count)]
    right = [(1.0, end[i], f"{shown[i][1]}  {names[i]}") for i in range(count)]
    return line_labels(ax, left, theme, side="left") + line_labels(ax, right, theme)


def labelled_scatter(
    ax: Axes,
    x: Sequence[float] | np.ndarray[Any, Any],
    y: Sequence[float] | np.ndarray[Any, Any],
    names: Sequence[str],
    theme: Theme,
    *,
    size: float = 30,
    slot: int = 0,
    offset: float = 6,
) -> list[Annotation]:
    """Scatter plot with the name of every point next to it, placed so that texts stay apart.

    Each name goes to the first of eight places around its point, right of it first, where it
    covers no other name and no other point and stays within the axes; if none is free, to the one
    with the fewest hits. Points with a NaN are left out. Call this after the limits and the
    figure size are final, as with :func:`line_labels`.

    Args:
        ax: Axes to draw on.
        x: Horizontal position of each point.
        y: Vertical position of each point.
        names: Name of each point.
        theme: Theme of the figure.
        size: Area of a marker in square points.
        slot: Series colour of the markers.
        offset: Distance of a name from its point, in points.

    Returns:
        The labels of the points that are drawn, in order.

    Raises:
        ValueError: If the lengths differ or no point has a finite position.
    """
    px = np.asarray(x, dtype=float).ravel()
    py = np.asarray(y, dtype=float).ravel()
    if px.size != py.size or len(names) != px.size:
        msg = f"{px.size} x, {py.size} y and {len(names)} names do not fit"
        raise ValueError(msg)
    finite = np.isfinite(px) & np.isfinite(py)
    if not finite.any():
        msg = "a scatter plot needs a point with a finite position"
        raise ValueError(msg)
    keep = [i for i in range(px.size) if finite[i]]
    ax.scatter(px[keep], py[keep], s=size, color=theme.series[slot], linewidths=0, zorder=3)
    return _place(ax, [(px[i], py[i], names[i]) for i in keep], theme, size, offset)


_Horizontal = Literal["left", "center", "right"]
_Vertical = Literal["bottom", "center", "top"]

# Places around a point as (dx, dy) in units of the offset, with the alignment of the text.
_PLACES: tuple[tuple[int, int, _Horizontal, _Vertical], ...] = (
    (1, 0, "left", "center"),
    (-1, 0, "right", "center"),
    (0, 1, "center", "bottom"),
    (0, -1, "center", "top"),
    (1, 1, "left", "bottom"),
    (1, -1, "left", "top"),
    (-1, 1, "right", "bottom"),
    (-1, -1, "right", "top"),
)


def _place(
    ax: Axes,
    points: Sequence[tuple[float, float, str]],
    theme: Theme,
    size: float,
    offset: float,
) -> list[Annotation]:
    """Annotate ``points`` with the least crowded of the places around each."""
    figure = ax.get_figure()
    scale = (figure.dpi if figure is not None else 72) / 72
    radius = (size**0.5 / 2 + 1) * scale
    # Every marker is an obstacle for the names, and each placed name is one for the next.
    taken = []
    for x, y, _ in points:
        cx, cy = ax.transData.transform((x, y))
        taken.append(Bbox([[cx - radius, cy - radius], [cx + radius, cy + radius]]))
    frame = ax.get_window_extent()
    labels: list[Annotation] = []
    for x, y, name in points:
        label = ax.annotate(
            name,
            xy=(x, y),
            xytext=(offset, 0),
            textcoords="offset points",
            fontsize=theme.type.annotation,
            color=theme.secondary,
            annotation_clip=False,
        )
        best = (len(taken) + 5, 0)
        choice = _PLACES[0]
        for rank, (dx, dy, ha, va) in enumerate(_PLACES):
            label.set_position((dx * offset, dy * offset))
            label.set_horizontalalignment(ha)
            label.set_verticalalignment(va)
            box = label.get_window_extent()
            hits = sum(box.overlaps(other) for other in taken)
            inside = frame.contains(box.x0, box.y0) and frame.contains(box.x1, box.y1)
            score = (hits + (0 if inside else 4), rank)
            if score < best:
                best, choice = score, (dx, dy, ha, va)
        dx, dy, ha, va = choice
        label.set_position((dx * offset, dy * offset))
        label.set_horizontalalignment(ha)
        label.set_verticalalignment(va)
        taken.append(label.get_window_extent())
        labels.append(label)
    return labels
