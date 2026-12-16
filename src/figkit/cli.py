"""Command line: ``figkit check``, ``embed``, ``init``, ``style preview`` and ``style migrate``."""

import argparse
import io
import math
import sys
import warnings
from collections.abc import Sequence
from pathlib import Path

from figkit.access import check_style
from figkit.check import check, check_tokens
from figkit.embed import END, START, embed, into
from figkit.export import WEB_WIDTH
from figkit.preview import preview
from figkit.project import _write_atomic, init, migrate, project
from figkit.theme import StyleError, load_style


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command and return its exit code.

    Python hides a ``DeprecationWarning`` outside ``__main__``; the command shows those of figkit,
    such as a tokens file in an old version, since its users do not run tests that would.
    """
    with warnings.catch_warnings():
        warnings.filterwarnings("default", category=DeprecationWarning, module=r"figkit(\.|$)")
        return _run(argv)


def _run(argv: Sequence[str] | None) -> int:
    parser = argparse.ArgumentParser(prog="figkit", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    checker = commands.add_parser(
        "check",
        help="check light/dark and language pairs, transparency, widths, sizes and the manifest",
        description=(
            "Without --style and --css the settings come from [tool.figkit] in the nearest "
            "pyproject.toml, and without those from the bundled style."
        ),
    )
    checker.add_argument("directories", nargs="*", type=Path)
    checker.add_argument(
        "--opaque",
        action="append",
        default=None,
        metavar="NAME",
        help="figure that is opaque on purpose (repeatable, default: card)",
    )
    widths = checker.add_mutually_exclusive_group()
    widths.add_argument(
        "--any-width",
        action="store_true",
        help="do not require the fixed canvas width of web figures",
    )
    widths.add_argument(
        "--width",
        type=_inches,
        metavar="INCHES",
        help=f"canvas width the figures must have instead of {WEB_WIDTH} in, such as 3.5",
    )
    checker.add_argument(
        "--a11y",
        action="store_true",
        help=(
            "check the contrast of text, the colour-blind separation of series and the ramp, "
            "in the style and in the SVGs of the directories, and the alt texts of figures.json"
        ),
    )
    checker.add_argument(
        "--css",
        "--tokens",
        dest="css",
        type=Path,
        metavar="CSS",
        help="stylesheet whose page colours the figures must share, such as tokens.css",
    )
    checker.add_argument(
        "--style",
        type=Path,
        metavar="TOKENS",
        help="tokens file of the style that wrote the figures, such as figures/tokens.json",
    )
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
    args = parser.parse_args(argv)

    if args.command == "embed":
        return _embed(args)
    if args.command == "init":
        return _init(args.tokens, args.css)
    if args.command == "style" and args.action == "migrate":
        return _migrate(args.tokens, args.output)
    if args.command == "style":
        return _preview(args.directory, args.style)
    return _check(parser, args)


def _inches(value: str) -> float:
    """A positive, finite width in inches for ``--width``."""
    try:
        inches = float(value)
    except ValueError:
        inches = math.nan
    if not math.isfinite(inches) or inches <= 0:
        msg = f"{value!r} is not a positive width in inches"
        raise argparse.ArgumentTypeError(msg)
    return inches


def _embed(args: argparse.Namespace) -> int:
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
        _write_atomic(path, new)
    except OSError as error:
        print(f"{path}: {error}", file=sys.stderr)
        return 1
    return 0


def _init(tokens: Path, css: Path | None) -> int:
    try:
        written = init(Path.cwd(), tokens, css)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    for path in written:
        print(f"{path}: written")
    return 0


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


def _report(problems: list[str], passed: str) -> bool:
    """Print the problems, or ``passed`` without any; return whether there were problems."""
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print(passed)
    return bool(problems)


def _check(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    try:
        settings = project()
        style = settings.style() if args.style is None else load_style(args.style)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    css = args.css or settings.css
    if not args.directories and css is None and not args.a11y:
        parser.error("check needs a directory, --a11y, --css or css in [tool.figkit]")

    failed = False
    if args.a11y:
        label = str(style.source) if style.source is not None else "bundled style"
        failed = _report([f"{label}: {p}" for p in check_style(style)], f"{label}: accessible")
    if css is not None:
        try:
            problems = check_tokens(css, style)
        except OSError as error:
            problems = [f"{css}: cannot be read, {error.strerror or error}"]
        failed = _report(problems, f"{css}: ok") or failed
    for directory in args.directories:
        if not directory.is_dir():
            print(f"{directory}: not a directory", file=sys.stderr)
            failed = True
            continue
        problems = check(
            directory,
            opaque=args.opaque or ("card",),
            width=None if args.any_width else (args.width or WEB_WIDTH),
            style=style,
            a11y=args.a11y,
        )
        for problem in problems:
            print(f"{directory / problem}", file=sys.stderr)
        failed = failed or bool(problems)
        if not problems:
            print(f"{directory}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
