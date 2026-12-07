# qbank API for topic modules

A topic module is `<course>/topics/<file>.py`. `qb build` loads `course.toml` first, then imports the module,
so the module can use every `qbank` function. Its asserts run at import time: a wrong answer key stops the
build before any file is written. The module must define `QUESTIONS`, a list of question dicts made by the
builders below. Topic modules may import helper modules placed in the course folder (it is on `sys.path`).

Start from a template (`qb add-topic` copies one): `templates/topics/concepts.py` (no code), `c.py`, `python.py`, `cpp.py`.
Complete working modules: `courses/sample/topics/*.py` in the project (concepts without code, C snippets
and a compile error, a flowchart image, Python, CodeRunner in both languages).

## Builders (`from qbank.core import ...`)

Every builder takes `name` (`<Prefix>_<code><NN>`, checked against course.toml), the question `text` (HTML),
`lo` (learning outcome, HTML inline; rendered as `<p><strong>Learning outcome:</strong> lo</p>`) and `expl` (the
explanation after it, HTML), plus `term=True` for terminology questions.

| builder | arguments | notes |
|---|---|---|
| `mc(name, text, options, lo, expl, term=False, shuffle=True)` | `options`: `[(answer_html, is_correct, feedback_html), ...]` | single answer; ≥3 options, exactly one correct. `shuffle=False` only when the order matters (e.g. options that are numbered lines). |
| `tf(name, text, answer, fb_true, fb_false, lo, expl, term=False)` | `answer`: bool | feedback for both choices |
| `sa(name, text, answers, lo, expl, usecase=False, term=False)` | `answers`: `[(text, percent, feedback), ...]` | first answer 100; last `("*", 0, fb)`; escape a literal `*` as `\*` |
| `num(name, text, answers, lo, expl, term=False)` | `answers`: `[(value_str, tolerance, percent, feedback), ...]` | first answer 100; last `("*", 0, 0, fb)`; values are plain numbers |
| `match(name, text, pairs, lo, expl, fb_correct, fb_wrong, distractors=(), term=False)` | `pairs`: `[(stem_html, choice_text), ...]` | ≥3 pairs; choices are plain text without `< > &` |
| `cloze(name, text, lo, expl, term=False)` | `text` contains blanks from `qbank.cloze` | see below |
| `coderunner(name, text, answer, tests, lo, expl, term=False, answerboxlines=18, preload=None, language="c", prototype=None, all_or_nothing=True)` | `tests`: `[dict(stdin=..., expected=..., example=bool, hidden=bool, testcode=..., mark=1), ...]`; `all_or_nothing=False` shares the mark out by the `mark` of each test passed (use it for graded exams) | `language` must be in course.toml `[coding] languages`; `prototype` picks another allowed prototype (C: `c_function`, C++: `cpp_function`, whose tests carry `testcode`); ≥4 tests, 1–2 examples, ≥1 hidden; `preload=None` uses the prototype's or language's skeleton |
| `ddwtos(name, text, gaps, distractors, lo, expl, fb_correct, fb_wrong, term=False, shuffle=True)` | `text` has gaps `[[1]]`, `[[2]]`, ... in reading order; `gaps`: the correct choice per gap (`"text"` or `("text", group)`); `distractors`: `[("text", feedback)` or `("text", group, feedback)]` | drag and drop into text. Choices are plain text without `< > &`; a choice used by several gaps becomes `<infinite/>`; each distractor's feedback is listed in the wrong-attempt feedback |
| `gapselect(...)` | same as `ddwtos` | select missing words: one dropdown per gap with the choices of its group (≥2 per group) |

HTML helpers: `p(*parts)` (each part in `<p>`), `c(s)` (inline `<code>`, escapes `s`), `pre(src, numbered=False)`
(code block `<pre><code>`, escapes `src`; `numbered=True` adds line numbers), `esc(s)` (HTML-escape plain
text). Write HTML entities yourself only in raw HTML strings (e.g. `&amp;` in a `p("...")`).

