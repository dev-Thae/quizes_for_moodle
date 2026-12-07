"""Question builders and Moodle XML rendering. Course settings come from qbank.config (course.toml)."""
import base64
import html
import math
import re

from . import config

TYPE_SLUG = {
    "multichoice": "multiple_choice",
    "truefalse": "true_false",
    "matching": "matching",
    "cloze": "cloze",
    "numerical": "numerical",
    "shortanswer": "short_answer",
    "ddwtos": "drag_drop",
    "gapselect": "select_missing_words",
    "coderunner": "coderunner",
}
TYPE_ORDER = list(TYPE_SLUG)


# ---------------------------------------------------------------- HTML helpers
def esc(s):
    """Plain text -> HTML text."""
    return html.escape(s, quote=False)


def c(s):
    """Inline code."""
    return "<code>" + esc(s) + "</code>"


def pre(src, numbered=False):
    """Code block. `src` is plain text; it is HTML-escaped here."""
    lines = src.strip("\n").split("\n")
    if numbered:
        width = len(str(len(lines)))
        lines = [f"{i:>{width}}  {line}" for i, line in enumerate(lines, 1)]
    return "<pre><code>" + esc("\n".join(lines)) + "</code></pre>"


IMAGES = {}   # image name -> (png bytes, svg text); filled while topic modules are imported
_IMG_RE = re.compile(r"@@PLUGINFILE@@/([A-Za-z0-9_.-]+)\.png")


def image(name, svg, alt, zoom=2):
    """Render an SVG to PNG, register it as an embedded question file and return the <img> tag."""
    from .flow import svg_size, svg_to_png
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise ValueError(f"bad image name {name!r}")
    if not alt.strip():
        raise ValueError(f"image {name} needs alt text")
    png = svg_to_png(svg, zoom)
    if name in IMAGES and IMAGES[name][1] != svg:
        raise ValueError(f"two different images named {name}")
    IMAGES[name] = (png, svg)
    w, h = svg_size(svg)
    return (f'<img src="@@PLUGINFILE@@/{name}.png" alt="{html.escape(alt, quote=True)}" '
            f'width="{w}" height="{h}">')


def _files_for(text, indent):
    """<file> elements for every image referenced in text (Moodle stores them with that text)."""
    pad = " " * indent
    out = ""
    for name in dict.fromkeys(_IMG_RE.findall(text or "")):
        data = base64.b64encode(IMAGES[name][0]).decode("ascii")
        out += f'{pad}<file name="{name}.png" path="/" encoding="base64">{data}</file>\n'
    return out


def p(*parts):
    return "".join(f"<p>{x}</p>" for x in parts)


def gfb(lo, expl):
    """General feedback: the learning outcome (label from course.toml [style] outcome_label), then the explanation."""
    return f"<p><strong>{esc(config.get().outcome_label)}</strong> {lo}</p>{expl}"


def parse_name(name):
    """'IfElse_T04' -> ('IfElse', 'T', 4), checked against the course's topics and difficulty codes."""
    m = config.get().name_re.match(name)
    if not m:
        raise ValueError(f"bad question name {name!r} (expected Topic_<code><NN> with a topic and code "
                         f"from course.toml)")
    return m.group(1), m.group(2), int(m.group(3))


# ------------------------------------------------------------ question builders
def _base(qtype, name, text, lo, expl, term):
    parse_name(name)
    return dict(qtype=qtype, name=name, text=text, general=gfb(lo, expl), term=term)


def mc(name, text, options, lo, expl, term=False, shuffle=True):
    """options: list of (answer_html, is_correct, feedback_html)."""
    q = _base("multichoice", name, text, lo, expl, term)
    q.update(options=options, shuffle=shuffle)
    return q


def tf(name, text, answer, fb_true, fb_false, lo, expl, term=False):
    q = _base("truefalse", name, text, lo, expl, term)
    q.update(answer=bool(answer), fb_true=fb_true, fb_false=fb_false)
    return q


