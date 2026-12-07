"""Topic __PREFIX__: <what this topic covers, in one line>. <n> questions: <split>, <n> terminology.

Created from the skill's templates/topics/cpp.py (C++). Replace every [EXAMPLE] question: the checks reject
them. Every snippet is compiled and run with g++ here, so the answer keys come from the compiler:
  - output / expect_output: output of a complete program (program(body, before=classes) wraps statements)
  - expect_error / compiles: code that must NOT compile (expect_error(line=n): n is the only error line)
  - expect_sanitizer: code with a memory error / undefined behavior, proven by AddressSanitizer/UBSan
  - check_coderunner(answer, tests, wrong=[...], prototype="cpp_program" | "cpp_function")
Question-writing rules: the skill's references/writing-questions.md. The C++ runner (sanitizers,
cpp_function tests) is described in the skill's references/api.md.
"""
import textwrap

from qbank.core import c, coderunner, ddwtos, mc, p, pre
from qbank.runners.cpp import check_coderunner, output, program

TOPIC = "__PREFIX__"
LO1 = "Predict the output of short programs that use classes."
LO2 = "Write a class that meets a given interface."
Q = []


def body(code):
    return textwrap.indent(textwrap.dedent(code).strip("\n"), "    ")


# ============================================================================ multiple choice (output)
SRC = program(body("""
int a = 7, b = 2;
cout << a / b << ' ' << a % b << '\\n';
"""))
OUT = output(SRC)
assert OUT == "3 1\n"
Q.append(mc(
    f"{TOPIC}_K01",
    p("[EXAMPLE] What does this program print?") + pre(SRC),
    [
        (c(OUT.strip()), True, "Both operands are int: 7 / 2 is 3 and 7 % 2 is 1."),
        (c("3.5 1"), False, "Dividing two ints gives an int: the fractional part is discarded."),
        (c("3 0"), False, "% is the remainder: 7 = 3 × 2 + 1."),
    ],
    LO1,
    p("With int operands, / discards the fractional part and % gives the remainder."),
))

# ============================================================================ drag and drop into text
Q.append(ddwtos(
    f"{TOPIC}_T01",
    p("[EXAMPLE] Complete the sentence.",
      "A [[1]] is a blueprint; an [[2]] is one instance of it."),
    ["class", "object"],
    [("method", "A method is a member function, not the blueprint or the instance.")],
    LO1, p("A class defines a type; objects are its instances."),
    fb_correct=p("The class is the type, the object is a value of that type."),
    fb_wrong=p("Check which word names the type and which names a value of the type."),
    term=True,
))

# ============================================================================ CodeRunner (cpp_function)
ANSWER = """class Counter {
public:
    void add() { ++n; }
    int value() const { return n; }
private:
    int n = 0;
};
"""
TESTS = [
    dict(testcode="Counter c; c.add(); c.add(); cout << c.value() << endl;", expected="2", example=True),
    dict(testcode="Counter c; cout << c.value() << endl;", expected="0"),
    dict(testcode="Counter a, b; a.add(); cout << a.value() << b.value() << endl;", expected="10"),
    dict(testcode="Counter c; for (int i = 0; i < 100; ++i) c.add(); cout << c.value() << endl;",
         expected="100", hidden=True),
]
check_coderunner(ANSWER, TESTS, prototype="cpp_function", wrong=[ANSWER.replace("int n = 0;", "int n = 1;")])
Q.append(coderunner(
    f"{TOPIC}_M01",
    p("[EXAMPLE] Write a class <code>Counter</code> with <code>add()</code> and a const <code>value()</code>."),
    ANSWER, TESTS, LO2,
    p("Initialize the counter to 0 and mark value() const."),
    language="cpp", prototype="cpp_function",
))

QUESTIONS = Q
