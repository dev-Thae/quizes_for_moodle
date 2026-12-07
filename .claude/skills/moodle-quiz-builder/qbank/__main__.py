"""qb: command line of the Moodle question-bank builder (run it with scripts/qb or `python3 -m qbank`).

  qb new COURSE_DIR --name "Course name" [--id ID] [--coding c,python]
  qb add-topic COURSE_DIR Prefix [--file file_name] [--week week03] [--out output] [--kind concepts|c|python]
  qb build COURSE_DIR TOPIC... | --all [--out DIR]
  qb check COURSE_DIR [XML_FILE_OR_DIR ...]
  qb stats COURSE_DIR [XML_FILE_OR_DIR ...]
  qb bundle COURSE_DIR [--out FILE] [--only PATTERN ...]
  qb preview FILE.xml ...
  qb sheet IMAGES_DIR OUT.png [NAME_PREFIX ...]
  qb extract MATERIAL_FILE ... [--out DIR]
  qb doctor
"""
import argparse
import fnmatch
import pathlib
import re
import sys
import traceback
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

from . import build, checks, config, preview, tools
from .core import TYPE_SLUG

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = SKILL_DIR / "templates"
KINDS = ("concepts", "c", "python", "cpp")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(2)


# ------------------------------------------------------------------------------------------------ build
def cmd_build(a):
    cfg = config.load(a.course)
    if a.all:
        topics = list(cfg.topics.values())
    elif a.topics:
        try:
            topics = [build.resolve_topic(cfg, t) for t in a.topics]
        except KeyError as e:
            die(e.args[0])
    else:
        die("name the topics to build (file or prefix) or use --all")
    failed = False
    for topic in topics:
        try:
            questions, files, probs, warns, removed = build.build_topic(cfg, topic, a.out)
        except Exception:
            failed = True
            print(f"topic={topic.file} FAILED:")
            traceback.print_exc(file=sys.stdout)
            print()
            continue
        out_dir = pathlib.Path(a.out).resolve() if a.out else cfg.out_dir(topic)
        print(build.summary(cfg, topic, questions, files) + f"\n  -> {out_dir}")
        for name in removed:
            print(f"  removed stale file {name}")
        for w in warns:
            print(f"  WARNING: {w}")
        if probs:
            failed = True
            print(f"  {len(probs)} PROBLEM(S) in {out_dir}:")
            for line in probs:
                print("    - " + line)
        else:
            print("  all checks passed")
        print()
    sys.exit(1 if failed else 0)


# ------------------------------------------------------------------------------------------- check/stats
def _xml_files(cfg, paths):
    if not paths:
        paths = sorted({cfg.out_dir(t) for t in cfg.topics.values()})
    files = []
    for p in map(pathlib.Path, paths):
        if p.is_dir():
            files += sorted(p.glob("*.xml"))
        elif p.exists():
            files.append(p)
        else:
            print(f"(skipping {p}: not built yet)")
    return files


def cmd_check(a):
    cfg = config.load(a.course)
    files = _xml_files(cfg, a.paths)
    probs, seen, total = checks.Problems(), set(), 0
    for f in files:
        total += checks.check_file(f, seen, probs)
    print(f"{len(files)} files, {total} questions checked")
    if probs:
        print(f"{len(probs)} PROBLEM(S):")
        for line in probs:
            print("  - " + line)
        sys.exit(1)
    print("all checks passed")


_QUESTION_RE = re.compile(r"  <question type=\"(?!category\")[a-z]+\">\n.*?\n  </question>\n", re.S)