def sa(name, text, answers, lo, expl, usecase=False, term=False):
    """answers: list of (answer_text, fraction_percent, feedback_html)."""
    q = _base("shortanswer", name, text, lo, expl, term)
    q.update(answers=answers, usecase=usecase)
    return q


def num(name, text, answers, lo, expl, term=False):
    """answers: list of (value_str, tolerance, fraction_percent, feedback_html)."""
    q = _base("numerical", name, text, lo, expl, term)
    q.update(answers=answers)
    return q


def match(name, text, pairs, lo, expl, fb_correct, fb_wrong, distractors=(), term=False):
    """pairs: list of (stem_html, answer_plain_text)."""
    q = _base("matching", name, text, lo, expl, term)
    q.update(pairs=pairs, distractors=list(distractors), fb_correct=fb_correct, fb_wrong=fb_wrong)
    return q


def cloze(name, text, lo, expl, term=False):
    """text: HTML containing blanks built with qbank.cloze helpers."""
    return _base("cloze", name, text, lo, expl, term)


GAP_RE = re.compile(r"\[\[(\d+)\]\]")


def _gap_question(qtype, name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term, shuffle):
    """Shared builder of drag-and-drop-into-text (ddwtos) and select-missing-words (gapselect).

    text: HTML whose gaps are written [[1]], [[2]], ... in reading order (gap numbers, not choice numbers).
    gaps: the correct choice of each gap, in order: "text" or ("text", group).
    distractors: wrong choices, each ("text", feedback_html) or ("text", group, feedback_html); every
    distractor's feedback is listed in the feedback shown after a wrong attempt.
    Choices are plain text without < > & (Moodle shows them as plain text)."""
    q = _base(qtype, name, text, lo, expl, term)
    found = [int(n) for n in GAP_RE.findall(text)]
    if found != list(range(1, len(gaps) + 1)):
        raise ValueError(f"{name}: gaps in the text are {found}, expected [[1]]..[[{len(gaps)}]] in order")
    gaps = [(g, 1) if isinstance(g, str) else tuple(g) for g in gaps]
    dis = [(d[0], 1, d[1]) if len(d) == 2 else tuple(d) for d in distractors]
    choices, uses = [], {}
    for g in gaps:
        if g not in choices:
            choices.append(g)
        uses[g] = uses.get(g, 0) + 1
    for text_, group, _ in dis:
        if (text_, group) in choices:
            raise ValueError(f"{name}: distractor {text_!r} is also a correct choice in group {group}")
        choices.append((text_, group))
    for text_, _ in choices:
        if re.search(r"[<>&]", text_) or not text_.strip():
            raise ValueError(f"{name}: choice {text_!r} is empty or contains < > & (use the question text)")
    if len(set(choices)) != len(choices):
        raise ValueError(f"{name}: duplicate choices")
    for _, group in gaps:
        if sum(1 for _, g in choices if g == group) < 2:
            raise ValueError(f"{name}: group {group} needs at least two choices")
    if not dis or any(not fb for *_, fb in dis):
        raise ValueError(f"{name}: needs at least one distractor, each with feedback")
    # ddwtos: a choice that fills several gaps must be reusable (<infinite/>); dropdowns always are
    infinite = {c for c, k in uses.items() if k > 1} if qtype == "ddwtos" else set()
    body = GAP_RE.sub(lambda m: f"[[{choices.index(gaps[int(m.group(1)) - 1]) + 1}]]", text)
    wrong = fb_wrong + "<ul>" + "".join(f"<li>{c(t)}: {fb}</li>" for t, _, fb in dis) + "</ul>"
    q.update(text=body, choices=[(t, g, (t, g) in infinite) for t, g in choices], shuffle=shuffle,
             fb_correct=fb_correct, fb_wrong=wrong, gaps=gaps)
    return q


def ddwtos(name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term=False, shuffle=True):
    """Drag and drop into text. See _gap_question for the arguments."""
    return _gap_question("ddwtos", name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term, shuffle)


