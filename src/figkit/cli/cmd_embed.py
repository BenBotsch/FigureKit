"""``figkit embed``: the ``<picture>`` of each figure, printed or written into a file."""

import argparse
import io
import sys
from pathlib import Path

from figkit.embed import END, START, embed, into
from figkit.fsutil import write_atomic
from figkit.project import project
from figkit.theme import StyleError, load_style


def register(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the ``embed`` command."""
    embedder = commands.add_parser(
        "embed",
        help="print the <picture> of each figure in figures.json, with its alt text",
        description=(
            "Prints HTML for a README or a page. Without --style the style comes from "
            "[tool.figkit] in the nearest pyproject.toml, and without that it is the bundled one."
        ),
    )
    embedder.add_argument("directory", type=Path, help="folder with the figures.json")
    embedder.add_argument("names", nargs="*", metavar="NAME", help="figure to embed (default: all)")
    embedder.add_argument(
        "--language",
        metavar="CODE",
        help="language of the figures, such as de; needed if figures.json has several",
    )
    embedder.add_argument(
        "--base",
        metavar="URL",
        help=(
            "path or URL of the folder as the page sees it, such as /images/recall "
            "(default: the folder from the working directory)"
        ),
    )
    embedder.add_argument(
        "--caption",
        action="store_true",
        help="put title and subtitle above each figure, whose file leaves them out",
    )
    embedder.add_argument(
        "--style", type=Path, metavar="TOKENS", help="tokens file of the style that wrote them"
    )
    embedder.add_argument(
        "--into",
        type=Path,
        metavar="FILE",
        help=f"replace the lines between {START} and {END} in FILE instead of printing",
    )
    embedder.add_argument(
        "--check",
        action="store_true",
        help="with --into: change nothing, fail if the lines in FILE are out of date",
    )
    embedder.set_defaults(run=run)


def run(args: argparse.Namespace) -> int:
    """Print the pictures or write them into a file; return the exit code."""
    try:
        style = project().style() if args.style is None else load_style(args.style)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    if args.check and args.into is None:
        print("--check needs --into", file=sys.stderr)
        return 1
    if not args.directory.is_dir():
        print(f"{args.directory}: not a directory", file=sys.stderr)
        return 1
    try:
        pictures = embed(args.directory, args.names, args.language, args.base, style, args.caption)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    if args.into is not None:
        return _embed_into(args.into, pictures, check=args.check)
    # A pipe or a file on Windows gets the ANSI code page otherwise, which lacks many characters
    # of an alt text; HTML and Markdown are UTF-8.
    if isinstance(sys.stdout, io.TextIOWrapper) and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    # The empty line ends the HTML block in Markdown.
    print("\n\n".join(pictures))
    return 0


def _embed_into(path: Path, pictures: list[str], *, check: bool) -> int:
    try:
        # newline="" keeps \r\n, so the text outside the markers stays byte for byte.
        with path.open(encoding="utf-8", newline="") as file:
            text = file.read()
        new = into(text, pictures)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f"{path}: {error}", file=sys.stderr)
        return 1
    if new == text:
        return 0
    if check:
        print(
            f"{path}: figures out of date; run figkit embed --into without --check", file=sys.stderr
        )
        return 1
    try:
        write_atomic(path, new)
    except OSError as error:
        print(f"{path}: {error}", file=sys.stderr)
        return 1
    return 0
