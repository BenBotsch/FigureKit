"""``figkit check``: the checks of a directory of figures, of a style and of a stylesheet."""

import argparse
import math
import sys
from pathlib import Path

from figkit.access import check_style
from figkit.check import check, check_tokens
from figkit.export import WEB_WIDTH
from figkit.project import project
from figkit.theme import StyleError, load_style


def register(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    """Add the ``check`` command."""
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
    checker.set_defaults(run=run)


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


def _report(problems: list[str], passed: str) -> bool:
    """Print the problems, or ``passed`` without any; return whether there were problems."""
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print(passed)
    return bool(problems)


def run(args: argparse.Namespace) -> int:
    """Check the style, the stylesheet and the directories; return the exit code."""
    try:
        settings = project()
        style = settings.style() if args.style is None else load_style(args.style)
    except (StyleError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    css = args.css or settings.css
    if not args.directories and css is None and not args.a11y:
        args.parser.error("check needs a directory, --a11y, --css or css in [tool.figkit]")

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
