"""Shared helpers for the language runners."""
from ..tools import TOOLS, WORK  # noqa: F401


def clean_output(s):
    """CodeRunner's exact-match cleaning: rtrim every line, drop trailing blank lines."""
    lines = [line.rstrip() for line in s.split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)
