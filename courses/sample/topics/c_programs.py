"""Topic CPrograms: short C programs, a flowchart and a CodeRunner task (week02). 5 questions: K 2, T 2, M 1;
1 terminology.

Sample topic with C: every snippet is compiled and run with gcc (course.toml [coding.c]), so the answer keys
come from the compiler; the flowchart's key comes from the pseudocode interpreter. Question types: multiple
choice (code output, and a flowchart image), true/false (a compile error), select missing words and CodeRunner
(c_program).
"""
import textwrap

from qbank.core import c, coderunner, gapselect, image, mc, p, pre, tf
from qbank.flow import Chain, Flowchart, If, Print, Read
from qbank.pseudo import output as pseudo_output
from qbank.runners.c import check_coderunner, compiles, decl_compiles, expect_error, program, run_c

TOPIC = "CPrograms"
LO1 = "Trace a while loop and predict what the program prints."
LO2 = "Name the parts of a C declaration and recognize a write to a const variable."
LO3 = "Trace an if / else if chain in a flowchart, including the boundary values."
LO4 = "Write a complete program that reads input with scanf and prints a formatted result."
Q = []


def body(code):
    return textwrap.indent(textwrap.dedent(code).strip("\n"), "    ")


def out_of(code, stdin=""):
    """stdout of the statements in `code`, run inside main by gcc."""
    return run_c(program(body(code)), stdin)[0]


# ============================================================================ multiple choice (output)
SNIPPET = """
int charge = 95, minutes = 0;
while (charge < 100) {
    charge += 2;
    minutes += 5;
}
printf("%d %d\\n", charge, minutes);
"""
OUT = out_of(SNIPPET)
passes = len(range(95, 100, 2))                        # 95, 97, 99: three passes
assert OUT == f"{95 + 2 * passes} {5 * passes}\n" == "101 15\n"
ONE_SHORT = f"{95 + 2 * (passes - 1)} {5 * (passes - 1)}"
ONE_EXTRA_MINUTES = f"{95 + 2 * passes} {5 * (passes + 1)}"
assert len({OUT.strip(), "100 15", ONE_SHORT, ONE_EXTRA_MINUTES}) == 4
Q.append(mc(
    f"{TOPIC}_K01",
    p("A phone charges 2% every 5 minutes. What does this code print?") + pre(SNIPPET),
    [
        (c(OUT.strip()), True, "charge goes 95, 97, 99, 101. The test 101 &lt; 100 is false, so the loop stops "
                               "after 3 passes: 3 × 5 = 15 minutes."),
        (c("100 15"), False, "charge grows in steps of 2 from an odd number, so it is never exactly 100. The "
                             "loop stops at the first value that is not below 100: 101."),
        (c(ONE_SHORT), False, "After 2 passes charge is 99, and 99 &lt; 100 is still true, so the body runs once "
                              "more."),
        (c(ONE_EXTRA_MINUTES), False, "This counts one pass too many. The body runs 3 times (95 → 97 → 99 → "
                                      "101), and each pass adds 5 minutes: 15."),
    ],
    LO1,
    p("A while loop tests its condition before every pass and stops the first time it is false. Here the "
      "condition is false only when charge reaches 101."),
))

# ============================================================================ true / false (compile error)
BAD = program(body("""
const double rate = 0.18;
rate = 0.20;
printf("%.2f\\n", rate);
"""))
expect_error(BAD, line=6, pattern="read-only")       # gcc: assignment of read-only variable 'rate'
assert compiles(BAD.replace("const double", "double"))
Q.append(tf(
    f"{TOPIC}_K02",
    p("This program compiles without errors.") + pre(BAD, numbered=True),
    False,
    fb_true="rate is declared const on line 5, so line 6 may not assign to it. gcc stops with "
            "\"assignment of read-only variable 'rate'\".",
    fb_false="Right: a const variable gets its value once, in its declaration. The assignment on line 6 is a "
             "compile error.",
    lo=LO2,
    expl=p("<code>const</code> makes a variable read-only after its initialization. Remove "
           "<code>const</code> if the value has to change, or give the new value a new variable."),
))

# ============================================================================ select missing words (terminology)
assert compiles(program(body('int count = 0;\nprintf("%d\\n", count);')))
assert decl_compiles("count") and not decl_compiles("int")    # int is reserved: it cannot be a name
Q.append(gapselect(
    f"{TOPIC}_T01",
    p("Look at the declaration " + c("int count = 0;"),
      f"{c('count')} is the [[1]], {c('int')} is the [[2]] and {c('0')} is the [[3]]."),
    ["identifier", "keyword", "initializer"],
    [("operator", "An operator such as + or * combines values. None of count, int and 0 is an operator.")],
    LO2,
    p("An identifier is a name the programmer chooses. A keyword is a word reserved by C, such as "
      "<code>int</code>, <code>while</code> or <code>return</code>, and cannot be used as a name. The "
      "initializer is the value after <code>=</code> that the variable starts with."),
    fb_correct=p("count is a name you chose, int is reserved by C, and 0 is the starting value."),
    fb_wrong=p("Ask of each part: did the programmer choose it, is it reserved by C, or is it the starting "
               "value?"),
    term=True,
))

