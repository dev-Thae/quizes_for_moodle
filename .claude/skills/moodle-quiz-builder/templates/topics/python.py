"""Topic __PREFIX__: <what this topic covers, in one line> (<week>). <n> questions: <split>, <n> terminology.

Created from the skill's templates/topics/python.py (Python programming). Replace every [EXAMPLE] question:
the checks reject them. Every snippet runs with python3 here, so the answer keys come from the interpreter:
  - run_py / expect_output: output of a complete program (with optional stdin)
  - expect_error(src, exc_name="TypeError"): questions about code that fails
  - check_coderunner(answer, tests, wrong=[...]): the reference solution passes every test; each wrong
    solution must fail at least one (CodeRunner python3 prototype: stdin in, exact stdout out)
Write code that also runs on the Python version of your Jobe server (note it in COURSE.md).
Question-writing rules: the skill's references/writing-questions.md.
"""
import textwrap

from qbank.cloze import num_blank
from qbank.core import c, cloze, coderunner, mc, num, p, pre
from qbank.runners.python import check_coderunner, expect_error, run_py

TOPIC = "__PREFIX__"
LO1 = "Predict the result of list indexing and slicing."
LO2 = "Write a complete program that reads input and prints a computed result."
Q = []


def code(src):
    return textwrap.dedent(src).strip("\n") + "\n"


# ============================================================================ multiple choice (output)
SNIPPET = code("""
nums = [4, 8, 15, 16, 23, 42]
print(nums[1:4])
""")
OUT = run_py(SNIPPET)[0]
assert OUT == "[8, 15, 16]\n"
Q.append(mc(
    f"{TOPIC}_K01",
    p("[EXAMPLE] What does this program print?") + pre(SNIPPET),
    [
        (c(OUT.strip()), True, "A slice [1:4] starts at index 1 and stops before index 4: indexes 1, 2 and 3."),
        (c("[4, 8, 15, 16]"), False, "Indexes start at 0, so index 1 is the second element, 8."),
        (c("[8, 15, 16, 23]"), False, "The stop index is excluded: [1:4] ends with index 3."),
        (c("[8, 16]"), False, "A slice takes every element between start and stop, not only the two ends."),
    ],
    LO1,
    p("<code>a[start:stop]</code> contains the elements with index start, start+1, ..., stop−1."),
))

# ============================================================================ numerical (error questions)
BAD = code("""
nums = [1, 2, 3]
print(nums[3])
""")
expect_error(BAD, exc_name="IndexError")
Q.append(num(
    f"{TOPIC}_K02",
    p("[EXAMPLE] The list below has three elements. What is the largest index you can use with it?")
    + pre("nums = [1, 2, 3]"),
    [
        ("2", 0, 100, "Indexes run from 0 to len(nums) − 1 = 2; nums[3] raises IndexError."),
        ("3", 0, 0, "Indexes start at 0, so a list of 3 elements has indexes 0, 1 and 2. nums[3] raises "
                    "IndexError."),
        ("*", 0, 0, "The first index is 0 and the last one is len(nums) − 1."),
    ],
    LO1,
    p("A list of n elements has the indexes 0 to n − 1."),
    term=True,
))

# ============================================================================ cloze (numeric blank)
EXPR = "len(list(range(2, 11, 3)))"
VALUE = int(run_py(f"print({EXPR})\n")[0])
assert VALUE == 3
Q.append(cloze(
    f"{TOPIC}_T01",
    p(f"[EXAMPLE] {c(EXPR)} is "
      + num_blank((str(VALUE), 0, "range(2, 11, 3) gives 2, 5 and 8: three numbers."),
                  wrongs=[("4", 0, "The stop value 11 is excluded: after 8 the next number would be 11, "
                                   "which range does not produce.")],
                  catchall="List the numbers: start at 2 and add 3 while the number is below 11.")
      + "."),
    LO1,
    p("range(start, stop, step) stops before stop."),
))

# ============================================================================ CodeRunner (python3)
M01_ANSWER = code("""
a = int(input())
b = int(input())
print(a * b)
""")
M01_TESTS = [
    dict(stdin="3\n4\n", expected="12", example=True),
    dict(stdin="-2\n5\n", expected="-10", example=True),
    dict(stdin="0\n9\n", expected="0"),
    dict(stdin="1000\n1000\n", expected="1000000", hidden=True),
]
check_coderunner(M01_ANSWER, M01_TESTS, wrong=[
    M01_ANSWER.replace("a * b", "a + b"),
    M01_ANSWER.replace("int(input())", "input()"),       # str * str raises TypeError
])
Q.append(coderunner(
    f"{TOPIC}_M01",
    p("[EXAMPLE] Write a program that reads two integers, one per line, and prints their product.",
      "<strong>Input:</strong> two integers, each on its own line.",
      "<strong>Output:</strong> their product."),
    M01_ANSWER, M01_TESTS, LO2,
    p("<code>input()</code> returns text: convert it with <code>int()</code> before multiplying. Print only "
      "the result, with no prompt text."),
    language="python",
))

QUESTIONS = Q
