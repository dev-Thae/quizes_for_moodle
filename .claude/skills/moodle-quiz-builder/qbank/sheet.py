"""Contact sheet for visual review: qb sheet <images_dir> <out.png> [name_prefix ...]

Puts the PNG images (with their SVG sizes) into one picture, labeled with their names, so many flowcharts
can be inspected at once (the Read tool shows PNG files).
"""
import base64
import pathlib
import re
import sys

from .flow import FONT_DIR, svg_to_png


def sheet(img_dir, names, cols=4, cell=420):
    parts, x, y, rowh = [], 10, 10, 0
    for i, n in enumerate(names):
        svg = (img_dir / f"{n}.svg").read_text(encoding="utf-8")
        w, h = map(int, re.search(r'width="(\d+)" height="(\d+)"', svg).groups())
        scale = min(1.0, (cell - 20) / w)
        if i and i % cols == 0:
            x, y, rowh = 10, y + rowh + 30, 0
        data = base64.b64encode((img_dir / f"{n}.png").read_bytes()).decode()
        parts.append(f'<text x="{x}" y="{y + 12}" font-family="Liberation Sans" font-size="13">{n}</text>'
                     f'<image x="{x}" y="{y + 18}" width="{w * scale:.0f}" height="{h * scale:.0f}" '
                     f'href="data:image/png;base64,{data}"/>')
        x += cell
        rowh = max(rowh, h * scale + 18)
    width, height = cols * cell + 20, y + rowh + 20
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}">'
           f'<rect width="100%" height="100%" fill="#FFFFFF"/>' + "".join(parts) + "</svg>")
    return svg_to_png(doc, zoom=1)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    img_dir, out = pathlib.Path(argv[0]), pathlib.Path(argv[1])
    prefixes = argv[2:]
    names = sorted(p.stem for p in img_dir.glob("*.png")
                   if not prefixes or any(p.stem.startswith(pre) for pre in prefixes))
    out.write_bytes(sheet(img_dir, names))
    print(f"{len(names)} images -> {out} (fonts: {FONT_DIR})")


if __name__ == "__main__":
    main()
