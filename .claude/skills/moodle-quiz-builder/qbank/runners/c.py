"""C runner: compile and run snippets with gcc to verify answer keys and CodeRunner questions.

Flags come from course.toml [coding.c]: verify_flags (strict local check, default C11 -pedantic -Wall -Wextra),
jobe_flags (what CodeRunner's Jobe server uses, default -Wall -Werror -std=c99 -x c) and link_flags (after the
source file, default -lm so that math.h snippets link).
Two CodeRunner prototypes:
- c_program: the student writes a whole program; each test gives stdin and the expected stdout.
- c_function: the student writes functions without main; each test gives `testcode` (statements that run in
  main) and the expected stdout. function_program() builds the program the way CodeRunner's template does.
"""
import hashlib
import os
import re
import subprocess

from .. import config
from ..tools import CC
from .common import WORK, clean_output


def _settings():
    return config.get().coding.get("c", config.DEFAULT_CODING["c"])


def _cc():
    if not os.path.exists(CC):
        raise RuntimeError(f"C compiler {CC} not found: run `bash scripts/setup_tools.sh c`")
    return CC


def compile_c(src, flags=None, tag=""):
    """Return (ok, diagnostics, exe_path). The course's link_flags follow the source file."""
    flags = list(_settings()["verify_flags"] if flags is None else flags)
    link = list(_settings().get("link_flags", ["-lm"]))
    h = hashlib.sha1((tag + src).encode()).hexdigest()[:16]
    d = WORK / h
    d.mkdir(parents=True, exist_ok=True)
    (d / "prog.c").write_text(src)
    exe = d / "prog"
    r = subprocess.run([_cc(), *flags, "-o", str(exe), str(d / "prog.c"), *link],
                       capture_output=True, text=True, timeout=60)
    return r.returncode == 0, r.stderr, exe


def run_c(src, stdin="", allow_warnings=False):
    """Compile (must succeed) and run. Returns (stdout, exit_code, diagnostics)."""
    ok, diag, exe = compile_c(src)
    if not ok:
        raise AssertionError(f"compile failed:\n{diag}\n--- source ---\n{src}")
    if diag.strip() and not allow_warnings:
        raise AssertionError(f"unexpected warnings:\n{diag}\n--- source ---\n{src}")
    r = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, errors="replace", timeout=10)
    return r.stdout, r.returncode, diag


def expect_output(src, expected, stdin="", allow_warnings=False):
    out, rc, _ = run_c(src, stdin, allow_warnings)
    if out != expected or rc != 0:
        raise AssertionError(f"output {out!r} (exit {rc}) != expected {expected!r}\n--- source ---\n{src}")
    return out


def expect_error(src, line=None, pattern=None):
    """Compilation must fail; optionally at a given line and with a message matching pattern."""
    ok, diag, _ = compile_c(src)
    if ok:
        raise AssertionError(f"expected a compile error, but it compiled:\n{src}")
    if line is not None and not re.search(rf"prog\.c:{line}:\d+: error", diag):
        raise AssertionError(f"expected an error on line {line}:\n{diag}")
    if pattern and not re.search(pattern, diag):
        raise AssertionError(f"error message does not match {pattern!r}:\n{diag}")
    return diag


def compiles(src):
    return compile_c(src)[0]


def program(body, includes=("stdio.h",)):
    """Wrap statements (written with 4-space indentation) into a complete program."""
    inc = "".join(f"#include <{h}>\n" for h in includes)
    return f"{inc}\nint main(void)\n{{\n{body.rstrip()}\n    return 0;\n}}\n"


def decl_compiles(name, value="1"):
    """Does `int <name> = <value>;` compile inside main?"""
    return compiles(program(f"    int {name} = {value};"))


def jobe_compiles(src):
    """Compile with the course's Jobe flags (CodeRunner's server)."""
    ok, diag, _ = compile_c(src, flags=_settings()["jobe_flags"], tag="jobe")
    return ok, diag


# The head of CodeRunner's c_function template (the student answer follows it, then main with the tests)
SEPARATOR = "#<ab@17943918#@>#"
FUNCTION_PREFIX = ("#include <stdio.h>\n#include <stdlib.h>\n#include <ctype.h>\n#include <string.h>\n"
                   "#include <stdbool.h>\n#include <math.h>\n"
                   f'#define SEPARATOR "{SEPARATOR}"\n\n')


