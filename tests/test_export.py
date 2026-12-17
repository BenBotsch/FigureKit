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
from matplotlib.figure import Figure
from matplotlib.text import Text
from PIL import Image
from support import chart, narrow

import figkit
from figkit.check import check
from figkit.export import palette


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


def test_import_keeps_the_matplotlib_backend() -> None:
    code = (
        "import matplotlib; matplotlib.use('pdf'); import figkit; print(matplotlib.get_backend())"
    )

    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )

    assert result.stdout.strip() == "pdf"


def test_render_uses_the_minimum_of_the_theme(tmp_path: Path) -> None:
    strict = replace(figkit.LIGHT, type=replace(figkit.TYPE, minimum=9.0))

    def chart(theme: figkit.Theme) -> Figure:
        figure, ax = plt.subplots(figsize=(figkit.WEB_WIDTH, 2))
        figkit.value(ax, 0.5, 0.5, "8 pt", theme)
        return figure

    figkit.render(tmp_path, "ok", chart, (figkit.SVG,), (figkit.LIGHT,))
    with pytest.raises(ValueError, match="minimum is 9"):
        figkit.render(tmp_path, "strict", chart, (figkit.SVG,), (strict,))


@pytest.mark.parametrize("tight", [True, False])
def test_pixels_without_a_canvas_width_decide_the_resolution(tmp_path: Path, tight: bool) -> None:
    output = figkit.Output("png", pixels=500, tight=tight)

    figkit.render(tmp_path, "fixed", chart, (output,), (figkit.LIGHT,))

    with Image.open(tmp_path / "fixed.png") as image:
        assert abs(image.width - 500) <= 1


def test_check_text_uses_the_minimum_of_the_bundled_style_by_default() -> None:
    figure, ax = plt.subplots()
    ax.set_title("tiny", fontsize=figkit.TYPE.minimum - 1)

    with pytest.raises(ValueError, match="the minimum is"):
        figkit.check_text(figure)
    plt.close(figure)
