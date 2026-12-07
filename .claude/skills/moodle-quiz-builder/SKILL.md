---
name: moodle-quiz-builder
description: Build verified, auto-graded Moodle XML question banks for any course, with or without programming. Supports multiple choice, true/false, short answer, numerical, matching, cloze, drag-and-drop-into-text and select-missing-words questions; CodeRunner questions in C, C++ or Python; and flowchart or diagram images. Every answer key is computed, never typed. Use it when the user wants quiz or question-bank questions planned, written, changed, regenerated, checked or prepared for import into Moodle, for a new course or an existing one in the project's courses/ folder.
---

# Moodle question-bank builder

Questions are Python data in one module per topic. Each module computes and asserts its own answer keys: plain
arithmetic, gcc, python3, a pseudocode interpreter, or the flowchart model. `qb build` writes the Moodle XML
files and then checks every file in the output folder against the course rules in `course.toml`.

`qb` means `<this skill's folder>/scripts/qb`. It works from any folder, so call it by its full path.

## Setup (each session, only what the course needs)

```bash
bash <skill>/scripts/setup_tools.sh c images    # c: gcc for C questions; cpp: g++; images: resvg + fonts. No root.
<skill>/scripts/qb doctor                       # shows what is available
```

Python 3.11+ is required (for tomllib). Python questions use the same python3. Courses without code or images
need nothing else. The tools live in `~/.cache/qgen` (override with `QGEN_TOOLS`; set `QGEN_CC` to use
another C compiler).

## Layout

| where | what |
|---|---|
| `<course>/course.toml` | settings: category, difficulty codes and split, tags, banned words, coding languages and flags, topics (prefix, file, week, output folder) |
| `<course>/COURSE.md` | the teacher's decisions for this course: audience, notation, topic limits, blueprint, decision log, status. **Read it before touching a course.** |
| `<course>/topics/<file>.py` | one module per topic: `QUESTIONS = [...]` built with `qbank.core`, answer keys asserted |
| `<course>/<out>/` | generated XML (`<file>_<type>.xml`) and `images/` (PNG + SVG of every image) |
| `qbank/` | engine: `core` (builders, XML), `cloze`, `checks`, `build`, `config`, `runners/{c,cpp,python}`, `pseudo`, `flow`, `preview`, `sheet` |
| `templates/` | `course.toml` (every key, commented), `COURSE.md`, `topics/{concepts,c,cpp,python}.py` |
| `references/` | `request-template.md` (intake), `writing-questions.md` (quality rules), `moodle-xml.md` (verified Moodle facts), `api.md` (module API) |

Courses live in `courses/<id>/` at the project root:
- `courses/sample`: the example course (15 questions in 3 topics: number systems without code, C and Python).
  Between them its modules use every question type, the C and Python runners and a flowchart image. Read them before writing a new topic, and build it to check a setup (`qb build courses/sample --all`).
- Any other folder in `courses/` is one of the user's own courses: read its COURSE.md first. These folders are
  git-ignored, so they never reach the published repository.

## Workflow (the teacher approved this process; keep it)

1. **Intake.** Get the facts in `references/request-template.md`: the outline, the topics in order, the
   language, whether there is programming (language and Jobe), images, and the conventions. Ask everything
   that is missing in one round, and propose defaults.
2. **Blueprint.** For each topic, give the learning outcomes, the terminology, the types, the counts per type
   and per difficulty code, and the file names. Justify the counts. **Wait for approval.**
3. **Scaffold.** Run `qb new <course> --name "..." [--coding c|python]`, edit `course.toml`, then fill in
   `COURSE.md` (blueprint and decisions). Run `qb add-topic <course> <Prefix> --week weekNN` for each topic.
4. **One topic at a time.**
   - Write the module, replacing every `[EXAMPLE]` question. Follow `references/writing-questions.md` and
     `references/api.md`.
   - Run `qb build <course> <topic>`. It must end with "all checks passed", and any balance warning must be
     fixed or explained.
   - Review by reading `qb preview <xml>...` as a student would. For images, look at a `qb sheet` contact
     sheet. Fix what you find.
   - Report each file as a heading with its questions, plus the counts per code and the terminology share.
     **Stop and wait** for the teacher.
5. **Finish.** Run `qb check <course>` and `qb stats <course>`. Record the status and decisions in COURSE.md,
   and tell the teacher where the files are and how to import them (`references/moodle-xml.md`, last section).

## Commands

```bash
qb new <course_dir> --name "Course name" [--id short-id] [--coding c,python]
qb add-topic <course_dir> <Prefix> [--file file_name] [--week week03] [--out output] [--kind concepts|c|python]
qb build <course_dir> <topic>... | --all [--out <scratch_dir>]   # verify, write, check (exit 1 on problems)
qb check <course_dir> [xml files or folders]                    # checks only (default: every topic's folder)
qb stats <course_dir>                                            # counts per topic, code, terminology, type
qb bundle <course_dir> [--out file.xml] [--only 'Name_*' ...]    # one import file (all, or the named questions)
qb preview <file.xml>...                                         # text dump for the content review
qb sheet <images_dir> <out.png> [name_prefix...]                 # contact sheet of images (view it with Read)
qb doctor
```

A failing assert in a topic module stops that topic before anything is written, and the traceback shows the
line. A build also deletes that topic's stale XML files: names from an older plan.

## Rules for every course (details: references/writing-questions.md)

- Exactly one correct answer, objectively verifiable. Every answer key is computed in the module, never
  typed.
- Every wrong option gets feedback on its misconception. The correct answer explains why (never a bare
  "Correct"). General feedback starts with the outcome label ("Learning outcome:").
- The difficulty is hidden: names are `<Prefix>_<code><NN>`, numbered consecutively per code. No word that
  reveals difficulty appears anywhere, which the course's banned list enforces.
- Tags are the topic, the week (if enabled), the code, and the terminology tag on terminology questions.
- No concept from a later topic. Every assumption is stated in the question. Typed answers state their
  format.
- Teacher decisions belong in COURSE.md. Never change an approved decision without asking.
- After any change to `qbank/`, rebuild the existing courses (at least `courses/sample`) into a scratch folder
  with `--out`. Confirm the output is byte-identical (`sha256sum`), unless the change is meant to alter it.

## Moodle facts that shape the questions (details: references/moodle-xml.md)

- Cloze blanks cannot contain `~`, and a blank's answer cannot start with `=` or end with `&`. Put `&&`, `<`
  and `>` options in normal multiple choice.
- Matching choices are plain text without `< > &`, so code goes in the stems.
- Images are embedded PNG files, because Moodle downloads SVG instead of showing it. Keep each file under
  about 1.5 MB.
- CodeRunner on Jobe compiles C with `gcc -Wall -Werror -std=c99`, so every warning fails. Reference
  solutions are checked with those flags and with the course's strict flags.
