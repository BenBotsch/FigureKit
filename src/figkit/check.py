"""Checks of figures for CI.

A directory is checked for light/dark and language pairs, transparency, widths, file sizes and
its ``figures.json``; a stylesheet for the page colours that the figures share with it. With
``a11y`` the colours of the SVGs and the alt texts are checked as well.
"""

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from pathlib import Path

from PIL import Image

from figkit import manifest
from figkit.access import check_figure
from figkit.export import RASTER_DPI, WEB_WIDTH
from figkit.theme import DEFAULT, Style

FORMATS = (".svg", ".pdf", ".png", ".webp")
# Bytes. Above these, a chart usually embeds a raster or far too many points. A PDF carries its
# font subsets as well.
BUDGET = {".svg": 150_000, ".pdf": 200_000, ".png": 250_000, ".webp": 250_000}
# A PNG next to a WebP of the same name is the lossless copy of a photograph, which is larger.
PHOTO_PNG_BUDGET = 1_000_000
# The figure background is the first patch matplotlib writes into an SVG.
_BACKGROUND = re.compile(r'<g id="patch_1">\s*<path[^>]*style="([^"]*)"')
_SVG_WIDTH = re.compile(r'<svg[^>]* width="([\d.]+)pt"')
_PDF_BOX = re.compile(rb"/MediaBox \[\s*([\d.-]+)\s+[\d.-]+\s+([\d.-]+)")
# ``failure-modes.de`` is the German file of ``failure-modes``.
_LANGUAGE = re.compile(r"^(?P<name>.+)\.(?P<language>[a-z]{2})$")
_CSS_COLOUR = re.compile(
    r"--color-([\w-]+):\s*light-dark\(\s*(#[0-9a-fA-F]{6})\s*,\s*(#[0-9a-fA-F]{6})"
)
# Alt texts with --a11y, after docs/style-guide.md: the finding and the numbers that carry it, in
# one or two sentences. A text of fewer words is still long enough if it has this many characters,
# which a language written without spaces needs.
MIN_ALT_WORDS = 4
MIN_ALT_CHARS = 25
MAX_ALT_CHARS = 300
# What a screen reader says anyway, "image of ...", and the kind of chart at the place of the
# finding, "bar chart of ...". By language code; the other languages are not checked for them.
_ANNOUNCED = {
    "en": re.compile(
        r"(?:an?\s+)?(?:image|picture|photo|photograph|graphic)\s+(?:of|showing)\b", re.I
    ),
    "de": re.compile(
        r"(?:ein\s+)?(?:bild|foto|grafik|abbildung)\s+(?:von|vom|der|des|zeigt)\b", re.I
    ),
}
_KIND = {
    "en": re.compile(
        r"(?:(?:bar|line|box|scatter|pie|area)\s+)?(?:chart|graph|plot)\b|diagram\b|heatmap\b", re.I
    ),
    "de": re.compile(r"(?:balken|linien|säulen|streu|kuchen)?diagramm\b|heatmap\b|boxplot\b", re.I),
}


def _figure_name(path: Path, style: Style) -> str:
    """Name of the figure without theme and language, ``card`` for ``card.de-dark.png``."""
    stem, _ = style.split(path.stem)
    match = _LANGUAGE.match(stem)
    return match["name"] if match else stem


def check(
    directory: Path,
    opaque: Iterable[str] = ("card",),
    width: float | None = WEB_WIDTH,
    style: Style | None = None,
    a11y: bool = False,
) -> list[str]:
    """Problems of the figures in ``directory``; an empty list means it passes.

    Args:
        directory: Folder with a file per theme of ``style``, ``<name>.<format>`` and
            ``<name>-dark.<format>`` in the bundled one.
        opaque: Figure names that are deliberately opaque, such as a social card, in every
            language. Their width is not checked either.
        width: Canvas width in inches that every other figure must have, so that pages show
            all of them with the same text size; ``None`` skips the check.
        style: Style that named the files; each file of a theme with a pair needs the file of
            that pair. By default the bundled style.
        a11y: Also check the colours that each SVG uses with
            :func:`figkit.access.check_figure`, against the theme of its file name. A PNG or
            PDF needs an SVG of the same name to be checked in its place. A WebP is a photo
            and needs none, nor does the PNG next to it. The alt texts of ``figures.json`` are
            checked for more than being there, see :func:`alt_problems`.

    Returns:
        One message per problem, with the file it concerns.
    """
    style = style or DEFAULT
    keep_opaque = set(opaque)
    files = sorted(p for p in directory.iterdir() if p.suffix in FORMATS and p.is_file())
    problems = []
    names = {p.name for p in files}
    for path in files:
        stem, theme = style.split(path.stem)
        pair = style.pairs.get(theme)
        partner = f"{stem}{style.suffix(pair)}{path.suffix}" if pair else None
        if partner is not None and partner not in names:
            problems.append(f"{path.name}: missing its pair {partner}")
        size, budget = path.stat().st_size, BUDGET[path.suffix]
        if path.suffix == ".png" and f"{path.stem}.webp" in names:
            budget = PHOTO_PNG_BUDGET
        if size > budget:
            problems.append(f"{path.name}: {size:,} bytes, budget {budget:,}")
        if _figure_name(path, style) in keep_opaque:
            continue
        if path.suffix == ".svg":
            found = _svg_problems(path, width)
            if a11y:
                try:
                    found += check_figure(path, style.theme(theme))
                except ValueError as error:
                    # A broken file is a problem of the directory, not a crash of the check.
                    found.append(str(error).removeprefix(f"{path.name}: "))
        elif path.suffix == ".pdf":
            found = _pdf_problems(path, width)
        else:
            found = _raster_problems(path, width)
        if a11y and _lacks_svg(path, names):
            found.append(f"no {path.stem}.svg, so --a11y cannot check its colours")
        problems += [f"{path.name}: {problem}" for problem in found]
    if a11y and not files:
        problems.append("no figures, so --a11y has no colours to check")
    problems += _language_problems(files, style)
    problems += _manifest_problems(directory, names, [t.name for t in style.themes], a11y)
    return problems


