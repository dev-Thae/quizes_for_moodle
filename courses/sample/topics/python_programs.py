"""Topic PythonPrograms: lists, strings, dictionaries and a CodeRunner task (week03). 5 questions: K 2, T 2,
M 1; 1 terminology.

Sample topic with Python: every snippet runs with python3, so the answer keys come from the interpreter.
Question types: short answer, true/false (a runtime error), cloze, multiple choice and CodeRunner (python3).
"""
import textwrap

from qbank.cloze import num_blank
from qbank.core import c, cloze, coderunner, mc, p, pre, sa, tf
from qbank.runners.python import check_coderunner, expect_error, run_py

TOPIC = "PythonPrograms"
LO1 = "Name the built-in functions that work on lists."
LO2 = "Predict the result of mixing text and numbers, and of splitting text."
LO3 = "Trace changes to a dictionary."
LO4 = "Write a complete program that reads a line of numbers and counts the ones with a given property."
Q = []


def code(src):
    return textwrap.dedent(src).strip("\n") + "\n"


def out(src, stdin=""):
    return run_py(code(src), stdin)[0]


# ============================================================================ short answer (terminology)
assert out("print(len([3, 1, 4]))") == "3\n"
expect_error("print(size([3, 1, 4]))\n", exc_name="NameError")
expect_error("print(length([3, 1, 4]))\n", exc_name="NameError")
assert out("print([3, 1, 4, 1].count(1))") == "2\n"           # count counts one value, not every item
Q.append(sa(
    f"{TOPIC}_K01",
    p(f"Which built-in Python function returns the number of items in a list, for example 3 for "
      f"{c('[3, 1, 4]')}? Type the name of the function only, without parentheses."),
    [
        ("len", 100, "len(x) gives the number of items in x: len([3, 1, 4]) is 3."),
        ("len()", 100, "Yes: the function is len, as in len([3, 1, 4])."),
        ("size", 0, "Python has no built-in size(); calling it raises NameError. The function is len."),
        ("length", 0, "Python has no built-in length(); the name is shortened to len."),
        ("count", 0, "count is a list method that counts one value: [3, 1, 4, 1].count(1) is 2. The number of "
                     "items is len."),
        ("*", 0, "It is a three-letter built-in function: try it on [3, 1, 4] in the Python shell."),
    ],
    LO1,
    p("<code>len()</code> works on every collection: lists, strings, dictionaries and more."),
    term=True,
))

# ============================================================================ true / false (runtime error)
BAD = code("""
x = "3"
print(x + 4)
""")
expect_error(BAD, exc_name="TypeError")
Q.append(tf(
    f"{TOPIC}_K02",
    p("This program prints 7.") + pre(BAD),
    False,
    fb_true="x holds the text \"3\", not the number 3. Python does not convert between text and numbers on its "
            "own, so str + int raises a TypeError.",
    fb_false="Right: \"3\" + 4 mixes a str and an int, and the program stops with a TypeError. int(x) + 4 "
             "would print 7.",
    lo=LO2,
    expl=p("Convert explicitly: <code>int(x) + 4</code> gives 7, and <code>x + str(4)</code> gives the text "
           "34."),
))

# ============================================================================ cloze (numeric blanks)
DICT_SRC = code("""
stock = {"pen": 3, "ink": 5}
stock["pen"] += 2
stock["cap"] = 1
print(len(stock), stock["pen"])
""")
N_KEYS, PENS = map(int, run_py(DICT_SRC)[0].split())
assert (N_KEYS, PENS) == (3, 5)
Q.append(cloze(
    f"{TOPIC}_T01",
    p("This program prints two numbers.") + pre(DICT_SRC)
    + p("The first number is "
        + num_blank((str(N_KEYS), 0, "The dictionary has the keys pen, ink and cap: 3 keys."),
                    wrongs=[(str(N_KEYS - 1), 0, "Assigning to a key that is not in the dictionary adds it, so "
                                                 "cap is a third key.")],
                    catchall="len() of a dictionary counts its keys.")
        + " and the second number is "
        + num_blank((str(PENS), 0, "stock[\"pen\"] += 2 changes the stored value: 3 + 2 = 5."),
                    wrongs=[(str(PENS - 2), 0, "+= stores the new value back under the key pen: 3 + 2 = 5.")],
                    catchall="Follow the value stored under pen through each line.")
        + "."),
    LO3,
    p("<code>d[key] = value</code> adds the key if it is new and replaces the value if it exists. "
      "<code>d[key] += 2</code> reads the value, adds 2 and stores the result under the same key."),
))

# ============================================================================ multiple choice (output)
SPLIT_SRC = 'print("2,4,,8".split(","))'
SPLIT_OUT = out(SPLIT_SRC).strip()
assert SPLIT_OUT == "['2', '4', '', '8']"
assert out('print("2 4  8".split())').strip() == "['2', '4', '8']"   # only split() with no argument drops empties
Q.append(mc(
    f"{TOPIC}_T02",
    p("What does this program print?") + pre(SPLIT_SRC),
    [
        (c(SPLIT_OUT), True, "split(\",\") cuts at every comma. Between the two commas there is nothing, so "
                             "one item is the empty string ''."),
        (c("['2', '4', '8']"), False, "Only split() with no argument drops empty items, and it splits at "
                                      "whitespace. split(\",\") keeps the empty string between two commas."),
        (c("[2, 4, '', 8]"), False, "split() never converts: every item is a str, so the numbers keep their "
                                    "quotes."),
        (c("['2', ',', '4', ',', ',', '8']"), False, "The separator is removed: it marks where to cut, and it "
                                                     "is not an item of the result."),
    ],
    LO2,
    p("<code>s.split(sep)</code> returns the pieces between the separators, as strings. Two separators side by "
      "side give an empty piece."),
))

# ============================================================================ CodeRunner (python3)
M01_ANSWER = code("""
nums = [int(x) for x in input().split()]
count = 0
for n in nums:
    if n % 2 == 0:
        count += 1
print(count)
""")
M01_TESTS = [
    dict(stdin="3 8 10 7\n", expected="2", example=True),
    dict(stdin="1 3 5\n", expected="0", example=True),
    dict(stdin="0\n", expected="1"),
    dict(stdin="-4 -3 6\n", expected="2"),
    dict(stdin="2 4 6 8 10 12 14 16 18 20 21\n", expected="10", hidden=True),
]
check_coderunner(M01_ANSWER, M01_TESTS, wrong=[
    M01_ANSWER.replace("n % 2 == 0", "n % 2 == 1"),                     # counts the odd numbers
    M01_ANSWER.replace("if n % 2 == 0", "if n and n % 2 == 0"),         # forgets that 0 is even
    M01_ANSWER.replace("[int(x) for x in input().split()]", "input().split()"),   # str % int: TypeError
])
Q.append(coderunner(
    f"{TOPIC}_M01",
    p("Write a program that reads one line of integers, separated by spaces, and prints how many of them are "
      "even.",
      "<strong>Input:</strong> one line with at least one integer; the integers may be negative or 0.",
      "<strong>Output:</strong> the number of even integers.",
      "For example, the input <code>3 8 10 7</code> gives <code>2</code>."),
    M01_ANSWER, M01_TESTS, LO4,
    p("Split the line, convert each piece with <code>int()</code> and test <code>n % 2 == 0</code>.")
    + "<ul><li>0 is even: 0 % 2 is 0.</li>"
      "<li>input().split() gives strings; convert them before using %.</li>"
      "<li>Print only the count, with no prompt text.</li></ul>",
    language="python",
))

QUESTIONS = Q
