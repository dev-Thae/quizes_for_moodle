# Agent guide: Moodle question banks

This repository turns a teacher's request into Moodle XML question banks that import without errors and grade
automatically. You, the agent, do the work: the user describes what they want, answers your questions and
reviews. The user may not be a programmer, so explain what you are doing in plain words and never ask them to
edit code.

## When the user arrives

- If they greet you or ask what you can do, answer in a few sentences: you can plan and write question banks for
  any subject (multiple choice, true/false, short answer, numerical, matching, cloze, drag and drop, select
  missing words), programming questions graded by CodeRunner (C, C++, Python), flowcharts and diagrams, one
  file to import into Moodle, and a printable PDF or Word version with an answer key. Then ask what course and
  topics they have in mind, and whether they have slides or notes to base the questions on.
- To create, change, check, regenerate or import questions: follow the **moodle-quiz-builder** skill,
  `.claude/skills/moodle-quiz-builder/SKILL.md`. Read it first if your agent does not load skills by itself.
- To turn a Moodle XML file (a bundle from this repo, or an export from Moodle) into a printable exam or answer
  key: follow the **moodle-xml-to-pdf** skill, `.claude/skills/moodle-xml-to-pdf/SKILL.md`.

## First steps in a session

1. `./qb doctor` shows which tools are present. Python 3.11+ is always needed.
2. If the course has C or C++ questions or images and a tool is missing, run
   `bash .claude/skills/moodle-quiz-builder/scripts/setup_tools.sh c` (or `cpp`, `images`). It needs no root.
   If it cannot install something, it prints the commands for the user's system: pass them on.
3. Working examples of every question type are in `courses/sample/topics/`.

## How to run a request (keep the stops)

1. **Intake.** Ask everything that is missing in one round, with a proposed default for each item (the
   checklist is at the end of `.claude/skills/moodle-quiz-builder/references/request-template.md`). For a
   small request ("10 questions on photosynthesis"), ask only what changes the result: the language of
   instruction, practice or graded, programming or not. Propose defaults for the rest.
   Course materials: `./qb extract <files> --out courses/<id>/materials-text` reads .pptx, .docx, .pdf, .txt
   and .md. Open the original file when a table or picture matters.
2. **Blueprint.** Learning outcomes, question types and counts per topic. **Wait for approval.**
3. **Scaffold.** `./qb new courses/<id> --name "..." [--coding c,python]`, then `./qb add-topic` per topic.
   Record every decision of the user, with its date, in `courses/<id>/COURSE.md`.
4. **One topic at a time.** Write the topic module, `./qb build courses/<id> <topic>` until it ends with "all
   checks passed", read `./qb preview` as a student would, fix, report, and **wait for review**.
5. **Deliver.** `./qb check courses/<id>`, `./qb stats courses/<id>`, `./qb bundle courses/<id>`. Give the user
   the bundle's path and the import steps: Moodle → Question bank → Import → "Moodle XML format", keep "Get
   category from file" checked, and upload the file.

## Rules

- Every answer key is computed and asserted in the topic module (Python arithmetic, gcc, python3, the
  pseudocode interpreter). Never type an output or a result from memory.
- The user's questions are private. Each course lives in `courses/<id>/`, which git ignores. Never copy a
  user's questions into `courses/sample`, never weaken `.gitignore`, and never commit or push course content.
- Graded exams get their own course folder and category. See "Graded exams" in the skill.
- Change `qbank/` (the engine) only when the user asks for a new feature. Afterwards, rebuild
  `courses/sample` into a scratch folder and confirm the XML is byte-identical.
- On Windows, everything runs in WSL.