def _lacks_svg(path: Path, names: set[str]) -> bool:
    """Whether the colours of a PNG or PDF stay unchecked, because no SVG stands in for it.

    A WebP is a photo, whose colours follow no theme, and a PNG of the same name its copy.
    """
    if path.suffix == ".png" and f"{path.stem}.webp" in names:
        return False
    return path.suffix in {".png", ".pdf"} and f"{path.stem}.svg" not in names


def _language_problems(files: Iterable[Path], style: Style) -> list[str]:
    """Every figure that exists in one language exists in all of them."""
    languages: dict[tuple[str, str], set[str]] = defaultdict(set)
    for path in files:
        match = _LANGUAGE.match(style.split(path.stem)[0])
        if match:
            languages[match["name"], path.suffix].add(match["language"])
    every = set().union(*languages.values()) if languages else set()
    return [
        f"{name}{suffix}: missing the {code} file {name}.{code}{suffix}"
        for (name, suffix), found in sorted(languages.items())
        for code in sorted(every - found)
    ]


def _manifest_problems(
    directory: Path, names: set[str], modes: Sequence[str], a11y: bool = False
) -> list[str]:
    """``figures.json`` lists exactly the files of the directory, each with its texts.

    The file may be edited by hand, so every part of it is checked for its type and a broken
    part is reported instead of failing the check. With ``a11y`` the alt texts are checked for
    more than being there, see :func:`alt_problems`.
    """
    try:
        content = manifest.contents(directory)
    except ValueError as error:
        return [str(error)]
    if content is None:
        return []
    codes, figures = content
    problems = []
    listed: set[str] = set()
    for index, entry in enumerate(figures):
        problems += entry_problems(entry, index, codes, names, listed, modes)
        if a11y:
            problems += alt_problems(entry, index, codes)
    page_files = {n for n in names if Path(n).suffix in (".svg", ".webp")}
    problems += [
        f"{file}: not in {manifest.FILE}, so the page has no alt text for it"
        for file in sorted(page_files - listed)
    ]
    return problems


def entry_problems(
    entry: object,
    index: int,
    codes: list[str],
    names: set[str],
    listed: set[str],
    modes: Sequence[str],
) -> list[str]:
    """Problems of one figure in the manifest; adds the files it lists to ``listed``."""
    if not isinstance(entry, dict):
        return [f"{manifest.FILE}: figure {index + 1} is not an object"]
    name = _entry_name(entry, index)
    problems = []
    for code in codes:
        for key in ("title", "alt"):
            texts = entry.get(key)
            text = texts.get(code) if isinstance(texts, dict) else None
            if not isinstance(text, str) or not text.strip():
                problems.append(f"{manifest.FILE}: {name} has no {key} in {code}")
        every = entry.get("files")
        files = every.get(code) if isinstance(every, dict) else None
        if not isinstance(files, dict):
            problems.append(f"{manifest.FILE}: {name} has no files in {code}")
            continue
        for mode in modes:
            file = files.get(mode)
            if not isinstance(file, str):
                problems.append(f"{manifest.FILE}: {name} has no {mode} file in {code}")
                continue
            listed.add(file)
            if file not in names:
                problems.append(f"{manifest.FILE}: {name} lists {file}, which does not exist")
    return problems


def _entry_name(entry: dict[str, object], index: int) -> str:
    """Name of a figure in the manifest for messages, its place if it has none."""
    return str(entry.get("name") or f"figure {index + 1}")


