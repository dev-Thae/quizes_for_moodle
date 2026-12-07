"""Course configuration: <course_dir>/course.toml (see templates/course.toml for every key)."""
import pathlib
import re
import tomllib
from dataclasses import dataclass, field

# Words that reveal difficulty. Courses add their own (other languages) under [style] banned_words.
DEFAULT_BANNED = [
    "easy", "easily", "easier", "easiest", "medium", "hard", "harder", "hardest", "level", "levels",
    "basic", "basics", "basically", "advanced", "simple", "simpler", "simplest", "simply", "difficult",
    "difficulty", "tricky", "trivial", "beginner", "beginners", "intermediate", "expert", "challenging",
    "elementary",
]

# Feedback that explains nothing; refused as the whole feedback of an option or blank.
DEFAULT_EMPTY_FEEDBACK = ["Correct", "Right", "Well done", "Wrong", "Incorrect"]
DEFAULT_BANNED_OPTIONS = ["all of the above", "none of the above"]

DEFAULT_CODING = {
    "c": {"prototype": "c_program",
          "extra_prototypes": ["c_function"],
          "verify_flags": ["-std=c11", "-pedantic", "-Wall", "-Wextra"],
          "jobe_flags": ["-Wall", "-Werror", "-std=c99", "-x", "c"],
          "link_flags": ["-lm"]},
    "python": {"prototype": "python3"},
    "cpp": {"prototype": "cpp_program",
            "extra_prototypes": ["cpp_function"],
            "verify_flags": ["-std=c++17", "-pedantic", "-Wall", "-Wextra"],
            "jobe_flags": ["-Wall", "-Werror", "-std=c++17"],
            "sandboxparams": '{"compileargs": ["-Wall", "-Werror", "-std=c++17"]}'},
}


@dataclass
class Topic:
    prefix: str          # question-name prefix and topic tag, e.g. "IfElse"
    file: str            # file prefix and topic module name, e.g. "if_else"
    week: str = ""       # week tag, e.g. "week07" (optional)
    out: str = "output"  # output folder, relative to the course folder


@dataclass
class Config:
    root: pathlib.Path
    id: str
    name: str
    category: str = "$course$/top/General"
    max_per_file: int = 10
    max_file_bytes: int = 1_500_000
    penalty: float = 0.0
    marks: dict = field(default_factory=dict)        # code -> default mark; missing codes get 1
    codes: list = field(default_factory=lambda: ["K", "T", "M"])
    split: list = field(default_factory=lambda: [40, 40, 20])
    split_tolerance: int = 0                         # allowed deviation (questions per code) before a warning
    week_tags: bool = True
    terminology_tag: str = "terminology"
    terminology_share: tuple = (25, 30)
    banned: list = field(default_factory=lambda: list(DEFAULT_BANNED))
    allowed_words: dict = field(default_factory=dict)   # topic prefix -> banned words allowed in that topic
    outcome_label: str = "Learning outcome:"       # general feedback starts with this
    empty_feedback: list = field(default_factory=lambda: list(DEFAULT_EMPTY_FEEDBACK))
    banned_options: list = field(default_factory=lambda: list(DEFAULT_BANNED_OPTIONS))
    topics: dict = field(default_factory=dict)      # prefix -> Topic
    coding: dict = field(default_factory=dict)      # language -> settings

    @property
    def banned_re(self):
        if not self.banned:
            return None
        return re.compile(r"\b(" + "|".join(re.escape(w) for w in self.banned) + r")\b", re.I)

    def banned_re_for(self, topic):
        """banned_re without the words that [style] allowed_words permits in this topic (e.g. a subject
        term such as "level" in a tree topic)."""
        allowed = {w.lower() for w in self.allowed_words.get(topic, [])}
        words = [w for w in self.banned if w.lower() not in allowed]
        if not words:
            return None
        return re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.I)

    @property
    def name_re(self):
        return re.compile(r"^(%s)_(%s)(\d{2})$" % ("|".join(map(re.escape, self.topics)),
                                                   "|".join(map(re.escape, self.codes))))

    @property
    def banned_options_re(self):
        if not self.banned_options:
            return None
        return re.compile(r"\b(" + "|".join(re.escape(w) for w in self.banned_options) + r")\b", re.I)

    def is_empty_feedback(self, plain_text):
        return plain_text.strip().rstrip(".!").strip().lower() in {w.lower() for w in self.empty_feedback}

    def topic_by_file(self, file_prefix):
        for t in self.topics.values():
            if t.file == file_prefix:
                return t
        raise KeyError(f"no topic with file prefix {file_prefix!r} in {self.root / 'course.toml'}")

    def out_dir(self, topic):
        return (self.root / topic.out).resolve()

    def prototypes(self):
        return {lang: s["prototype"] for lang, s in self.coding.items()}

    def allowed_prototypes(self):
        """Every CodeRunner type the course may use (main and extra prototypes of each language)."""
        return {p for s in self.coding.values() for p in [s["prototype"], *s.get("extra_prototypes", [])]}


