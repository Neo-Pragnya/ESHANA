"""`eshana`: the one command of the Python package.

Every capability is a subcommand of `eshana` (`eshana --help` lists them by group):

    eshana chart vedic --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090
    eshana report --date 1990-05-15 --time 14:30 --tz Asia/Kolkata --lat 28.6139 --lon 77.2090 -o chart.html
    eshana new                      # a form in the browser, then the chart file
    eshana studio                   # the studio as a local app: a library of people, live charts, a JSON API
    eshana mcp                      # the MCP server for AI assistants (stdio)
    eshana places madurai           # a birth place's coordinates and time zone (offline gazetteer)

The computing commands are the Rust CLI compiled into the extension module, so their output and exit status are the
binary's own. `report`, `new`, `studio`, `mcp` and `places` are served here, in Python. `python -m eshana` is the same command.
"""
from __future__ import annotations

import sys
from typing import Callable, Dict, List, Optional


def _report(args: List[str]) -> int:
    from .report import main

    return main(args)


def _new(args: List[str]) -> int:
    from .intake import main

    return main(args)


def _studio(args: List[str]) -> int:
    from .app import main

    return main(args)


def _mcp(args: List[str]) -> int:
    from .mcp import main

    return main(args)


def _places(args: List[str]) -> int:
    from .places import main

    return main(args)


PYTHON_COMMANDS: Dict[str, Callable[[List[str]], int]] = {"report": _report, "new": _new, "studio": _studio, "mcp": _mcp,
                                                          "places": _places}


def main(argv: Optional[List[str]] = None) -> int:
    """Run `eshana` with ``argv`` (default: the process arguments) and return its exit status."""
    args = list(sys.argv[1:] if argv is None else argv)
    # the first word that is not the global --compact flag names the command
    i = next((k for k, a in enumerate(args) if a != "--compact"), None)
    if i is not None and args[i] in PYTHON_COMMANDS:
        return int(PYTHON_COMMANDS[args[i]](args[i + 1:]) or 0)
    if i is not None and args[i] == "help" and args[i + 1:i + 2] and args[i + 1] in PYTHON_COMMANDS:
        try:
            return int(PYTHON_COMMANDS[args[i + 1]](["--help"]) or 0)
        except SystemExit as e:  # argparse exits after printing help
            return int(e.code or 0)
    from . import _native

    # the CLI writes to the process's stdout and stderr directly; flush Python's buffers first so output keeps its order
    sys.stdout.flush()
    sys.stderr.flush()
    return int(_native.cli(["eshana", *args]))


def _alias(old: str, new: str) -> int:
    print(f"{old} is now `{new}` (one `eshana` command for everything); {old} will be removed in 0.6.0.", file=sys.stderr)
    return main(new.split()[1:] + sys.argv[1:])


def report_alias() -> int:
    """`eshana-report` (deprecated): runs `eshana report`, or `eshana new` for `eshana-report new`."""
    if sys.argv[1:2] == ["new"]:
        sys.argv.pop(1)
        return _alias("eshana-report new", "eshana new")
    return _alias("eshana-report", "eshana report")


def mcp_alias() -> int:
    """`eshana-mcp` (deprecated): runs `eshana mcp`."""
    return _alias("eshana-mcp", "eshana mcp")


if __name__ == "__main__":
    raise SystemExit(main())
