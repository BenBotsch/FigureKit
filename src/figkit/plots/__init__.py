"""Small building blocks that keep figures of different projects alike.

The modules group them by what they touch: :mod:`~figkit.plots.axes` the furniture of an axes,
:mod:`~figkit.plots.annotate` text and lines on the plot, :mod:`~figkit.plots.charts` and
:mod:`~figkit.plots.basic` drawings, :mod:`~figkit.plots.steps` a figure of numbered steps,
:mod:`~figkit.plots.layout` panels and :mod:`~figkit.plots.colour` colours. Everything public is
also in :mod:`figkit`.
"""

from figkit.plots.annotate import (
    bar_labels,
    callout,
    line_labels,
    reference_line,
    value,
    zone,
)
from figkit.plots.axes import (
    Axis,
    category_axis,
    grid,
    legend_top,
    mono,
    mono_ticks,
    percent,
    title,
)
from figkit.plots.basic import histogram, labelled_scatter, slope_chart, stacked_bars
from figkit.plots.charts import band, box_plot, colour_bar, error_bars, heatmap, interval_plot
from figkit.plots.colour import hex_colour, ink_on, ramp_cmap
from figkit.plots.layout import panel_labels, small_multiples
from figkit.plots.steps import step_banner

__all__ = [
    "Axis",
    "band",
    "bar_labels",
    "box_plot",
    "callout",
    "category_axis",
    "colour_bar",
    "error_bars",
    "grid",
    "heatmap",
    "hex_colour",
    "histogram",
    "ink_on",
    "interval_plot",
    "labelled_scatter",
    "legend_top",
    "line_labels",
    "mono",
    "mono_ticks",
    "panel_labels",
    "percent",
    "ramp_cmap",
    "reference_line",
    "slope_chart",
    "small_multiples",
    "stacked_bars",
    "step_banner",
    "title",
    "value",
    "zone",
]
