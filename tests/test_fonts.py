from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

import figkit
from figkit.fonts import FONTS


def test_fonts_resolve_to_the_bundled_files() -> None:
    sans, mono = figkit.register_fonts()

    assert (sans, mono) == ("Bricolage Grotesque", "JetBrains Mono")
    assert {p.name for p in FONTS.glob("OFL-*.txt")} == {
        "OFL-BricolageGrotesque.txt",
        "OFL-JetBrainsMono.txt",
    }


def test_fonts_resolve_when_the_package_path_is_spelled_differently(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Like a Windows 8.3 short path: another spelling of the same folder.
    monkeypatch.setattr("figkit.fonts.FONTS", FONTS / ".." / FONTS.name)

    assert figkit.register_fonts() == ("Bricolage Grotesque", "JetBrains Mono")


def test_log_scale_labels_use_the_bundled_fonts(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def log_chart(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        ax.plot([1, 2, 3], [1e-3, 1e-2, 1e-1], color=theme.series[0])
        ax.set_yscale("log")
        return figure

    # Hide the system fonts behind the generic families, as on a bare Linux runner.
    missing = ["No Such Font"]
    with plt.rc_context({"font.serif": missing, "font.cursive": missing, "font.fantasy": missing}):
        figkit.render(tmp_path, "log", log_chart, outputs=(figkit.SVG,), themes=(figkit.LIGHT,))

    assert not [r for r in caplog.records if "findfont" in r.getMessage()]


def test_a_math_italic_that_is_not_installed_fails_like_one_without_italics() -> None:
    missing = replace(figkit.TYPE, math_italic="No Such Family")

    with pytest.raises(RuntimeError, match="has no italic face"):
        figkit.register_fonts(missing)
