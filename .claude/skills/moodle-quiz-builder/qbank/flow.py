"""Structured flowcharts: a small program AST that is both drawn (SVG/PNG) and executed (pseudocode).

Statements: Read, Print, Assign, If, Chain (IF / ELSE IF / ELSE), While, DoWhile.
Flowchart(body).svg() draws standard symbols (terminal, process, input/output, decision) with
orthogonal arrows; .png() renders it with resvg; .pseudocode() gives the course pseudocode, which
qbank.pseudo can run, so every answer key comes from the same source as the picture.
"""
import functools
import html
import os
import pathlib
import struct
import subprocess
import tempfile
from dataclasses import dataclass, field

from .tools import FONT_DIR, RESVG, TOOLS  # noqa: F401  (installed by scripts/setup_tools.sh images)

FAMILY = "Liberation Sans, Arial, Helvetica, sans-serif"
FS = 15            # text size inside symbols
LINE_H = 19        # line height inside symbols
LABEL_FS = 13      # Yes / No labels
INK = "#263238"    # outlines, lines and text
FILL = {"terminal": "#DCEFD9", "process": "#DCEAF8", "io": "#FBE5CC", "decision": "#FFF1BF",
        "connector": "#FFFFFF"}
STROKE_W = 1.6
GAP = 30           # vertical space between consecutive symbols
SIDE_GAP = 34      # horizontal clearance for branches and rails


# ------------------------------------------------------------------ font metrics (TrueType hmtx/cmap)
class _Font:
    def __init__(self, path):
        data = pathlib.Path(path).read_bytes()
        ntab = struct.unpack(">H", data[4:6])[0]
        tables = {}
        for i in range(ntab):
            tag, _, off, length = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            tables[tag.decode("latin-1")] = off
        self.upem = struct.unpack(">H", data[tables["head"] + 18:tables["head"] + 20])[0]
        nhm = struct.unpack(">H", data[tables["hhea"] + 34:tables["hhea"] + 36])[0]
        hm = tables["hmtx"]
        self.adv = [struct.unpack(">H", data[hm + 4 * i:hm + 4 * i + 2])[0] for i in range(nhm)]
        cm = tables["cmap"]
        sub = None
        for i in range(struct.unpack(">H", data[cm + 2:cm + 4])[0]):
            pid, eid, off = struct.unpack(">HHI", data[cm + 4 + 8 * i:cm + 12 + 8 * i])
            if pid == 3 and eid == 1:
                sub = cm + off
        assert sub is not None and struct.unpack(">H", data[sub:sub + 2])[0] == 4
        seg2 = struct.unpack(">H", data[sub + 6:sub + 8])[0]
        seg = seg2 // 2
        ends = struct.unpack(f">{seg}H", data[sub + 14:sub + 14 + seg2])
        starts = struct.unpack(f">{seg}H", data[sub + 16 + seg2:sub + 16 + 2 * seg2])
        deltas = struct.unpack(f">{seg}h", data[sub + 16 + 2 * seg2:sub + 16 + 3 * seg2])
        rpos = sub + 16 + 3 * seg2
        roffs = struct.unpack(f">{seg}H", data[rpos:rpos + seg2])
        self.data, self.ends, self.starts, self.deltas, self.rpos, self.roffs = data, ends, starts, deltas, rpos, roffs

    def glyph(self, ch):
        c = ord(ch)
        for k in range(len(self.ends)):
            if self.starts[k] <= c <= self.ends[k]:
                if self.roffs[k] == 0:
                    return (c + self.deltas[k]) & 0xFFFF
                addr = self.rpos + 2 * k + self.roffs[k] + 2 * (c - self.starts[k])
                g = struct.unpack(">H", self.data[addr:addr + 2])[0]
                return (g + self.deltas[k]) & 0xFFFF if g else 0
        return 0

    def width(self, text, size):
        total = 0
        for ch in text:
            g = self.glyph(ch)
            if g == 0 and ch != " ":
                raise ValueError(f"character {ch!r} is not in the font")
            total += self.adv[min(g, len(self.adv) - 1)]
        return total * size / self.upem