# ============================================================================ multiple choice (flowchart image)
FC = Flowchart([Read("charge"),
                Chain([("charge ≥ 80", [Print('"full"')]), ("charge ≥ 20", [Print('"ok"')])],
                      orelse=[Print('"low"')])])
SRC = FC.pseudocode()
INPUT = 80
KEY = pseudo_output(SRC, [INPUT])
STRICT = pseudo_output(SRC.replace("≥", ">"), [INPUT])              # reads ≥ as >
SEPARATE = pseudo_output(Flowchart([Read("charge"),                  # two separate decisions, no else if
                                    If("charge ≥ 80", [Print('"full"')]),
                                    If("charge ≥ 20", [Print('"ok"')], [Print('"low"')])]).pseudocode(),
                         [INPUT])
assert (KEY, STRICT, SEPARATE) == (["full"], ["ok"], ["full", "ok"])
Q.append(mc(
    f"{TOPIC}_T02",
    p(f"What does this flowchart print when the input is {INPUT}?")
    + p(image(f"{TOPIC}_T02_chart", FC.svg(), "Flowchart: " + "; ".join(
        line.strip() for line in SRC.split("\n")[1:-1]))),
    [
        (c(KEY[0]), True, f"{INPUT} ≥ 80 is true, so the first decision takes the Yes exit, prints full and "
                          "goes straight to End."),
        (c(STRICT[0]), False, f"≥ means greater than or equal, so {INPUT} ≥ 80 is true. Reading it as &gt; "
                              "would send 80 to the next decision."),
        (f"{c(SEPARATE[0])} and then {c(SEPARATE[1])}", False, "The second decision sits on the No exit of the "
                                                               "first one. After full is printed the flow goes "
                                                               "to End, so it is never asked."),
    ],
    LO3,
    p("In an if / else if chain only the first decision whose answer is Yes runs its branch. Check boundary "
      "values such as 80 and 20 with care: ≥ includes the value itself."),
))

# ============================================================================ CodeRunner (c_program)
M01_ANSWER = r'''#include <stdio.h>

int main(void)
{
    int hours, minutes;
    scanf("%d %d", &hours, &minutes);
    int h12 = hours % 12;
    if (h12 == 0)
        h12 = 12;
    printf("%d:%02d %s\n", h12, minutes, hours < 12 ? "AM" : "PM");
    return 0;
}
'''
M01_TESTS = [
    dict(stdin="15 5\n", expected="3:05 PM", example=True),
    dict(stdin="0 30\n", expected="12:30 AM", example=True),
    dict(stdin="12 0\n", expected="12:00 PM"),
    dict(stdin="9 45\n", expected="9:45 AM"),
    dict(stdin="23 59\n", expected="11:59 PM", hidden=True),
]
check_coderunner(M01_ANSWER, M01_TESTS, wrong=[
    M01_ANSWER.replace("    if (h12 == 0)\n        h12 = 12;\n", ""),   # 0:30 AM at midnight
    M01_ANSWER.replace("hours < 12 ?", "hours <= 12 ?"),                        # noon shown as AM
    M01_ANSWER.replace("%d:%02d", "%d:%d"),                             # 3:5 PM
])
Q.append(coderunner(
    f"{TOPIC}_M01",
    p("Write a complete C program that converts a time from the 24-hour clock to the 12-hour clock.",
      "<strong>Input:</strong> the hours h (0 to 23) and the minutes m (0 to 59), separated by a space.",
      "<strong>Output:</strong> the hours without a leading zero, a colon, the minutes with two digits, a "
      "space and <code>AM</code> (h from 0 to 11) or <code>PM</code> (h from 12 to 23). Hour 0 is shown as 12 "
      "AM and hour 12 as 12 PM.",
      "For example, the input <code>15 5</code> gives <code>3:05 PM</code>."),
    M01_ANSWER, M01_TESTS, LO4,
    p("Use <code>hours % 12</code> for the hours and replace 0 by 12. Print the minutes with "
      "<code>%02d</code> so that 5 becomes 05.")
    + "<ul><li>Midnight (hour 0) is 12 AM, not 0 AM.</li>"
      "<li>Noon (hour 12) is already PM: compare with <code>hours &lt; 12</code>, not "
      "<code>hours &lt;= 12</code>.</li>"
      "<li>Print nothing else: no prompts.</li></ul>",
))

QUESTIONS = Q
