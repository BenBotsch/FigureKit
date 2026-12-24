"""Text and lines on the plot: values, bar labels, reference lines, zones and callouts."""

from collections.abc import Iterable, Sequence
from typing import Any, Literal

import numpy as np
from matplotlib.axes import Axes
from matplotlib.container import BarContainer
from matplotlib.text import Annotation, Text

from figkit.language import localize
from figkit.plots.axes import Axis, mono
from figkit.theme import Theme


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
    side: Literal["left", "right"] = "right",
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
        side: Side of the line end the text stands on; ``left`` for the start of a line.
    """
    right = side == "right"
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
            xytext=(offset if right else -offset, placed[i] - wanted[i]),
            textcoords="offset points",
            ha="left" if right else "right",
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
