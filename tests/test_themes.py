from dataclasses import replace
from pathlib import Path

import pytest
from support import contrast

import figkit


@pytest.mark.parametrize("theme", figkit.THEMES, ids=lambda t: t.name)
def test_text_colours_reach_wcag_contrast_on_every_page(theme: figkit.Theme) -> None:
    for page in theme.pages:
        assert contrast(theme.ink, page) >= 7
        assert contrast(theme.secondary, page) >= 4.5
        assert contrast(theme.muted, page) >= 3


def test_series_are_the_validated_palette() -> None:
    # Checked with the dataviz validator against both pages of each mode, see docs/style-guide.md.
    # Changing a colour means validating again and updating this snapshot.
    assert figkit.LIGHT.series == ("#2f5bd3", "#eb6834", "#1baf7a", "#eda100")
    assert figkit.DARK.series == ("#5b84ea", "#d95926", "#199e70", "#c98500")


def test_themes_are_hashable_and_read_only() -> None:
    assert {figkit.LIGHT: 1, figkit.DARK: 2}[figkit.DARK] == 2
    with pytest.raises(TypeError):
        figkit.LIGHT.status["good"] = "#000000"  # type: ignore[index]


def test_custom_themes_get_their_own_files(tmp_path: Path) -> None:
    sepia = replace(figkit.LIGHT, name="sepia")

    assert figkit.path_for(tmp_path, "f", figkit.LIGHT, figkit.SVG).name == "f.svg"
    assert figkit.path_for(tmp_path, "f", figkit.DARK, figkit.SVG).name == "f-dark.svg"
    assert figkit.path_for(tmp_path, "f", sepia, figkit.SVG, "de").name == "f.de-sepia.svg"


def test_typography_comes_from_the_tokens() -> None:
    font = figkit.tokens()["font"]
    assert figkit.LIGHT.type == figkit.DARK.type == figkit.TYPE
    assert (figkit.TYPE.sans, figkit.TYPE.mono) == (font["sans"], font["mono"])
    assert figkit.TYPE.minimum == font["minimum"]
    assert figkit.rc(figkit.LIGHT)["axes.titlesize"] == font["title"]