def function_program(answer, testcode):
    """The program CodeRunner's c_function prototype runs for one test."""
    return f"{FUNCTION_PREFIX}{answer}\n\nint main() {{\n   {{\n    {testcode};\n   }}\n    return 0;\n}}\n"


def combined_program(answer, tests):
    """The single program CodeRunner's c_function template (a combinator) runs for all tests at once:
    each testcode in its own block, separated by printed SEPARATOR lines."""
    blocks = '\nprintf("%s\\n", SEPARATOR);\n'.join(f"   {{\n    {t['testcode']};\n   }}" for t in tests)
    return f"{FUNCTION_PREFIX}{answer}\n\nint main() {{\n{blocks}\n    return 0;\n}}\n"


def _check_function(answer, tests, wrong):
    """check_coderunner for c_function: every test runs inside the template, alone and (as CodeRunner runs
    them when no test has stdin) all together in one program."""
    for t in tests:
        if not t.get("testcode", "").strip():
            raise AssertionError("c_function tests need testcode")
        src = function_program(answer, t["testcode"])
        ok, diag = jobe_compiles(src)
        if not ok:
            raise AssertionError(f"reference answer fails with the Jobe flags:\n{diag}\n--- source ---\n{src}")
        out, rc, _ = run_c(src, t.get("stdin", ""))
        if clean_output(out) != clean_output(t["expected"]) or rc != 0:
            raise AssertionError(f"reference answer wrong on test {t['testcode']!r}: {out!r} != {t['expected']!r}")
    if len(tests) > 1 and not any(t.get("stdin") for t in tests):
        src = combined_program(answer, tests)
        ok, diag = jobe_compiles(src)
        if not ok:
            raise AssertionError(f"combined test program fails with the Jobe flags:\n{diag}\n--- source ---\n{src}")
        out, rc, _ = run_c(src)
        parts = out.split(SEPARATOR + "\n")
        if rc != 0 or len(parts) != len(tests):
            raise AssertionError(f"combined run printed {len(parts)} parts for {len(tests)} tests (exit {rc})")
        for t, got in zip(tests, parts):
            if clean_output(got) != clean_output(t["expected"]):
                raise AssertionError(f"combined run differs on test {t['testcode']!r}:\n{got!r} != {t['expected']!r}")
    for bad in wrong:
        failed = False
        for t in tests:
            okj, _, exe = compile_c(function_program(bad, t["testcode"]), flags=_settings()["jobe_flags"], tag="jobe")
            if not okj:
                failed = True
                break
            r = subprocess.run([str(exe)], input=t.get("stdin", ""), capture_output=True, text=True,
                               errors="replace", timeout=10)
            if r.returncode != 0 or clean_output(r.stdout) != clean_output(t["expected"]):
                failed = True
                break
        if not failed:
            raise AssertionError(f"tests do not catch this wrong solution:\n{bad}")


def check_coderunner(answer, tests, wrong=(), prototype="c_program"):
    """Reference answer must compile cleanly (strict flags and Jobe flags) and pass every test.
    Each program in `wrong` must fail to compile with the Jobe flags or, built exactly as Jobe builds it,
    fail at least one test. With prototype="c_function" the answer is functions only, and each test's
    testcode runs inside CodeRunner's template (see _check_function)."""
    if prototype == "c_function":
        return _check_function(answer, tests, wrong)
    if prototype != "c_program":
        raise ValueError(f"unknown C prototype {prototype!r}")
    ok, diag = jobe_compiles(answer)
    if not ok:
        raise AssertionError(f"reference answer fails with the Jobe flags:\n{diag}")
    for t in tests:
        out, rc, _ = run_c(answer, t["stdin"])
        if clean_output(out) != clean_output(t["expected"]) or rc != 0:
            raise AssertionError(f"reference answer wrong on {t['stdin']!r}: {out!r} != {t['expected']!r}")
    for bad in wrong:
        okj, _, exe = compile_c(bad, flags=_settings()["jobe_flags"], tag="jobe")
        if not okj:
            continue
        failed = False
        for t in tests:
            r = subprocess.run([str(exe)], input=t["stdin"], capture_output=True, text=True,
                               errors="replace", timeout=10)
            if clean_output(r.stdout) != clean_output(t["expected"]):
                failed = True
                break
        if not failed:
            raise AssertionError(f"tests do not catch this wrong solution:\n{bad}")
