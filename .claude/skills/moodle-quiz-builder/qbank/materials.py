"""Plain text from course materials, for planning questions: `qb extract FILE... [--out DIR]`.

  .pptx       slide text in presentation order: titles (#), bullets indented by level, tables as | rows |,
              a count of the pictures on each slide, and the speaker notes
  .docx       paragraphs in order, headings as #, list items as -, tables as | rows |
  .pdf        through pdftotext (poppler-utils) when it is installed, with page markers
  .txt, .md   as they are

Standard library only. Pictures are not extracted: when a slide's content is in a picture, look at the file
itself (or a PDF/PNG export of it). Old binary .ppt/.doc files and OpenDocument files must be converted first,
e.g. `soffice --headless --convert-to pptx slides.ppt`.
"""
import pathlib
import posixpath
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def _q(prefix, tag):
    return f"{{{NS[prefix]}}}{tag}"


TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".csv", ".tex", ".html", ".htm"}
CONVERT_FIRST = {".ppt", ".doc", ".odp", ".odt", ".key", ".pages", ".rtf"}


# ------------------------------------------------------------------------------------------- packages
def _rels(z, part):
    """[(type, target part)] of one part of an Office package (external links skipped)."""
    folder, name = posixpath.split(part)
    rels_path = posixpath.join(folder, "_rels", name + ".rels")
    if rels_path not in z.namelist():
        return []
    out = []
    for rel in ET.fromstring(z.read(rels_path)).findall("rel:Relationship", NS):
        if rel.get("TargetMode") == "External":
            continue
        target = rel.get("Target", "")
        path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(folder, target))
        out.append((rel.get("Type", ""), rel.get("Id"), path))
    return out


# ----------------------------------------------------------------------------------------------- pptx
def _a_par(par):
    """Text of one DrawingML paragraph, indented by its list level (a line break inside it becomes a space)."""
    parts = []
    for el in par.iter():
        if el.tag == _q("a", "t"):
            parts.append(el.text or "")
        elif el.tag == _q("a", "br"):
            parts.append(" ")
    text = " ".join("".join(parts).split(" ")).strip()
    if not text:
        return ""
    ppr = par.find("a:pPr", NS)
    level = int(ppr.get("lvl", "0")) if ppr is not None else 0
    return "  " * level + text


def _a_lines(node):
    """Lines of text in reading order below a node: paragraphs, and tables as | cell | cell | rows."""
    lines = []
    if node.tag == _q("a", "tbl"):
        for tr in node.iter(_q("a", "tr")):
            cells = [" ".join(filter(None, (_a_par(p).strip() for p in tc.iter(_q("a", "p")))))
                     for tc in tr.findall("a:tc", NS)]
            lines.append("| " + " | ".join(cells) + " |")
        return lines
    if node.tag == _q("a", "p"):
        text = _a_par(node)
        return [text] if text else []
    if node.tag == _q("p", "sp"):
        ph = node.find("p:nvSpPr/p:nvPr/p:ph", NS)
        kind = ph.get("type", "body") if ph is not None else ""
        if kind in ("sldNum", "dt", "ftr"):                       # slide number, date and footer boxes
            return []
        inner = [ln for child in node for ln in _a_lines(child)]
        if kind in ("title", "ctrTitle") and inner:
            return ["# " + " ".join(ln.strip() for ln in inner)]
        return inner
    for child in node:
        lines += _a_lines(child)
    return lines


def pptx_text(path):
    with zipfile.ZipFile(path) as z:
        pres = "ppt/presentation.xml"
        targets = {rid: target for _, rid, target in _rels(z, pres)}
        order = [targets[s.get(_q("r", "id"))]
                 for s in ET.fromstring(z.read(pres)).findall("p:sldIdLst/p:sldId", NS)]
        out = []
        for n, slide in enumerate(order, 1):
            root = ET.fromstring(z.read(slide))
            hidden = " (hidden slide)" if root.get("show") == "0" else ""
            out.append(f"=== Slide {n}{hidden} ===")
            tree = root.find("p:cSld/p:spTree", NS)
            out += _a_lines(tree) if tree is not None else []
            pictures = len(root.findall(".//p:pic", NS))
            if pictures:
                out.append(f"[{pictures} picture{'s' if pictures > 1 else ''} on this slide]")
            for rtype, _, target in _rels(z, slide):
                if rtype.endswith("/notesSlide") and target in z.namelist():
                    notes = []
                    for sp in ET.fromstring(z.read(target)).iter(_q("p", "sp")):
                        ph = sp.find("p:nvSpPr/p:nvPr/p:ph", NS)
                        if ph is not None and ph.get("type") == "body":
                            notes += [ln for child in sp for ln in _a_lines(child)]
                    if notes:
                        out.append("Notes: " + " / ".join(ln.strip() for ln in notes))
            out.append("")
        return "\n".join(out)


