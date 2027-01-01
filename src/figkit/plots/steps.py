"""A row of numbered steps, such as the banner at the top of a README."""

from collections.abc import Sequence

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from matplotlib.text import Text

from figkit.export import WEB_WIDTH, complete_glyphs
from figkit.theme import Theme

# The export pads a drawing to the web width, so one data unit of this figure is one inch.
_WIDTH = WEB_WIDTH - 0.32
_HEIGHT = 1.22
_GAP = 0.12

# The box of each step with its texts from top to bottom.
_Steps = list[tuple[FancyBboxPatch, list[Text]]]


def step_banner(steps: Sequence[tuple[str, str]], theme: Theme) -> Figure:
    """Numbered steps side by side, each in a box with its name and a detail below it.

    The figure spans the web canvas and is 1.22 in high. To write it, bind the steps and pass the
    result to :func:`render`: ``functools.partial(figkit.step_banner, steps)``.

    Args:
        steps: Name and detail of each step in reading order. A detail may break into lines.
        theme: Theme of the figure.

    Returns:
        A new figure.

    Raises:
        ValueError: If there is no step, a text does not fit its box or a character has no glyph.
    """
    if not steps:
        msg = "step_banner needs at least one step"
        raise ValueError(msg)
    figure = plt.figure(figsize=(_WIDTH, _HEIGHT))
    try:
        boxes = _draw(figure, steps, theme)
        # The fit check lays the text out before render does, so it reports missing glyphs
        # itself. It measures without hinting, as the SVG draws the text. With hinting the widths
        # would change with the resolution.
        with complete_glyphs(), plt.rc_context({"text.hinting": "no_hinting"}):
            _check_fit(figure, boxes)
    except Exception:
        plt.close(figure)
        raise
    return figure


def _draw(figure: Figure, steps: Sequence[tuple[str, str]], theme: Theme) -> _Steps:
    """Draw a box with number, name and detail per step."""
    width = (_WIDTH - (len(steps) - 1) * _GAP) / len(steps)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set(xlim=(0, _WIDTH), ylim=(0, _HEIGHT))
    axes.axis("off")
    boxes: _Steps = []
    for index, (name, detail) in enumerate(steps):
        left = index * (width + _GAP)
        box = FancyBboxPatch(
            (left, 0.02),
            width,
            1.18,
            boxstyle="round,pad=0,rounding_size=0.08",
            facecolor="none",
            edgecolor=theme.axis,
            linewidth=1,
            clip_on=False,
        )
        axes.add_patch(box)
        x = left + 0.11
        number = axes.text(
            x, 1.03, str(index + 1), fontsize=theme.type.label, color=theme.series[0], va="center"
        )
        heading = axes.text(
            x,
            0.76,
            name,
            # Half a point above a title, so that each name reads as the heading of its step.
            fontsize=theme.type.title + 0.5,
            fontweight="semibold",
            color=theme.ink,
            va="center",
        )
        below = axes.text(
            x, 0.36, detail, fontsize=theme.type.tick, color=theme.secondary, va="center"
        )
        boxes.append((box, [number, heading, below]))
    return boxes


def _check_fit(figure: Figure, boxes: _Steps) -> None:
    """Fail when a text leaves its box or runs into the text below it."""
    figure.draw_without_rendering()
    for box, texts in boxes:
        frame = box.get_window_extent()
        floor = frame.y0
        for text in reversed(texts):
            extent = text.get_window_extent()
            if extent.x1 > frame.x1 or extent.y0 < floor or extent.y1 > frame.y1:
                msg = (
                    f"text {text.get_text()!r} does not fit the box of its step, "
                    "shorten it or use fewer steps"
                )
                raise ValueError(msg)
            floor = extent.y1
