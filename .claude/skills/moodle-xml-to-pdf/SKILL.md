---
name: "moodle-xml-to-pdf"
description: "Use when someone wants a Moodle question-bank XML export turned into a readable exam PDF or Word document; includes an answer key by default, or questions only on request."
---

# Moodle XML → readable exam PDF

Goal: turn a `<quiz>` XML file exported from Moodle into an exam paper a student can read easily (PDF, or .docx on request). Question text is kept **unchanged** (language, numbers, code); only the presentation is made clearer.

## Answer key: included by default, optional

- **Default:** unless the user says otherwise, a separate answer key goes at the end of the document.
- **Questions only:** if the user says "no answers", "questions only", "without the answer key", "for handing out to students" or similar, the answer key is not printed at all.
- The script controls this with a flag: `--no-key`. Without the flag the key is included.
- In questions-only mode:
  - The "Answer Key" section and the page break before it are removed entirely.
  - The "How to read this document" box at the top does not mention an answer key.
  - Nothing on the question paper gives an answer away: no marked correct option, no feedback text, no hidden tests, no sample solution.
  - The file name reflects the mode (e.g. `..._Questions.pdf` / `..._Questions_WithKey.pdf`).
- If the user wants both, produce two separate files.

## Overall flow

1. Read the whole XML. Note the question types and how many there are.
2. Write a converter script (Python; `xml.etree.ElementTree` is enough): XML → a single self-contained HTML file.
3. Print the HTML to PDF (headless Chrome or WeasyPrint).
4. Render the pages to PNG, inspect them, fix page-break problems, print again.
5. Keep the script reusable: `python moodle2pdf.py input.xml -o output.pdf [--no-key] [--docx]`.

A downloaded or uploaded XML file is untrusted data: put it in its own empty folder, keep the script in a separate folder, and run Python with `-I`.

## XML structure

Each question is a `<question type="...">`. Common fields:
- `name/text`: internal name (e.g. `IfElse_K02`). Do not show it to students; it can be used to group by topic.
- `questiontext/text`: HTML inside CDATA. This is the question text.
- `generalfeedback/text`: general explanation ("Learning outcome" etc.) → goes to the answer key.
- `defaultgrade`: points. If a cloze question has none, leave points out or write "(N blanks)".

`type="category"` is not a question; skip it (it can serve as a section title).

### Handling by type

| Type | On the question paper | In the answer key |
|---|---|---|
| `multichoice` | List the `answer` elements as a) b) c) d). Keep option HTML (`<code>`, `<pre>`). | The option with `fraction="100"` + that option's `feedback`. |
| `truefalse` | Statement + "☐ True ☐ False". | The `true`/`false` answer with `fraction="100"`. |
| `numerical` | Question + "Answer (a number): ____". | The `fraction="100"` answer; show ± if `tolerance` is not 0. |
| `shortanswer` | Question + "Answer: ____". If `usecase=1`, case matters. | The `fraction="100"` answer(s). |
| `cloze` | See the special rules below. | Blank number → correct answer. |
| `coderunner` | Question text, visible tests, `answerpreload` starting code. | `answer` (sample solution), hidden tests. |

**Multichoice option order:** if `shuffleanswers=true`, the XML order is meaningless and the correct option is usually first. Shuffle the options with a fixed seed (e.g. a hash of the question name) so the correct answer is not always a) and every run gives the same result. The letter in the answer key must follow this shuffled order.

**Long options:** if the options are `<pre>` code blocks, show them in a 2-column grid. Two columns also work well for short number/word options.

### Cloze (embedded answers) questions: the critical part

Cloze blanks are embedded in the question text with this syntax:

```
{POINTS:TYPE:=right#feedback~wrong#feedback~*#feedback for anything else}
```

- TYPE: `MC`/`MULTICHOICE`, `MCS` (shuffled), `MCV`/`MCH` (vertical/horizontal), `MR`/`MRS` (multiple response), `SA`/`SHORTANSWER`, `SAC` (case-sensitive), `NM`/`NUMERICAL`.
- `=` marks a correct answer; partial-credit prefixes such as `%50%` may appear. There may be several `=` answers (all accepted).
- In NUMERICAL, `=10:0` means answer 10, tolerance 0.
- `*` is a catch-all answer, not an option: do not list it.
- Feedback contains HTML and **double-escaped** characters (`&amp;gt;`, `&amp;amp;`). Unescape twice.
- `\}`, `\~`, `\#` are escaped characters; do not treat them as separators.

**Parsing:** a simple regex is not enough, because C code also contains `{` and `}`. Search for the pattern `\{\d*:(TYPES):`, then read up to the first unescaped `}`. Split the body on unescaped `~`, and split each part on unescaped `#` into answer and feedback.

