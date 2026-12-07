"""Validation of generated Moodle XML files. Course rules come from qbank.config (course.toml)."""
import base64
import html
import re
import xml.etree.ElementTree as ET

from . import cloze as clz
from . import config
from .core import TYPE_SLUG


def file_re():
    cfg = config.get()
    return re.compile(r"^(%s)_(%s)(_\d+)?\.xml$" % ("|".join(t.file for t in cfg.topics.values()),
                                                    "|".join(TYPE_SLUG.values())))


XMLTYPE_SLUG = {"multichoice": "multiple_choice", "truefalse": "true_false", "matching": "matching",
                "cloze": "cloze", "numerical": "numerical", "shortanswer": "short_answer",
                "ddwtos": "drag_drop", "gapselect": "select_missing_words", "coderunner": "coderunner"}


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _text(el, path):
    node = el.find(path)
    return "" if node is None or node.text is None else node.text


def _all_text(el):
    return " ".join(t for t in el.itertext())


HTML_TAGS = {"a", "b", "br", "code", "div", "em", "h3", "h4", "h5", "hr", "i", "img", "kbd", "li", "ol", "p",
             "pre", "samp", "small", "span", "strong", "sub", "sup", "table", "tbody", "td", "th", "thead", "tr",
             "tt", "u", "ul", "var"}


def unknown_tags(text):
    """Names in '<name' that are not HTML tags: code such as <iostream> or vector<int> written unescaped."""
    return sorted({m.group(1) for m in re.finditer(r"</?([A-Za-z][A-Za-z0-9]*)", text or "")
                   if m.group(1).lower() not in HTML_TAGS})


class Problems(list):
    def add(self, where, msg):
        self.append(f"{where}: {msg}")