Images: `image(name, svg, alt, zoom=2)` renders the SVG to PNG (resvg, fonts from setup_tools.sh), registers
it, and returns an `<img>` tag. Put the tag in question text, an MC option or a matching stem; the build
embeds the PNG in that element and also saves `images/<name>.png` and `.svg` next to the XML files (handy for
slides). Names must be unique per topic; alt text is required (`[image: alt]` in the preview).

## Cloze blanks (`from qbank.cloze import mc_blank, num_blank, sa_blank`)

- `mc_blank([(text, is_correct, feedback_html), ...], shuffle=True)`: dropdown, exactly one correct.
- `num_blank((value, tolerance, feedback), wrongs=[(value, tolerance, feedback)], catchall="...")`
- `sa_blank([(text, feedback)], wrongs=[(text, feedback)], catchall="...", case_sensitive=False)`

The helpers escape `}` `#` and HTML, and refuse what Moodle cannot store: `~` anywhere, an answer starting with
`=` or ending with `&` (so `&&`, `<`, `>` work better in normal multiple choice). `qbank.cloze.parse()` is a
port of Moodle's parser; the checks use it on every cloze question.

## Runners: computing answer keys from real code

`from qbank.runners.c import ...` (gcc; flags from course.toml `[coding.c]`)

| function | use |
|---|---|
| `program(body, includes=("stdio.h",))` | wrap statements (indented 4 spaces) into `int main(void)` |
| `run_c(src, stdin="", allow_warnings=False)` | compile with verify_flags (warnings are errors unless allowed) and run → `(stdout, exit_code, diagnostics)` |
| `expect_output(src, expected, stdin="")` | assert the exact output |
| `expect_error(src, line=None, pattern=None)` | assert that compilation fails (optionally on that line, with that message) |
| `compiles(src)`, `compile_c(src, flags=None)` | compile only (course.toml `link_flags`, default `-lm`, follow the source, so math.h snippets link) |
| `decl_compiles(name, value="1")` | does `int <name> = <value>;` compile (identifier questions) |
| `jobe_compiles(src)` | compile with the Jobe flags (CodeRunner's server) |
| `function_program(answer, testcode)`, `combined_program(answer, tests)` | the program CodeRunner's `c_function` template builds for one test, and for all tests at once |
| `check_coderunner(answer, tests, wrong=[...], prototype="c_program")` | reference passes every test (strict and Jobe flags); each wrong solution fails at least one test when built as Jobe builds it. With `prototype="c_function"` the tests carry `testcode`, and the reference must also pass as the one combined program CodeRunner runs |

`from qbank.runners.cpp import ...` (g++; flags from course.toml `[coding.cpp]`, default C++17)

| function | use |
|---|---|
| `program(body, includes=("iostream",), before="", using=True)` | wrap statements (indented 4 spaces) into `int main()`; `before` = classes/functions above main |
| `output(src, stdin="", allow_warnings=False, exit_code=0)` | compile with verify_flags (warnings are errors unless allowed), run → stdout |
| `run_streams(src, stdin="")` | → `(stdout, stderr, exit_code)` (questions about `cerr`) |
| `expect_output`, `expect_error(src, line=None, pattern=None)`, `compiles` | as for C; `line` = the ONLY line with an error |
| `expect_sanitizer(src, line=None, pattern=None)` | the program must be stopped by AddressSanitizer/UBSan (use after free, double delete, leak, out of bounds): proves "which line has undefined behavior" keys |
| `expect_clean_under_sanitizers(src)` | runs cleanly, no leaks → stdout (proves "this version fixes the leak") |
| `function_program(answer, testcode)` | the program CodeRunner's `cpp_function` template builds for one test |
| `check_coderunner(answer, tests, wrong=[...], prototype="cpp_program")` | reference passes every test with strict and Jobe flags and runs clean under the sanitizers (for `cpp_function` also as the one combined program CodeRunner runs); each wrong solution fails a test |

`from qbank.runners.python import ...` (the python3 running qb, isolated mode `-I`)

| function | use |
|---|---|
| `run_py(src, stdin="")` | → `(stdout, exit_code, stderr)` |
| `expect_output(src, expected, stdin="")`, `expect_error(src, stdin="", exc_name=None)` | assertions |
| `syntax_ok(src)` | compiles without SyntaxError |
| `check_coderunner(answer, tests, wrong=[...])` | as for C, for the python3 prototype |

`clean_output(s)` (in `qbank.runners.common`) mimics CodeRunner's exact-match grader: trailing spaces on each line
and trailing blank lines are ignored.

## Pseudocode and flowcharts (any programming course)

`from qbank.pseudo import output, run`: an interpreter for the pseudocode notation BEGIN/END, `READ a, b`,
`PRINT expr`, `x ← expr`, `IF c THEN` / `ELSE IF c THEN` / `ELSE` / `END IF`, `WHILE c DO` / `END WHILE`,
`DO` / `WHILE c`; operators `+ - * /` (real division), `MOD`, `= ≠ < ≤ > ≥`, `AND OR NOT`.
`output(src, inputs)` → printed lines; `run(src, inputs)` → `dict(output, vars, snaps, iterations)` (`snaps` =
variables at the end of each loop pass, for trace tables).

`from qbank.flow import Flowchart, Read, Print, Assign, If, Chain, While, DoWhile, legend, symbol_svg`

```python
fc = Flowchart([Read("n"), If("n MOD 2 = 0", [Print('"even"')], [Print('"odd"')])])
fc.svg()            # standard symbols, orthogonal arrows; text measured with real font metrics
fc.pseudocode()     # the same program as pseudocode -> run it with qbank.pseudo for the answer key
image("fc_k01", fc.svg(), alt=fc.pseudocode())
```

- `If(cond, then, orelse=None, yes_no=("Yes", "No"))`, `Chain([(cond, body), ...], orelse=None)`,
  `While(cond, body)`, `DoWhile(body, cond)`.
- Keyword options on every statement: `label="A"` (badge for "which symbol..." questions), `blank=True`
  ("?" instead of the text, for fill-in questions), `shape="process"` (deliberately wrong symbol, for
  error-spotting questions). `If(..., yes_no=("No", "Yes"))` swaps the exit labels.
- `Flowchart(body, start=None, end=None)` draws a fragment with in/out arrows. `legend()` draws the symbol
  sheet; `symbol_svg(kind, text)` one symbol (`terminal`, `process`, `io`, `decision`, `connector`).
- Use alt text that does not give the answer away when the picture is the question.

## Course settings in code

`from qbank import config; cfg = config.get()` gives the loaded course: `cfg.codes`, `cfg.topics`,
`cfg.coding`, `cfg.category`, ... (see `qbank/config.py`). Topic modules rarely need it.

## Adding a language

1. Write `qbank/runners/<lang>.py` with at least `check_coderunner(answer, tests, wrong=())` and a way to run
   snippets (copy `runners/python.py`; compile/run with the same version and flags as the Jobe server).
2. Add the language to `DEFAULT_CODING` in `qbank/config.py` with its CodeRunner prototype name (e.g.
   `java_program`, check the prototype list on the Moodle site), or set `[coding.<lang>] prototype = ...` in
   course.toml.
3. Add a starter skeleton to `SKELETONS` in `qbank/core.py` (or `skeleton = ...` in course.toml) and, if you
   like, a `templates/topics/<lang>.py` (add it to `KINDS` in `qbank/__main__.py`).

## Adding a question type

Add a builder in `core.py`, its XML in `render_question`, its slug in `TYPE_SLUG` (file names, order of
files), and its checks in `checks.check_question`. Verify the XML against the Moodle source of that question
type (`question/type/<type>/format/xml` export) and test-import one file on the site.

## Invariants worth keeping

- After any engine change, rebuild an existing course into a scratch folder (`qb build <course> --all --out
  <scratch>`) and compare with `sha256sum`: the output must be byte-identical unless the change is meant to
  alter it.
- `qb build` deletes this topic's stale XML files in its output folder (names that the new plan no longer
  uses), never other files. Images are only added or overwritten.