def gapselect(name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term=False, shuffle=True):
    """Select missing words (one dropdown per gap, listing the choices of its group)."""
    return _gap_question("gapselect", name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term,
                         shuffle)


SKELETONS = {   # starter code preloaded into the answer box, per language (or per prototype)
    "c": "#include <stdio.h>\n\nint main(void)\n{\n    \n    return 0;\n}\n",
    "c_function": "",
    "python": "",
    "cpp_program": "#include <iostream>\nusing namespace std;\n\nint main()\n{\n    \n    return 0;\n}\n",
    "cpp_function": "",
}


def coderunner(name, text, answer, tests, lo, expl, term=False, answerboxlines=18, preload=None,
               language="c", prototype=None, all_or_nothing=True):
    """tests: list of dicts(stdin, expected, example=bool, hidden=bool, testcode=str (function prototypes),
    mark=number (default 1)). all_or_nothing=False gives partial credit: the question's mark is shared out by
    the marks of the tests passed. Keep the default for practice; graded exams should turn it off.
    language must be listed under [coding] in course.toml; its prototype gives the CodeRunner type.
    prototype overrides it with another prototype the language allows (coding.<lang>.extra_prototypes)."""
    settings = config.get().coding.get(language)
    if settings is None:
        raise ValueError(f"{name}: language {language!r} is not enabled in course.toml [coding]")
    allowed = [settings["prototype"], *settings.get("extra_prototypes", [])]
    prototype = prototype or settings["prototype"]
    if prototype not in allowed:
        raise ValueError(f"{name}: prototype {prototype!r} is not allowed for {language} ({allowed})")
    q = _base("coderunner", name, text, lo, expl, term)
    if preload is None:
        preload = settings.get("skeleton", SKELETONS.get(prototype, SKELETONS.get(language, "")))
    q.update(answer=answer, tests=tests, answerboxlines=answerboxlines, preload=preload,
             prototype=prototype, sandboxparams=settings.get("sandboxparams", ""),
             all_or_nothing=all_or_nothing)
    return q


# ---------------------------------------------------------------- XML rendering
def cdata(s):
    if "]]>" in s:
        raise ValueError("CDATA terminator inside content")
    return f"<![CDATA[{s}]]>"


def _text_el(tag, content, fmt="html", indent=4):
    pad = " " * indent
    inner = cdata(content) if content else ""
    return (f'{pad}<{tag} format="{fmt}">\n{pad}  <text>{inner}</text>\n'
            + _files_for(content, indent + 2) + f'{pad}</{tag}>\n')


def _answer_el(fraction, text, feedback, fmt="moodle_auto_format", extra=""):
    return (
        f'    <answer fraction="{fraction}" format="{fmt}">\n'
        f"      <text>{cdata(text)}</text>\n"
        + _files_for(text, 6) +
        f'      <feedback format="html">\n'
        f"        <text>{cdata(feedback)}</text>\n"
        f"      </feedback>\n"
        f"{extra}"
        f"    </answer>\n"
    )


def tags_for(q):
    """[topic, week (if enabled), code] + terminology tag for terminology questions."""
    cfg = config.get()
    topic, code, _ = parse_name(q["name"])
    week = cfg.topics[topic].week
    tags = [topic] + ([week] if cfg.week_tags and week else []) + [code]
    if q["term"]:
        tags.append(cfg.terminology_tag)
    return tags


