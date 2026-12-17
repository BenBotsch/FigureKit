"""``figkit init``: copy the bundled style into the project."""

import argparse
import sys
from pathlib import Path

from figkit.project import init
from figkit.theme import StyleError


def register(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the ``init`` command."""
    starter = commands.add_parser(
        "init",
        help="copy the bundled style into the project and name it in [tool.figkit]",
        description=(
            "Writes the tokens and their schema, unless the tokens file exists, and appends "
            "[tool.figkit] to the pyproject.toml of the working directory."
        ),
    )
    starter.add_argument(
        "--tokens",
        type=Path,
        default=Path("figures/tokens.json"),
        metavar="TOKENS",
        help="tokens file of the project (default: figures/tokens.json)",
    )
    starter.add_argument(
        "--css", type=Path, metavar="CSS", help="stylesheet that figkit check compares"
    )
    starter.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    """Write the tokens and print what was written."""
    return _init(args.tokens, args.css)


def _init(tokens: Path, css: Path | None) -> int:
    try:
        written = init(Path.cwd(), tokens, css)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for path in written:
        print(f"{path}: written")
    return 0
