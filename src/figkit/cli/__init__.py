"""Command line: ``figkit check``, ``embed``, ``init``, ``style preview`` and ``style migrate``."""

import argparse
import warnings
from collections.abc import Sequence

from figkit.cli import cmd_check, cmd_embed, cmd_init, cmd_style

# Each module adds its command with ``register`` and sets ``run`` as the function to call.
COMMANDS = (cmd_check, cmd_embed, cmd_init, cmd_style)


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
    parser.set_defaults(parser=parser)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in COMMANDS:
        command.register(commands)
    args = parser.parse_args(argv)
    return int(args.run(args))