_CONFIG = None


def load(course_dir):
    """Read <course_dir>/course.toml and make it the active configuration."""
    global _CONFIG
    root = pathlib.Path(course_dir).resolve()
    data = tomllib.loads((root / "course.toml").read_text(encoding="utf-8"))
    course = data.get("course", {})
    diff = data.get("difficulty", {})
    tags = data.get("tags", {})
    style = data.get("style", {})
    cfg = Config(root=root, id=course.get("id", root.name), name=course.get("name", root.name))
    cfg.category = course.get("category", cfg.category)
    cfg.max_per_file = int(course.get("max_questions_per_file", cfg.max_per_file))
    cfg.max_file_bytes = int(float(course.get("max_file_mb", 1.5)) * 1_000_000)
    cfg.penalty = float(course.get("penalty", cfg.penalty))
    cfg.marks = {code: float(mark) for code, mark in data.get("marks", {}).items()}
    cfg.codes = list(diff.get("codes", cfg.codes))
    cfg.split = list(diff.get("split_percent", cfg.split))
    cfg.split_tolerance = int(diff.get("tolerance", cfg.split_tolerance))
    if set(cfg.marks) - set(cfg.codes):
        raise ValueError("[marks] keys must be difficulty codes")
    if len(cfg.codes) != len(cfg.split):
        raise ValueError("difficulty.codes and difficulty.split_percent must have the same length")
    cfg.week_tags = bool(tags.get("week", True))
    cfg.terminology_tag = tags.get("terminology", cfg.terminology_tag)
    cfg.terminology_share = tuple(tags.get("terminology_share", cfg.terminology_share))
    if cfg.terminology_share and len(cfg.terminology_share) != 2:
        raise ValueError("tags.terminology_share must be [min_percent, max_percent] or []")
    cfg.banned = list(DEFAULT_BANNED if style.get("default_banned_words", True) else []) \
        + list(style.get("banned_words", []))
    cfg.allowed_words = {k: list(v) for k, v in style.get("allowed_words", {}).items()}
    cfg.outcome_label = style.get("outcome_label", cfg.outcome_label)
    cfg.empty_feedback = list(style.get("empty_feedback", cfg.empty_feedback))
    cfg.banned_options = list(style.get("banned_option_phrases", cfg.banned_options))
    for t in data.get("topics", []):
        topic = Topic(prefix=t["prefix"], file=t["file"], week=t.get("week", ""), out=t.get("out", "output"))
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", topic.prefix) or not re.fullmatch(r"[a-z][a-z0-9_]*", topic.file):
            raise ValueError(f"bad topic prefix/file: {t}")
        cfg.topics[topic.prefix] = topic
    coding = data.get("coding", {})
    for lang in coding.get("languages", []):
        settings = dict(DEFAULT_CODING.get(lang, {}))
        settings.update(coding.get(lang, {}))
        if "prototype" not in settings:
            raise ValueError(f"coding.{lang}.prototype is required (the CodeRunner question type)")
        cfg.coding[lang] = settings
    _CONFIG = cfg
    return cfg


def get():
    if _CONFIG is None:
        raise RuntimeError("no course loaded: build questions with `qb build <course_dir> <topic>`")
    return _CONFIG