def cmd_bundle(a):
    """Concatenate every topic's files (course.toml order) into one Moodle XML file with one category entry.
    The question elements are copied byte for byte from the checked files."""
    cfg = config.load(a.course)
    files = []
    for t in cfg.topics.values():
        files += sorted(cfg.out_dir(t).glob(f"{t.file}_*.xml"))
    if not files:
        die("nothing built yet: run qb build first")
    parts, names = [], []
    for f in files:
        text = f.read_text(encoding="utf-8")
        found = _QUESTION_RE.findall(text)
        file_names = [n.text for n in ET.parse(f).getroot().findall("question[@type!='category']/name/text")]
        if len(found) != len(file_names):
            die(f"{f}: could not split the file into questions")
        for block, name in zip(found, file_names):
            if not a.only or any(fnmatch.fnmatchcase(name, pat) for pat in a.only):
                parts.append(block)
                names.append(name)
    if not names:
        die("no question matches --only")
    if len(set(names)) != len(names):
        die("duplicate question names: " + ", ".join(sorted(n for n, k in Counter(names).items() if k > 1)))
    head = ('<?xml version="1.0" encoding="UTF-8"?>\n<quiz>\n  <question type="category">\n    <category>\n'
            f"      <text>{cfg.category}</text>\n    </category>\n  </question>\n")
    default = f"{cfg.id}_selected.xml" if a.only else f"{cfg.id}_all.xml"
    out = pathlib.Path(a.out) if a.out else cfg.root / "bundle" / default
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(head + "".join(parts) + "</quiz>\n", encoding="utf-8")
    root = ET.parse(out).getroot()
    assert len(root.findall("question[@type!='category']")) == len(names)
    size = out.stat().st_size
    print(f"{len(names)} questions from {len(files)} files -> {out} ({size / 1e6:.2f} MB)")
    for line in _bundle_summary(names):
        print("  " + line)
    if size > cfg.max_file_bytes:
        print(f"WARNING: larger than {cfg.max_file_bytes / 1e6:.1f} MB; check the site's upload limit")


def _bundle_summary(names):
    per_topic = Counter(n.rsplit("_", 1)[0] for n in names)
    return [f"{topic}: {count}" for topic, count in per_topic.items()]


def cmd_stats(a):
    cfg = config.load(a.course)
    per_topic = defaultdict(list)
    for f in _xml_files(cfg, a.paths):
        for q in ET.parse(f).getroot().findall("question")[1:]:
            name = q.findtext("name/text", "")
            m = cfg.name_re.match(name)
            if not m:
                continue
            tags = [t.text for t in q.findall("tags/tag/text")]
            per_topic[m.group(1)].append(dict(name=name, term=cfg.terminology_tag in tags, qtype=q.get("type")))
    short = {"multichoice": "mc", "truefalse": "tf", "shortanswer": "sa", "numerical": "num", "matching": "match",
             "cloze": "cloze", "ddwtos": "dd", "gapselect": "gs", "coderunner": "code"}
    head = f"{'topic':22s} {'n':>4s} " + " ".join(f"{c:>4s}" for c in cfg.codes) + f" {'term':>5s} {'share':>6s}  types"
    print(head)
    print("-" * len(head))
    total = Counter()
    for prefix in cfg.topics:
        qs = per_topic.get(prefix, [])
        if not qs:
            print(f"{prefix:22s} (not built)")
            continue
        codes = Counter(m.group(2) for m in (cfg.name_re.match(q["name"]) for q in qs))
        terms = sum(q["term"] for q in qs)
        types = Counter(q["qtype"] for q in qs)
        total.update(n=len(qs), term=terms, **{f"code_{c}": codes[c] for c in cfg.codes})
        print(f"{prefix:22s} {len(qs):4d} " + " ".join(f"{codes[c]:4d}" for c in cfg.codes)
              + f" {terms:5d} {100 * terms / len(qs):5.0f}%  "
              + ", ".join(f"{short[t]} {types[t]}" for t in TYPE_SLUG if types[t]))
        for w in build.balance_warnings(cfg, qs):
            print(f"{'':22s} WARNING: {w}")
    if total["n"]:
        print("-" * len(head))
        print(f"{'total':22s} {total['n']:4d} " + " ".join(f"{total['code_' + c]:4d}" for c in cfg.codes)
              + f" {total['term']:5d} {100 * total['term'] / total['n']:5.0f}%")