@functools.lru_cache(maxsize=None)
def _font(bold=False):
    return _Font(FONT_DIR / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"))


@functools.lru_cache(maxsize=None)
def _arrow_font():
    return _Font(FONT_DIR / "DejaVuSans.ttf")


ARROW = "←"   # drawn with DejaVu Sans: the Liberation Sans arrow is too small to read comfortably


def text_width(text, size=FS, bold=False):
    plain = text.replace(ARROW, "")
    return _font(bold).width(plain, size) + text.count(ARROW) * _arrow_font().width(ARROW, size)


def _wrap(text, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            trial = (cur + " " + w).strip()
            if cur and text_width(trial) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ program AST
@dataclass
class Stmt:
    label: str = field(default=None, kw_only=True)   # badge letter drawn next to the symbol
    blank: bool = field(default=False, kw_only=True)  # draw "?" instead of the text (fill-in questions)
    shape: str = field(default=None, kw_only=True)    # override the symbol (to draw deliberate mistakes)


@dataclass
class Read(Stmt):
    names: str

    def text(self):
        return f"READ {self.names}"

    def lines(self, ind):
        return [ind + self.text()]


@dataclass
class Print(Stmt):
    what: str

    def text(self):
        return f"PRINT {self.what}"

    def lines(self, ind):
        return [ind + self.text()]


@dataclass
class Assign(Stmt):
    var: str
    expr: str

    def text(self):
        return f"{self.var} ← {self.expr}"

    def lines(self, ind):
        return [ind + self.text()]


@dataclass
class If(Stmt):
    cond: str
    then: list
    orelse: list = None
    yes_no: tuple = ("Yes", "No")

    def lines(self, ind):
        out = [f"{ind}IF {self.cond} THEN"]
        for s in self.then:
            out += s.lines(ind + "  ")
        if self.orelse:
            out.append(f"{ind}ELSE")
            for s in self.orelse:
                out += s.lines(ind + "  ")
        out.append(f"{ind}END IF")
        return out


@dataclass
class Chain(Stmt):
    branches: list            # [(cond, [stmts]), ...]
    orelse: list = None

    def lines(self, ind):
        out = []
        for i, (cond, body) in enumerate(self.branches):
            out.append(f"{ind}{'IF' if i == 0 else 'ELSE IF'} {cond} THEN")
            for s in body:
                out += s.lines(ind + "  ")
        if self.orelse:
            out.append(f"{ind}ELSE")
            for s in self.orelse:
                out += s.lines(ind + "  ")
        out.append(f"{ind}END IF")
        return out


@dataclass
class While(Stmt):
    cond: str
    body: list

    def lines(self, ind):
        out = [f"{ind}WHILE {self.cond} DO"]
        for s in self.body:
            out += s.lines(ind + "  ")
        out.append(f"{ind}END WHILE")
        return out


@dataclass
class DoWhile(Stmt):
    body: list
    cond: str

    def lines(self, ind):
        out = [f"{ind}DO"]
        for s in self.body:
            out += s.lines(ind + "  ")
        out.append(f"{ind}WHILE {self.cond}")
        return out


# ------------------------------------------------------------------ SVG drawing helpers
class _Canvas:
    def __init__(self):
        self.shapes, self.lines, self.top = [], [], []

    def path(self, pts, arrow=False):
        d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        self.lines.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{STROKE_W}" '
                          f'stroke-linejoin="round"/>')
        if arrow:
            self.arrowhead(pts[-2], pts[-1])

    def arrowhead(self, p0, p1, length=9.0, half=4.6):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        n = (dx * dx + dy * dy) ** 0.5 or 1.0
        ux, uy = dx / n, dy / n
        bx, by = x1 - ux * length, y1 - uy * length
        pts = [(x1, y1), (bx - uy * half, by + ux * half), (bx + uy * half, by - ux * half)]
        self.top.append('<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
                        + f'" fill="{INK}"/>')

    def dot(self, x, y, r=3.2):
        self.top.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{INK}"/>')

    def text(self, x, y, s, size=FS, anchor="middle", bold=False, halo=False, color=INK):
        weight = ' font-weight="bold"' if bold else ""
        halo_attr = (f' stroke="#FFFFFF" stroke-width="4" stroke-linejoin="round" paint-order="stroke"'
                     if halo else "")
        body = html.escape(s).replace(ARROW, f'<tspan font-family="DejaVu Sans">{ARROW}</tspan>')
        self.top.append(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY}" font-size="{size}" '
                        f'text-anchor="{anchor}" fill="{color}"{weight}{halo_attr}>{body}</text>')

    def text_block(self, cx, cy, lines, size=FS):
        n = len(lines)
        for i, line in enumerate(lines):
            y = cy + (i - (n - 1) / 2) * LINE_H + size * 0.35
            self.text(cx, y, line, size)

    def badge(self, x, y, letter):
        self.top.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{INK}"/>')
        self.text(x, y + 4.6, letter, size=13, bold=True, color="#FFFFFF")


