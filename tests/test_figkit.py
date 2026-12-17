import base64
import io
import re
import subprocess
import sys
import zlib
from dataclasses import replace
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.text import Annotation, Text
from PIL import Image

import figkit
from figkit.check import BUDGET, PHOTO_PNG_BUDGET, check
from figkit.cli import main
from figkit.export import palette
from figkit.fonts import FONTS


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


def test_render_writes_a_transparent_svg_and_png_per_theme(tmp_path: Path) -> None:
    paths = figkit.render(tmp_path, "example", chart)

    assert [p.name for p in paths] == [
        "example.svg",
        "example.png",
        "example-dark.svg",
        "example-dark.png",
    ]
    for svg in tmp_path.glob("*.svg"):
        text = svg.read_text(encoding="utf-8")
        assert "<dc:date>" not in text
        assert "<text" not in text, "text must be stored as paths, so pages need no font"
    with Image.open(tmp_path / "example-dark.png") as image:
        rgba = image.convert("RGBA")
    assert rgba.getpixel((0, 0))[3] == 0  # type: ignore[index]
    assert check(tmp_path) == []


def test_the_dark_file_uses_the_dark_ink(tmp_path: Path) -> None:
    figkit.render(tmp_path, "example", chart, outputs=(figkit.SVG,))

    light = (tmp_path / "example.svg").read_text(encoding="utf-8")
    dark = (tmp_path / "example-dark.svg").read_text(encoding="utf-8")
    assert figkit.LIGHT.ink in light
    assert figkit.LIGHT.ink not in dark
    assert figkit.DARK.ink in dark


def test_svg_files_are_reproducible(tmp_path: Path) -> None:
    first = figkit.render(tmp_path / "a", "example", chart, outputs=(figkit.SVG,))
    second = figkit.render(tmp_path / "b", "example", chart, outputs=(figkit.SVG,))

    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes()


def test_pdf_files_are_reproducible_and_embed_their_fonts(tmp_path: Path) -> None:
    first = figkit.render(tmp_path / "a", "example", chart, outputs=(figkit.PDF,))
    second = figkit.render(tmp_path / "b", "example", chart, outputs=(figkit.PDF,))

    assert [p.name for p in first] == ["example.pdf", "example-dark.pdf"]
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes()
    data = first[0].read_bytes()
    assert b"/CreationDate" not in data
    assert b"/Producer" not in data
    # TrueType subsets keep the text selectable and searchable, unlike Type 3 outlines.
    assert b"/FontFile2" in data
    assert b"BricolageGrotesque" in data
    assert check(tmp_path / "a") == []


def test_check_reports_a_pdf_off_the_canvas(tmp_path: Path) -> None:
    column = figkit.Output("pdf", width=3.5)
    figkit.render(tmp_path, "column", lambda theme: chart(theme, 3.0), outputs=(column,))

    assert any("pt wide, the canvas is 460.8 pt" in p for p in check(tmp_path))
    assert check(tmp_path, width=3.5) == []
    assert check(tmp_path, width=None) == []


@pytest.mark.parametrize(
    ("outputs", "width"), [(figkit.COLUMN, 3.5), (figkit.TWO_COLUMNS, 7.16)], ids=["one", "two"]
)
def test_paper_columns_keep_the_text_size(
    tmp_path: Path, outputs: tuple[figkit.Output, ...], width: float
) -> None:
    with figkit.styled(figkit.LIGHT):
        figure = chart(figkit.LIGHT, 6.4)
        figure.draw_without_rendering()
        sizes = sorted(
            float(t.get_fontsize()) for t in figure.findobj(Text) if t.get_text().strip()
        )

        path = figkit.save(figure, tmp_path / "chart.pdf", outputs[0])

    box = re.search(rb"/MediaBox \[\s*([\d.-]+)\s+[\d.-]+\s+([\d.-]+)", path.read_bytes())
    assert box is not None
    assert float(box.group(2)) - float(box.group(1)) == pytest.approx(width * 72, abs=0.1)
    after = sorted(float(t.get_fontsize()) for t in figure.findobj(Text) if t.get_text().strip())
    assert after == sizes
    assert min(after) >= figkit.TYPE.minimum
    plt.close(figure)


def test_check_width_checks_paper_columns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figkit.render(tmp_path, "column", chart, outputs=figkit.COLUMN)

    assert main(["check", str(tmp_path), "--width", "3.5"]) == 0
    assert main(["check", str(tmp_path), "--width", "7.16"]) == 1
    assert "252 pt wide, the canvas is 515.52 pt" in capsys.readouterr().err
    assert main(["check", str(tmp_path)]) == 1