# ---------------------------------------------------------------------------------------------- scaffold
def _toml_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def cmd_new(a):
    root = pathlib.Path(a.course).resolve()
    if (root / "course.toml").exists():
        die(f"{root / 'course.toml'} already exists")
    langs = [x.strip().lower() for x in (a.coding or "").split(",") if x.strip()]
    for lang in langs:
        if lang not in config.DEFAULT_CODING:
            die(f"no built-in runner for {lang!r} (built in: {', '.join(config.DEFAULT_CODING)}); "
                "see references/api.md 'Adding a language'")
    course_id = a.id or root.name
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", course_id):
        die(f"bad course id {course_id!r} (letters, digits, - _ .)")
    (root / "topics").mkdir(parents=True, exist_ok=True)
    fill = {"{{ID}}": _toml_str(course_id), "{{NAME}}": _toml_str(a.name),
            "{{LANGUAGES}}": "[" + ", ".join(_toml_str(x) for x in langs) + "]"}
    text = (TEMPLATES / "course.toml").read_text(encoding="utf-8")
    for k, v in fill.items():
        text = text.replace(k, v)
    (root / "course.toml").write_text(text, encoding="utf-8")
    notes = (TEMPLATES / "COURSE.md").read_text(encoding="utf-8")
    notes = notes.replace("{{NAME}}", a.name).replace("{{ID}}", course_id) \
        .replace("{{CODING}}", ", ".join(langs) if langs else "none (no programming questions)")
    if not (root / "COURSE.md").exists():
        (root / "COURSE.md").write_text(notes, encoding="utf-8")
    config.load(root)   # the new file must load
    print(f"created {root}/course.toml, COURSE.md and topics/")
    print("next: edit course.toml ([course], [difficulty], [tags], [style]), fill in COURSE.md, then add topics:")
    print(f"  qb add-topic {a.course} MyTopic --week week01")


def _snake(prefix):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", prefix).lower()


def cmd_add_topic(a):
    cfg = config.load(a.course)
    prefix = a.prefix
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", prefix):
        die("the topic prefix must be letters and digits, starting with a letter (e.g. IfElse)")
    file = a.file or _snake(prefix)
    if not re.fullmatch(r"[a-z][a-z0-9_]*", file):
        die("the file name must be lowercase letters, digits and _ (e.g. if_else)")
    if prefix in cfg.topics or any(t.file == file for t in cfg.topics.values()):
        die(f"course.toml already has a topic {prefix} / {file}")
    if a.week and not cfg.week_tags:
        print("note: [tags] week = false in course.toml, so the week is stored but not used as a tag")
    kind = a.kind or next(iter(cfg.coding), "concepts")
    if kind not in KINDS:
        die(f"--kind must be one of {KINDS}")
    if kind != "concepts" and kind not in cfg.coding:
        die(f"--kind {kind} needs {kind!r} in [coding] languages of course.toml")
    module = cfg.root / "topics" / f"{file}.py"
    if module.exists():
        die(f"{module} already exists")
    text = (TEMPLATES / "topics" / f"{kind}.py").read_text(encoding="utf-8").replace("__PREFIX__", prefix)
    if cfg.codes != ["K", "T", "M"]:        # the templates name their examples with K, T and M
        if len(cfg.codes) == 3:
            mapping = dict(zip("KTM", cfg.codes))
            text = re.sub(r'(\{TOPIC\}_)([KTM])(\d\d")', lambda m: m.group(1) + mapping[m.group(2)] + m.group(3), text)
        else:
            print(f"note: the template's example names use the codes K, T and M; this course uses {cfg.codes}, "
                  "so rename them before building")
    module.write_text(text, encoding="utf-8")
    entry = f'\n[[topics]]\nprefix = "{prefix}"\nfile = "{file}"\n'
    if a.week:
        entry += f"week = {_toml_str(a.week)}\n"
    entry += f"out = {_toml_str(a.out)}\n"
    toml = cfg.root / "course.toml"
    toml.write_text(toml.read_text(encoding="utf-8").rstrip("\n") + "\n" + entry, encoding="utf-8")
    config.load(cfg.root)
    print(f"added topic {prefix} -> topics/{file}.py (from templates/topics/{kind}.py) and course.toml")
    print("the module holds working [EXAMPLE] questions; the checks reject them until they are replaced")
    print(f"  qb build {a.course} {file}")


