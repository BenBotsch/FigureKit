"""The matplotlib settings that turn a theme into a figure style."""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, cast

import matplotlib.pyplot as plt
from cycler import cycler

from figkit.fonts import register_fonts
from figkit.theme import Theme


def rc(theme: Theme) -> dict[str, Any]:
    """Matplotlib settings for the theme: recessive axes, hairline grid, text in ink."""
    register_fonts(theme.type)
    size = theme.type
    sans, mono = size.sans, size.mono
    return {
        "figure.facecolor": theme.surface,
        "axes.facecolor": theme.surface,
        "savefig.facecolor": theme.surface,
        "axes.edgecolor": theme.axis,
        "axes.linewidth": 0.8,
        "axes.labelcolor": theme.secondary,
        "axes.titlecolor": theme.ink,
        "axes.titlesize": size.title,
        "axes.titleweight": "semibold",
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.labelsize": size.label,
        "axes.labelpad": 6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "axes.axisbelow": True,
        "axes.prop_cycle": cycler(color=list(theme.series)),
        "grid.color": theme.grid,
        "grid.linewidth": 0.8,
        "xtick.color": theme.axis,
        "ytick.color": theme.axis,
        "xtick.labelcolor": theme.secondary,
        "ytick.labelcolor": theme.secondary,
        "xtick.labelsize": size.tick,
        "ytick.labelsize": size.tick,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "text.color": theme.ink,
        "legend.frameon": False,
        "legend.fontsize": size.label,
        "legend.labelcolor": theme.secondary,
        "legend.handlelength": 1.4,
        "font.family": "sans-serif",
        "font.sans-serif": [sans],
        "font.monospace": [mono],
        "font.size": size.size,
        "mathtext.fontset": "custom",
        # Mathtext loads every face of the custom set for each label, log ticks too. Faces left
        # at their defaults fall back to generic families such as cursive, which a bare Linux
        # system lacks, so all of them point to installed fonts. The bundle has semibold but no
        # italic and no Greek, so variables take the math italic and the rest the fallback.
        "mathtext.rm": sans,
        "mathtext.it": f"{size.math_italic}:italic",
        "mathtext.bf": f"{sans}:semibold",
        "mathtext.bfit": f"{size.math_italic}:italic:bold",
        "mathtext.fallback": size.math_fallback,
        "mathtext.sf": sans,
        "mathtext.tt": mono,
        "mathtext.cal": sans,
        "lines.linewidth": 2,
        "lines.markersize": 6,
        "lines.solid_capstyle": "round",
        "patch.linewidth": 0,
        "svg.fonttype": "path",
        # TrueType subsets instead of Type 3 outlines: the text of a PDF stays selectable.
        "pdf.fonttype": 42,
    }


@contextmanager
def styled(theme: Theme) -> Iterator[None]:
    """Apply the theme's matplotlib settings inside the block."""
    # The settings are checked by matplotlib at run time; its stubs list every key as a literal.
    with plt.rc_context(cast("Any", rc(theme))):
        yield
