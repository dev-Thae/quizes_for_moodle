"""Tiny interpreter for the course pseudocode notation, used to verify answer keys.

BEGIN/END, READ a, b, PRINT expr, x ← expr, IF c THEN / ELSE IF c THEN / ELSE / END IF,
WHILE c DO / END WHILE, DO / WHILE c (post-test loop). Operators: + - * / (real division), MOD, = ≠ < ≤ > ≥, AND OR NOT.
"""
import re


class InfiniteLoop(Exception):
    pass


def _expr(e):
    parts = re.split(r'("[^"]*")', e)
    out = []
    for part in parts:
        if part.startswith('"'):
            out.append(part)
            continue
        q = part.replace("≠", "!=").replace("≤", "<=").replace("≥", ">=").replace("−", "-")
        q = re.sub(r"(?<![<>!=])=(?!=)", "==", q)
        q = re.sub(r"\bMOD\b", "%", q)
        q = re.sub(r"\bAND\b", "and", q)
        q = re.sub(r"\bOR\b", "or", q)
        q = re.sub(r"\bNOT\b", "not", q)
        out.append(q)
    return "".join(out)


def translate(src):
    lines, stack, indent = [], [], 1
    for raw in src.strip("\n").split("\n"):
        s = raw.strip()
        if not s or s in ("BEGIN", "END"):
            continue
        pad = "    " * indent
        if s == "END IF":
            assert stack.pop() == "IF", src
            indent -= 1
            continue
        if s == "END WHILE":
            assert stack.pop() == "WHILE", src
            lines.append(pad + "_snap(locals())")
            indent -= 1
            continue
        m = re.fullmatch(r"ELSE IF (.+) THEN", s)
        if m:
            assert stack[-1] == "IF", src
            lines.append("    " * (indent - 1) + f"elif {_expr(m.group(1))}:")
            continue
        if s == "ELSE":
            assert stack[-1] == "IF", src
            lines.append("    " * (indent - 1) + "else:")
            continue
        m = re.fullmatch(r"IF (.+) THEN", s)
        if m:
            lines.append(pad + f"if {_expr(m.group(1))}:")
            stack.append("IF")
            indent += 1
            continue
        m = re.fullmatch(r"WHILE (.+) DO", s)
        if m:
            lines.append(pad + f"while {_expr(m.group(1))}:")
            lines.append(pad + "    _guard()")
            stack.append("WHILE")
            indent += 1
            continue
        if s == "DO":
            lines.append(pad + "while True:")
            lines.append(pad + "    _guard()")
            stack.append("DO")
            indent += 1
            continue
        m = re.fullmatch(r"WHILE (.+)", s)
        if m and stack and stack[-1] == "DO":
            stack.pop()
            lines.append(pad + "_snap(locals())")
            lines.append(pad + f"if not ({_expr(m.group(1))}):")
            lines.append(pad + "    break")
            indent -= 1
            continue
        m = re.fullmatch(r"READ (.+)", s)
        if m:
            for v in m.group(1).split(","):
                lines.append(pad + f"{v.strip()} = _read()")
            continue
        m = re.fullmatch(r"PRINT (.+)", s)
        if m:
            lines.append(pad + f"_print({_expr(m.group(1))})")
            continue
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*) ← (.+)", s)
        if m:
            lines.append(pad + f"{m.group(1)} = {_expr(m.group(2))}")
            continue
        raise ValueError(f"cannot translate pseudocode line: {s!r}")
    assert not stack, f"unclosed block in:\n{src}"
    return "def _main():\n" + "\n".join(lines or ["    pass"]) + "\n    return locals()\n"


def fmt(v):
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else repr(v)
    return str(v)


def run(src, inputs=(), max_iter=10000):
    """Run pseudocode. Returns dict(output=[lines], vars={...}, snaps=[...], iterations=n)."""
    code = translate(src)
    it = iter(inputs)
    out, snaps, counter = [], [], [0]

    def _read():
        return next(it)

    def _print(*vals):
        out.append(" ".join(fmt(v) for v in vals))

    def _guard():
        counter[0] += 1
        if counter[0] > max_iter:
            raise InfiniteLoop()

    def _snap(loc):
        snaps.append({k: v for k, v in loc.items() if not k.startswith("_")})

    ns = {"_read": _read, "_print": _print, "_guard": _guard, "_snap": _snap}
    exec(code, ns)
    final = ns["_main"]()
    return dict(output=out, vars={k: v for k, v in final.items() if not k.startswith("_")},
                snaps=snaps, iterations=counter[0])


def output(src, inputs=()):
    return run(src, inputs)["output"]