def check_question(q, fname, probs, seen_names):
    qtype = q.get("type")
    name = _text(q, "name/text")
    where = f"{fname}:{name}"
    cfg = config.get()
    m = cfg.name_re.match(name)
    if not m:
        probs.add(where, "name does not match Topic_<code><NN>")
        return
    topic, code = m.group(1), m.group(2)
    if name in seen_names:
        probs.add(where, "duplicate question name")
    seen_names.add(name)
    if not fname.startswith(cfg.topics[topic].file + "_"):
        probs.add(where, "question topic does not match file name")
    if not re.search(r"_%s(_\d+)?\.xml$" % XMLTYPE_SLUG.get(qtype, "?"), fname):
        probs.add(where, f"question type {qtype} does not match file name")

    tags = [t.text for t in q.findall("tags/tag/text")]
    week = cfg.topics[topic].week
    base = [topic] + ([week] if cfg.week_tags and week else []) + [code]
    if tags not in (base, base + [cfg.terminology_tag]):
        probs.add(where, f"unexpected tags {tags}")

    gf = _text(q, "generalfeedback/text")
    if not strip_tags(gf).startswith(cfg.outcome_label):
        probs.add(where, f"general feedback does not start with {cfg.outcome_label!r}")
    if q.find("questiontext").get("format") != "html" or q.find("generalfeedback").get("format") != "html":
        probs.add(where, "questiontext/generalfeedback must use format=html")

    if "[EXAMPLE]" in _all_text(q):
        probs.add(where, "template [EXAMPLE] question left in the bank: replace it with a real question")

    banned_re = cfg.banned_re_for(topic)
    bad = banned_re.findall(_all_text(q)) if banned_re else []
    if bad:
        probs.add(where, f"banned difficulty words: {sorted(set(w.lower() for w in bad))}")

    for el in q.iter():
        t = el.find("text")
        if t is None or t.text is None:
            continue
        refs = set(re.findall(r"@@PLUGINFILE@@/([A-Za-z0-9_.-]+\.png)", t.text))
        files = {fe.get("name"): fe.text or "" for fe in el.findall("file")}
        for r in refs - set(files):
            probs.add(where, f"image {r} is referenced but not embedded in <{el.tag}>")
        for name, data in files.items():
            try:
                raw = base64.b64decode(data, validate=True)
            except Exception:
                raw = b""
            if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                probs.add(where, f"embedded file {name} is not a PNG")
        for img in re.findall(r"<img\b[^>]*>", t.text):
            alt = re.search(r'alt="([^"]*)"', img)
            if not alt or not alt.group(1).strip():
                probs.add(where, "image without alt text")

    html_fields = [q.find(t) for t in ("questiontext", "generalfeedback", "correctfeedback",
                                        "partiallycorrectfeedback", "incorrectfeedback")]
    html_fields += q.findall("answer/feedback") + q.findall("subquestion")
    if qtype == "multichoice":
        html_fields += q.findall("answer")
    for el in html_fields:
        text = _text(el, "text") if el is not None else ""
        for name in unknown_tags(text):
            probs.add(where, f"<{name}> is not an HTML tag: escape code as &lt;{name}&gt; (use c() or pre())")
    if qtype == "cloze":
        for sub in clz.parse(_text(q, "questiontext/text"))[1]:
            for alt in sub["alts"]:
                for name in unknown_tags(alt["feedback"] or ""):
                    probs.add(where, f"<{name}> in cloze feedback is not an HTML tag: escape it as &lt;{name}&gt;")

    qt = _text(q, "questiontext/text")
    if "<pre>" in qt and "<pre><code>" not in qt:
        probs.add(where, "code block not wrapped in <pre><code>")

    answers = q.findall("answer")
    if qtype == "multichoice":
        if _text(q, "single") != "true":
            probs.add(where, "multichoice must be single")
        fr = [a.get("fraction") for a in answers]
        if fr.count("100") != 1 or any(f not in ("100", "0") for f in fr) or len(fr) < 3:
            probs.add(where, f"multichoice needs >=3 options with exactly one 100%: {fr}")
        for a in answers:
            if not strip_tags(_text(a, "feedback/text")):
                probs.add(where, "option without feedback")
            elif cfg.is_empty_feedback(strip_tags(_text(a, "feedback/text"))):
                probs.add(where, "feedback that does not explain anything")
        texts = [strip_tags(_text(a, "text")) or _text(a, "text") for a in answers]
        if len(set(texts)) != len(texts):
            probs.add(where, "duplicate option texts")
        for t in texts:
            if cfg.banned_options_re and cfg.banned_options_re.search(t):
                probs.add(where, f"banned option phrase in {t!r}")
    elif qtype == "truefalse":
        vals = {_text(a, "text"): a.get("fraction") for a in answers}
        if sorted(vals) != ["false", "true"] or sorted(vals.values()) != ["0", "100"]:
            probs.add(where, f"bad true/false answers {vals}")
        for a in answers:
            if not strip_tags(_text(a, "feedback/text")):
                probs.add(where, "true/false answer without feedback")
            elif cfg.is_empty_feedback(strip_tags(_text(a, "feedback/text"))):
                probs.add(where, "feedback that does not explain anything")
    elif qtype in ("shortanswer", "numerical"):
        fr = [a.get("fraction") for a in answers]
        if not fr or fr[0] != "100":
            probs.add(where, "first answer must be the 100% answer")
        if _text(answers[-1], "text") != "*" or fr[-1] != "0":
            probs.add(where, "last answer must be a 0% catch-all '*'")
        for a in answers:
            if not strip_tags(_text(a, "feedback/text")):
                probs.add(where, "answer without feedback")
            elif cfg.is_empty_feedback(strip_tags(_text(a, "feedback/text"))):
                probs.add(where, "feedback that does not explain anything")
        if qtype == "numerical":
            for a in answers:
                t = _text(a, "text")
                if t != "*" and not re.fullmatch(r"-?\d+(\.\d+)?", t):
                    probs.add(where, f"numerical answer is not a number: {t!r}")
        else:
            for a in answers[:-1]:
                if "*" in _text(a, "text").replace("\\*", ""):
                    probs.add(where, "unescaped * wildcard inside a short answer")
    elif qtype == "matching":
        subs = q.findall("subquestion")
        stems = [s for s in subs if _text(s, "text").strip()]
        choices = {_text(s, "answer/text").strip() for s in subs}
        if len(stems) < 3 or len(choices) < 3:
            probs.add(where, "matching needs >= 3 stems and >= 3 distinct choices")
        for s in subs:
            a = _text(s, "answer/text")
            if re.search(r"[<>&]", a):
                probs.add(where, f"matching choice contains <, > or &: {a!r}")
        for tag in ("partiallycorrectfeedback", "incorrectfeedback"):
            if not strip_tags(_text(q, tag + "/text")):
                probs.add(where, f"matching question without {tag}")
    elif qtype == "cloze":
        rest, subs = clz.parse(qt)
        if not subs:
            probs.add(where, "cloze question has no blanks")
        if re.search(r"\{[0-9]*:(NUMERICAL|NM|MULTICHOICE|MC|SHORTANSWER|SA|MW)", rest):
            probs.add(where, "unparsed cloze blank left in the text")
        for i, sub in enumerate(subs, 1):
            alts = sub["alts"]
            correct = [a for a in alts if a["fraction"] == 1.0]
            if sub["kind"] in ("MC", "MCS", "MCV", "MCH", "MCVS", "MCHS"):
                if len(alts) < 2 or len(correct) != 1:
                    probs.add(where, f"blank {i}: dropdown needs >= 2 options and exactly one correct")
                if any(a["fraction"] not in (0.0, 1.0) for a in alts):
                    probs.add(where, f"blank {i}: partial credit option")
                if len({a['answer'] for a in alts}) != len(alts):
                    probs.add(where, f"blank {i}: duplicate dropdown options")
            elif sub["kind"] in ("NUMERICAL", "SA", "SAC"):
                if not correct:
                    probs.add(where, f"blank {i}: no fully correct answer")
                if alts[-1]["answer"] != "*":
                    probs.add(where, f"blank {i}: missing '*' catch-all")
            else:
                probs.add(where, f"blank {i}: unexpected blank type {sub['kind']}")
            for a in alts:
                if not strip_tags(a["feedback"] or ""):
                    probs.add(where, f"blank {i}: answer {a['answer']!r} without feedback")
                elif cfg.is_empty_feedback(strip_tags(a["feedback"])):
                    probs.add(where, f"blank {i}: feedback for {a['answer']!r} does not explain anything")
    elif qtype in ("ddwtos", "gapselect"):
        tag = "dragbox" if qtype == "ddwtos" else "selectoption"
        choices = [(_text(b, "text"), _text(b, "group")) for b in q.findall(tag)]
        gaps = [int(n) for n in re.findall(r"\[\[(\d+)\]\]", qt)]
        if not gaps:
            probs.add(where, "gap question without [[n]] gaps")
        if any(not 1 <= n <= len(choices) for n in gaps):
            probs.add(where, "a gap refers to a choice that does not exist")
        if len(set(choices)) != len(choices):
            probs.add(where, "duplicate choices")
        if len(choices) <= len(set(gaps)):
            probs.add(where, "no distractor: every choice is a correct answer")
        for text, group in choices:
            if re.search(r"[<>&]", text) or not text.strip():
                probs.add(where, f"choice is empty or contains <, > or &: {text!r}")
            if qtype == "gapselect" and sum(1 for _, g in choices if g == group) < 2:
                probs.add(where, f"dropdown group {group} has fewer than two options")
        if qtype == "ddwtos":
            for n in set(gaps):
                if gaps.count(n) > 1 and q.findall(tag)[n - 1].find("infinite") is None:
                    probs.add(where, f"choice {n} fills several gaps but is not marked <infinite/>")
        for tag2 in ("partiallycorrectfeedback", "incorrectfeedback", "correctfeedback"):
            if not strip_tags(_text(q, tag2 + "/text")):
                probs.add(where, f"gap question without {tag2}")
    elif qtype == "coderunner":
        tests = q.findall("testcases/testcase")
        if len(tests) < 4:
            probs.add(where, "CodeRunner question needs at least 4 tests")
        ex = [t for t in tests if t.get("useasexample") == "1"]
        hidden = [t for t in tests if _text(t, "display/text") == "HIDE"]
        if not 1 <= len(ex) <= 2:
            probs.add(where, "CodeRunner question needs 1-2 example tests")
        if not hidden:
            probs.add(where, "CodeRunner question needs at least one hidden test")
        if any(t in hidden for t in ex):
            probs.add(where, "an example test is hidden")
        if not _text(q, "answer").strip():
            probs.add(where, "CodeRunner question without reference answer")
        if _text(q, "coderunnertype") not in cfg.allowed_prototypes():
            probs.add(where, "CodeRunner type is not one of the prototypes in course.toml [coding]")
    else:
        probs.add(where, f"unexpected question type {qtype}")


def check_file(path, seen_names, probs):
    fname = path.name
    cfg = config.get()
    if not file_re().match(fname):
        probs.add(fname, "file name does not follow topic_question_type(_n).xml")
    raw = path.read_bytes()
    if len(raw) > cfg.max_file_bytes:
        probs.add(fname, f"file is {len(raw) / 1e6:.2f} MB (limit {cfg.max_file_bytes / 1e6:.2f} MB from course.toml)")
    if not raw.startswith(b'<?xml version="1.0" encoding="UTF-8"?>'):
        probs.add(fname, "missing XML declaration")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        probs.add(fname, f"XML not well formed: {e}")
        return 0
    if root.tag != "quiz":
        probs.add(fname, "root element is not <quiz>")
    qs = root.findall("question")
    if not qs or qs[0].get("type") != "category" or _text(qs[0], "category/text") != cfg.category:
        probs.add(fname, "first question is not the General category")
    body = qs[1:]
    if not 1 <= len(body) <= cfg.max_per_file:
        probs.add(fname, f"{len(body)} questions in file (must be 1-{cfg.max_per_file})")
    for q in body:
        check_question(q, fname, probs, seen_names)
    return len(body)