@pytest.mark.parametrize("value", ["0", "-3.5", "wide", "nan", "inf"])
def test_check_width_must_be_a_positive_number(
    value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_:
        main(["check", "--a11y", "--width", value])

    assert exit_.value.code == 2
    assert "not a positive width in inches" in capsys.readouterr().err


def test_check_width_and_any_width_exclude_each_other(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit):
        main(["check", str(tmp_path), "--any-width", "--width", "3.5"])

    assert "not allowed with argument" in capsys.readouterr().err


def test_embedded_images_do_not_depend_on_the_png_compression(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def heatmap(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        ax.imshow(np.arange(36).reshape(6, 6), cmap="Blues")
        return figure

    first = figkit.render(tmp_path / "a", "h", heatmap, (figkit.SVG,), (figkit.LIGHT,))
    # Another zlib, as in a Pillow build of another platform, compresses the same pixels to
    # other bytes; a lower level stands in for it.
    save = Image.Image.save

    def other_zlib(image: Image.Image, fp: Any, format: str | None = None, **params: Any) -> None:
        if format == "png":
            params["compress_level"] = 1
        save(image, fp, format, **params)

    monkeypatch.setattr(Image.Image, "save", other_zlib)
    second = figkit.render(tmp_path / "b", "h", heatmap, (figkit.SVG,), (figkit.LIGHT,))

    assert first[0].read_bytes() == second[0].read_bytes()
    assert b"data:image/png" in first[0].read_bytes()


def test_embedded_images_do_not_depend_on_the_zlib_of_python(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def heatmap(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        ax.imshow(np.arange(36).reshape(6, 6), cmap="Blues")
        return figure

    first = figkit.render(tmp_path / "a", "h", heatmap, (figkit.SVG,), (figkit.LIGHT,))
    # Python 3.14 ships zlib-ng, which compresses the same bytes to other bytes than the zlib
    # of 3.12 and 3.13; another level stands in for it.
    compress = zlib.compress
    monkeypatch.setattr(zlib, "compress", lambda data, *args, **kwargs: compress(data, 1))
    second = figkit.render(tmp_path / "b", "h", heatmap, (figkit.SVG,), (figkit.LIGHT,))

    assert first[0].read_bytes() == second[0].read_bytes()


def test_embedded_image_is_a_png_with_the_colours_of_the_cells(tmp_path: Path) -> None:
    def cells(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        ax.imshow(np.array([[0, 1], [2, 3]]), cmap="Blues", interpolation="nearest")
        return figure

    [path] = figkit.render(tmp_path, "cells", cells, (figkit.SVG,), (figkit.LIGHT,))
    embedded = re.search(rb'data:image/png;base64,\n([A-Za-z0-9+/=]+)"', path.read_bytes())

    assert embedded is not None
    with Image.open(io.BytesIO(base64.b64decode(embedded[1]))) as image:
        assert image.format == "PNG"
        pixels = np.asarray(image.convert("RGBA")).reshape(-1, 4)
    assert len(np.unique(pixels, axis=0)) == 4


def test_svg_files_end_lines_with_lf_on_every_platform(tmp_path: Path) -> None:
    paths = figkit.render(tmp_path, "example", chart, outputs=(figkit.SVG,))

    for path in paths:
        data = path.read_bytes()
        assert b"\n" in data
        assert b"\r\n" not in data


def test_every_web_file_has_the_canvas_width(tmp_path: Path) -> None:
    def huge(theme: figkit.Theme) -> Figure:
        figure = chart(theme, width=12)
        figure.axes[0].set_ylabel("a label long enough to stick out of the figure on the left")
        return figure

    for name, draw in (("wide", chart), ("narrow", narrow), ("huge", huge)):
        figkit.render(tmp_path, name, draw)
        svg = (tmp_path / f"{name}.svg").read_text("utf-8")
        width = re.search(r'<svg[^>]* width="([\d.]+)pt"', svg)
        assert width is not None
        assert float(width.group(1)) == pytest.approx(figkit.WEB_WIDTH * 72)
        with Image.open(tmp_path / f"{name}.png") as image:
            assert image.width == figkit.WEB_WIDTH * figkit.RASTER_DPI
    assert check(tmp_path) == []


def test_canvas_rejects_content_that_cannot_fit() -> None:
    figure = plt.figure(figsize=(6.4, 2))
    figure.text(0, 0.5, "a fixed text that is far wider than the canvas " * 3)

    with pytest.raises(ValueError, match="does not fit"):
        figkit.canvas(figure, figkit.WEB_WIDTH)
    plt.close(figure)


def test_render_names_the_figure_that_does_not_fit(tmp_path: Path) -> None:
    def wide(theme: figkit.Theme) -> Figure:
        figure = plt.figure(figsize=(6.4, 2))
        figure.text(0, 0.5, "a fixed text that is far wider than the canvas " * 3)
        return figure

    with pytest.raises(ValueError, match="does not fit") as error:
        figkit.render(tmp_path, "wide", wide, outputs=(figkit.SVG,))
    assert "while writing figure 'wide' in the light theme" in error.value.__notes__


def test_check_reports_a_figure_off_the_canvas(tmp_path: Path) -> None:
    free = figkit.Output("svg")
    figkit.render(tmp_path, "free", narrow, outputs=(free,))

    assert any("pt wide, the canvas is 460.8 pt" in p for p in check(tmp_path))
    assert check(tmp_path, width=None) == []


def test_line_labels_do_not_overlap() -> None:
    figure, ax = plt.subplots(figsize=(4, 3))
    ax.set_ylim(0, 1)
    labels = figkit.line_labels(ax, [(1, 0.50, "a"), (1, 0.51, "b"), (1, 0.9, "c")], figkit.LIGHT)

    def height(label: Annotation) -> float:
        return float(ax.transData.transform(label.xy)[1]) * 72 / figure.dpi + label.xyann[1]

    a, b = (height(label) for label in labels[:2])
    gap = figkit.tokens()["font"]["annotation"] * 1.35
    assert b - a == pytest.approx(gap)
    assert labels[2].xyann[1] == 0  # far enough away to stay at its line end
    assert {label.get_color() for label in labels} == {figkit.LIGHT.secondary}
    plt.close(figure)


def test_card_is_opaque_and_exactly_1200_by_630(tmp_path: Path) -> None:
    def card(theme: figkit.Theme) -> Figure:
        figure = plt.figure(figsize=figkit.CARD_INCHES)
        figure.text(0.1, 0.5, "card")
        return figure

    paths = figkit.render(tmp_path, "card", card, outputs=figkit.CARD)

    for path in paths:
        with Image.open(path) as image:
            assert image.size == (1200, 630)
            assert image.convert("RGBA").getpixel((0, 0))[3] == 255  # type: ignore[index]
    assert check(tmp_path) == []
    assert check(tmp_path, opaque=()) != []


def test_opaque_names_cover_every_language(tmp_path: Path) -> None:
    def card(theme: figkit.Theme) -> Figure:
        figure = plt.figure(figsize=figkit.CARD_INCHES)
        figure.text(0.1, 0.5, "card")
        return figure

    for code in ("de", "en"):
        figkit.render(tmp_path, "card", card, outputs=figkit.CARD, language=code)

    assert check(tmp_path) == []


def test_photo_output_writes_transparent_webp(tmp_path: Path) -> None:
    paths = figkit.render(tmp_path, "photo", chart, outputs=figkit.PHOTO)

    assert {p.suffix for p in paths} == {".webp", ".png"}
    assert check(tmp_path) == []


def test_png_palette_keeps_the_tones_of_a_photograph_and_its_soft_edges() -> None:
    # A grey ramp on an empty background with an anti-aliased border, like an image in a figure.
    ramp = np.tile(np.linspace(0, 255, 512).round().astype(np.uint8), (64, 1))
    rgba = np.zeros((80, 528, 4), dtype=np.uint8)
    rgba[8:72, 8:520, :3] = ramp[..., None]
    rgba[8:72, 8:520, 3] = 255
    rgba[7, 8:520] = (30, 30, 30, 96)

    result = np.asarray(palette(Image.fromarray(rgba, "RGBA")).convert("RGBA")).astype(int)

    inside = result[8:72, 8:520]
    assert np.abs(inside[..., :3] - rgba[8:72, 8:520, :3]).max() <= 4
    assert len(np.unique(inside[..., 0])) >= 200
    assert abs(result[7, 100, 3] - 96) <= 8
    assert result[0, 0, 3] == 0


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


def test_check_allows_a_larger_png_next_to_a_photo(tmp_path: Path) -> None:
    for suffix in ("", "-dark"):
        noise = np.random.default_rng(0).integers(0, 255, (300, 400, 4), dtype=np.uint8)
        noise[..., 3] = 255
        noise[0, 0, 3] = noise[-1, -1, 3] = noise[0, -1, 3] = noise[-1, 0, 3] = 0
        Image.fromarray(noise, "RGBA").save(tmp_path / f"photo{suffix}.png")
    size = (tmp_path / "photo.png").stat().st_size
    assert BUDGET[".png"] < size < PHOTO_PNG_BUDGET

    assert any("budget" in p for p in check(tmp_path, width=None))
    for suffix in ("", "-dark"):
        with Image.open(tmp_path / f"photo{suffix}.png") as image:
            image.save(tmp_path / f"photo{suffix}.webp", quality=50)
    assert check(tmp_path, width=None) == []


def test_check_reports_missing_pairs_and_opaque_backgrounds(tmp_path: Path) -> None:
    figkit.render(tmp_path, "solid", chart, outputs=(figkit.Output("svg", transparent=False),))
    figkit.render(tmp_path, "single", chart, outputs=(figkit.SVG,), themes=(figkit.LIGHT,))

    problems = check(tmp_path)

    assert "single.svg: missing its pair single-dark.svg" in problems
    assert any(p.startswith("solid.svg: opaque background") for p in problems)


def test_cli_returns_non_zero_on_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    figkit.render(tmp_path, "single", chart, outputs=(figkit.SVG,), themes=(figkit.LIGHT,))

    assert main(["check", str(tmp_path)]) == 1
    assert "missing its pair" in capsys.readouterr().err
    (tmp_path / "single.svg").unlink()
    assert main(["check", str(tmp_path)]) == 0
    assert main(["check", str(tmp_path / "absent")]) == 1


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


def test_import_keeps_the_matplotlib_backend() -> None:
    code = (
        "import matplotlib; matplotlib.use('pdf'); import figkit; print(matplotlib.get_backend())"
    )

    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "pdf"


def test_ink_on_picks_readable_text_for_a_fill() -> None:
    assert figkit.ink_on("#ffffff") == figkit.LIGHT.ink
    assert figkit.ink_on(figkit.LIGHT.ramp[-1]) == "#ffffff"
    assert figkit.hex_colour((1.0, 0.5, 0.0, 1.0)) == "#ff8000"


def test_reference_line_label_can_sit_left_of_a_vertical_line() -> None:
    figure, ax = plt.subplots()
    right = figkit.reference_line(ax, 0.5, "limit", figkit.LIGHT)
    left = figkit.reference_line(ax, 0.9, "limit", figkit.LIGHT, side="left")
    assert (right.get_horizontalalignment(), right.get_text()) == ("left", " limit")
    assert (left.get_horizontalalignment(), left.get_text()) == ("right", "limit ")
    plt.close(figure)


def test_typography_comes_from_the_tokens() -> None:
    font = figkit.tokens()["font"]
    assert figkit.LIGHT.type == figkit.DARK.type == figkit.TYPE
    assert (figkit.TYPE.sans, figkit.TYPE.mono) == (font["sans"], font["mono"])
    assert figkit.TYPE.minimum == font["minimum"]
    assert figkit.rc(figkit.LIGHT)["axes.titlesize"] == font["title"]


def test_helpers_take_the_type_of_their_theme() -> None:
    large = replace(figkit.LIGHT, type=replace(figkit.TYPE, annotation=12.0, mono="DejaVu Sans"))
    figure, ax = plt.subplots()
    text = figkit.value(ax, 0, 0, "1", large)
    [label] = figkit.line_labels(ax, [(1, 0.5, "a")], large)
    plt.close(figure)

    assert text.get_fontsize() == label.get_fontsize() == 12.0
    assert text.get_fontfamily() == ["DejaVu Sans"]
    assert figkit.mono(large) == "DejaVu Sans"
    assert figkit.mono() == figkit.TYPE.mono


def test_render_uses_the_minimum_of_the_theme(tmp_path: Path) -> None:
    strict = replace(figkit.LIGHT, type=replace(figkit.TYPE, minimum=9.0))

    def chart(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        figkit.value(ax, 0.5, 0.5, "8 pt", theme)
        return figure

    figkit.render(tmp_path, "ok", chart, (figkit.SVG,), (figkit.LIGHT,))
    with pytest.raises(ValueError, match="minimum is 9"):
        figkit.render(tmp_path, "strict", chart, (figkit.SVG,), (strict,))


def test_ramp_cmap_runs_from_the_first_to_the_last_ramp_colour() -> None:
    cmap = figkit.ramp_cmap(figkit.DARK)

    assert figkit.hex_colour(cmap(0.0)) == figkit.DARK.ramp[0]
    assert figkit.hex_colour(cmap(1.0)) == figkit.DARK.ramp[-1]


def test_band_lies_behind_its_line_in_the_series_colour() -> None:
    figure, ax = plt.subplots()
    (line,) = ax.plot([0, 1, 2], [1, 2, 3], color=figkit.LIGHT.series[1])
    shade = figkit.band(ax, [0, 1, 2], [0, 1, 2], [2, 3, 4], figkit.LIGHT, slot=1)

    assert (
        figkit.hex_colour(list(np.asarray(shade.get_facecolor())[0, :3])) == figkit.LIGHT.series[1]
    )
    assert shade.get_alpha() == 0.2
    assert shade.get_zorder() < line.get_zorder()
    plt.close(figure)


def test_error_bars_are_thin_lines_in_secondary_ink_without_caps() -> None:
    figure, ax = plt.subplots()
    bars = figkit.error_bars(ax, [0, 1], [1, 2], [[0.1, 0.2], [0.3, 0.4]], figkit.DARK, axis="x")

    data_line, caps, (lines,) = bars.lines
    assert data_line is None and not caps
    assert figkit.hex_colour(lines.get_colors()[0]) == figkit.DARK.secondary
    # Horizontal bars span x - lower to x + upper.
    ends = np.array([segment[:, 0] for segment in lines.get_segments()])
    assert ends == pytest.approx(np.array([[-0.1, 0.3], [0.8, 1.4]]))
    plt.close(figure)


def test_callout_points_at_its_target_from_an_offset() -> None:
    figure, ax = plt.subplots()
    note = figkit.callout(ax, "outlier", (2, 3), (-20, 15), figkit.LIGHT)

    assert note.xy == (2, 3)
    assert note.xyann == (-20, 15)
    assert (note.get_horizontalalignment(), note.get_verticalalignment()) == ("right", "bottom")
    assert note.get_color() == figkit.LIGHT.secondary
    assert note.get_fontsize() == figkit.LIGHT.type.annotation
    assert note.arrow_patch is not None
    plt.close(figure)


def test_small_multiples_share_axes_and_label_only_the_outer_panels() -> None:
    figure, panels = figkit.small_multiples(5, columns=3, height=1.5)

    assert len(panels) == 5 and len(figure.axes) == 5
    assert tuple(figure.get_size_inches()) == pytest.approx((figkit.WEB_WIDTH, 3.0))
    panels[0].set_ylim(0, 7)
    assert panels[4].get_ylim() == (0, 7)

    # Panel 2 has no panel below it, so it keeps its x labels.
    x_labels = [ax.xaxis.get_major_ticks()[0].label1.get_visible() for ax in panels]
    y_labels = [ax.yaxis.get_major_ticks()[0].label1.get_visible() for ax in panels]
    assert x_labels == [False, False, True, True, True]
    assert y_labels == [True, False, False, True, False]
    plt.close(figure)


def test_small_multiples_need_a_panel() -> None:
    with pytest.raises(ValueError, match="at least one panel"):
        figkit.small_multiples(0)


def test_new_helpers_render_within_the_canvas(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, panels = figkit.small_multiples(3)
        x = np.arange(5)
        for slot, ax in enumerate(panels):
            ax.plot(x, x * 0.1, color=theme.series[slot])
            figkit.band(ax, x, x * 0.1 - 0.05, x * 0.1 + 0.05, theme, slot=slot)
            figkit.error_bars(ax, x, x * 0.1, 0.03, theme)
        figkit.callout(panels[0], "start", (0, 0), (15, 15), theme)
        return figure

    paths = figkit.render(tmp_path, "multiples", draw)
    assert len(paths) == 4
    assert check(tmp_path) == []


def test_heatmap_writes_readable_values_and_names() -> None:
    figure, ax = plt.subplots()
    image = figkit.heatmap(
        ax, [[0.0, 0.25], [0.5, 1.0]], figkit.LIGHT, rows=["a", "b"], columns=["c", "d"]
    )

    assert [t.get_text() for t in ax.texts] == ["0.00", "0.25", "0.50", "1.00"]
    assert [t.get_position() for t in ax.texts] == [(0, 0), (1, 0), (0, 1), (1, 1)]
    assert (ax.texts[0].get_color(), ax.texts[3].get_color()) == (figkit.LIGHT.ink, "#ffffff")
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["c", "d"]
    assert image.get_clim() == (0, 1)
    plt.close(figure)


def test_heatmap_takes_labels_and_limits_and_leaves_nan_empty() -> None:
    figure, (left, right) = plt.subplots(1, 2)
    image = figkit.heatmap(
        left, [[0.2, np.nan]], figkit.DARK, labels=[[12, 0]], limits=(0, 1), fmt=None
    )
    figkit.heatmap(right, [[3, 3]], figkit.DARK, fmt=None)

    assert [t.get_text() for t in left.texts] == ["12"]
    assert image.get_clim() == (0, 1)
    assert not right.texts
    assert len(left.get_xticks()) == len(left.get_yticks()) == 0
    plt.close(figure)


def test_heatmap_takes_names_as_an_array() -> None:
    figure, ax = plt.subplots()
    names: Any = np.array(["a", "b"])
    figkit.heatmap(ax, np.eye(2), figkit.LIGHT, rows=names, columns=names)

    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b"]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b"]
    plt.close(figure)


@pytest.mark.parametrize(
    ("values", "options", "message"),
    [
        ([1, 2], {}, "needs a matrix"),
        ([[np.nan]], {}, "finite value"),
        ([[1, 2]], {"labels": [["a"]]}, "labels have the shape"),
        ([[1, 2]], {"rows": ["a", "b"]}, "2 names for 1 rows"),
        ([[1, 2]], {"columns": ["a"]}, "1 names for 2 columns"),
    ],
)
def test_heatmap_rejects_what_does_not_fit(
    values: Any, options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.heatmap(ax, values, figkit.LIGHT, **options)
    plt.close(figure)


def test_colour_bar_is_as_high_as_the_cells() -> None:
    figure, ax = plt.subplots(figsize=(3, 5))
    image = figkit.heatmap(ax, np.eye(3), figkit.LIGHT)
    bar = figkit.colour_bar(image, figkit.LIGHT, "share")
    figure.draw_without_rendering()

    cells, scale = ax.get_window_extent(), bar.ax.get_window_extent()
    assert (scale.y0, scale.y1) == pytest.approx((cells.y0, cells.y1))
    assert scale.x0 > cells.x1
    assert bar.ax.get_ylabel() == "share"
    plt.close(figure)


def test_heatmap_with_colour_bar_renders_in_german(tmp_path: Path) -> None:
    drawn: list[Figure] = []

    def draw(code: str, theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(4, 3))
        figkit.colour_bar(figkit.heatmap(ax, [[0.0, 0.5], [0.5, 1.0]], theme), theme)
        drawn.append(figure)
        return figure

    text = {code: figkit.Caption("Matrix", "A matrix.") for code in ("de", "en")}
    figkit.write_manifest(tmp_path, [figkit.page(tmp_path, "m", draw, text)])

    assert check(tmp_path) == []
    labels = [{t.get_text() for ax in f.axes for t in ax.findobj(Text)} for f in drawn]
    assert any("0,50" in found and "0,2" in found for found in labels)
    assert any("0.50" in found and "0.2" in found for found in labels)


def test_panel_labels_stand_left_of_the_axes_on_the_line_of_the_title() -> None:
    figure, panels = figkit.small_multiples(2)
    figkit.title(panels[0], "One", figkit.LIGHT, subtitle="moves the title up")
    figkit.title(panels[1], "Two", figkit.LIGHT)
    labels = figkit.panel_labels(panels, figkit.LIGHT)
    figure.draw_without_rendering()

    assert [label.get_text() for label in labels] == ["(a)", "(b)"]
    for ax, label in zip(panels, labels, strict=True):
        assert label.get_window_extent().x1 < ax.get_window_extent().x0
        (heading,) = (t for t in ax.findobj(Text) if t.get_text() in {"One", "Two"})
        baselines = [t.get_transform().transform(t.get_position())[1] for t in (heading, label)]
        assert baselines[0] == pytest.approx(baselines[1])
    plt.close(figure)


def test_panel_labels_take_the_form_of_a_journal() -> None:
    figure, panels = figkit.small_multiples(3)
    labels = figkit.panel_labels(panels, figkit.LIGHT, labels="ABC", fmt="{}")

    assert [label.get_text() for label in labels] == ["A", "B", "C"]
    with pytest.raises(ValueError, match="2 labels for 3 panels"):
        figkit.panel_labels(panels, figkit.LIGHT, labels="AB")
    with pytest.raises(ValueError, match="26 labels for 27 panels"):
        figkit.panel_labels(panels * 9, figkit.LIGHT)
    plt.close(figure)


def test_panel_labels_stay_in_a_headless_paper_figure(tmp_path: Path) -> None:
    drawn: list[str] = []

    def draw(theme: figkit.Theme) -> Figure:
        figure, panels = figkit.small_multiples(3)
        figkit.title(panels[0], "Title", theme)
        figkit.panel_labels(panels, theme)
        drawn.extend(t.get_text() for t in figure.findobj(Text))
        return figure

    figkit.render(tmp_path, "p", draw, figkit.TWO_COLUMNS, headless=True)

    assert {"(a)", "(b)", "(c)"} <= set(drawn)
    assert "Title" not in drawn
    assert check(tmp_path, width=figkit.TWO_COLUMNS_WIDTH) == []


def test_box_plot_draws_groups_in_the_series_colour() -> None:
    figure, ax = plt.subplots()
    parts = figkit.box_plot(
        ax, [[1, 2, 3, 4, 40], [2, 3, np.nan, 4]], figkit.DARK, names=["a", "b"], slot=1
    )

    colour = figkit.DARK.series[1]
    assert len(parts["boxes"]) == 2
    assert parts["boxes"][0].get_edgecolor()[:3] == pytest.approx(to_rgb(colour))
    assert parts["boxes"][0].get_facecolor()[3] == pytest.approx(0.25)
    assert [list(m.get_ydata()) for m in parts["medians"]] == [[3, 3], [3, 3]]
    assert list(parts["fliers"][0].get_ydata()) == [40]
    assert not parts["caps"]
    assert [t.get_text() for t in ax.get_xticklabels()] == ["a", "b"]
    plt.close(figure)


def test_box_plot_with_points_keeps_empty_and_single_groups() -> None:
    figure, ax = plt.subplots()
    parts = figkit.box_plot(ax, [[5.0], [np.nan], [1, 2, 3]], figkit.LIGHT, points=True)

    assert len(parts["boxes"]) == 2
    assert not any(len(f.get_ydata()) for f in parts["fliers"])
    offsets = [np.asarray(c.get_offsets()) for c in ax.collections]
    assert [len(o) for o in offsets] == [1, 3]
    assert abs(offsets[1][:, 0] - 2).max() <= 0.12
    assert ax.get_xlim() == pytest.approx((-0.6, 2.6))
    assert len(ax.get_xticks()) == 0
    again, other = plt.subplots()
    figkit.box_plot(other, [[5.0], [np.nan], [1, 2, 3]], figkit.LIGHT, points=True)
    assert np.array_equal(np.asarray(other.collections[1].get_offsets()), offsets[1])
    plt.close(figure)
    plt.close(again)


@pytest.mark.parametrize(
    ("groups", "options", "message"),
    [
        ([[np.nan], []], {}, "finite value"),
        ([[1, 2]], {"names": ["a", "b"]}, "2 names for 1 groups"),
    ],
)
def test_box_plot_rejects_what_does_not_fit(
    groups: list[list[float]], options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.box_plot(ax, groups, figkit.LIGHT, **options)
    plt.close(figure)


def test_box_plot_renders_and_passes_the_checks(tmp_path: Path) -> None:
    def draw(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 3))
        groups = [np.linspace(0, 1, 20) + i for i in range(3)]
        figkit.box_plot(ax, groups, theme, names=["a", "b", "c"], points=True)
        return figure

    paths = figkit.render(tmp_path, "boxes", draw)
    assert len(paths) == 4
    assert check(tmp_path, a11y=True) == []


def test_interval_plot_draws_rows_from_the_top_and_keeps_empty_ones() -> None:
    figure, ax = plt.subplots()
    labels = figkit.interval_plot(
        ax,
        [0.5, np.nan, 0.8],
        [(0.4, 0.6), (0.1, 0.2), (0.7, 0.95)],
        figkit.DARK,
        names=["a", "b", "c"],
        slot=1,
    )

    assert [t.get_text() for t in labels] == ["0.50", "0.80"]
    assert [t.xy for t in labels] == [(0.6, 0), (0.95, 2)]
    segments = ax.collections[0].get_segments()  # type: ignore[attr-defined]
    assert [s.tolist() for s in segments] == [[[0.4, 0], [0.6, 0]], [[0.7, 2], [0.95, 2]]]
    assert list(np.asarray(ax.lines[0].get_xdata())) == [0.5, 0.8]
    assert ax.lines[0].get_color() == figkit.DARK.series[1]
    assert [t.get_text() for t in ax.get_yticklabels()] == ["a", "b", "c"]
    assert ax.get_ylim() == pytest.approx((2.6, -0.6))
    plt.close(figure)


def test_interval_plot_takes_texts_as_labels() -> None:
    figure, ax = plt.subplots()
    labels = figkit.interval_plot(
        ax, [np.nan, 2], [(1, 3), (1, 3)], figkit.LIGHT, labels=["none", "2 of 3"]
    )
    assert [t.get_text() for t in labels] == ["2 of 3"]
    assert len(ax.get_yticks()) == 0
    plt.close(figure)


@pytest.mark.parametrize(
    ("values", "intervals", "options", "message"),
    [
        ([], [], {}, "needs a finite row, got 0 rows"),
        ([np.nan], [(0, 1)], {}, "needs a finite row"),
        ([1, 2], [(0, 3)], {}, "1 intervals for 2 values"),
        ([1], [(0, 2)], {"names": ["a", "b"]}, "2 names for 1 values"),
        ([1], [(0, 2)], {"labels": []}, "0 labels for 1 values"),
        ([5], [(0.2, 0.3)], {}, "row 0: 5 is outside its interval 0.2 to 0.3"),
    ],
)
def test_interval_plot_rejects_what_does_not_fit(
    values: list[float], intervals: list[tuple[float, float]], options: dict[str, Any], message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.interval_plot(ax, values, intervals, figkit.LIGHT, **options)
    plt.close(figure)


def test_zone_shades_a_range_of_either_axis_behind_the_marks() -> None:
    figure, (left, right) = plt.subplots(1, 2)
    upright = figkit.zone(left, 2, 3, "warning", figkit.LIGHT)
    level = figkit.zone(right, 2, 3, "alert", figkit.LIGHT, status="critical", axis="y")

    for ax, status in ((left, "warning"), (right, "critical")):
        patch = ax.patches[0]
        assert patch.get_facecolor()[:3] == pytest.approx(to_rgb(figkit.LIGHT.status[status]))
        assert patch.get_zorder() == 0
    figure.canvas.draw()
    for ax, label in ((left, upright), (right, level)):
        zone, text = ax.patches[0].get_window_extent(), label.get_window_extent()
        assert zone.x0 < text.x0
        assert text.y1 < zone.y1
    assert upright.get_horizontalalignment() == "left"
    assert level.get_horizontalalignment() == "right"
    plt.close(figure)


@pytest.mark.parametrize(
    ("low", "high", "status", "message"),
    [
        (2, 2, "warning", "low < high"),
        (3, 2, "warning", "low < high"),
        (0, float("inf"), "warning", "finite ends"),
        (0, 1, "bad", "no status 'bad', the theme has good"),
    ],
)
def test_zone_rejects_empty_ranges_and_unknown_status(
    low: float, high: float, status: str, message: str
) -> None:
    figure, ax = plt.subplots()
    with pytest.raises(ValueError, match=message):
        figkit.zone(ax, low, high, "zone", figkit.LIGHT, status=status)
    plt.close(figure)


def test_interval_plot_values_follow_the_language(tmp_path: Path) -> None:
    found: list[str] = []

    def draw(language: str, theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        figkit.zone(ax, 0.8, 1, "good", theme, status="good")
        labels = figkit.interval_plot(ax, [0.5], [(0.4, 0.6)], theme, names=["a"])
        found.append(f"{language} {labels[0].get_text()}")
        return figure

    text = {
        "en": figkit.Caption(
            "Latency", "One model at 0.50, between 0.40 and 0.60, in the good zone."
        ),
        "de": figkit.Caption(
            "Latenz", "Ein Modell bei 0,50, zwischen 0,40 und 0,60, in der guten Zone."
        ),
    }
    figkit.write_manifest(tmp_path, [figkit.page(tmp_path, "intervals", draw, text)])

    assert set(found) == {"en 0.50", "de 0,50"}
    assert check(tmp_path, a11y=True) == []
