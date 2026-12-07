"""C++ runner: compile and run snippets with g++ to verify answer keys and CodeRunner C++ questions.

Flags come from course.toml [coding.cpp]: verify_flags (strict local check, default C++17 -pedantic -Wall
-Wextra) and jobe_flags (what the Jobe server uses; the questions pass them as sandbox parameters).
Two CodeRunner prototypes:
- cpp_program: the student writes a whole program; each test gives stdin and the expected stdout.
- cpp_function: the student writes functions or classes; each test gives `testcode` (statements that run in
  main) and the expected stdout. function_program() builds the program the way CodeRunner's template does.
"""
import hashlib
import os
import re
import subprocess

from .. import config
from ..tools import CXX
from .common import WORK, clean_output

# The head of CodeRunner's cpp_function template (the student answer follows it, then main with the tests)
FUNCTION_PREFIX = ("#include <iostream>\n#include <fstream>\n#include <string>\n#include <cmath>\n"
                   "#include <vector>\n#include <algorithm>\nusing namespace std;\n\n")


def _settings():
    return config.get().coding.get("cpp", config.DEFAULT_CODING["cpp"])


def _cxx():
    if not os.path.exists(CXX) and os.sep in CXX:
        raise RuntimeError(f"C++ compiler {CXX} not found: run `bash scripts/setup_tools.sh cpp`")
    return CXX


def compile_cpp(src, flags=None, tag=""):
    """Return (ok, diagnostics, exe_path)."""
    flags = list(_settings()["verify_flags"] if flags is None else flags)
    h = hashlib.sha1((tag + " ".join(flags) + src).encode()).hexdigest()[:16]
    d = WORK / ("cpp" + h)
    d.mkdir(parents=True, exist_ok=True)
    (d / "prog.cpp").write_text(src)
    exe = d / "prog"
    r = subprocess.run([_cxx(), *flags, "-o", str(exe), str(d / "prog.cpp")],
                       capture_output=True, text=True, timeout=120)
    return r.returncode == 0, r.stderr, exe


def _exec(exe, stdin="", timeout=10):
    r = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, errors="replace",
                       timeout=timeout)
    return r.stdout, r.returncode, r.stderr


def run_cpp(src, stdin="", allow_warnings=False):
    """Compile (must succeed) and run. Returns (stdout, exit_code, stderr, diagnostics)."""
    ok, diag, exe = compile_cpp(src)
    if not ok:
        raise AssertionError(f"compile failed:\n{diag}\n--- source ---\n{src}")
    if diag.strip() and not allow_warnings:
        raise AssertionError(f"unexpected warnings:\n{diag}\n--- source ---\n{src}")
    out, rc, err = _exec(exe, stdin)
    return out, rc, err, diag


def output(src, stdin="", allow_warnings=False, exit_code=0):
    """stdout of a program that must compile cleanly and exit with exit_code (default 0)."""
    out, rc, err, _ = run_cpp(src, stdin, allow_warnings)
    if rc != exit_code:
        raise AssertionError(f"exit code {rc} (expected {exit_code})\nstderr: {err}\n--- source ---\n{src}")
    return out


def run_streams(src, stdin="", allow_warnings=False):
    """(stdout, stderr, exit_code) of a program that must compile cleanly."""
    out, rc, err, _ = run_cpp(src, stdin, allow_warnings)
    return out, err, rc


def expect_output(src, expected, stdin="", allow_warnings=False):
    out = output(src, stdin, allow_warnings)
    if out != expected:
        raise AssertionError(f"output {out!r} != expected {expected!r}\n--- source ---\n{src}")
    return out


def expect_error(src, line=None, pattern=None):
    """Compilation must fail; optionally with an error on `line` and a message matching `pattern`."""
    ok, diag, _ = compile_cpp(src)
    if ok:
        raise AssertionError(f"expected a compile error, but it compiled:\n{src}")
    if line is not None:
        lines = sorted({int(n) for n in re.findall(r"prog\.cpp:(\d+):\d+: error", diag)})
        if lines != [line]:
            raise AssertionError(f"expected errors on line {line} only, got lines {lines}:\n{diag}")
    if pattern and not re.search(pattern, diag):
        raise AssertionError(f"error message does not match {pattern!r}:\n{diag}")
    return diag


def compiles(src):
    return compile_cpp(src)[0]


def expect_sanitizer(src, line=None, pattern=None, stdin=""):
    """The program must compile and then be stopped by AddressSanitizer/UBSan (proof of a memory error or
    undefined behavior); optionally reported at `line` and matching `pattern`. Returns the report."""
    flags = list(_settings()["verify_flags"]) + ["-g", "-O0", "-fsanitize=address,undefined",
                                                 "-fno-sanitize-recover=all", "-static-libasan",
                                                 "-static-libubsan"]
    ok, diag, exe = compile_cpp(src, flags=flags, tag="san")
    if not ok:
        raise AssertionError(f"compile failed:\n{diag}\n--- source ---\n{src}")
    env = dict(os.environ, ASAN_OPTIONS="detect_leaks=1:abort_on_error=0",
               UBSAN_OPTIONS="print_stacktrace=1")
    r = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, errors="replace",
                       timeout=30, env=env)
    if r.returncode == 0:
        raise AssertionError(f"the sanitizers found nothing:\n{src}")
    if line is not None and not re.search(rf"prog\.cpp:{line}\b", r.stderr):
        raise AssertionError(f"sanitizer report does not point at line {line}:\n{r.stderr}")
    if pattern and not re.search(pattern, r.stderr):
        raise AssertionError(f"sanitizer report does not match {pattern!r}:\n{r.stderr}")
    return r.stderr


