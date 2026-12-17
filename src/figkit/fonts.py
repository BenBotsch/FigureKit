"""The fonts of a style: bundled files, registered with matplotlib."""

from functools import cache
from importlib import resources
from pathlib import Path

from matplotlib import font_manager

from figkit.theme import TYPE, Typography

FONTS = Path(str(resources.files("figkit") / "fonts"))


@cache
def register_fonts(typography: Typography | None = None) -> tuple[str, str]:
    """Add the fonts of a typography to matplotlib and return the sans and mono family names.

    Args:
        typography: Fonts to add; by default those of the bundled style.

    Raises:
        RuntimeError: If matplotlib does not resolve a family to one of the files. A silent
            fallback to another font would change every figure without an error.
    """
    typography = typography or TYPE
    files = typography.files or tuple(sorted(FONTS.glob("*.ttf")))
    for path in files:
        font_manager.fontManager.addfont(str(path))
    for family in (typography.sans, typography.mono):
        found = Path(
            font_manager.findfont(
                font_manager.FontProperties(family=family), fallback_to_default=False
            )
        )
        # The same file, however it is spelled: Windows may give the package a short 8.3
        # path such as RUNNER~1 while matplotlib reports the long one.
        if not any(found.samefile(path) for path in files):
            msg = (
                f"font {family!r} resolved to {found}, not to a file of the style; matplotlib "
                "keeps one file per family, so two styles need fonts of different names"
            )
            raise RuntimeError(msg)
    _check_math_italic(typography.math_italic)
    return typography.sans, typography.mono


def _check_math_italic(family: str) -> None:
    """Fail unless ``family`` has an italic face; matplotlib would set variables upright."""
    try:
        found = Path(
            font_manager.findfont(
                font_manager.FontProperties(family=family, style="italic"),
                fallback_to_default=False,
            )
        )
    except ValueError:
        found = None
    italic = found is not None and any(
        entry.name == family
        and entry.style in ("italic", "oblique")
        and Path(entry.fname).samefile(found)
        for entry in font_manager.fontManager.ttflist
    )
    if not italic:
        msg = f"font.math.italic {family!r} has no italic face that matplotlib can find"
        raise RuntimeError(msg)
