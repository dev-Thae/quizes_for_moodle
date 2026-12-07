"""Build topics of a course: import <course>/topics/<file>.py, write Moodle XML (and images), check the output.

Library entry point: build_topic(cfg, file_prefix, out_dir=None). The command line is `qb build` (see __main__.py).
"""
import importlib.util
import math
import pathlib
import re
import sys
from collections import Counter

from . import config, core
from .checks import Problems, check_file
from .core import TYPE_SLUG, parse_name, plan_files, render_file


def resolve_topic(cfg, name):
    """Accept a topic's file prefix (if_else), its name prefix (IfElse) or a path to its module."""
    stem = pathlib.Path(name).stem if name.endswith(".py") else name
    if stem in cfg.topics:
        return cfg.topics[stem]
    return cfg.topic_by_file(stem)


def load_questions(cfg, topic):
    """Import the topic module (its verification asserts run now) and return its QUESTIONS list."""
    path = cfg.root / "topics" / f"{topic.file}.py"
    if not path.exists():
        raise FileNotFoundError(f"{path} does not exist (create it with `qb add-topic`)")
    if str(cfg.root) not in sys.path:
        sys.path.insert(0, str(cfg.root))      # topic modules may import course-level helper modules
    spec = importlib.util.spec_from_file_location(f"qbank_course_topics.{topic.file}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    if not hasattr(mod, "QUESTIONS"):
        raise AttributeError(f"{path} must define QUESTIONS (a list of question dicts)")
    return list(mod.QUESTIONS)


def target_counts(n, split):
    """Largest-remainder rounding of the difficulty split for n questions."""
    raw = [n * s / sum(split) for s in split]
    counts = [math.floor(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: raw[i] - counts[i], reverse=True)[:n - sum(counts)]:
        counts[i] += 1
    return counts


def balance_warnings(cfg, questions):
    """Difficulty split and terminology share against course.toml (warnings, not errors)."""
    warns = []
    n = len(questions)
    codes = Counter(parse_name(q["name"])[1] for q in questions)
    want = target_counts(n, cfg.split)
    actual = [codes[c] for c in cfg.codes]
    if any(abs(a - w) > cfg.split_tolerance for a, w in zip(actual, want)):
        warns.append("difficulty split " + "/".join(f"{c}={a}" for c, a in zip(cfg.codes, actual))
                     + " differs from the target " + "/".join(f"{c}={w}" for c, w in zip(cfg.codes, want))
                     + f" ({'/'.join(map(str, cfg.split))}%)")
    if cfg.terminology_share:
        lo, hi = cfg.terminology_share
        terms = sum(1 for q in questions if q["term"])
        share = 100 * terms / n if n else 0
        if not lo <= share <= hi:
            warns.append(f"terminology share {terms}/{n} = {share:.0f}% is outside {lo}-{hi}%")
    return warns


def build_topic(cfg, topic, out_dir=None):
    """Write one topic's files. Returns (questions, files, problems, warnings, removed_files)."""
    out_dir = pathlib.Path(out_dir).resolve() if out_dir else cfg.out_dir(topic)
    out_dir.mkdir(parents=True, exist_ok=True)
    core.IMAGES.clear()
    questions = load_questions(cfg, topic)
    if not questions:
        raise ValueError(f"topic {topic.file} has no questions")

    names = [q["name"] for q in questions]
    dups = sorted(n for n, k in Counter(names).items() if k > 1)
    if dups:
        raise ValueError(f"duplicate question names: {dups}")
    by_code = {}
    for q in questions:
        t, code, n = parse_name(q["name"])
        if t != topic.prefix:
            raise ValueError(f"{q['name']} is in topics/{topic.file}.py but its prefix is not {topic.prefix}")
        by_code.setdefault(code, []).append(n)
    for code, nums in by_code.items():
        if sorted(nums) != list(range(1, len(nums) + 1)):
            raise ValueError(f"{topic.prefix}_{code}: numbers are not consecutive from 01: {sorted(nums)}")

    files = plan_files(questions)
    planned = {fname for fname, _ in files}
    own = re.compile(r"^%s_(%s)(_\d+)?\.xml$" % (re.escape(topic.file), "|".join(TYPE_SLUG.values())))
    removed = []
    for old in sorted(out_dir.glob(f"{topic.file}_*.xml")):
        if own.match(old.name) and old.name not in planned:   # stale file from an earlier build of this topic
            old.unlink()
            removed.append(old.name)
    for fname, qs in files:
        (out_dir / fname).write_text(render_file(qs), encoding="utf-8")

    if core.IMAGES:
        img_dir = out_dir / "images"
        img_dir.mkdir(exist_ok=True)
        for name, (png, svg) in core.IMAGES.items():
            (img_dir / f"{name}.png").write_bytes(png)
            (img_dir / f"{name}.svg").write_text(svg, encoding="utf-8")

    probs = check_dir(out_dir)
    return questions, files, probs, balance_warnings(cfg, questions), removed


def check_dir(out_dir):
    """Run every check on every XML file in a folder (names must be unique across the folder)."""
    probs, seen = Problems(), set()
    for path in sorted(pathlib.Path(out_dir).glob("*.xml")):
        check_file(path, seen, probs)
    return probs


def summary(cfg, topic, questions, files):
    codes = Counter(parse_name(q["name"])[1] for q in questions)
    terms = sum(1 for q in questions if q["term"])
    lines = [f"topic={topic.file} questions={len(questions)} "
             + " ".join(f"{c}={codes[c]}" for c in cfg.codes) + f" terminology={terms}"]
    for fname, qs in files:
        lines.append(f"  {fname:45s} {len(qs):2d}  " + ", ".join(q["name"] for q in qs))
    return "\n".join(lines)
