"""Figures and colour maths that several test files share."""

import matplotlib.pyplot as plt
from matplotlib.figure import Figure

import figkit


def chart(theme: figkit.Theme, width: float = 6.4) -> Figure:
    figure, ax = plt.subplots(figsize=(width, 3.0))
    bars = ax.bar(["a", "b", "c"], [0.2, 0.5, 0.9], color=theme.series[0])
    figkit.bar_labels(ax, bars, theme)
    figkit.reference_line(ax, 0.5, "target", theme, axis="y")
    figkit.title(ax, "Example", theme, subtitle="three bars")
    return figure


def narrow(theme: figkit.Theme) -> Figure:
    return chart(theme, width=3.2)


def relative_luminance(colour: str) -> float:
    def channel(value: int) -> float:
        c = value / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(int(colour[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    high, low = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)
