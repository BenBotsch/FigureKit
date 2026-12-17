"""Checks of a tokens file: every problem with the path of the value, before a style is built."""

import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_COLOURS = ("surface", "ink", "secondary", "muted", "grid", "axis")
_LISTS = ("pages", "series", "ramp")
_STATUS = ("good", "warning", "serious", "critical")
_SIZES = ("size", "title", "label", "tick", "annotation", "minimum")
# Fallback fonts that matplotlib bundles for characters missing in the text fonts of mathtext.
MATH_FALLBACKS = ("cm", "stix", "stixsans")
# Version 1 is no longer read since 1.0; docs/api.md keeps the steps to version 2.
VERSION_1_REMOVED = (
    "version: tokens of version 1 are no longer read since figkit 1.0; figkit style migrate "
    "turns them into version 2, docs/api.md describes the steps under Tokens of version 1"
)


def problems(data: object) -> list[str]:
    """Every problem of a tokens file, each starting with the path of the value."""
    if not isinstance(data, dict):
        return ["the file must hold a JSON object"]
    problems = _unknown("", data, ("$schema", "version", "default", "font", "themes", "css"))
    version = data.get("version", 1)
    if version == 1 and not isinstance(version, bool):
        # Further problems would describe the old format; the steps to version 2 come first.
        return [VERSION_1_REMOVED]
    if version != 2 or isinstance(version, bool):
        problems.append(f"version: {version!r} is not 2")
    problems += _font_problems(data.get("font"))
    themes = data.get("themes")
    if not isinstance(themes, dict) or not themes:
        return [*problems, "themes: must be an object with at least one theme"]
    for name, raw in themes.items():
        problems += _theme_problems(name, raw, themes)
    default = data.get("default")
    if default is not None and default not in themes:
        problems.append(f"default: {default!r} is not a theme")
    if "css" in data:
        problems += _css_problems(data["css"], themes)
    return problems


def _font_problems(font: object) -> list[str]:
    if not isinstance(font, dict):
        return ["font: must be an object"]
    problems = _unknown("font.", font, ("sans", "mono", *_SIZES, "files", "math"))
    problems += _math_problems(font.get("math", {}))
    problems += [
        f"font.{key}: must be a family name"
        for key in ("sans", "mono")
        if not isinstance(font.get(key), str) or not font[key]
    ]
    bad = [
        key
        for key in _SIZES
        if isinstance(font.get(key), bool)
        or not isinstance(font.get(key), int | float)
        or font[key] <= 0
    ]
    problems += [f"font.{key}: must be a positive size in pt" for key in bad]
    if not bad:
        problems += [
            f"font.{key}: {font[key]} is below font.minimum {font['minimum']}"
            for key in ("size", "title", "label", "tick", "annotation")
            if font[key] < font["minimum"]
        ]
    files = font.get("files", [])
    if not isinstance(files, list) or not all(isinstance(f, str) and f for f in files):
        problems.append("font.files: must be a list of glob patterns")
    else:
        # Path.glob accepts only relative patterns; an anchored one would raise instead.
        problems += [
            f"font.files: {f!r} must be relative to the tokens file"
            for f in files
            if Path(f).anchor or Path(f).is_absolute()
        ]
    return problems


def _math_problems(math: object) -> list[str]:
    if not isinstance(math, dict):
        return ["font.math: must be an object"]
    problems = _unknown("font.math.", math, ("italic", "fallback"))
    if "italic" in math and (not isinstance(math["italic"], str) or not math["italic"]):
        problems.append("font.math.italic: must be a family name")
    if "fallback" in math and math["fallback"] not in MATH_FALLBACKS:
        problems.append(f"font.math.fallback: must be one of {', '.join(MATH_FALLBACKS)}")
    return problems


def _theme_problems(name: str, raw: object, themes: Mapping[str, Any]) -> list[str]:
    where = f"themes.{name}"
    if not isinstance(raw, dict):
        return [f"{where}: must be an object"]
    problems = _unknown(f"{where}.", raw, (*_COLOURS, *_LISTS, "status", "pair"))
    problems += [_colour(f"{where}.{key}", raw.get(key)) for key in _COLOURS]
    for key, least in zip(_LISTS, (1, 1, 2), strict=True):
        values = raw.get(key)
        if not isinstance(values, list) or len(values) < least:
            problems.append(f"{where}.{key}: must be a list of at least {least} colours")
            continue
        problems += [_colour(f"{where}.{key}[{i}]", v) for i, v in enumerate(values)]
    status = raw.get("status")
    if not isinstance(status, dict) or sorted(status) != sorted(_STATUS):
        problems.append(f"{where}.status: must have exactly {', '.join(_STATUS)}")
    else:
        problems += [_colour(f"{where}.status.{key}", status[key]) for key in _STATUS]
    if "pair" in raw:
        problems += _pair_problems(name, raw, themes)
    return [p for p in problems if p]


def _pair_problems(name: str, raw: Mapping[str, Any], themes: Mapping[str, Any]) -> list[str]:
    where = f"themes.{name}.pair"
    pair = raw["pair"]
    partner = themes.get(pair) if isinstance(pair, str) else None
    if pair == name or not isinstance(partner, dict):
        return [f"{where}: {pair!r} is not another theme"]
    if partner.get("pair") != name:
        return [f"{where}: {pair!r} does not pair back with {name!r}"]
    series = raw.get("series")
    if isinstance(series, list) and len(partner.get("series") or []) != len(series):
        return [f"themes.{name}.series: must be as long as in its pair {pair!r}"]
    return []


def _css_problems(css: object, themes: Mapping[str, Any]) -> list[str]:
    if not isinstance(css, dict):
        return ["css: must be an object"]
    problems = []
    for prop, target in css.items():
        single = isinstance(target, list) and len(target) == 1 and target[0] in _COLOURS
        indexed = (
            isinstance(target, list)
            and len(target) == 2
            and target[0] in _LISTS
            and isinstance(target[1], int)
            and not isinstance(target[1], bool)
            and target[1] >= 0
        )
        if not (single or indexed):
            problems.append(f"css.{prop}: must be [colour token] or [list token, index]")
            continue
        if indexed:
            key, index = target
            # Every theme must hold the entry, or check_tokens would fail on the missing one.
            problems += [
                f"css.{prop}: themes.{name}.{key} has no entry {index}"
                for name, raw in themes.items()
                if isinstance(raw, dict)
                and isinstance(raw.get(key), list)
                and index >= len(raw[key])
            ]
    return problems


def _unknown(where: str, raw: Mapping[str, Any], known: Sequence[str]) -> list[str]:
    """A problem per key that is neither known nor a ``$comment``, which catches typos."""
    return [f"{where}{key}: unknown key" for key in raw if key not in known and key != "$comment"]


def _colour(where: str, value: object) -> str:
    if isinstance(value, str) and _HEX.match(value):
        return ""
    return f"{where}: {value!r} is not a #rrggbb colour"
