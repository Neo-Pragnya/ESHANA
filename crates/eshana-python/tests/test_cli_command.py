"""The package's `eshana` command is the full Rust CLI: the console script and `python -m eshana` report the
version, exit 0/2 like the binary, and print exactly what the binary prints."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

import eshana

SCRIPT = Path(sys.executable).parent / ("eshana.exe" if os.name == "nt" else "eshana")


def run(*args, via="module"):
    cmd = [sys.executable, "-m", "eshana", *args] if via == "module" else [str(SCRIPT), *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("via", ["module", "script"])
def test_version_and_exit_codes(via):
    if via == "script" and not SCRIPT.exists():
        pytest.skip("console script not installed in this environment")
    v = run("--version", via=via)
    assert v.returncode == 0 and v.stdout.strip() == f"eshana {eshana.__version__}"
    assert run("--help", via=via).returncode == 0
    bad = run("chart", "vedic", "--date", "1990-05-15", "--time", "14:30", via=via)
    assert bad.returncode == 2 and "ESH-INPUT" in bad.stderr
    assert run("no-such-command", via=via).returncode == 2


def test_in_process_main_returns_the_status(capfd):
    from eshana.cli import main

    assert main(["--version"]) == 0
    assert capfd.readouterr().out.strip() == f"eshana {eshana.__version__}"


def test_output_matches_the_rust_binary():
    binary = os.environ.get("ESHANA_BIN")
    if not binary or not Path(binary).exists():
        pytest.skip("set ESHANA_BIN to the Rust binary to compare")
    args = ["positions", "--utc", "2026-01-01T00:00:00Z", "--zodiac", "sidereal", "--ayanamsha", "lahiri"]
    ours = run(*args)
    theirs = subprocess.run([binary, *args], capture_output=True, text=True, timeout=120)
    assert ours.returncode == theirs.returncode == 0 and ours.stdout == theirs.stdout


def test_one_command_lists_every_group_and_runs_the_studio_and_mcp(tmp_path):
    help_ = run("--help")
    for group in ("Charts:", "Time, calendars and events:", "KP:", "Studio and assistants:", "Setup and reference:"):
        assert group in help_.stdout, group
    out = tmp_path / "c.html"
    r = run("report", "--date", "2000-01-01", "--time", "12:00", "--tz", "UTC", "--systems", "numerology", "-o", str(out))
    assert r.returncode == 0 and out.read_text().startswith("<!doctype html>")
    assert "usage: eshana report" in run("report", "--help").stdout
    assert "usage: eshana report" in run("help", "report").stdout
    assert "usage: eshana new" in run("new", "--help").stdout
    assert "usage: eshana studio" in run("studio", "--help").stdout
    ping = subprocess.run([sys.executable, "-m", "eshana", "mcp"], input='{"jsonrpc":"2.0","id":1,"method":"ping"}\n',
                          capture_output=True, text=True, timeout=60)
    assert ping.returncode == 0 and '"result": {}' in ping.stdout


@pytest.mark.parametrize("old,new", [("eshana-report", "eshana report"), ("eshana-mcp", "eshana mcp")])
def test_old_names_still_work_and_say_where_they_moved(old, new):
    script = Path(sys.executable).parent / old
    if not script.exists():
        pytest.skip("console scripts not installed in this environment")
    r = subprocess.run([str(script), "--help"], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and f"is now `{new}`" in r.stderr and f"usage: {new}" in r.stdout


def test_the_cli_reference_maps_every_command():
    """docs/reference/cli.md's command map names every command `eshana --help` lists."""
    import re

    doc = (Path(__file__).resolve().parents[3] / "docs" / "reference" / "cli.md").read_text(encoding="utf-8")
    listed = re.findall(r"^  ([a-z][a-z-]+)  ", run("--help").stdout, re.M)
    assert len(listed) >= 30
    missing = [c for c in listed if f"`eshana {c}`" not in doc]
    assert not missing, f"add to the command map in docs/reference/cli.md: {missing}"