# ------------------------------------------------------------------ layout blocks
class _Block:
    """A laid-out piece of flowchart. Coordinates are relative to the block's axis (x = 0) and top (y = 0).
    Entry is (0, 0); exit is (0, h). left/right are the extents on either side of the axis."""
    left = right = h = 0
    arrow_in = True

    def draw(self, cv, x, y):
        raise NotImplementedError


class _Symbol(_Block):
    MAXW = 230

    def __init__(self, kind, text, label=None):
        self.kind, self.label = kind, label
        self.lines_ = _wrap(text, self.MAXW)
        tw = max(text_width(s) for s in self.lines_)
        th = len(self.lines_) * LINE_H
        if kind == "decision":
            self.b = max(th / 2 + tw / 4 + 9, 30)
            self.a = max(2 * self.b, tw / 2 + 2 * th / 2 + 18)
            self.w2, self.h = self.a, 2 * self.b
        else:
            self.h = max(th + 18, 40)
            w = max(tw + 34, 96)
            if kind == "io":
                w += 24
            if kind == "terminal":
                w = max(w, 108)
            self.w2 = w / 2
        self.left = self.right = self.w2
        if label:
            self.right = self.w2 + 16

    def draw(self, cv, x, y):
        k, w2, h = self.kind, self.w2, self.h
        style = f'fill="{FILL[k]}" stroke="{INK}" stroke-width="{STROKE_W}"'
        if k == "terminal":
            cv.shapes.append(f'<rect x="{x - w2:.1f}" y="{y:.1f}" width="{2 * w2:.1f}" height="{h:.1f}" '
                             f'rx="{h / 2:.1f}" ry="{h / 2:.1f}" {style}/>')
        elif k == "process":
            cv.shapes.append(f'<rect x="{x - w2:.1f}" y="{y:.1f}" width="{2 * w2:.1f}" height="{h:.1f}" '
                             f'rx="3" ry="3" {style}/>')
        elif k == "io":
            s = 12
            pts = [(x - w2 + s, y), (x + w2, y), (x + w2 - s, y + h), (x - w2, y + h)]
            cv.shapes.append('<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
                             + f'" {style}/>')
        elif k == "decision":
            pts = [(x, y), (x + w2, y + h / 2), (x, y + h), (x - w2, y + h / 2)]
            cv.shapes.append('<polygon points="' + " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
                             + f'" {style}/>')
        cv.text_block(x, y + h / 2, self.lines_)
        if self.label:   # top-right corner: nothing else is ever drawn there
            if k == "decision":
                ex, ey = w2, h / 2                  # outward normal of the upper-right edge
                n = (ex * ex + ey * ey) ** 0.5
                cv.badge(x + w2 / 2 + 14 * ey / n, y + h / 4 - 14 * ex / n, self.label)
            else:
                cv.badge(x + w2 + 2, y - 1, self.label)


