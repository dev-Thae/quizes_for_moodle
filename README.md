# Moodle Quiz Builder

Open this folder with an AI coding agent, say what questions you need, and get Moodle XML that imports without
errors and grades automatically. Every answer key is **computed, never typed**. C code is compiled and run
with gcc, Python with python3, and pseudocode and flowcharts with built-in models, all before a file is
written. Each file is then checked against Moodle's import rules and a set of question-quality rules.

The repository holds everything the agent needs: two skills (instructions it follows), the `qb` engine, a
worked sample course, and setup scripts. It works best with [Claude Code](https://claude.com/claude-code),
which loads the skills automatically. Other agents read `AGENTS.md`.

## Use it

```bash
git clone <this repository> moodle-quiz-builder
cd moodle-quiz-builder
claude                     # or open the folder with your agent
```

Then ask, for example:

> I teach Introduction to Statistics in English. Make practice questions for weeks 1 to 4: descriptive
> statistics, probability, the normal distribution and sampling. Here are my slides: week1.pptx, week2.pdf.

> I need a graded C lab exam on loops and functions: 12 questions and one CodeRunner task.

> Turn courses/stats/bundle/stats_all.xml into a printable PDF with an answer key.

The agent asks what is missing in one round (language, practice or graded, programming, how many questions),
proposes a blueprint and waits for your approval. It then writes and checks one topic at a time, stopping for
your review after each. At the end you get one import file: in Moodle, go to Question bank → Import, choose
"Moodle XML format", keep "Get category from file" checked, and upload it. CodeRunner questions need the
[CodeRunner](https://moodle.org/plugins/qtype_coderunner) plugin and a Jobe server.

In Claude Code you can also start the workflow directly with `/moodle-quiz-builder`.

## What it can make

- Question types: multiple choice, true/false, short answer, numerical, matching, cloze (embedded answers),
  drag and drop into text, select missing words, and CodeRunner (C, C++ and Python).
- Programming questions with keys from real compilers: gcc/g++ with the same flags as CodeRunner's Jobe
  server, plus AddressSanitizer and UBSan for undefined-behavior questions. Each CodeRunner reference
  solution must pass every test, and each deliberately wrong solution must fail one.
- Flowcharts and diagrams drawn from a model, embedded as PNG (the SVG is kept for slides).
- Built-in checks: exactly one correct answer, feedback on every wrong option, a "Learning outcome" in the
  general feedback, hidden difficulty codes (`Topic_K01`, `Topic_T01`, `Topic_M01`), no words that give the
  difficulty away, Moodle's cloze and matching limits, file size, tags and the share of terminology questions.
- Graded exams (marks per difficulty code, partial credit for code), and one import file per course or one
  with only the new questions.
- Course materials as input: `qb extract` reads .pptx, .docx, .pdf, .txt and .md.
- Printable versions: any Moodle XML file as a PDF or Word exam paper, with or without an answer key.

## Requirements

- Python 3.11 or newer. Courses without code or images need nothing else. (`QB_PYTHON=python3.12` selects a
  different interpreter.)
- For C or C++ questions: GNU gcc/g++. For images: [resvg](https://github.com/linebender/resvg) and the
  Liberation Sans and DejaVu Sans fonts. `setup_tools.sh` uses the ones installed on the system, and
  otherwise unpacks Debian packages into `~/.cache/qgen` without root (Debian/Ubuntu on x86_64). Elsewhere
  it prints the install commands to use. On macOS, install GNU gcc with `brew install gcc`, because Apple's
  `gcc` is clang. On Windows, use WSL.
- For printable PDFs: Chrome/Chromium or WeasyPrint, plus poppler-utils (`pdftoppm`) for the page check.

## Without an agent

```bash
bash .claude/skills/moodle-quiz-builder/scripts/setup_tools.sh c images   # only what your course needs
./qb doctor                                  # which tools are available
./qb build courses/sample --all              # verify, write and check the sample course
./qb preview courses/sample/output/*.xml     # read the questions as text
./qb bundle courses/sample                   # one import file: courses/sample/bundle/sample_all.xml

./qb new courses/stats --name "Introduction to Statistics"     # add --coding c,python for programming
./qb add-topic courses/stats Probability --week week03         # --kind concepts | c | cpp | python
# edit courses/stats/topics/probability.py: replace every [EXAMPLE] question, then
./qb build courses/stats probability
```

`course.toml` holds a course's settings (category, difficulty codes and split, tags, banned words, compiler
flags, topics), and `COURSE.md` records the teacher's decisions. The templates list every option with a
comment. The module API is described in `.claude/skills/moodle-quiz-builder/references/api.md`.

## Layout

```
AGENTS.md, CLAUDE.md      instructions for the agent (CLAUDE.md imports AGENTS.md)
qb                        shortcut for .claude/skills/moodle-quiz-builder/scripts/qb
.claude/skills/
  moodle-quiz-builder/    the main skill
    SKILL.md              workflow, commands, rules
    scripts/              qb (new, add-topic, build, check, stats, bundle, preview, sheet, extract, doctor)
                          and setup_tools.sh
    qbank/                engine: builders and XML, cloze, checks, runners (c, cpp, python), pseudocode,
                          flowcharts, materials
    templates/            course.toml, COURSE.md and one topic template per kind (concepts, c, cpp, python)
    references/           question-writing rules, verified Moodle XML facts, module API, request template
  moodle-xml-to-pdf/      skill: Moodle XML to a printable exam (PDF or Word), with or without answer key
courses/
  sample/                 example course: 15 questions in 3 topics, with its built XML and import file
  <your courses>/         git-ignored (see below)
shared/moodle-question-bank/
  SKILL.md                the same method in one file, without the engine: the agent writes the XML itself
                          (for Claude apps where you upload a skill, such as claude.ai)
```

## The sample course

`courses/sample` has 5 questions in each of 3 topics, and between them they use every question type:

| topic | shows |
|---|---|
| `NumberSystems` | a course without code: keys computed with Python arithmetic; multiple choice, drag and drop, numerical, matching, cloze |
| `CPrograms` | gcc-verified output and compile-error questions, select missing words, a flowchart image, a CodeRunner `c_program` task with wrong solutions that must fail |
| `PythonPrograms` | interpreter-verified output and runtime-error questions, short answer, cloze, a CodeRunner `python3` task |

Its built XML (`output/`) and import file (`bundle/sample_all.xml`) are committed, so you can try an import
before installing anything.

## Your question banks stay private

`.gitignore` excludes every folder in `courses/` except `courses/sample`, plus Moodle XML, GIFT and backup
files anywhere else in the tree. Courses you create with `qb new courses/<id>` are never committed, so
students cannot find your quizzes on GitHub. To version a course, keep it in a separate private repository,
or add a `!/courses/<id>/` line to `.gitignore` in your own private fork.

## Extending

`references/api.md` explains how to add a language runner or a question type. After any change to `qbank/`,
rebuild the sample course into a scratch folder and compare checksums: the output must stay byte-identical
unless the change is meant to alter it.

```bash
./qb build courses/sample --all --out /tmp/qb-check && (cd /tmp/qb-check && sha256sum *.xml) \
  | diff - <(cd courses/sample/output && sha256sum *.xml) && echo identical
```

## License

[MIT](LICENSE)
