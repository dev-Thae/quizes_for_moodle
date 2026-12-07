"""Topic __PREFIX__: <what this topic covers, in one line> (<week>). <n> questions: <split>, <n> terminology.

Created from the skill's templates/topics/concepts.py (no programming). Replace every [EXAMPLE] question:
the checks reject them. Rules (details in the skill's references/writing-questions.md):
  - names are f"{TOPIC}_<code><NN>"; the codes come from course.toml [difficulty]; numbers run 01, 02, ...
    per code with no gaps, and difficulty words never appear anywhere in a question
  - every answer key is COMPUTED in this file (Python arithmetic, a runner, an interpreter) and asserted
  - exactly one correct option; every wrong option names the misconception behind it; the correct answer
    explains why it is right (never a bare "Correct.")
  - lo = the learning outcome (shown after the outcome label); expl = the worked explanation (HTML)
  - term=True marks terminology questions (definitions, vocabulary): they get the terminology tag
"""
from qbank.cloze import mc_blank, num_blank
from qbank.core import cloze, match, mc, num, p, sa, tf

TOPIC = "__PREFIX__"
LO1 = "Compute the result of a percentage increase or decrease."
LO2 = "Use the terms percent and percentage point correctly."
Q = []


def g(x):
    """Number for display: 100.0 -> '100', 0.8 -> '0.8'."""
    return f"{x:g}"


# ============================================================================ multiple choice
price, rate = 240, 25
new_price = price * (100 + rate) / 100          # the answer key is computed, never typed
assert new_price == 300
Q.append(mc(
    f"{TOPIC}_K01",
    p(f"[EXAMPLE] A bicycle costs {price}. Its price rises by {rate}%. What is the new price?"),
    [
        (g(new_price), True, f"{rate}% of {price} is {g(price * rate / 100)}, and {price} + "
                             f"{g(price * rate / 100)} = {g(new_price)}. In one step: {price} × "
                             f"{g(1 + rate / 100)} = {g(new_price)}."),
        (g(price + rate), False, f"This adds {rate} as an amount. {rate}% means {rate} hundredths of the price, "
                                 f"so the increase is {g(price * rate / 100)}."),
        (g(price * rate / 100), False, f"{g(price * rate / 100)} is only the increase. The new price is the old "
                                       "price plus the increase."),
        (g(price * (100 - rate) / 100), False, "This is a decrease of 25%. A rise adds the percentage."),
    ],
    LO1,
    p("To increase a value by r%, multiply it by (1 + r/100). For a decrease, multiply by (1 − r/100)."),
))

# ============================================================================ true / false
start = 100
after = start * 1.5 * 0.5
assert after == 75
Q.append(tf(
    f"{TOPIC}_K02",
    p("[EXAMPLE] Increasing a number by 50% and then decreasing the result by 50% gives back the original "
      "number."),
    False,
    fb_true=f"The second 50% is taken of a larger number. {start} → {g(start * 1.5)} → {g(after)}, which is "
            f"less than {start}.",
    fb_false=f"Right: {start} → {g(start * 1.5)} → {g(after)}. The decrease is taken of the larger value, so "
             "it removes more than the increase added.",
    lo=LO1,
    expl=p("Percentage changes multiply: 1.5 × 0.5 = 0.75, so the result is 75% of the start."),
))

# ============================================================================ short answer (terminology)
Q.append(sa(
    f"{TOPIC}_K03",
    p("[EXAMPLE] An interest rate rises from 20% to 25%. Complete the sentence with two words: "
      "the rate rose by 5 ________."),
    [
        ("percentage points", 100, "The difference of two percentages is measured in percentage points: "
                                   "25 − 20 = 5 percentage points."),
        ("percentage point", 100, "Yes (the plural is usual here): 25 − 20 = 5 percentage points."),
        ("percent", 0, "The relative change is (25 − 20) / 20 = 25%, not 5%. The difference of 5 is "
                       "measured in percentage points."),
        ("*", 0, "The two words name the unit for the difference of two percentages."),
    ],
    LO2,
    p("A change from 20% to 25% is +5 percentage points (absolute) and +25% (relative)."),
    term=True,
))

# ============================================================================ numerical
old, new = 250, 200
drop = (old - new) / old * 100
assert drop == 20
Q.append(num(
    f"{TOPIC}_T01",
    p(f"[EXAMPLE] A price falls from {old} to {new}. By what percentage did it fall? Enter the number only."),
    [
        (g(drop), 0, 100, f"The fall is {old - new}, and {old - new} / {old} = {g(drop / 100)}, which is "
                          f"{g(drop)}%."),
        (g((old - new) / new * 100), 0, 0, f"This divides by the new price. A percentage change is always "
                                           f"relative to the starting value, {old}."),
        (g(old - new), 0, 0, f"{old - new} is the fall as an amount, not as a percentage of {old}."),
        ("*", 0, 0, "Divide the change by the starting value and multiply by 100."),
    ],
    LO1,
    p("Percentage change = (new − old) / old × 100."),
))

# ============================================================================ matching
mult = {"an increase of 20%": 1 + 20 / 100, "a decrease of 20%": 1 - 20 / 100,
        "an increase of 100%": 1 + 100 / 100, "a decrease of 5%": 1 - 5 / 100}
assert len({g(v) for v in mult.values()}) == len(mult)
Q.append(match(
    f"{TOPIC}_T02",
    p("[EXAMPLE] Match each change with the number you multiply by."),
    [(change, g(m)) for change, m in mult.items()],
    LO1,
    p("Multiply by 1 + r/100 for an increase of r% and by 1 − r/100 for a decrease."),
    fb_correct=p("Each multiplier is 1 plus or minus the percentage written as a decimal."),
    fb_wrong=p("Write the percentage as a decimal (20% = 0.2), then add it to 1 for an increase or subtract it "
               "from 1 for a decrease. An increase of 100% doubles the value."),
    distractors=[g(0.2)],
))

# ============================================================================ cloze
base, r = 200, 10
final = base * (1 + r / 100) * (1 - r / 100)
assert round(final, 9) == 198
Q.append(cloze(
    f"{TOPIC}_M01",
    p(f"[EXAMPLE] A price of {base} rises by {r}% and then falls by {r}%.")
    + p("The final price is "
        + num_blank((g(round(final, 9)), 0, f"{base} × 1.1 = 220, then 220 × 0.9 = 198."),
                    wrongs=[(g(base), 0, "The fall is 10% of 220, which is more than the rise of 10% of 200.")],
                    catchall="Apply the rise first (× 1.1), then the fall (× 0.9).")
        + ".")
    + p("Compared with the original price, the final price is "
        + mc_blank([("lower", True, "1.1 × 0.9 = 0.99, so the price ends 1% lower."),
                    ("higher", False, "The fall is taken of the larger price, so it removes more than the rise "
                                      "added."),
                    ("the same", False, "The two changes are 10% of different amounts: 20 up, then 22 down.")])
        + "."),
    LO1,
    p("Consecutive percentage changes multiply: 1.1 × 0.9 = 0.99."),
))

QUESTIONS = Q