def alt_problems(entry: object, index: int, codes: Sequence[str]) -> list[str]:
    """Alt texts of one figure in the manifest that cannot stand in for the figure.

    An alt text that is missing is reported by :func:`entry_problems`, not here. Per language
    the first flaw is named: the text repeats the title, is too short, starts with "image of",
    names the kind of chart without a number, or is longer than a screen reader should read. A
    text that equals the one of an earlier language is not translated.

    Args:
        entry: Figure of the manifest, as read from ``figures.json``.
        index: Place of the figure in the manifest, to name it if it has no name.
        codes: Language codes of the manifest, in its order.

    Returns:
        One message per flawed alt text.
    """
    if not isinstance(entry, dict):
        return []
    name = _entry_name(entry, index)
    alts, titles = entry.get("alt"), entry.get("title")
    problems = []
    first: dict[str, str] = {}
    for code in codes:
        alt = alts.get(code) if isinstance(alts, dict) else None
        if not isinstance(alt, str) or not alt.strip():
            continue
        title = titles.get(code) if isinstance(titles, dict) else None
        flaw = _alt_flaw(alt, title if isinstance(title, str) else "", code)
        earlier = first.setdefault(_plain(alt), code)
        if flaw is None and earlier != code:
            flaw = f"is the text of {earlier}, not translated"
        if flaw is not None:
            problems.append(f"{manifest.FILE}: {name} alt in {code} {flaw}")
    return problems


def _plain(text: str) -> str:
    """Text to compare: one case, single spaces, without the full stop that ends it."""
    return " ".join(text.split()).casefold().rstrip(".:;!? ")


def _alt_flaw(alt: str, title: str, code: str) -> str | None:
    """First flaw of an alt text in the language ``code``, or ``None``."""
    text = " ".join(alt.split())
    if title.strip() and _plain(text) == _plain(title):
        return "repeats the title, give the finding"
    words = len(text.split())
    if words < MIN_ALT_WORDS and len(text) < MIN_ALT_CHARS:
        return f"has {words} word{'' if words == 1 else 's'}, give the finding in a sentence"
    announced, kind = _ANNOUNCED.get(code), _KIND.get(code)
    if announced and announced.match(text):
        return "starts with 'image of', a screen reader says that already"
    if kind and kind.match(text) and not any(c.isdigit() for c in text):
        return "names the kind of chart without a number, give the finding"
    if len(text) > MAX_ALT_CHARS:
        return f"has {len(text)} characters, more than {MAX_ALT_CHARS}; shorten it to the finding"
    return None


def check_tokens(css: Path, style: Style | None = None) -> list[str]:
    """Colours of the figures that differ from the stylesheet of the website.

    Text and lines of the figures use the page colours of ``css``, a file with properties such
    as ``--color-text: light-dark(#1d1e22, #eceef3)``. A change on one side only shows as text in
    a figure that no longer matches the page around it. The first colour of ``light-dark`` is
    compared with the default theme of ``style``, the second with its pair; ``style.css`` names
    the properties.
    """
    style = style or DEFAULT
    if not style.css:
        return [f"{css.name}: the style names no custom properties, add css to its tokens"]
    pair = style.pairs.get(style.default)
    if pair is None:
        return [f"{css.name}: the default theme {style.default!r} has no pair for light-dark()"]
    themes = (style.theme(style.default), style.theme(pair))
    found = {
        m[1]: (m[2].lower(), m[3].lower()) for m in _CSS_COLOUR.finditer(css.read_text("utf-8"))
    }
    problems = []
    for prop, (key, index) in style.css.items():
        if prop not in found:
            problems.append(f"{css.name}: --color-{prop} is missing")
            continue
        for theme, colour in zip(themes, found[prop], strict=True):
            token = getattr(theme, key)
            value: str = token if index is None else token[index]
            mode = theme.name
            if value.lower() != colour:
                problems.append(
                    f"{css.name}: --color-{prop} is {colour} in {mode}, the figures use {value}"
                )
    return problems


def _svg_problems(path: Path, width: float | None) -> list[str]:
    text = path.read_text(encoding="utf-8")
    problems = []
    match = _BACKGROUND.search(text)
    if match and "fill: none" not in match.group(1):
        problems.append("opaque background, render with a transparent output")
    size = _SVG_WIDTH.search(text)
    if width is not None and size and abs(float(size.group(1)) - width * 72) > 0.1:
        problems.append(f"{float(size.group(1)):g} pt wide, the canvas is {width * 72:g} pt")
    return problems


def _pdf_problems(path: Path, width: float | None) -> list[str]:
    """The page of the PDF is as wide as the canvas.

    Transparency is not checked: a PDF has no background unless the figure draws one.
    """
    box = _PDF_BOX.search(path.read_bytes())
    if width is None or box is None:
        return []
    points = float(box.group(2)) - float(box.group(1))
    if abs(points - width * 72) > 0.1:
        return [f"{points:g} pt wide, the canvas is {width * 72:g} pt"]
    return []


def _raster_problems(path: Path, width: float | None) -> list[str]:
    with Image.open(path) as image:
        rgba = image.convert("RGBA")
    problems = []
    corners = [(0, 0), (rgba.width - 1, 0), (0, rgba.height - 1), (rgba.width - 1, rgba.height - 1)]
    if any(rgba.getpixel(c)[3] != 0 for c in corners):  # type: ignore[index]
        problems.append("corners are not transparent")
    pixels = None if width is None else round(width * RASTER_DPI)
    if pixels is not None and abs(rgba.width - pixels) > 1:
        problems.append(f"{rgba.width} px wide, the canvas is {pixels} px")
    return problems
