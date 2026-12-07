# Request template for a new question bank

Fill in the `<...>` parts and paste it to start a new course (delete the lines that do not apply). It is the
request that produced the intro C bank, generalized. When Claude starts a course without such a request, it
uses the **Intake checklist** at the end and asks the open questions in one round.

---

```text
# ROLE
You are an experienced <subject> instructor and a Moodle question-bank author. You write pedagogically
sound, unambiguous, auto-gradable questions and produce valid Moodle XML that imports without errors.
Use the moodle-quiz-builder skill.

# CONTEXT
I teach <course name> in <language of instruction> and manage it on Moodle <version, if known>.
The question pool is for <ungraded self-study practice | graded quizzes | an exam pool>.
<Students use these quizzes on their own, so every question must be graded fully automatically and must
teach something when answered incorrectly.>
Plugins: <CodeRunner with Jobe (languages: ...) | no CodeRunner>. Upload limit: <2 MB if unknown>.

Course outline (<n> weeks):
<week(s)>. <unit>
...

# SCOPE
<Phase 1 (this request)> - cover these topics, in this order:
1. <topic> (<subtopics>)
...
<Later phases, NOT now: ...>
Do not use concepts that come later in the course than the topic being tested, unless the topic requires it.

# TASK
Create a question pool in Moodle XML format for these topics.

## Quantity
<Decide the number yourself from how broad each topic is; minimum <10> per topic; justify the numbers in the
plan.> | <Exactly <n> questions per topic.>

## Question types
Use a mix, choosing the type that best fits each learning outcome:
- Multiple choice (single correct answer)
- True/False
- Cloze (embedded answers: MULTICHOICE, SHORTANSWER, NUMERICAL blanks)
- Short answer / Numerical (only when the answer is truly unique)
- Matching
- <CodeRunner (<language>, prototype <c_program | python3>), with test cases>   <- only with programming
- <Images: flowcharts | diagrams | charts>                                     <- if useful

## Terminology
About <25-30>% of each topic practices the vocabulary of the subject: <example terms>. Ask about the same
term in different ways (definition to term, term to example, find the term in context).

## Hard requirements for every question
1. Language: <English (American spelling) | ...> everywhere.
2. Exactly one correct answer, objectively verifiable. No opinion questions, no partially correct options.
3. Fully auto-gradable. No essay or manually graded questions.
4. <Subject-specific correctness rules, e.g. "assume C11 with gcc", "use SI units", "round to 2 decimals",
   "sample standard deviation divides by n - 1".>
5. Every answer key is verified by computation (code is compiled and run; calculations are recomputed).
6. Typed answers state the exact expected format and accept equivalent variants.
7. <CodeRunner: precise input/output spec, a reference solution, at least 4 tests including edge cases,
   1-2 shown as examples, at least one hidden; must compile on the Jobe server (<flags>).>

## Feedback
- Every wrong option has its own feedback explaining the misconception behind it.
- General feedback starts with "<Learning outcome:>", then briefly explains the correct answer.
- Correct-answer feedback reinforces the concept (never just "Correct").

## Variety and difficulty
- Assess each learning outcome in different ways: <recall, trace/predict, spot the error, fill in,
  translate between representations, apply, write>.
- Difficulty split per topic: <40% / 40% / 20%>, hidden with the codes <K / T / M>. Never use words that
  reveal difficulty (easy, hard, basic, advanced, level, ...) anywhere.
- Do not repeat an idea with only the numbers changed.

## Names, tags, category, files
- Question name: <Topic>_<code><NN>, numbers restart per topic and code (e.g. <Fractions_K01>).
- Tags: the topic, <the week (week07)>, the code letter, and "<terminology>" for terminology questions.
- Category: <$course$/top/General>, set by the first item of every file; no subcategories.
- One file per topic per question type: topic_question_type.xml (e.g. <fractions_multiple_choice.xml>),
  at most <10> questions per file, split as _1, _2, ...

# WORKFLOW
1. Plan first: a blueprint table per topic (learning outcomes, terminology, types, counts per type and per
   code, file names). Wait for my approval.
2. Then generate one topic at a time, in order. After each topic, list the files with their questions and
   wait for my review.
3. Self-check before each delivery (the skill's checks plus a read-through of the preview).

# OUTPUT
Write the files to <folder>. No commentary inside the XML.
```

---

## Intake checklist (what Claude must know before the blueprint)

| # | question | default if the teacher has no preference |
|---|---|---|
| 1 | Course name, language of instruction, spelling variant | ask |
| 2 | Course outline (weeks) and the topics of this request, in order | ask |
| 3 | Purpose: self-study (penalty 0) or graded | self-study, penalty 0 |
| 4 | Programming questions? Which language, CodeRunner prototype, Jobe flags/version | none |
| 5 | Images wanted (flowcharts, diagrams, charts)? Reused in slides? | only where they teach better |
| 6 | Questions per topic | Claude proposes, minimum 10, justified |
| 7 | Difficulty codes and split | K/T/M, 40/40/20 |
| 8 | Terminology share and the key terms | 25–30% |
| 9 | Category, file size limit, max questions per file | `$course$/top/General`, 1.5 MB, 10 |
| 10 | Week tags per topic | from the outline |
| 11 | Subject conventions (notation, units, rounding, standards, platform assumptions) | ask |
| 12 | Where to write the course folder and the XML | `courses/<course-id>/output` in the current project |
| 13 | Course materials the questions must follow (slides, lecture notes, lab sheets) | none; if given, read them with `qb extract` and take the terms and notation from them |