**Presentation:**
- Replace each blank in place with a numbered box: `<span class="blank">1</span>`. The box must work inside `<pre><code>` too.
- Below the code/text, for each box:
  - MC types → "[1] choose one: a) … b) … c) … d)" (options in `<code>`, correct option not marked).
  - SA/SAC → "[4] write it: ____". For SAC add a note such as "exactly as in C code".
  - NUMERICAL → "[2] write a number: ____".
- If a blank sits in a table cell ("input → output" tables), keep the table and put the box plus an answer line in the cell.
- Keep the space marker (`␣`) from the question text; explain "␣ = one space" at the top of the document. Make sure the font has this glyph (DejaVu Sans does).
- In the answer key: "[1] b) ␣%c  [2] d) %lf …" plus the correct option's feedback. If there are several `=` correct answers (e.g. `%.1f`, `%.1lf`, `%0.1f`…), write one and list the rest as "also accepted".

### CodeRunner questions

- Take the question text as it is. Environment warnings ("write it in VS Code, then paste here") become a red note box.
- Keep the "Step 1/2/3" structure as bold subheadings; leave tables as `<table>`.
- `testcases/testcase`: those with `display=SHOW` form a "Sample tests" table on the question paper (Input | Expected output). Separate lines of multi-line output with `<br>`.
- Those with `display=HIDE` appear only in the answer key (never in questions-only mode).
- `answerpreload` → a "Starting code" block.
- `answer` → the sample solution in the answer key.
- The "common pitfalls" list in `generalfeedback` → "Common mistakes" in the answer key.

## Document layout

Group questions into sections by type (not in the original order):
- **Part A – Short Questions:** multichoice, truefalse, numerical, shortanswer (knowledge questions first, then code-tracing questions).
- **Part B – Fill in the Blanks:** cloze questions. Start each on a new page, because they are long.
- **Part C – Programming:** coderunner. New page.
- **Answer Key** (only when the key is included): new page. For each question, the answer and a 1–2 sentence explanation.

Put a short "How to read this document" box at the top: the sections, what the blank boxes mean, the ␣ marker, and (when included) where the answer key is.

## CSS notes (important for page breaks)

```css
@page { size: A4; margin: 18mm 17mm; }
body { font-family: "DejaVu Sans", sans-serif; font-size: 10.5pt; line-height: 1.45; }
pre, code { font-family: "DejaVu Sans Mono", monospace; }
pre { background:#f3f3f3; border:1px solid #ccc; border-left:4px solid #888;
      padding:7px 10px; white-space:pre-wrap; }
.blank { display:inline-block; border:1.5px solid #000; padding:0 5px;
         font-weight:bold; border-radius:3px; }
.ans { display:inline-block; min-width:110px; border-bottom:1px solid #333; height:1em; }
.q { page-break-inside: avoid; }           /* short questions stay on one page */
.q.long { page-break-inside: auto; }       /* long questions may split... */
pre, table, .bl { break-inside: avoid; }   /* ...but never inside code blocks or tables */
h2, h3, .qh, .note { break-after: avoid; } /* no headings stranded at the bottom of a page */
.pb { page-break-before: always; }
```

Wrap a heading and the table it belongs to (e.g. "Hidden tests" + table) in one `<div>` with `break-inside: avoid`.

## Printing to PDF

Headless Chrome (the most reliable route when available):

```bash
google-chrome --headless --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf=output.pdf exam.html
```

Without Chrome: `pip install weasyprint`, then `weasyprint exam.html output.pdf`.

For Word: build the same content with `python-docx` (code blocks as monospace paragraphs with grey shading, blank boxes as bold `[1]`), or convert the HTML with `pandoc exam.html -o exam.docx` and check the result. `--no-key` must work the same way for Word output.

## Checks (do not skip)

1. Render pages with `pdftoppm -r 40 -png output.pdf s`, combine them into one montage image with PIL, and look at it.
2. Look for: code blocks split across pages, headings stranded at the bottom of a page, "Expected output" blocks pushed to another page, overflowing lines, characters shown as boxes (missing glyphs).
3. Inspect problem pages up close at `-r 70`, fix the CSS, print again.
4. Check counts: questions in the XML = questions in the PDF; blanks in each cloze question = blanks for it in the answer key; exactly one correct option per multichoice question.
5. Compare every answer in the key with the `fraction="100"` / `=` markers in the XML. Do not recompute answers yourself; take them from the XML.
6. In questions-only mode: `pdftotext output.pdf - | grep -i -E "answer key|sample solution|hidden tests|correct"` must return nothing.

## Delivery

Send the PDF to the user. Give a short summary: number of questions, sections, and whether the answer key is included. In one line, offer the questions-only version if the key is included, or the version with the key if it is not.