def expect_clean_under_sanitizers(src, stdin=""):
    """The program must run cleanly under AddressSanitizer (leaks included) and UBSan. Returns stdout."""
    flags = list(_settings()["verify_flags"]) + ["-g", "-O0", "-fsanitize=address,undefined",
                                                 "-fno-sanitize-recover=all", "-static-libasan",
                                                 "-static-libubsan"]
    ok, diag, exe = compile_cpp(src, flags=flags, tag="san")
    if not ok:
        raise AssertionError(f"compile failed:\n{diag}\n--- source ---\n{src}")
    env = dict(os.environ, ASAN_OPTIONS="detect_leaks=1")
    r = subprocess.run([str(exe)], input=stdin, capture_output=True, text=True, errors="replace",
                       timeout=30, env=env)
    if r.returncode != 0:
        raise AssertionError(f"sanitizers report a problem:\n{r.stderr}\n--- source ---\n{src}")
    return r.stdout


def program(body, includes=("iostream",), before="", using=True):
    """Wrap statements (written with 4-space indentation) into a complete program.
    `before` is code placed above main (classes, functions)."""
    inc = "".join(f"#include <{h}>\n" for h in includes)
    use = "using namespace std;\n" if using else ""
    top = f"\n{before.strip()}\n" if before.strip() else ""
    return f"{inc}{use}{top}\nint main()\n{{\n{body.rstrip()}\n    return 0;\n}}\n"


def function_program(answer, testcode):
    """The program CodeRunner's cpp_function prototype runs for one test."""
    return f"{FUNCTION_PREFIX}{answer}\n\nint main() {{\n   {{\n    {testcode};\n   }}\n    return 0;\n}}\n"


def jobe_compiles(src):
    """Compile with the course's Jobe flags (CodeRunner's server)."""
    ok, diag, _ = compile_cpp(src, flags=_settings()["jobe_flags"], tag="jobe")
    return ok, diag


def _programs(answer, tests, prototype):
    for t in tests:
        if prototype == "cpp_function":
            if not t.get("testcode", "").strip():
                raise AssertionError("cpp_function tests need testcode")
            yield t, function_program(answer, t["testcode"])
        else:
            yield t, answer


SEPARATOR = "#<ab@17943918#@>#"


def combined_program(answer, tests):
    """The single program CodeRunner's cpp_function template (a combinator) runs for all tests at once:
    each testcode in its own block, separated by printed SEPARATOR lines."""
    blocks = f"\n    cout << \"{SEPARATOR}\" << endl;\n".join(
        f"   {{\n    {t['testcode']};\n   }}" for t in tests)
    return f"{FUNCTION_PREFIX}{answer}\n\nint main() {{\n{blocks}\n    return 0;\n}}\n"


def _check_combined(answer, tests):
    """The reference answer must also pass when all tests run in one program (shared static state)."""
    src = combined_program(answer, tests)
    ok, diag = jobe_compiles(src)
    if not ok:
        raise AssertionError(f"combined test program fails with the Jobe flags:\n{diag}\n--- source ---\n{src}")
    parts = output(src).split(SEPARATOR + "\n")
    if len(parts) != len(tests):
        raise AssertionError(f"combined run printed {len(parts)} parts for {len(tests)} tests")
    for t, got in zip(tests, parts):
        if clean_output(got) != clean_output(t["expected"]):
            raise AssertionError(f"combined run differs on test {t}:\n{got!r} != {t['expected']!r}")


def check_coderunner(answer, tests, wrong=(), prototype="cpp_program"):
    """The reference answer must compile with the Jobe flags and without warnings under the strict flags,
    run cleanly under the sanitizers, and pass every test. Each solution in `wrong` must fail to compile
    with the Jobe flags or fail at least one test."""
    for t, src in _programs(answer, tests, prototype):
        ok, diag = jobe_compiles(src)
        if not ok:
            raise AssertionError(f"reference answer fails with the Jobe flags:\n{diag}\n--- source ---\n{src}")
        out = output(src, t.get("stdin", ""))
        if clean_output(out) != clean_output(t["expected"]):
            raise AssertionError(f"reference answer wrong on test {t}:\n{out!r} != {t['expected']!r}")
        expect_clean_under_sanitizers(src, t.get("stdin", ""))
    # CodeRunner combines cpp_function tests into one program unless a test has its own stdin
    if prototype == "cpp_function" and len(tests) > 1 and not any(t.get("stdin") for t in tests):
        _check_combined(answer, tests)
    for bad in wrong:
        failed = False
        for t, src in _programs(bad, tests, prototype):
            ok, _, exe = compile_cpp(src, flags=_settings()["jobe_flags"], tag="jobe")
            if not ok:
                failed = True
                break
            out, rc, _ = _exec(exe, t.get("stdin", ""))
            if rc != 0 or clean_output(out) != clean_output(t["expected"]):
                failed = True
                break
        if not failed:
            raise AssertionError(f"tests do not catch this wrong solution:\n{bad}")
