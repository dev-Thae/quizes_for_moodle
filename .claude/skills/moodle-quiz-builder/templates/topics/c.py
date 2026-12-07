"""Topic __PREFIX__: <what this topic covers, in one line> (<week>). <n> questions: <split>, <n> terminology.

Created from the skill's templates/topics/c.py (C programming). Replace every [EXAMPLE] question: the checks
reject them. Every snippet is compiled and run with gcc here, so the answer keys come from the compiler:
  - run_c / expect_output: output of a complete program (program(body) wraps statements into main)
  - expect_error / compiles: questions about code that must NOT compile (error line and message checked)
  - check_coderunner(answer, tests, wrong=[...]): the reference solution passes every test with the course's
    verify flags AND the Jobe flags (course.toml [coding.c]); each wrong solution must fail a test
Question-writing rules: the skill's references/writing-questions.md. A complete working example:
courses/sample/topics/c_programs.py in the project.
"""
import textwrap

from qbank.cloze import mc_blank
from qbank.core import c, cloze, coderunner, mc, p, pre, tf
from qbank.runners.c import check_coderunner, compiles, expect_error, program, run_c

TOPIC = "__PREFIX__"
LO1 = "Predict the output of short programs that use integer arithmetic."
LO2 = "Write a complete program that reads input with scanf and prints a computed result."
Q = []


def body(code):
    return textwrap.indent(textwrap.dedent(code).strip("\n"), "    ")


def out_of(code, stdin=""):
    """stdout of the statements in `code`, run inside main by gcc."""
    return run_c(program(body(code)), stdin)[0]


# ============================================================================ multiple choice (output)
SNIPPET = """
int a = 7, b = 2;
printf("%d %d\\n", a / b, a % b);
"""
OUT = out_of(SNIPPET)
assert OUT == "3 1\n"
Q.append(mc(
    f"{TOPIC}_K01",
    p("[EXAMPLE] What does this code print?") + pre(SNIPPET),
    [
        (c(OUT.strip()), True, "Both operands are int, so 7 / 2 is integer division (3) and 7 % 2 is the "
                               "remainder (1)."),
        (c("3.5 1"), False, "Dividing two ints gives an int: the fractional part is discarded."),
        (c("3 0"), False, "<code>%</code> is the remainder: 7 = 3 × 2 + 1, so the remainder is 1."),
        (c("4 1"), False, "Integer division truncates toward zero; it does not round 3.5 up."),
    ],
    LO1,
    p("With int operands, <code>/</code> discards the fractional part and <code>%</code> gives the remainder."),
))

# ============================================================================ true / false (compile error)
BAD = program(body("""
int count = 5
printf("%d\\n", count);
"""))
expect_error(BAD, line=6, pattern="expected")      # the compiler confirms the answer key
assert not compiles(BAD)
Q.append(tf(
    f"{TOPIC}_K02",
    p("[EXAMPLE] This program compiles without errors.") + pre(BAD, numbered=True),
    False,
    fb_true="Line 5 has no semicolon after the declaration, so the compiler stops at the next line.",
    fb_false="Right: line 5 needs a semicolon. gcc reports the error on line 6, where it notices it.",
    lo=LO1,
    expl=p("Every declaration and statement ends with a semicolon. The error is often reported on the next "
           "line, because the compiler notices the missing semicolon there."),
))

# ============================================================================ cloze (dropdown)
Q.append(cloze(
    f"{TOPIC}_T01",
    p("[EXAMPLE] To print an <code>int</code> with printf, use the conversion "
      + mc_blank([("%d", True, "%d prints a signed int in decimal."),
                  ("%f", False, "%f is for double values; passing an int is undefined behavior."),
                  ("%c", False, "%c prints one character, not a number.")])
      + "."),
    LO1,
    p("The conversion must match the type of the argument: %d for int, %f for double, %c for char."),
    term=True,
))

# ============================================================================ CodeRunner (c_program)
M01_ANSWER = r'''#include <stdio.h>

int main(void)
{
    int a, b;
    scanf("%d %d", &a, &b);
    printf("%d\n", a * b);
    return 0;
}
'''
M01_TESTS = [
    dict(stdin="3 4\n", expected="12", example=True),
    dict(stdin="-2 5\n", expected="-10", example=True),
    dict(stdin="0 9\n", expected="0"),
    dict(stdin="1000 1000\n", expected="1000000", hidden=True),
]
check_coderunner(M01_ANSWER, M01_TESTS, wrong=[
    M01_ANSWER.replace("a * b", "a + b"),             # each wrong solution must fail at least one test
])
Q.append(coderunner(
    f"{TOPIC}_M01",
    p("[EXAMPLE] Write a complete C program that reads two integers and prints their product.",
      "<strong>Input:</strong> two integers a and b.",
      "<strong>Output:</strong> a × b on one line."),
    M01_ANSWER, M01_TESTS, LO2,
    p("Read both numbers with one <code>scanf(\"%d %d\", &amp;a, &amp;b)</code> and print "
      "<code>a * b</code>. Print nothing else: no prompts."),
))

QUESTIONS = Q
