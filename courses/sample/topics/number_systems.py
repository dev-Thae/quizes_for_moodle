"""Topic NumberSystems: binary and hexadecimal numbers (week01). 5 questions: K 2, T 2, M 1; 1 terminology.

Sample topic without programming: every answer key is computed with Python's int(), bin() and arithmetic,
and asserted before the question is built. Question types: multiple choice, drag and drop into text,
numerical, matching and cloze.
"""
from qbank.cloze import num_blank, sa_blank
from qbank.core import c, cloze, ddwtos, match, mc, num, p

TOPIC = "NumberSystems"
LO1 = "Convert numbers between binary, decimal and hexadecimal."
LO2 = "Use the terms bit, nibble and byte correctly."
LO3 = "Work out the range of values that a given number of bits can hold."
Q = []


def b2(s):
    """A binary numeral with its base as a subscript, e.g. 1011₂."""
    return f"{s}<sub>2</sub>"


# ============================================================================ multiple choice
BITS = "1011"
VALUE = int(BITS, 2)
FROM_LEFT = int(BITS[::-1], 2)                                             # place values read from the left
FROM_TWO = sum(int(b) * 2 ** (i + 1) for i, b in enumerate(reversed(BITS)))  # place values start at 2
AS_DECIMAL = int(BITS)                                                     # digits read in base 10
assert (VALUE, FROM_LEFT, FROM_TWO, AS_DECIMAL) == (11, 13, 22, 1011)
Q.append(mc(
    f"{TOPIC}_K01",
    p(f"What is the binary number {b2(BITS)} in decimal?"),
    [
        (str(VALUE), True, f"The place values from the right are 1, 2, 4 and 8: 1×8 + 0×4 + 1×2 + 1×1 = {VALUE}."),
        (str(FROM_LEFT), False, "This gives the leftmost bit the place value 1. The rightmost bit is the one "
                                "worth 1 (2<sup>0</sup>); the place values grow to the left."),
        (str(FROM_TWO), False, "This starts the place values at 2. The rightmost bit is worth 2<sup>0</sup> = 1, "
                               "so the result is half of this."),
        (str(AS_DECIMAL), False, "This reads the digits as a decimal number. In base 2 each place is worth "
                                 "twice the place to its right, not ten times."),
    ],
    LO1,
    p(f"{b2(BITS)} = 1×2<sup>3</sup> + 0×2<sup>2</sup> + 1×2<sup>1</sup> + 1×2<sup>0</sup> = 8 + 0 + 2 + 1 "
      f"= {VALUE}."),
))

# ============================================================================ drag and drop (terminology)
assert 2 ** 8 == 256 and 2 ** 4 == 16
Q.append(ddwtos(
    f"{TOPIC}_K02",
    p("Complete the sentences.",
      "A [[1]] is one binary digit, 0 or 1. A group of 8 of them is a [[2]], and half of that group, "
      "4 binary digits, is a [[3]]."),
    ["bit", "byte", "nibble"],
    [("word", "A word is the unit of data a processor handles at once; its size depends on the machine "
              "(often 32 or 64 bits), so it is not a fixed group of 8 or 4.")],
    LO2,
    p("bit = one binary digit; nibble = 4 bits (one hexadecimal digit); byte = 8 bits, which can hold "
      f"2<sup>8</sup> = {2 ** 8} different values."),
    fb_correct=p("A bit is one binary digit, a nibble is 4 bits and a byte is 8 bits."),
    fb_wrong=p("Start from the smallest unit, one binary digit, and build up: 4 of them, then 8 of them."),
    term=True,
))

