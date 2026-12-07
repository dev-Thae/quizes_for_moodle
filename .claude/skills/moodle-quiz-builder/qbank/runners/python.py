"""Python runner: run snippets with the local python3 to verify answer keys and CodeRunner python3 questions.

CodeRunner's python3 prototype runs the student's program with stdin from the test case and compares stdout
(exact match after trimming trailing spaces and blank lines). Keep reference solutions free of features newer
than the Python version on your Jobe server (set coding.python.min_version in course.toml as a reminder).
"""
import hashlib
import py_compile
import subprocess
import sys

from .common import WORK, clean_output

PYTHON = sys.executable


def _write(src, tag=""):
    h = hashlib.sha1((tag + src).encode()).hexdigest()[:16]
    d = WORK / ("py" + h)
    d.mkdir(parents=True, exist_ok=True)
    path = d / "prog.py"
    path.write_text(src, encoding="utf-8")
    return path


def syntax_ok(src):
    """True if the source compiles (no SyntaxError)."""
    try:
        py_compile.compile(str(_write(src, "syntax")), doraise=True)
        return True
    except py_compile.PyCompileError:
        return False


def run_py(src, stdin="", timeout=10):
    """Run a complete program in isolated mode. Returns (stdout, exit_code, stderr)."""
    path = _write(src)
    r = subprocess.run([PYTHON, "-I", str(path)], input=stdin, capture_output=True, text=True,
                       errors="replace", timeout=timeout, cwd=str(path.parent))
    return r.stdout, r.returncode, r.stderr


def expect_output(src, expected, stdin=""):
    out, rc, err = run_py(src, stdin)
    if out != expected or rc != 0:
        raise AssertionError(f"output {out!r} (exit {rc}) != expected {expected!r}\n{err}\n--- source ---\n{src}")
    return out


def expect_error(src, stdin="", exc_name=None):
    """The program must fail (non-zero exit), optionally with a given exception name in stderr."""
    out, rc, err = run_py(src, stdin)
    if rc == 0:
        raise AssertionError(f"expected an error, but the program ran:\n{src}\nstdout: {out!r}")
    if exc_name and exc_name not in err:
        raise AssertionError(f"expected {exc_name}, got:\n{err}")
    return err


def check_coderunner(answer, tests, wrong=()):
    """Reference answer must pass every test; each program in `wrong` must fail at least one test."""
    if not syntax_ok(answer):
        raise AssertionError("reference answer has a syntax error")
    for t in tests:
        out, rc, err = run_py(answer, t["stdin"])
        if clean_output(out) != clean_output(t["expected"]) or rc != 0:
            raise AssertionError(f"reference answer wrong on {t['stdin']!r}: {out!r} != {t['expected']!r}\n{err}")
    for bad in wrong:
        if not syntax_ok(bad):
            continue
        failed = False
        for t in tests:
            out, rc, _ = run_py(bad, t["stdin"])
            if rc != 0 or clean_output(out) != clean_output(t["expected"]):
                failed = True
                break
        if not failed:
            raise AssertionError(f"tests do not catch this wrong solution:\n{bad}")
