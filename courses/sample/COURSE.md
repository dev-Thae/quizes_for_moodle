# Sample course: Introduction to Programming (sample): question bank notes

This is the example course that ships with the framework: 15 questions in 3 topics, enough to show every
question type, the C and Python runners and a flowchart image. It is filled in the way a real course's notes
should be. Start your own course with `qb new courses/<id>` instead of editing this one.

Course-specific decisions for the question generator. Read this before writing or changing any topic.
Generic rules are in the skill (SKILL.md, references/writing-questions.md); this file records only what is
special about this course. Keep it current: every decision the teacher makes goes here, with its date.

## Course

- Audience and level of the students: first-year students in their first programming course.
- Language of instruction (spelling variant, e.g. American English): English, American spelling.
- Moodle site: version, plugins (CodeRunner? Jobe compile flags?), upload limit: Moodle 4.x with CodeRunner on
  a Jobe server (C compiled with `gcc -Wall -Werror -std=c99`, Python 3); 2 MB upload limit.
- Purpose of the quizzes (graded / ungraded self-study / exam pool): ungraded self-study, penalty 0.
- Programming: c, python

## Scope and order

| week | topic prefix | file | must NOT use (introduced later) |
|---|---|---|---|
| week01 | NumberSystems | number_systems | programming of any kind |
| week02 | CPrograms | c_programs | arrays, functions other than main, pointers |
| week03 | PythonPrograms | python_programs | functions, classes, files |

## Notation and conventions

- Symbols, units, number formats, rounding rules, notation students know (e.g. pseudocode keywords): binary
  numbers are written with a subscript base (1011<sub>2</sub>), hexadecimal ones without a prefix in text
  (`1F`); flowcharts use the pseudocode of the skill's `qbank.pseudo` (READ, PRINT, ≥, ELSE IF).
- Platform assumptions to state in questions (e.g. 32-bit int, ASCII): none needed; no question depends on
  the size of int.

## Blueprint (approved by the teacher on: n/a, sample)

| topic | questions | per difficulty code | terminology | types |
|---|---|---|---|---|
| NumberSystems | 5 | K 2, T 2, M 1 | 1 | multiple choice, drag and drop, numerical, matching, cloze |
| CPrograms | 5 | K 2, T 2, M 1 | 1 | multiple choice (code, flowchart image), true/false, select missing words, CodeRunner |
| PythonPrograms | 5 | K 2, T 2, M 1 | 1 | short answer, true/false, cloze, multiple choice, CodeRunner |

## Decisions log

- (2026-12-07) Terminology target lowered to 20-30% in course.toml: with 5 questions per topic, one
  terminology question is 20%.

## Status

- [x] blueprint approved
- [x] topics generated and reviewed: NumberSystems (5 files), CPrograms (4 files), PythonPrograms (5 files);
  one import file in `bundle/sample_all.xml`