# ============================================================================ numerical
N_BITS = 6
LARGEST = int("1" * N_BITS, 2)
assert LARGEST == 2 ** N_BITS - 1 == 63
Q.append(num(
    f"{TOPIC}_T01",
    p(f"What is the largest value that an unsigned binary number with {N_BITS} bits can hold? "
      "Enter the decimal number only."),
    [
        (str(LARGEST), 0, 100, f"All {N_BITS} bits set: {b2('1' * N_BITS)} = 32 + 16 + 8 + 4 + 2 + 1 = "
                               f"{LARGEST}, which is 2<sup>{N_BITS}</sup> − 1."),
        (str(2 ** N_BITS), 0, 0, f"{N_BITS} bits can hold 2<sup>{N_BITS}</sup> = {2 ** N_BITS} different "
                                 f"values, but they start at 0, so the largest one is {LARGEST}."),
        (str(2 ** (N_BITS - 1)), 0, 0, f"{2 ** (N_BITS - 1)} is the place value of the leftmost bit alone. "
                                       "The largest value has every bit set to 1."),
        ("*", 0, 0, f"Set all {N_BITS} bits to 1 and add up their place values."),
    ],
    LO3,
    p(f"With n bits the unsigned values run from 0 to 2<sup>n</sup> − 1. For n = {N_BITS}: 0 to {LARGEST}."),
))

# ============================================================================ matching
HEX = ["1F", "10", "A", "FF"]
VALUES = {h: int(h, 16) for h in HEX}
assert VALUES == {"1F": 31, "10": 16, "A": 10, "FF": 255}
DISTRACTOR = "15"                      # F alone; also what 1F gives when F is read as 5 (1×10 + 5)
assert DISTRACTOR not in {str(v) for v in VALUES.values()}
Q.append(match(
    f"{TOPIC}_T02",
    p("Match each hexadecimal number with its decimal value."),
    [(c(h), str(v)) for h, v in VALUES.items()],
    LO1,
    p("In base 16 each place is worth 16 times the place to its right, and the digits A to F stand for 10 "
      "to 15. So 1F = 1×16 + 15 = 31 and FF = 15×16 + 15 = 255."),
    fb_correct=p("Each hexadecimal place is worth 16 times the one to its right."),
    fb_wrong=p("Hexadecimal 10 is not ten: it is 1×16 + 0 = 16. Ten is the single digit A."),
    distractors=[DISTRACTOR],
))

# ============================================================================ cloze
NUMBER = 44
remainders = []
n = NUMBER
while n:
    remainders.append(n % 2)
    n //= 2
FOUND_ORDER = "".join(map(str, remainders))          # the remainders in the order they were found
BINARY = FOUND_ORDER[::-1]
assert BINARY == bin(NUMBER)[2:] == "101100" and FOUND_ORDER == "001101"
N_DIGITS = NUMBER.bit_length()
assert N_DIGITS == len(BINARY) == 6 and 2 ** (N_DIGITS - 1) <= NUMBER < 2 ** N_DIGITS
Q.append(cloze(
    f"{TOPIC}_M01",
    p(f"Convert {NUMBER} to binary by dividing by 2 again and again and writing down the remainders.")
    + p(f"{NUMBER} in binary, without leading zeros, is "
        + sa_blank([(BINARY, f"Reading the remainders from the last one to the first gives {BINARY}: "
                             f"32 + 8 + 4 = {NUMBER}.")],
                   wrongs=[(FOUND_ORDER, "These are the remainders in the order you found them. The first "
                                         "remainder is the rightmost bit, so read them from the last to the "
                                         "first."),
                           (FOUND_ORDER.lstrip("0"), "This is the remainders in the order found, with the "
                                                     "zeros in front dropped. Read them from the last to the "
                                                     "first.")],
                   catchall=f"Divide {NUMBER} by 2 until you reach 0, then read the remainders from the last "
                            "to the first.")
        + ".")
    + p("Written this way it has "
        + num_blank((str(N_DIGITS), 0, f"2<sup>5</sup> = 32 ≤ {NUMBER} < 64 = 2<sup>6</sup>, so {N_DIGITS} "
                                       "bits are needed."),
                    wrongs=[(str(N_DIGITS - 1), 0, "5 bits reach only 2<sup>5</sup> − 1 = 31, which is less than "
                                                   f"{NUMBER}.")],
                    catchall="Count the digits of the binary number.")
        + " bits."),
    LO1,
    p(f"{NUMBER} ÷ 2 = 22 r 0, 22 ÷ 2 = 11 r 0, 11 ÷ 2 = 5 r 1, 5 ÷ 2 = 2 r 1, 2 ÷ 2 = 1 r 0, 1 ÷ 2 = 0 r 1. "
      f"Read upwards: {b2(BINARY)}."),
))

QUESTIONS = Q
