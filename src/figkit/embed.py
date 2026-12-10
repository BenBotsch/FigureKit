"""HTML that shows the figures of a ``figures.json`` in a README or a page."""

import re
from collections.abc import Sequence
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

from figkit import manifest
from figkit.access import contrast
from figkit.check import entry_problems
from figkit.theme import DEFAULT, Style

# Not \s: a no-break space, as in "80 %", stays in the alt text.
_BREAKS = re.compile(r"[ \t\r\n]+")


def embed(
    directory: Path,
    names: Sequence[str] = (),
    language: str | None = None,
    base: str | None = None,
    style: Style | None = None,
    caption: bool = False,
) -> list[str]:
    """One ``<picture>`` per figure, with the alt text and files of the manifest.

    Args:
        directory: Folder with the ``figures.json``.
        names: Figures to embed, in this order; by default all in the order of the manifest.
        language: Language of the alt texts and files; optional if the manifest has only one.
        base: Path or URL of the folder as the page sees it, used as it is. By default the path
            of ``directory`` from the working directory.
        style: Style that wrote the figures. The default theme is the ``<img>``, its pair the
            ``<source>``; without a pair there is only the ``<img>``.
        caption: Put title and subtitle above the picture, since the files of
            :func:`figkit.page` leave them out.

    Raises:
        ValueError: If the manifest is missing or broken, lacks a figure, the language or a file,
            or ``directory`` is outside the working directory and ``base`` is missing.
    """
    style = style or DEFAULT
    content = manifest.contents(directory)
    if content is None:
        msg = f"{manifest.FILE}: missing; write it with write_manifest()"
        raise ValueError(msg)
    codes, figures = content
    code = _language(codes, language)
    modes = [style.default]
    if style.default in style.pairs:
        modes.append(style.pairs[style.default])
    prefix = _folder(directory) if base is None else base
    if prefix and not prefix.endswith("/"):
        prefix += "/"

    files = {path.name for path in directory.iterdir() if path.is_file()}
    chosen = _choose(figures, names)
    problems = [
        problem
        for index, entry in chosen
        for problem in entry_problems(entry, index, [code], files, set(), modes)
    ]
    if problems:
        raise ValueError("\n".join(problems))
    return [
        (_caption(entry, code) if caption else "") + _picture(entry, code, modes, prefix, style)
        for _, entry in chosen
    ]


def _language(codes: list[str], language: str | None) -> str:
    """The language to embed, which only a manifest in one language leaves open."""
    known = ", ".join(codes) or "none"
    if language is None:
        if len(codes) == 1:
            return codes[0]
        msg = f"{manifest.FILE}: choose one of its languages with --language: {known}"
        raise ValueError(msg)
    if language not in codes:
        msg = f"{manifest.FILE}: no language {language!r}, only: {known}"
        raise ValueError(msg)
    return language


def _choose(figures: list[Any], names: Sequence[str]) -> list[tuple[int, Any]]:
    """The entries called ``names``, or all, with their positions in the manifest."""
    if not figures:
        msg = f"{manifest.FILE}: lists no figures"
        raise ValueError(msg)
    every = list(enumerate(figures))
    if not names:
        return every
    chosen = []
    for name in names:
        found = [(i, e) for i, e in every if isinstance(e, dict) and e.get("name") == name]
        if not found:
            msg = f"{manifest.FILE}: no figure {name!r}"
            raise ValueError(msg)
        chosen.append(found[0])
    return chosen


def _folder(directory: Path) -> str:
    """``directory`` as a relative URL; a path of this computer means nothing to a page."""
    try:
        relative = directory.resolve().relative_to(Path.cwd().resolve())
    except ValueError:
        msg = f"{directory}: outside the working directory, so name its path or URL with --base"
        raise ValueError(msg) from None
    return "" if relative == Path() else quote(relative.as_posix())


def _text(text: str) -> str:
    """``text`` as HTML on one line; an empty line would end the HTML block in Markdown."""
    return escape(_BREAKS.sub(" ", text).strip())


def _caption(entry: dict[str, Any], code: str) -> str:
    """Title and subtitle as a paragraph; HTML, so that it fits a page as well as Markdown."""
    title = _text(entry["title"][code])
    subtitles = entry.get("subtitle")
    subtitle = subtitles.get(code) if isinstance(subtitles, dict) else None
    if not isinstance(subtitle, str) or not subtitle.strip():
        return f"<p><strong>{title}</strong></p>\n"
    stop = "" if entry["title"][code].rstrip().endswith((".", "!", "?", ":", "…")) else "."
    return f"<p><strong>{title}{stop}</strong> {_text(subtitle)}</p>\n"


def _picture(
    entry: dict[str, Any], code: str, modes: Sequence[str], prefix: str, style: Style
) -> str:
    """The HTML of one entry whose parts are checked."""
    urls = [escape(prefix + quote(entry["files"][code][mode])) for mode in modes]
    alt = _text(entry["alt"][code])
    lines = ["<picture>"]
    if len(modes) > 1:
        scheme = _scheme(style, modes[1])
        lines.append(f'  <source media="(prefers-color-scheme: {scheme})" srcset="{urls[1]}">')
    lines += [f'  <img src="{urls[0]}" alt="{alt}">', "</picture>"]
    return "\n".join(lines)


def _scheme(style: Style, pair: str) -> str:
    """Colour scheme of ``pair``, from its page, since a style names its themes freely."""
    page, default = style.theme(pair).pages[0], style.theme(style.default).pages[0]
    return "dark" if contrast(page, "#ffffff") > contrast(default, "#ffffff") else "light"
