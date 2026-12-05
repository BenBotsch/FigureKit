"""Settings of a project in the ``[tool.figkit]`` table of its ``pyproject.toml``.

A project with its own style names its tokens there once, and both its figure scripts and
``figkit check`` use them::

    [tool.figkit]
    tokens = "figures/tokens.json"        # style, relative to pyproject.toml
    css = "../Website/src/tokens.css"     # stylesheet that figkit check compares

Without the table, or without a ``pyproject.toml``, the bundled style applies.
"""

import json
import os
import shutil
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from figkit.theme import DEFAULT, SCHEMA, Style, StyleError, load_style, parse_style, tokens

FILE = "pyproject.toml"
_KEYS = ("tokens", "css")


@dataclass(frozen=True, slots=True)
class Project:
    """The figkit settings of a project.

    Attributes:
        tokens: Tokens file of the project's style, ``None`` for the bundled style.
        css: Stylesheet whose colours ``figkit check`` compares with the style, or ``None``.
        config: The ``pyproject.toml`` the settings came from, ``None`` without one.
    """

    tokens: Path | None = None
    css: Path | None = None
    config: Path | None = None

    def style(self) -> Style:
        """The style of ``tokens``, or the bundled style without them.

        Raises:
            StyleError: If the tokens are not a valid style.
            OSError: If the tokens file cannot be read.
        """
        return DEFAULT if self.tokens is None else load_style(self.tokens)


def find(start: Path | None = None) -> Path | None:
    """The nearest ``pyproject.toml`` in ``start`` or one of its parents, ``None`` without one."""
    folder = (start or Path.cwd()).resolve()
    for candidate in (folder, *folder.parents):
        if (candidate / FILE).is_file():
            return candidate / FILE
    return None


def project(start: Path | None = None) -> Project:
    """Settings of the project that contains ``start``, by default the working directory.

    Paths in the table are relative to the ``pyproject.toml`` that holds them. The style is read
    only by :meth:`Project.style`, so that a broken tokens file can be overridden.

    Raises:
        StyleError: If the file is not TOML or the table has unknown keys or values that are not
            paths.
        OSError: If the ``pyproject.toml`` cannot be read.
    """
    config = find(start)
    if config is None:
        return Project()
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise StyleError(str(config), [f"not TOML: {error}"]) from error
    table = data.get("tool", {}).get("figkit")
    if table is None:
        return Project(config=config)
    if not isinstance(table, dict):
        raise StyleError(str(config), ["tool.figkit: must be a table"])
    problems = [f"tool.figkit.{key}: unknown key" for key in table if key not in _KEYS]
    problems += [
        f"tool.figkit.{key}: must be a path"
        for key in _KEYS
        if key in table and (not isinstance(table[key], str) or not table[key])
    ]
    if problems:
        raise StyleError(str(config), problems)
    base = config.parent
    tokens = base / table["tokens"] if "tokens" in table else None
    css = base / table["css"] if "css" in table else None
    return Project(tokens, css, config)


def project_style(start: Path | None = None) -> Style:
    """Style of the project that contains ``start``, see :func:`project`.

    Raises:
        StyleError: If the settings or the tokens are not valid.
        OSError: If a file cannot be read.
    """
    return project(start).style()