class _Seq(_Block):
    def __init__(self, blocks):
        self.blocks = blocks
        self.left = max(b.left for b in blocks)
        self.right = max(b.right for b in blocks)
        self.h = sum(b.h for b in blocks) + GAP * (len(blocks) - 1)
        self.arrow_in = blocks[0].arrow_in

    def draw(self, cv, x, y):
        for i, b in enumerate(self.blocks):
            if i:
                cv.path([(x, y - GAP), (x, y)], arrow=b.arrow_in)
            b.draw(cv, x, y)
            y += b.h + GAP


class _IfElse(_Block):
    """Decision on the axis; Yes branch in a right column, No branch in a left column; merge below."""

    def __init__(self, dec, yes, no, yes_no):
        self.dec, self.yes, self.no, self.yes_no = dec, yes, no, yes_no
        self.xr = max(dec.a + 16, yes.left + SIDE_GAP / 2)
        self.xl = max(dec.a + 16, no.right + SIDE_GAP / 2)
        self.ytop_branch = dec.h / 2 + GAP
        bottom = self.ytop_branch + max(yes.h, no.h)
        self.ymerge = bottom + 22
        self.h = self.ymerge
        self.right = max(dec.right, self.xr + yes.right)
        self.left = max(dec.left, self.xl + no.left)

    def draw(self, cv, x, y):
        d = self.dec
        d.draw(cv, x, y)
        vy = y + d.h / 2
        xr, xl = x + self.xr, x - self.xl
        top = y + self.ytop_branch
        cv.path([(x + d.a, vy), (xr, vy), (xr, top)], arrow=self.yes.arrow_in)
        cv.path([(x - d.a, vy), (xl, vy), (xl, top)], arrow=self.no.arrow_in)
        cv.text(x + d.a + 6, vy - 7, self.yes_no[0], size=LABEL_FS, anchor="start", halo=True)
        cv.text(x - d.a - 6, vy - 7, self.yes_no[1], size=LABEL_FS, anchor="end", halo=True)
        self.yes.draw(cv, xr, top)
        self.no.draw(cv, xl, top)
        ym = y + self.ymerge
        cv.path([(xr, top + self.yes.h), (xr, ym), (x, ym)])
        cv.path([(xl, top + self.no.h), (xl, ym), (x, ym)])
        cv.dot(x, ym)


class _IfThen(_Block):
    """Decision on the axis; Yes branch to a right column; No goes straight down; merge below."""

    def __init__(self, dec, yes, yes_no):
        self.dec, self.yes, self.yes_no = dec, yes, yes_no
        self.xr = max(dec.a + 16, yes.left + SIDE_GAP)
        self.ytop_branch = dec.h / 2 + GAP
        self.ymerge = self.ytop_branch + yes.h + 22
        self.h = self.ymerge
        self.right = max(dec.right, self.xr + yes.right)
        self.left = dec.left

    def draw(self, cv, x, y):
        d = self.dec
        d.draw(cv, x, y)
        vy = y + d.h / 2
        xr = x + self.xr
        top = y + self.ytop_branch
        cv.path([(x + d.a, vy), (xr, vy), (xr, top)], arrow=self.yes.arrow_in)
        cv.text(x + d.a + 6, vy - 7, self.yes_no[0], size=LABEL_FS, anchor="start", halo=True)
        self.yes.draw(cv, xr, top)
        ym = y + self.ymerge
        cv.path([(x, y + d.h), (x, ym)])
        cv.text(x + 7, y + d.h + 15, self.yes_no[1], size=LABEL_FS, anchor="start", halo=True)
        cv.path([(xr, top + self.yes.h), (xr, ym), (x, ym)])
        cv.dot(x, ym)


