"""Cloze (embedded answers) blank builders and a port of Moodle's cloze parser.

The parser port mirrors question/type/multianswer/questiontype.php (Moodle 4.4):
answers and feedback are html_entity_decode()d once, then only \\} and \\# are
unescaped. A '~' can never be escaped, an answer may not start with '=' and may not
end with '&' or '&amp;'.
"""
import html
import re

from .core import esc

FRACTION = r"=|%(-?[0-9]+(?:[.,][0-9]*)?)%"
ANSWER = r".+?(?<!\\)(?<!&)(?<!&amp;)(?=[~#}]|$)"
FEEDBACK = r".*?(?<!\\)(?=[~}]|$)"
ALT = "(" + FRACTION + ")?" + "(" + ANSWER + ")" + "(#(" + FEEDBACK + "))?"
TYPEDEF = (
    "(NUMERICAL|NM)|(MULTICHOICE|MC)|(MULTICHOICE_V|MCV)|(MULTICHOICE_H|MCH)|"
    "(SHORTANSWER|SA|MW)|(SHORTANSWER_C|SAC|MWC)|"
    "(MULTICHOICE_S|MCS)|(MULTICHOICE_VS|MCVS)|(MULTICHOICE_HS|MCHS)|"
    "(MULTIRESPONSE|MR)|(MULTIRESPONSE_H|MRH)|(MULTIRESPONSE_S|MRS)|(MULTIRESPONSE_HS|MRHS)"
)
START = r"\{([0-9]*):(" + TYPEDEF + "):"
ANSWER_REGEX = START + "(" + ALT + "(~" + ALT + ")*)\\}"
NUMBER = r"-?(([0-9]+[.,]?[0-9]*|[.,][0-9]+)([eE][-+]?[0-9]+)?)"
NUMERICAL_ALT = "^(" + NUMBER + ")(:" + NUMBER + ")?$"
TYPE_NAMES = {3: "NUMERICAL", 4: "MC", 5: "MCV", 6: "MCH", 7: "SA", 8: "SAC", 9: "MCS",
              10: "MCVS", 11: "MCHS", 12: "MR", 13: "MRH", 14: "MRS", 15: "MRHS"}


def _enc(s):
    """HTML (as it should be stored) -> cloze source text."""
    if "~" in s:
        raise ValueError(f"'~' cannot be used inside a cloze blank: {s!r}")
    return s.replace("&", "&amp;").replace("}", "\\}").replace("#", "\\#")


def _check_answer_src(a):
    if a.startswith("="):
        raise ValueError(f"cloze answer may not start with '=': {a!r}")
    if re.match(r"%-?[0-9]+(?:[.,][0-9]*)?%", a):
        raise ValueError(f"cloze answer looks like a fraction: {a!r}")
    if a.endswith("\\") or a.endswith("&") or a.endswith("&amp;"):
        raise ValueError(f"cloze answer has a forbidden ending: {a!r}")
    if not a.strip():
        raise ValueError("empty cloze answer")


def mc_blank(options, shuffle=True):
    """Dropdown. options: list of (plain_text, is_correct, feedback_html)."""
    alts = []
    if sum(1 for _, ok, _ in options) < 2 or sum(1 for _, ok, _ in options if ok) != 1:
        raise ValueError("a dropdown needs >= 2 options and exactly one correct option")
    for text, ok, fb in options:
        a = _enc(esc(text))
        _check_answer_src(a)
        if not fb:
            raise ValueError("every dropdown option needs feedback")
        alts.append(("=" if ok else "") + a + "#" + _enc(fb))
    return "{1:%s:%s}" % ("MCS" if shuffle else "MC", "~".join(alts))


def num_blank(correct, wrongs=(), catchall=""):
    """correct: (value, tolerance, feedback); wrongs: list of (value, tolerance, feedback)."""
    v, tol, fb = correct
    alts = [f"={v}:{tol}#{_enc(fb)}"]
    for v, tol, fb in wrongs:
        alts.append(f"{v}:{tol}#{_enc(fb)}")
    if not catchall:
        raise ValueError("numerical blank needs a catch-all feedback")
    alts.append("*#" + _enc(catchall))
    return "{1:NUMERICAL:%s}" % "~".join(alts)


def sa_blank(corrects, wrongs=(), catchall="", case_sensitive=False):
    """corrects: list of (plain_text, feedback); wrongs: list of (plain_text, feedback).

    A literal '*' must be written as '\\*' by the caller (shortanswer wildcard)."""
    alts = []
    for text, fb in corrects:
        a = _enc(esc(text))
        _check_answer_src(a)
        alts.append("=" + a + "#" + _enc(fb))
    for text, fb in wrongs:
        a = _enc(esc(text))
        _check_answer_src(a)
        alts.append(a + "#" + _enc(fb))
    if not catchall:
        raise ValueError("short-answer blank needs a catch-all feedback")
    alts.append("*#" + _enc(catchall))
    return "{1:%s:%s}" % ("SAC" if case_sensitive else "SA", "~".join(alts))


def parse(text):
    """Emulate qtype_multianswer_extract_question(). Returns (remaining_text, subquestions)."""
    subs = []
    while True:
        m = re.search(ANSWER_REGEX, text, re.S)
        if not m:
            break
        kind = next(TYPE_NAMES[i] for i in range(3, 16) if m.group(i))
        remaining = m.group(16)
        alts = []
        while True:
            am = re.search("~?" + ALT, remaining, re.S)
            if not am:
                break
            if am.group(1) == "=":
                frac = 1.0
            elif am.group(2):
                frac = float(am.group(2).replace(",", ".")) / 100
            else:
                frac = 0.0
            fb = am.group(5)
            if fb is not None:
                fb = html.unescape(fb).replace("\\}", "}").replace("\\#", "#")
            raw = am.group(3)
            nm = re.search(NUMERICAL_ALT, raw, re.S) if kind == "NUMERICAL" else None
            if nm:
                ans = nm.group(1)
                tol = nm.group(6) if nm.group(5) else "0"
            else:
                ans = html.unescape(raw).replace("\\}", "}").replace("\\#", "#")
                tol = None
            alts.append(dict(fraction=frac, answer=ans, tolerance=tol, feedback=fb))
            remaining = remaining.split(am.group(0), 1)[1]
        subs.append(dict(kind=kind, alts=alts, source=m.group(0)))
        text = text.replace(m.group(0), "{#%d}" % len(subs), 1)
    return text, subs