def render_question(q):
    qt = q["qtype"]
    xmltype = "cloze" if qt == "cloze" else qt
    s = f'  <question type="{xmltype}">\n'
    s += f"    <name>\n      <text>{esc(q['name'])}</text>\n    </name>\n"
    s += _text_el("questiontext", q["text"])
    s += _text_el("generalfeedback", q["general"])
    if qt != "cloze":
        mark = config.get().marks.get(parse_name(q["name"])[1], 1)
        s += f"    <defaultgrade>{mark:.7f}</defaultgrade>\n"
    s += f"    <penalty>{config.get().penalty:.7f}</penalty>\n"
    s += "    <hidden>0</hidden>\n"
    s += "    <idnumber></idnumber>\n"

    if qt == "multichoice":
        s += "    <single>true</single>\n"
        s += f"    <shuffleanswers>{'true' if q['shuffle'] else 'false'}</shuffleanswers>\n"
        s += "    <answernumbering>abc</answernumbering>\n"
        s += "    <showstandardinstruction>0</showstandardinstruction>\n"
        s += _text_el("correctfeedback", "")
        s += _text_el("partiallycorrectfeedback", "")
        s += _text_el("incorrectfeedback", "")
        for ans, ok, fb in q["options"]:
            s += _answer_el(100 if ok else 0, ans, fb, fmt="html")
    elif qt == "truefalse":
        for val in ("true", "false"):
            ok = (val == "true") == q["answer"]
            fb = q["fb_true"] if val == "true" else q["fb_false"]
            s += (
                f'    <answer fraction="{100 if ok else 0}" format="moodle_auto_format">\n'
                f"      <text>{val}</text>\n"
                f'      <feedback format="html">\n'
                f"        <text>{cdata(fb)}</text>\n"
                f"      </feedback>\n"
                f"    </answer>\n"
            )
    elif qt == "shortanswer":
        s += f"    <usecase>{1 if q['usecase'] else 0}</usecase>\n"
        for ans, frac, fb in q["answers"]:
            s += _answer_el(frac, ans, fb)
    elif qt == "numerical":
        for val, tol, frac, fb in q["answers"]:
            s += _answer_el(frac, val, fb, extra=f"      <tolerance>{tol}</tolerance>\n")
        s += "    <unitgradingtype>0</unitgradingtype>\n"
        s += "    <unitpenalty>0.1000000</unitpenalty>\n"
        s += "    <showunits>3</showunits>\n"
        s += "    <unitsleft>0</unitsleft>\n"
    elif qt == "matching":
        s += "    <shuffleanswers>true</shuffleanswers>\n"
        s += _text_el("correctfeedback", q["fb_correct"])
        s += _text_el("partiallycorrectfeedback", q["fb_wrong"])
        s += _text_el("incorrectfeedback", q["fb_wrong"])
        s += "    <shownumcorrect/>\n"
        for stem, ans in q["pairs"]:
            s += (
                f'    <subquestion format="html">\n'
                f"      <text>{cdata(stem)}</text>\n"
                + _files_for(stem, 6) +
                f"      <answer>\n        <text>{cdata(ans)}</text>\n      </answer>\n"
                f"    </subquestion>\n"
            )
        for ans in q["distractors"]:
            s += (
                f'    <subquestion format="html">\n'
                f"      <text></text>\n"
                f"      <answer>\n        <text>{cdata(ans)}</text>\n      </answer>\n"
                f"    </subquestion>\n"
            )
    elif qt == "cloze":
        pass
    elif qt in ("ddwtos", "gapselect"):
        s += f"    <shuffleanswers>{1 if q['shuffle'] else 0}</shuffleanswers>\n"
        s += _text_el("correctfeedback", q["fb_correct"])
        s += _text_el("partiallycorrectfeedback", q["fb_wrong"])
        s += _text_el("incorrectfeedback", q["fb_wrong"])
        s += "    <shownumcorrect/>\n"
        tag = "dragbox" if qt == "ddwtos" else "selectoption"
        for text, group, infinite in q["choices"]:
            s += (f"    <{tag}>\n      <text>{esc(text)}</text>\n      <group>{group}</group>\n"
                  + ("      <infinite/>\n" if infinite else "") + f"    </{tag}>\n")
    elif qt == "coderunner":
        s += _coderunner_fields(q)
    else:
        raise ValueError(qt)

    s += "    <tags>\n"
    for t in tags_for(q):
        s += f"      <tag><text>{esc(t)}</text></tag>\n"
    s += "    </tags>\n"
    s += "  </question>\n"
    return s


