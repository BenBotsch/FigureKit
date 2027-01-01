"""One figure style for every project.

Draw a figure as a function of the :class:`Theme` and let :func:`render` write it::

    import matplotlib.pyplot as plt
    import figkit

    def draw(theme: figkit.Theme) -> plt.Figure:
        figure, ax = plt.subplots(figsize=(6.4, 3.4))
        ax.plot([1, 2, 3], [0.4, 0.7, 0.8], color=theme.series[0], label="model")
        figkit.title(ax, "Validation F1", theme)
        return figure

    figkit.render(Path("docs/figures"), "f1", draw)

This writes ``f1.svg``, ``f1-dark.svg``, ``f1.png`` and ``f1-dark.png``, all transparent. For a
website, :func:`page` writes the figure without its title per language, ``f1.de.svg`` and
``f1.en.svg``, and :func:`write_manifest` lists them with their titles and alt texts.
"""

from figkit.export import (
    CARD,
    CARD_INCHES,
    COLUMN,
    COLUMN_WIDTH,
    PDF,
    PHOTO,
    PNG,
    RASTER_DPI,
    SVG,
    TWO_COLUMNS,
    TWO_COLUMNS_WIDTH,
    WEB,
    WEB_WIDTH,
    Draw,
    Output,
    canvas,
    check_text,
    complete_glyphs,
    path_for,
    render,
    save,
)
from figkit.fonts import register_fonts
from figkit.language import headless, language, localize, number
from figkit.manifest import Caption, page
from figkit.manifest import entry as page_entry
from figkit.manifest import write as write_manifest
from figkit.plots import (
    band,
    bar_labels,
    box_plot,
    callout,
    category_axis,
    colour_bar,
    error_bars,
    grid,
    heatmap,
    hex_colour,
    histogram,
    ink_on,
    interval_plot,
    labelled_scatter,
    legend_top,
    line_labels,
    mono,
    mono_ticks,
    panel_labels,
    percent,
    ramp_cmap,
    reference_line,
    slope_chart,
    small_multiples,
    stacked_bars,
    step_banner,
    title,
    value,
    zone,
)
from figkit.project import Project, project, project_style
from figkit.rcparams import rc, styled
from figkit.theme import (
    DARK,
    DEFAULT,
    LIGHT,
    THEMES,
    TYPE,
    Style,
    StyleError,
    Theme,
    Typography,
    load_style,
    parse_style,
    tokens,
)

__all__ = [
    "CARD",
    "CARD_INCHES",
    "COLUMN",
    "COLUMN_WIDTH",
    "DARK",
    "DEFAULT",
    "LIGHT",
    "PDF",
    "PHOTO",
    "PNG",
    "RASTER_DPI",
    "SVG",
    "THEMES",
    "TWO_COLUMNS",
    "TWO_COLUMNS_WIDTH",
    "TYPE",
    "WEB",
    "WEB_WIDTH",
    "Caption",
    "Draw",
    "Output",
    "Project",
    "Style",
    "StyleError",
    "Theme",
    "Typography",
    "band",
    "bar_labels",
    "box_plot",
    "callout",
    "canvas",
    "category_axis",
    "check_text",
    "colour_bar",
    "complete_glyphs",
    "error_bars",
    "grid",
    "headless",
    "heatmap",
    "hex_colour",
    "histogram",
    "ink_on",
    "interval_plot",
    "labelled_scatter",
    "language",
    "legend_top",
    "line_labels",
    "load_style",
    "localize",
    "mono",
    "mono_ticks",
    "number",
    "page",
    "page_entry",
    "panel_labels",
    "parse_style",
    "path_for",
    "percent",
    "project",
    "project_style",
    "ramp_cmap",
    "rc",
    "reference_line",
    "register_fonts",
    "render",
    "save",
    "slope_chart",
    "small_multiples",
    "stacked_bars",
    "step_banner",
    "styled",
    "title",
    "tokens",
    "value",
    "write_manifest",
    "zone",
]