class _Chain(_Block):
    """IF / ELSE IF / ELSE cascade: decisions on the axis, Yes blocks in a right column, a return rail."""

    def __init__(self, decs, blocks, orelse):
        self.decs, self.blocks, self.orelse = decs, blocks, orelse
        maxa = max(d.a for d in decs)
        clear = max(maxa + 12, (orelse.right + SIDE_GAP) if orelse else 0, SIDE_GAP)
        self.xr = max(b.left for b in blocks) + clear
        self.xrail = self.xr + max(b.right for b in blocks) + SIDE_GAP / 2 + 6
        ys, y = [], 0.0
        for i, (d, b) in enumerate(zip(decs, blocks)):
            ys.append(y)
            bexit = y + d.h / 2 + GAP + b.h + 12
            if i + 1 < len(decs):
                nd = decs[i + 1]
                y = max(y + d.h + GAP, bexit + 16 - nd.h / 2)
        self.dec_y = ys
        last = decs[-1]
        self.else_top = ys[-1] + last.h + GAP
        else_bottom = self.else_top + (orelse.h if orelse else 0)
        last_block_exit = ys[-1] + last.h / 2 + GAP + blocks[-1].h + 12
        self.ymerge = max(else_bottom, last_block_exit) + 24
        self.h = self.ymerge
        self.left = max([d.left for d in decs] + ([orelse.left] if orelse else []))
        self.right = self.xrail + 8

    def draw(self, cv, x, y):
        xr, xrail = x + self.xr, x + self.xrail
        ym = y + self.ymerge
        joins = []
        for i, (d, b) in enumerate(zip(self.decs, self.blocks)):
            dy = y + self.dec_y[i]
            if i:
                prev = self.decs[i - 1]
                py = y + self.dec_y[i - 1] + prev.h
                cv.path([(x, py), (x, dy)], arrow=True)
                cv.text(x + 7, py + 15, "No", size=LABEL_FS, anchor="start", halo=True)
            d.draw(cv, x, dy)
            vy = dy + d.h / 2
            top = vy + GAP
            cv.path([(x + d.a, vy), (xr, vy), (xr, top)], arrow=b.arrow_in)
            cv.text(x + d.a + 6, vy - 7, "Yes", size=LABEL_FS, anchor="start", halo=True)
            b.draw(cv, xr, top)
            ey = top + b.h + 12
            cv.path([(xr, top + b.h), (xr, ey), (xrail, ey)])
            joins.append(ey)
        last = self.decs[-1]
        ly = y + self.dec_y[-1] + last.h
        cv.text(x + 7, ly + 15, "No", size=LABEL_FS, anchor="start", halo=True)
        if self.orelse:
            et = y + self.else_top
            cv.path([(x, ly), (x, et)], arrow=self.orelse.arrow_in)
            self.orelse.draw(cv, x, et)
            cv.path([(x, et + self.orelse.h), (x, ym)])
        else:
            cv.path([(x, ly), (x, ym)])
        cv.path([(xrail, joins[0]), (xrail, ym), (x, ym)])
        for j in joins[1:]:
            cv.dot(xrail, j)
        cv.dot(x, ym)


class _Loop(_Block):
    """WHILE: junction on top, decision, Yes down into the body, back edge on the left, No exit on the right."""
    arrow_in = False

    def __init__(self, dec, body, yes_no):
        self.dec, self.body, self.yes_no = dec, body, yes_no
        self.jgap = 22
        self.body_top = self.jgap + dec.h + GAP
        self.back_y = self.body_top + body.h + 16
        self.exit_y = self.back_y + 20
        self.h = self.exit_y
        self.xleft = max(dec.a, body.left) + SIDE_GAP
        self.xright = max(dec.a, body.right) + SIDE_GAP
        self.left = self.xleft + 4
        self.right = self.xright + 4

    def draw(self, cv, x, y):
        d = self.dec
        cv.path([(x, y), (x, y + self.jgap)], arrow=True)
        d.draw(cv, x, y + self.jgap)
        vy = y + self.jgap + d.h / 2
        bt = y + self.body_top
        cv.path([(x, y + self.jgap + d.h), (x, bt)], arrow=self.body.arrow_in)
        cv.text(x + 7, y + self.jgap + d.h + 15, self.yes_no[0], size=LABEL_FS, anchor="start", halo=True)
        self.body.draw(cv, x, bt)
        by = y + self.back_y
        xl = x - self.xleft
        cv.path([(x, bt + self.body.h), (x, by), (xl, by), (xl, y), (x, y)], arrow=True)
        cv.dot(x, y)
        xr = x + self.xright
        ey = y + self.exit_y
        cv.path([(x + d.a, vy), (xr, vy), (xr, ey), (x, ey)])
        cv.text(x + d.a + 6, vy - 7, self.yes_no[1], size=LABEL_FS, anchor="start", halo=True)
        cv.dot(x, ey)


