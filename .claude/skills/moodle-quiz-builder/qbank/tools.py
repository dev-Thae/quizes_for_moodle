"""Locations of the external tools that scripts/setup_tools.sh installs (no root needed), and a health check.

Environment overrides: QGEN_TOOLS (tool folder, default ~/.cache/qgen), QGEN_CC (C compiler command) and
QGEN_CXX (C++ compiler command).
Only what a course uses is needed: gcc for C questions, g++ for C++ questions, resvg + fonts for images.
Python questions run with the Python that runs qb.
"""
import atexit
import os
import pathlib
import shutil
import subprocess
import sys

TOOLS = pathlib.Path(os.environ.get("QGEN_TOOLS", pathlib.Path.home() / ".cache" / "qgen"))
FONT_DIR = TOOLS / "fonts"
RESVG = str(TOOLS / "bin" / "resvg")
CC = os.environ.get("QGEN_CC") or str(TOOLS / "bin" / "cc11")
CXX = os.environ.get("QGEN_CXX") or str(TOOLS / "bin" / "cxx17")
FONTS = ["LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "DejaVuSans.ttf"]


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# Compile/run scratch space for the runners: one folder per process, removed when it exits. Nothing is reused
# between runs (every program is compiled again), and one pass over the sanitizer-checked C++ courses writes
# gigabytes, so folders left by finished or killed runs are removed as well.
_SCRATCH = TOOLS / "cbuild"
if _SCRATCH.is_dir():
    for _old in _SCRATCH.iterdir():
        if not (_old.name.isdigit() and _alive(int(_old.name))):
            shutil.rmtree(_old, ignore_errors=True)
WORK = _SCRATCH / str(os.getpid())
atexit.register(shutil.rmtree, WORK, ignore_errors=True)


def _version(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return r.returncode == 0, (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else ""
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)


def doctor():
    """[(component, ok, detail)] for everything the framework can use."""
    rows = [("python", sys.version_info >= (3, 11), sys.version.split()[0] + " (3.11+ needed for tomllib)")]
    ok, detail = _version([CC, "--version"])
    rows.append(("C compiler (C questions)", ok, detail if ok else f"{CC} missing: bash scripts/setup_tools.sh c"))
    ok, detail = _version([CXX, "--version"])
    rows.append(("C++ compiler (C++ questions)", ok,
                 detail if ok else f"{CXX} missing: bash scripts/setup_tools.sh cpp"))
    ok, detail = _version([RESVG, "--version"])
    rows.append(("resvg (images)", ok, ("resvg " + detail) if ok else f"{RESVG} missing: bash scripts/setup_tools.sh images"))
    missing = [f for f in FONTS if not (FONT_DIR / f).exists()]
    rows.append(("fonts (images)", not missing, str(FONT_DIR) if not missing else f"missing {missing}: "
                 "bash scripts/setup_tools.sh images"))
    return rows
