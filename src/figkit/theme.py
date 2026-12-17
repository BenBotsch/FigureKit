"""Themes and styles: the colours and fonts of a figure, read from a tokens file."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from importlib import resources
from pathlib import Path
from types import MappingProxyType
from typing import Any, cast

from figkit.validation import problems as token_problems

TOKENS = Path(str(resources.files("figkit") / "tokens.json"))
SCHEMA = Path(str(resources.files("figkit") / "tokens.schema.json"))


class StyleError(ValueError):
    """A tokens file that does not describe a valid style.

    Attributes:
        problems: Every problem found, each starting with the path of the value in the file,
            such as ``themes.dark.series[2]: 'blue' is not a #rrggbb colour``.
    """

    def __init__(self, source: str, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__(f"{source}: invalid style\n" + "\n".join(f"  {p}" for p in problems))


@dataclass(frozen=True, slots=True)
class Typography:
    """Font families and sizes in pt of one style.

    Attributes:
        sans: Family of text.
        mono: Family of numbers and identifiers.
        size: Default size of text.
        title: Size of titles.
        label: Size of axis labels, legends and subtitles.
        tick: Size of tick labels.
        annotation: Size of values and annotations on the plot.
        minimum: Smallest size allowed; :func:`figkit.render` fails below it.
        files: Font files of both families. Empty means the fonts bundled with figkit.
        math_italic: Family of italic variables in mathtext, ``$x_i$``. Its italic face must be
            installed; DejaVu Sans comes with matplotlib.
        math_fallback: Font of mathtext for characters that ``sans`` and ``math_italic`` lack,
            such as Greek letters and operators: ``cm``, ``stix`` or ``stixsans``.
    """

    sans: str
    mono: str
    size: float
    title: float
    label: float
    tick: float
    annotation: float
    minimum: float
    files: tuple[Path, ...] = ()
    math_italic: str = "DejaVu Sans"
    math_fallback: str = "stixsans"

    @classmethod
    def from_tokens(cls, raw: Mapping[str, Any], files: Sequence[Path] = ()) -> "Typography":
        """Typography of the ``font`` section of a tokens file that is already valid."""
        return cls(
            sans=raw["sans"],
            mono=raw["mono"],
            size=float(raw["size"]),
            title=float(raw["title"]),
            label=float(raw["label"]),
            tick=float(raw["tick"]),
            annotation=float(raw["annotation"]),
            minimum=float(raw["minimum"]),
            files=tuple(files),
            **{
                f"math_{key}": value
                for key, value in raw.get("math", {}).items()
                if key in ("italic", "fallback")
            },
        )


@dataclass(frozen=True, slots=True)
class Theme:
    """Colours of one page mode.

    Attributes:
        name: Name of the mode, such as ``light`` or ``dark``. The files of the default theme of
            the style have no suffix, every other theme adds ``-<name>``.
        surface: Background of opaque output. Transparent output replaces it with ``none``.
        pages: Page colours the transparent output is meant for; the colours were checked on them.
        ink: Titles and values.
        secondary: Axis labels, tick labels, legends and annotations.
        muted: Reference lines and other marks that are not text.
        grid: Hairline grid.
        axis: Spines and baselines.
        series: Categorical colours, used in this fixed order.
        ramp: Sequential ramp from low to high, for heatmaps and confusion matrices.
        status: ``good``, ``warning``, ``serious`` and ``critical``. Never used for a series.
            Read-only and left out of the hash, so themes can be keys of a dict or a cache.
        type: Fonts and sizes; every helper takes them from the theme it receives.
    """

    name: str
    surface: str
    pages: tuple[str, ...]
    ink: str
    secondary: str
    muted: str
    grid: str
    axis: str
    series: tuple[str, ...]
    ramp: tuple[str, ...]
    status: Mapping[str, str] = field(hash=False)
    type: Typography = field(default_factory=lambda: TYPE)


@dataclass(frozen=True, slots=True)
class Style:
    """A complete figure style: the themes of one website or project and their type.

    Attributes:
        themes: Themes in the order :func:`figkit.render` draws them, all with the same type.
        default: Name of the theme for a single file, such as the light one.
        pairs: Each theme and the theme a page swaps it with, such as light and dark.
            Read-only and left out of the hash.
        css: Custom properties of the website's stylesheet and the token each equals, as
            ``(key, index)``; ``index`` picks an entry of a list token such as ``pages``.
            Empty when the tokens name none. Read-only and left out of the hash.
        source: File the style was read from, ``None`` for one built in code.
    """

    themes: tuple[Theme, ...]
    default: str
    pairs: Mapping[str, str] = field(hash=False)
    css: Mapping[str, tuple[str, int | None]] = field(hash=False)
    source: Path | None = None

    @property
    def type(self) -> Typography:
        """Typography of the style, shared by all themes."""
        return self.themes[0].type

    def theme(self, name: str) -> Theme:
        """The theme called ``name``.

        Raises:
            KeyError: If the style has no such theme.
        """
        for theme in self.themes:
            if theme.name == name:
                return theme
        msg = f"no theme {name!r}; the style has {', '.join(t.name for t in self.themes)}"
        raise KeyError(msg)

    def suffix(self, name: str) -> str:
        """Suffix of the files of theme ``name``: none for the default theme, else ``-<name>``."""
        return "" if name == self.default else f"-{name}"

    def split(self, stem: str) -> tuple[str, str]:
        """Split a file stem into the figure and the name of its theme.

        ``bars.de-dark`` gives ``("bars.de", "dark")``, ``bars.de`` gives the default theme. A
        stem may only end in the suffix of a theme of this style.
        """
        others = sorted((t.name for t in self.themes if t.name != self.default), key=len)
        for name in reversed(others):
            if stem.endswith(f"-{name}"):
                return stem.removesuffix(f"-{name}"), name
        return stem, self.default


def load_style(path: Path) -> Style:
    """Read a style from a tokens file in the format of the bundled ``tokens.json``.

    Patterns in ``font.files`` are relative to the tokens file. Without them the style uses the
    bundled fonts.

    Raises:
        StyleError: If the file is not JSON or not a valid style; the error lists every problem.
        OSError: If the file cannot be read.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise StyleError(str(path), [f"not JSON: {error}"]) from error
    return parse_style(data, base=path.parent, source=path)


