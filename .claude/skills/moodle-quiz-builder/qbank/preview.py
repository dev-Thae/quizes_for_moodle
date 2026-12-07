"""Readable text preview of generated files, used for the content review: qb preview <xml files...>"""
import html
import re
import sys
import xml.etree.ElementTree as ET

from . import cloze as clz


def plain(s):
    s = re.sub(r'<img\b[^>]*alt="([^"]*)"[^>]*>', lambda m: f"[image: {m.group(1)}]", s or "")
    s = re.sub(r"<pre><code>(.*?)</code></pre>",
               lambda m: "\n" + "\n".join("      | " + line for line in m.group(1).split("\n")) + "\n",
               s, flags=re.S)
    s = re.sub(r"</p>|<br\s*/?>|</li>|</tr>", "\n", s)
    s = re.sub(r"</?[A-Za-z][^>]*>", "", s)
    return html.unescape(s).strip()


def _t(el, path):
    node = el.find(path)
    return "" if node is None or node.text is None else node.text


def preview(path):
    root = ET.parse(path).getroot()
    out = [f"\n######## {path}"]
    for q in root.findall("question")[1:]:
        t, name = q.get("type"), _t(q, "name/text")
        tags = [x.text for x in q.findall("tags/tag/text")]
        qt = _t(q, "questiontext/text")
        out.append(f"\n=== {name} [{t}] tags={tags}")
        if t == "cloze":
            rest, subs = clz.parse(qt)
            out.append(plain(rest))
            for i, s in enumerate(subs, 1):
                out.append(f"   {{#{i}}} {s['kind']}:")
                for a in s["alts"]:
                    out.append(f"      {'✔' if a['fraction'] == 1 else '✘'} {a['answer']!s:22} → {plain(a['feedback'])}")
        else:
            out.append(plain(qt))
            if t in ("ddwtos", "gapselect"):
                choices = [_t(b, "text") + f" (g{_t(b, 'group')})"
                           for b in q.findall("dragbox") + q.findall("selectoption")]
                for n in re.findall(r"\[\[(\d+)\]\]", qt):
                    out.append(f"   [[{n}]] = {choices[int(n) - 1]}")
                out.append("   CHOICES: " + " | ".join(choices))
                out.append("   [wrong feedback] " + plain(_t(q, "incorrectfeedback/text")))
            for a in (q.findall("answer") if t != "coderunner" else []):
                fr = a.get("fraction")
                tol = a.find("tolerance")
                tol = f" ±{tol.text}" if tol is not None else ""
                out.append(f"   {'✔' if fr == '100' else '✘'} {plain(_t(a, 'text'))}{tol}\n"
                           f"        → {plain(_t(a, 'feedback/text'))}")
            for s in q.findall("subquestion"):
                out.append(f"   ⇄ {plain(_t(s, 'text')) or '(distractor)'}  ==>  {_t(s, 'answer/text')}")
            if t == "coderunner":
                out.append(f"   TYPE: {_t(q, 'coderunnertype')}  sandbox params: {_t(q, 'sandboxparams') or '-'}")
                out.append("   ANSWER:\n" + "\n".join("      : " + line for line in _t(q, "answer").splitlines()))
                for tc in q.findall("testcases/testcase"):
                    stdin = _t(tc, "stdin/text").replace("\n", "⏎")
                    exp = _t(tc, "expected/text").replace("\n", "⏎")
                    code = _t(tc, "testcode/text")
                    if code:
                        out.append("   TESTCODE:\n" + "\n".join("      ; " + line for line in code.splitlines()))
                    out.append(f"   TEST ex={tc.get('useasexample')} {_t(tc, 'display/text'):4} "
                               f"in=[{stdin}] out=[{exp}]")
            for tag in ("correctfeedback", "partiallycorrectfeedback"):
                text = _t(q, tag + "/text")
                if text and t == "matching":
                    out.append(f"   [{tag}] {plain(text)}")
        out.append("   GF: " + plain(_t(q, "generalfeedback/text")))
    return "\n".join(out)


def main(argv=None):
    for f in (sys.argv[1:] if argv is None else argv):
        print(preview(f))


if __name__ == "__main__":
    main()
