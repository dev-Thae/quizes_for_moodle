# Moodle Quiz Builder

A framework for building auto-graded Moodle question banks whose answer keys are **computed, never typed**.
Questions are written as Python data, one module per topic. Each module proves its own keys before anything
is written: C snippets are compiled and run with gcc, Python with python3, pseudocode with a built-in
interpreter, and flowcharts with a flowchart model. `qb build` then writes Moodle XML and checks every file
against Moodle's import rules and a set of question-quality rules.

It is packaged as a [Claude Code](https://claude.com/claude-code) skill, so Claude can plan and write a whole
bank with you, but the engine is plain Python and works on its own.

## Features

- Question types: multiple choice, true/false, short answer, numerical, matching, cloze (embedded answers),
  drag and drop into text, select missing words, and CodeRunner (C, C++ and Python).
- Computed keys: C/C++ via gcc/g++ with the same flags as CodeRunner's Jobe server (plus AddressSanitizer and
  UBSan for undefined-behavior questions), Python via python3, and a pseudocode interpreter.
- CodeRunner checks: each reference solution passes every test with both the strict and the Jobe compiler
  flags, and each deliberately wrong solution you list must fail at least one test.
- Flowcharts and diagrams: drawn from a model, rendered to PNG and embedded in the XML (the SVG is kept for
  slides).
- Checks before import: one correct answer, feedback on every wrong option, a "Learning outcome" in the
  general feedback, hidden difficulty codes (`Topic_K01`, `Topic_T01`, `Topic_M01`), no words that give the
  difficulty away, Moodle's cloze and matching limits, file size limits, tags and the terminology share.
- One import file per course, or only the new questions (`qb bundle --only`).

## Requirements

- Python 3.11 or newer (for `tomllib`). Courses without code or images need nothing else.
- For C or C++ questions: gcc/g++. For images: [resvg](https://github.com/linebender/resvg) and fonts.
  `setup_tools.sh` uses the system tools if they are installed. Otherwise it unpacks Debian packages into
  `~/.cache/qgen` without root (written for Debian 13; other releases may need other package names).

## Quick start

```bash
QB=.claude/skills/moodle-quiz-builder/scripts/qb
bash .claude/skills/moodle-quiz-builder/scripts/setup_tools.sh c images   # only what your course needs
$QB doctor                                  # shows which tools are available
$QB build courses/sample --all              # verify, write and check the sample course
$QB preview courses/sample/output/*.xml     # read the questions as text
$QB bundle courses/sample                   # one import file: courses/sample/bundle/sample_all.xml
```

To import, open Question bank → Import in Moodle, choose "Moodle XML format", leave "Get category from file"
checked, and upload the bundle. CodeRunner questions need the
[CodeRunner](https://moodle.org/plugins/qtype_coderunner) plugin and a Jobe server.

## Start your own course

```bash
$QB new courses/stats --name "Introduction to Statistics"          # add --coding c,python for programming
$QB add-topic courses/stats Probability --week week03              # --kind concepts | c | cpp | python
# edit courses/stats/topics/probability.py: replace every [EXAMPLE] question
$QB build courses/stats probability
```

`course.toml` holds the settings (category, difficulty codes and split, tags, banned words, compiler flags,
topics), and `COURSE.md` records the teacher's decisions. The templates list every option with a comment.

### With Claude Code

Open this folder in Claude Code. The skill in `.claude/skills/moodle-quiz-builder` is picked up
automatically. Ask for what you need, for example *"Build a Moodle question bank for my Python course, weeks 1
to 4"*. Claude follows the skill's workflow:

1. **Intake**: it asks for the outline, topics, language, programming setup and conventions in one round
   (`references/request-template.md` is a fill-in version).
2. **Blueprint**: learning outcomes, question types and counts per topic. It waits for your approval.
3. **One topic at a time**: it writes the module, builds and checks it, reviews it as a student would, then
   stops for your review.

To use the skill in other projects as well, link it into your user skills folder:
`ln -s "$PWD/.claude/skills/moodle-quiz-builder" ~/.claude/skills/`.

## Layout

```
.claude/skills/moodle-quiz-builder/
  SKILL.md            the skill: workflow, commands, rules
  scripts/qb          command line (new, add-topic, build, check, stats, bundle, preview, sheet, doctor)
  scripts/setup_tools.sh
  qbank/              engine: builders and XML, cloze, checks, runners (c, cpp, python), pseudocode, flowcharts
  templates/          course.toml, COURSE.md and one topic template per kind (concepts, c, cpp, python)
  references/         question-writing rules, verified Moodle XML facts, module API, request template
courses/
  sample/             example course: 15 questions in 3 topics, with its built XML and bundle
  <your courses>/     git-ignored (see below)
shared/moodle-question-bank/
  SKILL.md            the same method in one file, without the engine: Claude writes the XML itself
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
files anywhere else in the tree. Courses you create with `qb new courses/<id>` are never committed. Students
should not find a graded quiz on GitHub. If you want to version a course, keep it in a separate private
repository, or add a `!/courses/<id>/` line to `.gitignore`.

## Extending

`references/api.md` explains how to add a language runner or a question type. After any change to `qbank/`,
rebuild the sample course into a scratch folder and compare checksums: the output must stay byte-identical
unless the change is meant to alter it.

```bash
$QB build courses/sample --all --out /tmp/qb-check && (cd /tmp/qb-check && sha256sum *.xml) \
  | diff - <(cd courses/sample/output && sha256sum *.xml)
```
