"""Colours derived from a theme: hex strings, readable ink and the ramp as a colormap."""

from collections.abc import Sequence

from matplotlib.colors import LinearSegmentedColormap

from figkit.theme import DEFAULT, Style, Theme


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


def ramp_cmap(theme: Theme) -> LinearSegmentedColormap:
    """Colormap of the sequential ramp of ``theme``, from low to high, for heatmaps.

    :func:`heatmap` draws with it. Pair it with :func:`ink_on` and :func:`hex_colour` for values
    on the cells of other drawings.
    """
    return LinearSegmentedColormap.from_list(f"ramp-{theme.name}", theme.ramp)
