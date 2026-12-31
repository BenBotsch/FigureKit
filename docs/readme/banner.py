"""Draw the README banner in a light and a dark version, in the style of FigureKit.

Run from the repository root:

    uv run python docs/readme/banner.py
"""

from functools import partial
from pathlib import Path

import figkit

STEPS = (
    ("Draw", "a function of\nthe theme"),
    ("Render", "light and dark,\ntwo languages"),
    ("Export", "SVG, PNG\nand PDF"),
    ("Embed", "README, web\nand paper"),
    ("Check", "pairs, text,\ncontrast"),
)

if __name__ == "__main__":
    draw = partial(figkit.step_banner, STEPS)
    figkit.render(Path(__file__).parent, "banner", draw, outputs=(figkit.SVG,))