def _coderunner_fields(q):
    fields = [
        ("coderunnertype", q["prototype"]),
        ("prototypetype", "0"),
        ("allornothing", "1" if q["all_or_nothing"] else "0"),
        ("penaltyregime", "0"),
        ("precheck", "0"),
        ("hidecheck", "0"),
        ("showsource", "0"),
        ("answerboxlines", str(q["answerboxlines"])),
        ("answerboxcolumns", "100"),
        ("answerpreload", q["preload"]),
        ("globalextra", ""),
        ("useace", ""),
        ("resultcolumns", ""),
        ("template", ""),
        ("iscombinatortemplate", ""),
        ("allowmultiplestdins", ""),
        ("answer", q["answer"]),
        ("validateonsave", "1"),
        ("testsplitterre", ""),
        ("language", ""),
        ("acelang", ""),
        ("sandbox", ""),
        ("grader", ""),
        ("cputimelimitsecs", ""),
        ("memlimitmb", ""),
        ("sandboxparams", q.get("sandboxparams", "")),
        ("templateparams", ""),
        ("hoisttemplateparams", "1"),
        ("extractcodefromjson", "1"),
        ("templateparamslang", "twig"),
        ("templateparamsevalpertry", "0"),
        ("templateparamsevald", "{}"),
        ("twigall", "0"),
        ("uiplugin", ""),
        ("uiparameters", ""),
        ("attachments", "0"),
        ("attachmentsrequired", "0"),
        ("maxfilesize", "10240"),
        ("filenamesregex", ""),
        ("filenamesexplain", ""),
        ("displayfeedback", "1"),
        ("giveupallowed", "0"),
        ("prototypeextra", ""),
    ]
    s = ""
    for tag, val in fields:
        if tag in ("answer", "answerpreload") and val:
            s += f"    <{tag}>{cdata(val)}</{tag}>\n"
        elif val == "":
            s += f"    <{tag}></{tag}>\n"
        else:
            s += f"    <{tag}>{esc(val)}</{tag}>\n"
    s += "    <testcases>\n"
    for t in q["tests"]:
        display = "HIDE" if t.get("hidden") else "SHOW"
        mark = float(t.get("mark", 1))
        s += (
            f'      <testcase testtype="0" useasexample="{1 if t.get("example") else 0}" '
            f'hiderestiffail="0" mark="{mark:.7f}" >\n'
        )
        for field, val in (("testcode", t.get("testcode", "")), ("stdin", t.get("stdin", "")), ("expected", t["expected"]),
                           ("extra", ""), ("display", display)):
            inner = cdata(val) if val else ""
            s += f"      <{field}>\n                <text>{inner}</text>\n      </{field}>\n"
        s += "    </testcase>\n"
    s += "    </testcases>\n"
    return s


def render_file(questions):
    out = '<?xml version="1.0" encoding="UTF-8"?>\n<quiz>\n'
    out += (
        '  <question type="category">\n'
        f"    <category>\n      <text>{esc(config.get().category)}</text>\n    </category>\n"
        '    <info format="html">\n      <text></text>\n    </info>\n'
        "    <idnumber></idnumber>\n"
        "  </question>\n"
    )
    for q in questions:
        out += render_question(q)
    out += "</quiz>\n"
    return out


def sort_key(q):
    _, code, n = parse_name(q["name"])
    return (config.get().codes.index(code), n)


def plan_files(questions):
    """Group questions by type and split into files of at most max_questions_per_file (evenly)."""
    cfg = config.get()
    topic = parse_name(questions[0]["name"])[0]
    prefix = cfg.topics[topic].file
    files = []
    for qt in TYPE_ORDER:
        group = sorted((q for q in questions if q["qtype"] == qt), key=sort_key)
        if not group:
            continue
        k = math.ceil(len(group) / cfg.max_per_file)
        sizes = [len(group) // k + (1 if i < len(group) % k else 0) for i in range(k)]
        start = 0
        for i, size in enumerate(sizes, 1):
            suffix = f"_{i}" if k > 1 else ""
            files.append((f"{prefix}_{TYPE_SLUG[qt]}{suffix}.xml", group[start:start + size]))
            start += size
    return files