class _DoLoop(_Block):
    """DO ... WHILE: junction on top, body, decision below; Yes goes back up on the left, No continues down."""
    arrow_in = False

    def __init__(self, dec, body, yes_no):
        self.dec, self.body, self.yes_no = dec, body, yes_no
        self.jgap = 22
        self.dec_top = self.jgap + body.h + GAP
        self.h = self.dec_top + dec.h
        self.xleft = max(dec.a, body.left) + SIDE_GAP
        self.left = self.xleft + 4
        self.right = max(dec.right, body.right)

    def draw(self, cv, x, y):
        d = self.dec
        cv.path([(x, y), (x, y + self.jgap)], arrow=self.body.arrow_in)
        self.body.draw(cv, x, y + self.jgap)
        dt = y + self.dec_top
        cv.path([(x, y + self.jgap + self.body.h), (x, dt)], arrow=True)
        d.draw(cv, x, dt)
        vy = dt + d.h / 2
        xl = x - self.xleft
        cv.path([(x - d.a, vy), (xl, vy), (xl, y), (x, y)], arrow=True)
        cv.dot(x, y)
        cv.text(x - d.a - 6, vy - 7, self.yes_no[0], size=LABEL_FS, anchor="end", halo=True)
        cv.text(x + 7, dt + d.h + 15, self.yes_no[1], size=LABEL_FS, anchor="start", halo=True)


def _symbol_for(s):
    text = "?" if s.blank else s.text()
    kind = s.shape or ("io" if isinstance(s, (Read, Print)) else "process")
    return _Symbol(kind, text, s.label)


def _layout(stmts):
    blocks = []
    for s in stmts:
        if isinstance(s, (Read, Print, Assign)):
            blocks.append(_symbol_for(s))
        elif isinstance(s, If):
            dec = _Symbol(s.shape or "decision", "?" if s.blank else s.cond + "?", s.label)
            yes = _layout(s.then)
            if s.orelse:
                blocks.append(_IfElse(dec, yes, _layout(s.orelse), s.yes_no))
            else:
                blocks.append(_IfThen(dec, yes, s.yes_no))
        elif isinstance(s, Chain):
            decs = [_Symbol("decision", c + "?") for c, _ in s.branches]
            blocks.append(_Chain(decs, [_layout(b) for _, b in s.branches],
                                 _layout(s.orelse) if s.orelse else None))
        elif isinstance(s, DoWhile):
            dec = _Symbol(s.shape or "decision", "?" if s.blank else s.cond + "?", s.label)
            blocks.append(_DoLoop(dec, _layout(s.body), ("Yes", "No")))
        elif isinstance(s, While):
            dec = _Symbol("decision", "?" if s.blank else s.cond + "?", s.label)
            blocks.append(_Loop(dec, _layout(s.body), ("Yes", "No")))
        else:
            raise TypeError(s)
    return _Seq(blocks)


