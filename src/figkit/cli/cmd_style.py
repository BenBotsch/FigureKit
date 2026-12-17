"""``figkit style``: preview a style and migrate a tokens file."""

import argparse
import sys
from pathlib import Path

from figkit.preview import preview
from figkit.project import migrate, project
from figkit.theme import StyleError, load_style


def register(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the ``style`` command with ``preview`` and ``migrate``."""
    styles = commands.add_parser("style", help="work with the style of the project")
    actions = styles.add_subparsers(dest="action", required=True)
    previewer = actions.add_parser(
        "preview",
        help="render a specimen of every token in every theme",
        description=(
            "Without --style the style comes from [tool.figkit] in the nearest pyproject.toml, "
            "and without that it is the bundled one."
        ),
    )
    previewer.add_argument(
        "directory",
        nargs="?",
        type=Path,
        default=Path("figkit-preview"),
        help="folder of the specimen files (default: figkit-preview)",
    )
    previewer.add_argument("--style", type=Path, metavar="TOKENS", help="tokens file to preview")
    migrator = actions.add_parser(
        "migrate",
        help="rewrite a tokens file of version 1 in version 2",
        description=(
            "Follows the steps in docs/api.md. Without --output the file is replaced and the "
            "original kept as <file>.bak; a file in version 2 stays as it is."
        ),
    )
    migrator.add_argument("tokens", type=Path, metavar="TOKENS", help="tokens file to migrate")
    migrator.add_argument(
        "--output", type=Path, metavar="PATH", help="write the result here instead"
    )
    previewer.set_defaults(run=lambda args: _preview(args.directory, args.style))
    migrator.set_defaults(run=lambda args: _migrate(args.tokens, args.output))


def _migrate(tokens: Path, output: Path | None) -> int:
    try:
        written = migrate(tokens, output)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    if written is None:
        print(f"{tokens}: version 2 already")
    else:
        backup = "" if output is not None else f", original in {tokens.name}.bak"
        print(f"{written}: version 2{backup}")
    return 0


def _preview(directory: Path, tokens: Path | None) -> int:
    try:
        style = project().style() if tokens is None else load_style(tokens)
        paths = preview(directory, style)
    except (StyleError, OSError, ValueError) as error:
        print(error, file=sys.stderr)
        for note in getattr(error, "__notes__", []):
            print(note, file=sys.stderr)
        return 1
    for path in paths:
        print(path)
    return 0
