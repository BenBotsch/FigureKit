"""The grid of a figure with several panels and the letters that name the panels."""

from collections.abc import Iterable, Sequence
from string import ascii_lowercase

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.text import Annotation

from figkit.export import WEB_WIDTH
from figkit.theme import Theme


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