def parse_style(data: object, *, base: Path | None = None, source: Path | None = None) -> Style:
    """Build a style from the parsed contents of a tokens file.

    Args:
        data: Parsed JSON in version 2.
        base: Folder that the patterns of ``font.files`` are relative to, by default the working
            directory.
        source: File the data came from, kept on the style and named in errors.

    Raises:
        StyleError: If the data is not a valid style, such as tokens of version 1; the error
            lists every problem.
    """
    label = str(source) if source is not None else "style"
    problems = token_problems(data)
    if problems:
        raise StyleError(label, problems)
    raw = cast("dict[str, Any]", data)
    files: list[Path] = []
    for pattern in raw["font"].get("files", []):
        found = sorted((base or Path.cwd()).glob(pattern))
        if not found:
            problems.append(f"font.files: {pattern!r} matches no file")
        files.extend(found)
    if problems:
        raise StyleError(label, problems)
    typography = Typography.from_tokens(raw["font"], files)
    themes = tuple(_theme(name, value, typography) for name, value in raw["themes"].items())
    pairs = {name: value["pair"] for name, value in raw["themes"].items() if "pair" in value}
    css: dict[str, tuple[str, int | None]] = {}
    if "css" in raw:
        css = {
            key: (target[0], target[1] if len(target) > 1 else None)
            for key, target in raw["css"].items()
        }
    return Style(
        themes=themes,
        default=raw.get("default", themes[0].name),
        pairs=MappingProxyType(pairs),
        css=MappingProxyType(css),
        source=source,
    )


def _theme(name: str, raw: Mapping[str, Any], typography: Typography) -> Theme:
    return Theme(
        name=name,
        surface=raw["surface"],
        pages=tuple(raw["pages"]),
        ink=raw["ink"],
        secondary=raw["secondary"],
        muted=raw["muted"],
        grid=raw["grid"],
        axis=raw["axis"],
        series=tuple(raw["series"]),
        ramp=tuple(raw["ramp"]),
        status=MappingProxyType(dict(raw["status"])),
        type=typography,
    )


DEFAULT = load_style(TOKENS)
TYPE: Typography = DEFAULT.type
LIGHT = DEFAULT.theme("light")
DARK = DEFAULT.theme("dark")
THEMES = DEFAULT.themes


@cache
def tokens() -> dict[str, Any]:
    """The contents of the bundled ``tokens.json``, the source of :data:`DEFAULT`."""
    data: dict[str, Any] = json.loads(TOKENS.read_text(encoding="utf-8"))
    return data