# ----------------------------------------------------------------------------------------------- docx
def _w_par(par):
    parts = []
    for el in par.iter():
        if el.tag == _q("w", "t"):
            parts.append(el.text or "")
        elif el.tag == _q("w", "tab"):
            parts.append("\t")
        elif el.tag in (_q("w", "br"), _q("w", "cr")):
            parts.append("\n")
    text = "".join(parts).strip()
    if not text:
        return ""
    ppr = par.find("w:pPr", NS)
    style = ppr.find("w:pStyle", NS) if ppr is not None else None
    name = (style.get(_q("w", "val")) or "") if style is not None else ""
    if name.lower() == "title":
        return "# " + text
    if name.lower().startswith("heading") and name[7:].isdigit():
        return "#" * min(int(name[7:]) + 1, 6) + " " + text
    if ppr is not None and ppr.find("w:numPr", NS) is not None:
        ilvl = ppr.find("w:numPr/w:ilvl", NS)
        level = int(ilvl.get(_q("w", "val"), "0")) if ilvl is not None else 0
        return "  " * level + "- " + text
    return text


def _w_lines(node):
    if node.tag == _q("w", "p"):
        text = _w_par(node)
        return [text] if text else []
    if node.tag == _q("w", "tbl"):
        rows = []
        for tr in node.findall("w:tr", NS):
            cells = [" ".join(filter(None, (_w_par(p) for p in tc.iter(_q("w", "p")))))
                     for tc in tr.findall("w:tc", NS)]
            rows.append("| " + " | ".join(c.replace("\n", " ") for c in cells) + " |")
        return rows
    return [ln for child in node for ln in _w_lines(child)]       # w:body, w:sdt, w:sdtContent, ...


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        body = ET.fromstring(z.read("word/document.xml")).find("w:body", NS)
        return "\n".join(_w_lines(body)) + "\n"


# ------------------------------------------------------------------------------------------------ pdf
def pdf_text(path):
    tool = shutil.which("pdftotext")
    if not tool:
        raise RuntimeError("pdftotext is not installed (package poppler-utils): read the PDF with your own file "
                           "tool instead, or install poppler-utils")
    r = subprocess.run([tool, "-layout", str(path), "-"], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"pdftotext failed: {r.stderr.strip()}")
    pages = r.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return "\n".join(f"=== Page {n} ===\n{page.rstrip()}\n" for n, page in enumerate(pages, 1))


# ------------------------------------------------------------------------------------------------ cli
def extract(path):
    path = pathlib.Path(path)
    suffix = path.suffix.lower()
    if suffix == ".pptx":
        return pptx_text(path)
    if suffix == ".docx":
        return docx_text(path)
    if suffix == ".pdf":
        return pdf_text(path)
    if suffix in TEXT_SUFFIXES:
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix in CONVERT_FIRST:
        raise RuntimeError(f"convert {suffix} to .pptx, .docx or .pdf first, e.g. "
                           f"soffice --headless --convert-to {'pptx' if suffix in ('.ppt', '.odp', '.key') else 'docx'} "
                           f"'{path.name}'")
    raise RuntimeError(f"unsupported file type {suffix or '(none)'}: use .pptx, .docx, .pdf, .txt or .md")


def main(files, out_dir=None):
    failed = False
    if out_dir:
        out_dir = pathlib.Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
    for f in files:
        try:
            text = extract(f)
        except (RuntimeError, OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as e:
            failed = True
            print(f"error: {f}: {e}", file=sys.stderr)
            continue
        if out_dir:
            target = out_dir / (pathlib.Path(f).stem + ".txt")
            target.write_text(text, encoding="utf-8")
            print(f"{f} -> {target} ({len(text.split())} words)")
        else:
            print(f"##### {f}\n{text}")
    return 1 if failed else 0