# ------------------------------------------------------------------ public API
class Flowchart:
    def __init__(self, body, start="Start", end="End", margin=18):
        self.body, self.start, self.end, self.margin = body, start, end, margin

    def pseudocode(self):
        lines = ["BEGIN"]
        for s in self.body:
            lines += s.lines("  ")
        return "\n".join(lines + ["END"])

    def svg(self):
        parts = []
        if self.start:
            parts.append(_Symbol("terminal", self.start))
        parts.append(_layout(self.body))
        if self.end:
            parts.append(_Symbol("terminal", self.end))
        root = _Seq(parts)
        m = self.margin
        stub_in = 0 if self.start else 24      # fragments get short in/out arrows
        stub_out = 0 if self.end else 24
        w = root.left + root.right + 2 * m
        h = root.h + 2 * m + stub_in + stub_out
        cv = _Canvas()
        x0, y0 = root.left + m, m + stub_in
        if stub_in:
            cv.path([(x0, m), (x0, y0)], arrow=root.arrow_in)
        root.draw(cv, x0, y0)
        if stub_out:
            cv.path([(x0, y0 + root.h), (x0, y0 + root.h + stub_out)], arrow=True)
        return _svg_doc(w, h, cv)

    def png(self, zoom=2):
        return svg_to_png(self.svg(), zoom)


def _svg_doc(w, h, cv):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" '
            f'viewBox="0 0 {w:.1f} {h:.1f}">'
            f'<rect x="0" y="0" width="{w:.1f}" height="{h:.1f}" fill="#FFFFFF"/>'
            + "".join(cv.lines) + "".join(cv.shapes) + "".join(cv.top) + "</svg>")


def svg_to_png(svg, zoom=2):
    with tempfile.TemporaryDirectory() as d:
        src, out = pathlib.Path(d) / "in.svg", pathlib.Path(d) / "out.png"
        src.write_text(svg, encoding="utf-8")
        subprocess.run([RESVG, "--skip-system-fonts", "--use-fonts-dir", str(FONT_DIR),
                        "--font-family", "Liberation Sans", "--sans-serif-family", "Liberation Sans",
                        "--zoom", str(zoom), str(src), str(out)], check=True, capture_output=True)
        return out.read_bytes()


def svg_size(svg):
    import re
    m = re.search(r'width="(\d+)" height="(\d+)"', svg)
    return int(m.group(1)), int(m.group(2))


LEGEND = [("terminal", "Start / End", "Terminal: start or end"),
          ("io", "READ x", "Input / output"),
          ("process", "x ← x + 1", "Process: calculation"),
          ("decision", "x > 0?", "Decision: a Yes/No question"),
          ("flow", "", "Flow line: direction"),
          ("connector", "A", "Connector")]


def _draw_item(cv, kind, text, cx, cy):
    if kind == "flow":
        cv.path([(cx - 50, cy), (cx + 50, cy)], arrow=True)
    elif kind == "connector":
        cv.shapes.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="17" fill="#FFFFFF" '
                         f'stroke="{INK}" stroke-width="{STROKE_W}"/>')
        if text:
            cv.text(cx, cy + 5, text)
    else:
        sym = _Symbol(kind, text if text else " ")
        if not text:
            sym.lines_ = [""]
        sym.draw(cv, cx, cy - sym.h / 2)


def legend(cols=3):
    """The symbol sheet as a grid."""
    cellw, cellh = 220.0, 118.0
    rows = (len(LEGEND) + cols - 1) // cols
    cv = _Canvas()
    for i, (kind, text, cap) in enumerate(LEGEND):
        r, cidx = divmod(i, cols)
        cx = 14 + cellw * cidx + cellw / 2
        cy = 14 + cellh * r + 40
        _draw_item(cv, kind, text, cx, cy)
        cv.text(cx, cy + 58, cap, size=13)
    return _svg_doc(cols * cellw + 28, rows * cellh + 20, cv)


def symbol_svg(kind, text=""):
    """One symbol on its own (for symbol-identification questions). Empty text gives a plain shape."""
    cv = _Canvas()
    w, h = 170.0, 92.0
    _draw_item(cv, kind, text, w / 2, h / 2)
    return _svg_doc(w, h, cv)
