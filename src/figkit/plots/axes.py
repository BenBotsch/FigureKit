"""The furniture of an axes: title, legend, grid, tick formats and the mono font."""

from typing import Any, Literal

from matplotlib.axes import Axes
from matplotlib.legend import Legend
from matplotlib.ticker import PercentFormatter

from figkit.language import headless
from figkit.theme import TYPE, Theme

Axis = Literal["x", "y"]


def mono(theme: Theme | None = None) -> str:
    """Family of numbers and identifiers: values, feature names, code.

    Without a theme it is the family of the bundled style.
    """
    return (theme.type if theme is not None else TYPE).mono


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
