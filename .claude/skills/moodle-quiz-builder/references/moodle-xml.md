# Moodle XML facts the builders rely on

Verified against the Moodle 4.4 source (question/format/xml, question/type/*) and CodeRunner's source while
building the intro C course. The builders and checks already enforce them; this file explains why.

## Files

- One standalone document per file: `<?xml version="1.0" encoding="UTF-8"?>` and one `<quiz>` root. The first
  "question" is `<question type="category">` with the course category (default `$course$/top/General`), so
  every file imports into the same category, with no subcategories.
- File name `<topic file>_<type>.xml`, split evenly into `_1`, `_2`, ... above the per-file limit.
- All HTML is in CDATA with `format="html"`; code is in `<pre><code>`.
- Many sites limit uploads to 2 MB. Keep each file under about 1.5 MB (`max_file_mb`), mostly a concern for
  files with images.

## Question types

- **Multiple choice:** `<single>true</single>`, fractions 100/0 only, `<shuffleanswers>` per question, answer
  numbering `abc`, standard instruction hidden.
- **True/false:** answers `true` and `false`, each with its own feedback.
- **Short answer:** the response is trimmed before matching; `*` is a wildcard, so a literal `*` is `\*`. A
  last answer `*` with 0% gives feedback for every other response.
- **Numerical:** answers are plain numbers with a tolerance; `*` works as a catch-all. Units are off.
- **Matching:** stems are HTML (code and images go there); choices are plain text shown through
  `format_string`, so they must not contain `< > &`. Extra choices are subquestions with an empty stem.
- **Cloze (multianswer):**
  - answers and feedback inside a blank are `html_entity_decode`d once, then only `\}` and `\#` are
    unescaped; the builders double-encode HTML so it survives;
  - `~` can never appear in a blank; an answer cannot start with `=` (that marks the correct one) and cannot
    end with `&` or `&amp;`, so operators such as `&&` belong in normal multiple choice;
  - text outside the blanks needs no escaping (a backslash there is shown as typed);
  - the cloze question has no `defaultgrade` of its own (the blanks give the marks).
- **Marks:** every other type imports with `defaultgrade` 1, or the value for its code in course.toml
  `[marks]`. A quiz uses the default mark when a question is added, so graded exams can set weights there.
- **Question text** is rendered without HTML cleaning (`noclean`), but a teacher who later edits the question
  in the editor may break complex markup, so images are embedded files, not inline SVG.

- **Drag and drop into text (`ddwtos`) and select missing words (`gapselect`):** the question text holds
  `[[n]]` where n is the number of the choice that is correct there (1-based, in `<dragbox>` /
  `<selectoption>` order); each choice has `<text>` and `<group>`; a drag box that fills several gaps needs
  `<infinite/>`. Choices are plain text (no `< > &`). There is no per-choice feedback, so the builders list
  each distractor's misconception in the partially correct / incorrect feedback. `<shuffleanswers>` is 0/1.

## Images

- `<file name="x.png" path="/" encoding="base64">` inside the `<questiontext>`, `<answer>` or `<subquestion>`
  element whose text references `@@PLUGINFILE@@/x.png`. The file belongs to that text area.
- Use PNG: Moodle's `send_stored_file` serves SVG files as downloads, so SVG would not show inline.
- Give `width` and `height` (the builders use the SVG size; PNGs are rendered at 2x for sharpness).

## CodeRunner

- On import, empty "inherited" fields take the prototype's values (template, grader, language, sandbox,
  limits). The non-inherited fields must be present: `coderunnertype`, `prototypetype` 0, `allornothing`,
  `penaltyregime`, `answerboxlines`, `answerpreload`, `answer`, `validateonsave`, `testcases`, ...
- Each test case needs `useasexample`, `hiderestiffail`, `mark` and `display` (`SHOW`/`HIDE`) besides `stdin`
  and `expected`.
- The default exact-match grader ignores trailing spaces on each line and trailing blank lines
  (`qbank.runners.common.clean_output` does the same).
- `allornothing` is 1 by default, so one failing test scores 0. That suits practice but not a graded exam:
  use `all_or_nothing=False` with a `mark` on each test. The question's mark is then shared out by the marks
  of the tests passed.
- Prototypes used: `c_program` (complete C program, stdin → stdout), `c_function` and `python3`.
- **`c_function`:** the answer is one or more functions without main. The template starts with
  `#include <stdio.h> <stdlib.h> <ctype.h> <string.h> <stdbool.h> <math.h>`, then the answer, then
  `int main()` with each test's `testcode` in its own block. Like `cpp_function` it is a combinator: all tests
  run in one program, separated by printed `#<ab@17943918#@>#` lines, unless a test has stdin.
  `qbank.runners.c.check_coderunner(..., prototype="c_function")` builds both forms. Names in the answer must
  not clash with those headers (no function called `round`, `abs`, `remainder`, ...).
- Whether Jobe links C with `-lm` was not checked, so CodeRunner answers in the C courses avoid math.h
  functions. The local runner links `-lm` (course.toml `link_flags`) so that snippets using sqrt or pow run.
- **Jobe compiles C with `gcc -Wall -Werror -std=c99 -x c` by default.** Every warning is an error there:
  `if (x = 0)` and `1 <= x <= 10` fail to compile, unused variables fail; a missing `break` in `switch`
  compiles (`-Wimplicit-fallthrough` is only in `-Wextra`). The C runner checks every reference solution with
  these flags (course.toml `jobe_flags`) as well as the strict course flags.
- **C++:** prototypes `cpp_program` (stdin → stdout) and `cpp_function` (the answer is functions/classes;
  each test's `testcode` runs inside `main` in its own block). The `cpp_function` template starts with
  `#include <iostream> <fstream> <string> <cmath> <vector> <algorithm>` and `using namespace std;`, so other
  headers go in the answer. Jobe compiles C++ with `g++ -Wall -Werror` and the compiler's default standard;
  the C++ questions set `sandboxparams` `{"compileargs": ["-Wall", "-Werror", "-std=c++17"]}` so the
  standard is fixed (CodeRunner passes sandbox parameters to Jobe).
- `cpp_function` is a combinator template: CodeRunner runs **all tests in one program** (each testcode in its
  own block, separated by printed `#<ab@17943918#@>#` lines) and only falls back to one run per test on an
  error. Static/global state therefore carries over between tests; `check_coderunner` verifies this combined
  program as well as each test alone.
- Jobe's Python is whatever python3 the server has: keep reference solutions to features of that version.

## Importing (for the teacher)

Question bank → Import → format "Moodle XML format" → keep "Get category from file" checked → upload one file
at a time. To import everything at once, `qb bundle <course>` writes `<course>/bundle/<id>_all.xml`: one category
entry followed by every question, copied byte for byte from the checked files (keep it under the site's upload
limit). After adding questions to an imported course, `--only` with name patterns makes a file of just the new
ones, so nothing is imported twice. Import one file of each type first on a new site (especially CodeRunner and image questions) and
open a few questions in preview before importing the rest. Re-importing a file creates duplicates: delete or
hide the old versions first, or import into a fresh category.