# ------------------------------------------------------------------------------------------------- misc
def cmd_preview(a):
    preview.main(a.files)


def cmd_sheet(a):
    from . import sheet
    sheet.main([a.images, a.out, *a.prefixes])


def cmd_extract(a):
    from . import materials
    sys.exit(materials.main(a.files, a.out))


def cmd_doctor(a):
    bad = False
    for name, ok, detail in tools.doctor():
        print(f"  {'ok ' if ok else 'MISSING'}  {name:26s} {detail}")
        bad |= not ok
    print("(only the parts a course uses are needed)" if bad else "everything is available")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="qb", description="Moodle XML question-bank builder")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create a course folder (course.toml, COURSE.md, topics/)")
    s.add_argument("course")
    s.add_argument("--name", required=True, help="course name, e.g. 'Introduction to Statistics'")
    s.add_argument("--id", help="short id (default: folder name)")
    s.add_argument("--coding", default="", help="programming languages with CodeRunner questions, e.g. c or python")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("add-topic", help="add a topic to course.toml and create its module from a template")
    s.add_argument("course")
    s.add_argument("prefix", help="question-name prefix and topic tag, e.g. IfElse")
    s.add_argument("--file", help="file prefix / module name (default: snake_case of the prefix)")
    s.add_argument("--week", default="", help="week tag, e.g. week03")
    s.add_argument("--out", default="output", help="output folder relative to the course (default: output)")
    s.add_argument("--kind", choices=KINDS, help="template: concepts (no code), c or python")
    s.set_defaults(func=cmd_add_topic)

    s = sub.add_parser("build", help="verify, write and check topics")
    s.add_argument("course")
    s.add_argument("topics", nargs="*", help="topic file names or prefixes")
    s.add_argument("--all", action="store_true", help="build every topic in course.toml")
    s.add_argument("--out", help="write here instead of each topic's out folder (e.g. a scratch folder)")
    s.set_defaults(func=cmd_build)

    s = sub.add_parser("check", help="run the checks on built files (default: every topic's out folder)")
    s.add_argument("course")
    s.add_argument("paths", nargs="*")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("stats", help="questions per topic, difficulty code, terminology share and type")
    s.add_argument("course")
    s.add_argument("paths", nargs="*")
    s.set_defaults(func=cmd_stats)

    s = sub.add_parser("bundle", help="one Moodle XML file with every built question (for a single import)")
    s.add_argument("course")
    s.add_argument("--out", help="output file (default: COURSE/bundle/<id>_all.xml or <id>_selected.xml)")
    s.add_argument("--only", nargs="+", metavar="PATTERN",
                   help="only questions whose names match these patterns, e.g. 'Friends_*' 'Overloading_K07'")
    s.set_defaults(func=cmd_bundle)

    s = sub.add_parser("preview", help="readable text dump of XML files (for the content review)")
    s.add_argument("files", nargs="+")
    s.set_defaults(func=cmd_preview)

    s = sub.add_parser("sheet", help="contact sheet of rendered images (for the visual review)")
    s.add_argument("images")
    s.add_argument("out")
    s.add_argument("prefixes", nargs="*")
    s.set_defaults(func=cmd_sheet)

    s = sub.add_parser("extract", help="plain text of course materials (.pptx, .docx, .pdf, .txt, .md) for planning questions")
    s.add_argument("files", nargs="+")
    s.add_argument("--out", help="write <name>.txt files into this folder instead of printing")
    s.set_defaults(func=cmd_extract)

    s = sub.add_parser("doctor", help="show which external tools are installed")
    s.set_defaults(func=cmd_doctor)

    a = ap.parse_args(argv)
    a.func(a)


if __name__ == "__main__":
    main()
