# Writing questions that teach

The defaults below come from the first course built with this skill (intro C, 225 questions). A course can
change any of them, but the change must be the teacher's decision, recorded in its COURSE.md.

## Correctness (never relax these)

- **Exactly one correct answer**, objectively verifiable. No "choose the best", no opinion, no partially
  correct distractors, no "all/none of the above" (checked).
- **Compute every answer key** in the topic module and assert it: arithmetic in Python, code with a runner,
  pseudocode with `qbank.pseudo`, flowcharts through `Flowchart.pseudocode()`. Never type an output or a result
  by hand. When a distractor is "the value you get if you make mistake X", compute that too and assert that it
  differs from the key.
- **State every assumption** the answer depends on: data sizes, rounding, units, character set, which
  definition is used (e.g. "sample variance (divide by n − 1)").
- **Unique answers for typed responses:** a short-answer or numerical question states the exact format ("enter
  the number only", "one word", "round to two decimals"), and lists the accepted equivalent variants
  (singular/plural, `1.5`/`1.50` through a tolerance). If the answer cannot be made unique, use multiple choice.
- **Nothing beyond the topic order:** no concept the students have not met yet, unless the topic needs it.
  Record the course's limits in COURSE.md (e.g. "no loops before week 9").
- Undefined, unspecified or implementation-defined behavior (in code) only in questions that ask the student
  to recognize it, and only when the correct answer is still unambiguous.

## Feedback (it is the lesson)

- **Every wrong option names its misconception**: what the student probably thought, and why it fails ("This
  adds 25 as an amount; 25% means 25 hundredths of the price"). Never just "Incorrect".
- **The correct answer explains why** it is right: one sentence that reinforces the concept. Never a bare
  "Correct." (checked).
- **General feedback** = learning outcome + a short worked explanation (the builders add the label, by default
  "Learning outcome:"). For CodeRunner questions it lists the common pitfalls.
- Feedback must agree with the key. When an option's feedback depends on input values, write it per case.

## Distractors

- Each distractor comes from a real, typical mistake (wrong order of operations, off-by-one, confusing two
  terms, the mistaken rule students actually use). Compute it from that mistake.
- All options are plausible, similar in length and form, and grammatically fit the stem. The correct option
  must not be the longest or the only precise one.
- 4 options for multiple choice is the norm (3 when only 3 are meaningful).

## Variety

For each learning outcome, ask in several ways: terminology recall, trace or predict, spot the error, fill in
the missing part, translate between representations (words ↔ formula, pseudocode ↔ code ↔ flowchart), apply,
and (with code) write it. Do not repeat an idea with only the numbers changed.

| content | good types |
|---|---|
| vocabulary, definitions | matching (term → definition / example), cloze dropdowns, true/false, multiple choice |
| one exact number | numerical (with tolerance), cloze NUMERICAL blanks |
| a word or symbol with a unique spelling | short answer (state the format) |
| reasons, rules, which-one-is-wrong | multiple choice with misconception feedback |
| several steps of one situation | cloze with one blank per step |
| writing a program | CodeRunner (precise input/output spec, ≥4 tests incl. edge cases, 1–2 examples, ≥1 hidden) |
| reading diagrams or flowcharts | multiple choice / numerical with an image; badges or "?" boxes for parts |

## Terminology share

A share of each topic (default 25–30%, course.toml `[tags]`) practices the vocabulary: ask the same term
in different ways across questions (definition → term, term → example, find the term in a piece of code or
text). Mark these `term=True`; they get the terminology tag.

## Hidden difficulty

- Difficulty is encoded only by the code in the name and tag (default K, T, M = 40/40/20%). Words that
  reveal difficulty never appear anywhere (checked: the course's banned word list).
- Rough guide: first code = recall or one step; second code = apply or trace several steps, combine two
  ideas; third code = multi-step reasoning, subtle cases, error analysis, writing programs.
- Numbering restarts per topic and code, without gaps (`Fractions_K01`, `Fractions_K02`, ...). The build
  refuses gaps and duplicates.

## Images and accessibility

- Every image has alt text. If the picture is the question, the alt text must not give away the answer
  (describe what is shown, not the result).
- Images are PNG embedded in the XML (SVG is downloaded by Moodle, not shown). Keep files under the size limit
  (course.toml `max_file_mb`); split a topic's image questions across types if one file gets too big.
- Draw with `qbank.flow` (flowcharts) or any SVG you generate (charts, diagrams, number lines): compute the
  drawing from the same data as the answer key.

## Review before reporting a topic

1. `qb build` passes (no problems; balance warnings explained or fixed).
2. Read the whole `qb preview` output as a student would: is the stem unambiguous, does each option's
   feedback match that option, is anything from a later topic used, is the spelling consistent?
3. Look at every new image (`qb sheet` makes one contact sheet): overlaps, readability, that the defect in
   each wrong option is visible.
4. Report the files with their questions (one heading per file), the counts per code and the terminology
   share, then wait for the teacher.