def init(root: Path, tokens_file: Path, css: Path | None = None) -> list[Path]:
    """Give the project in ``root`` a style of its own and name it in ``[tool.figkit]``.

    Writes a copy of the bundled tokens to ``tokens_file`` with the schema next to it, unless
    the file exists; an existing file is kept and only checked. Then appends the table to the
    ``pyproject.toml`` of ``root``. Relative paths are relative to ``root``.

    Returns:
        The files written or changed, the ``pyproject.toml`` last.

    Raises:
        FileNotFoundError: If ``root`` has no ``pyproject.toml``.
        FileExistsError: If the project already has a ``[tool.figkit]`` table.
        StyleError: If the ``pyproject.toml`` is not TOML or an existing tokens file is not a
            valid style.
        OSError: If a file cannot be read or written.
    """
    config = root / FILE
    if not config.is_file():
        msg = f"{config}: not found; init needs the pyproject.toml of a project"
        raise FileNotFoundError(msg)
    text = config.read_text(encoding="utf-8")
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise StyleError(str(config), [f"not TOML: {error}"]) from error
    if "figkit" in data.get("tool", {}):
        msg = f"{config}: [tool.figkit] exists already; init leaves it as it is"
        raise FileExistsError(msg)

    target = tokens_file if tokens_file.is_absolute() else root / tokens_file
    written: list[Path] = []
    if target.exists():
        load_style(target)
    else:
        template = tokens()
        template["$schema"] = f"./{SCHEMA.name}"
        template["$comment"] = (
            "Colours and type of the figures of this project, a copy of the figkit style. "
            "Preview them with `figkit style preview`."
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8", newline="\n")
        written.append(target)
        schema = target.parent / SCHEMA.name
        if not schema.exists():
            shutil.copyfile(SCHEMA, schema)
            written.append(schema)

    table = ["[tool.figkit]", f"tokens = {_toml_path(target, root)}"]
    if css is not None:
        table.append(f"css = {_toml_path(css if css.is_absolute() else root / css, root)}")
    # The table keeps the line ends of the file, so that Git shows only the added lines.
    raw = config.read_bytes()
    end = "\r\n" if b"\r\n" in raw else "\n"
    lead = "" if not raw else (end if raw.endswith(b"\n") else end * 2)
    with config.open("a", encoding="utf-8", newline="") as file:
        file.write(lead + end.join(table) + end)
    written.append(config)
    return written


def _toml_path(path: Path, root: Path) -> str:
    """``path`` relative to ``root`` where it can be, with forward slashes, as a TOML string."""
    try:
        relative = path.relative_to(root).as_posix()
    except ValueError:
        relative = path.as_posix()
    return json.dumps(relative)  # A JSON string of a path is a valid TOML basic string.


def migrate(path: Path, output: Path | None = None) -> Path | None:
    """Rewrite a tokens file of version 1 in version 2, the steps of ``docs/api.md``.

    The result is read with :func:`figkit.parse_style` before anything is written, so an unknown
    key or another problem fails and leaves every file as it was. Without ``output`` the file is
    replaced atomically and the original is kept next to it as ``<name>.bak``.

    Returns:
        The file written, or ``None`` if ``path`` is in version 2 already.

    Raises:
        StyleError: If the file is not JSON, not a tokens object of version 1 or 2, or the result
            is not a valid style.
        FileExistsError: If the backup or ``output`` exists already.
        OSError: If a file cannot be read or written.
    """
    raw = path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise StyleError(str(path), [f"not JSON: {error}"]) from error
    if not isinstance(data, dict):
        raise StyleError(str(path), ["the file must hold a JSON object"])
    version = data.get("version", 1)
    if isinstance(version, bool) or version not in (1, 2):
        raise StyleError(str(path), [f"version: {version!r} is neither 1 nor 2"])
    if version == 2:
        load_style(path)  # Reports the problems of a broken file instead of calling it current.
        return None

    new = _version_2(data, path)
    parse_style(new, base=path.parent, source=path)
    text = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
    if output is not None:
        if output.exists():
            msg = f"{output}: exists already; migrate does not overwrite it"
            raise FileExistsError(msg)
        _write_atomic(output, text)
        return output
    backup = path.with_name(path.name + ".bak")
    if backup.exists():
        msg = f"{backup}: exists already; move it away to keep the original of {path}"
        raise FileExistsError(msg)
    shutil.copy2(path, backup)
    _write_atomic(path, text)
    return path


def _version_2(data: dict[str, Any], path: Path) -> dict[str, Any]:
    """``data`` in version 2; keys keep their order, ``version`` and ``default`` come first."""
    themes = data.get("themes")
    if not isinstance(themes, dict) or not {"light", "dark"} <= themes.keys():
        raise StyleError(str(path), ["themes: version 1 needs a light and a dark theme"])
    head: dict[str, Any] = {key: data[key] for key in ("$schema", "$comment") if key in data}
    new: dict[str, Any] = {**head, "version": 2, "default": "light"}
    new.update((key, value) for key, value in data.items() if key not in head and key != "version")
    new["themes"] = {
        name: {**theme, "pair": {"light": "dark", "dark": "light"}[name]}
        if name in ("light", "dark") and isinstance(theme, dict)
        else theme
        for name, theme in themes.items()
    }
    # Version 1 compared stylesheets with the css table of the bundled tokens without naming it.
    new.setdefault("css", tokens()["css"])
    return new


def _write_atomic(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` through a file in the same folder, so no half file remains."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as file:
            file.write(text)
        os.replace(name, path)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
