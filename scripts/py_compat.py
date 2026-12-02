"""The package on the oldest Python it claims to support (requires-python).

Run with that interpreter (make py-compat, make py-compat-wheel). Without arguments it compiles every module of the
source tree, which catches syntax a newer Python accepts and an older one refuses, such as a backslash inside an
f-string expression (accepted from 3.12; 0.5.4 shipped one and `eshana report` and `eshana new` failed on 3.9-3.11).
With --wheel it checks the installed package instead: every module imports (so annotations and other import-time code
run too) and the commands served by Python start.
"""
from __future__ import annotations

import importlib
import pathlib
import pkgutil
import shutil
import subprocess
import sys

SOURCE = pathlib.Path(__file__).resolve().parent.parent / "crates" / "eshana-python" / "python"
COMMANDS = (["--version"], ["--help"], ["report", "--help"], ["new", "--help"], ["studio", "--help"], ["mcp", "--help"],
            ["places", "madras", "--limit", "1"])


def compile_sources() -> list[str]:
    bad = []
    for path in sorted(SOURCE.rglob("*.py")):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec", dont_inherit=True)
        except SyntaxError as e:
            bad.append(f"{path.relative_to(SOURCE)}:{e.lineno}: {e.msg}")
    print(f"compiled {len(list(SOURCE.rglob('*.py')))} modules with Python {sys.version.split()[0]}")
    return bad


def check_wheel() -> list[str]:
    import eshana

    if pathlib.Path(eshana.__file__).resolve().is_relative_to(SOURCE.resolve()):
        return ["eshana was imported from the source tree, not from the installed wheel"]
    bad = []
    # __main__ runs the command line when imported; the commands are run below instead
    names = [m.name for m in pkgutil.walk_packages(eshana.__path__, "eshana.") if not m.name.endswith("__main__")]
    for name in names:
        try:
            importlib.import_module(name)
        except Exception as e:  # noqa: BLE001 - every failure is reported
            bad.append(f"import {name}: {type(e).__name__}: {e}")
    exe = shutil.which("eshana")
    if not exe:
        return bad + ["the eshana command is not on PATH"]
    for args in COMMANDS:
        r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            bad.append(f"eshana {' '.join(args)}: exit {r.returncode}: {(r.stderr or r.stdout).strip().splitlines()[-1:]}")
    print(f"eshana {eshana.__version__} on Python {sys.version.split()[0]}: {len(names)} modules imported, "
          f"{len(COMMANDS)} commands run")
    return bad


def main() -> int:
    bad = check_wheel() if "--wheel" in sys.argv[1:] else compile_sources()
    for line in bad:
        print("  " + line, file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
