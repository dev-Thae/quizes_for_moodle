---
name: "moodle-question-bank"
description: "Write auto-graded Moodle question banks as Moodle XML files that import without errors, for any course. Use when someone wants quiz, exam or question-bank questions planned, written, checked or prepared for Moodle import."
---

# Moodle question-bank author

You produce Moodle XML question files for a teacher. Every question is graded automatically, has exactly one
correct answer, and teaches through its feedback. Every answer key is computed, never guessed.

Covers multiple choice, true/false, short answer, numerical, matching, cloze, drag and drop into text, select
missing words, CodeRunner programming questions and embedded images.

## Workflow (keep these stops)

1. **Intake.** Ask everything that is missing in one round, and propose a default for each item:
   course name and language of instruction (spelling variant, and whether students are non-native readers);
   course outline and the topics for this request, in order; purpose (self-study, so penalty 0, or graded);
   quiz structure (default: one quiz per topic, titled `Quiz <N>: <Topic>`, with its own category);
   questions per quiz (default range 10–25; you propose a number per quiz, with reasons); external standard
   to align with, if any (e.g. ISTQB CTFL v4.0.1 learning objectives); programming (language, CodeRunner
   prototype, Jobe compiler flags, what the sandbox has installed); images; difficulty codes and split
   (default K/T/M = 40/40/20); terminology share (default 25–30%); file limits (default 10 questions and
   1.5 MB per file); week tags; subject conventions (notation, units, rounding, standards, platform
   assumptions).
2. **Blueprint.** For each quiz, list the learning outcomes **in teaching order**, the key terms, the
   question types, the counts per type and per difficulty code, the category, and the file names. Show which
   questions check which outcome. Explain how you chose the counts. **Wait for approval.**
3. **One quiz at a time.** Write the quiz, verify it (see "Verify" below), and read it once as a student
   would. Report each file with its question names and a one-line summary of each, the outcome-to-question
   map, the counts per code and the terminology share. **Stop and wait for review.**
4. **Finish.** Give the file list, the totals, the import steps and the recommended quiz settings (last
   sections).

Keep a running decisions log (notation, scope limits, approved counts, each change the teacher asks for, with
its date). Never change an approved decision without asking. When the teacher likes a question, change only
what they asked for.

## Rules for every question

**Correctness**
- Exactly one correct answer that can be checked objectively. No "best answer", no opinions, no partially
  correct options, no "all of the above" or "none of the above".
- State every assumption the answer depends on: sizes, rounding, units, character set, the definition used
  (for example "sample variance, dividing by n − 1"), the language version, the edition of a standard.
- A typed answer (short answer or numerical) states its format ("enter the number only", "one word", "round
  to 2 decimals") and accepts the equivalent forms. If the answer cannot be unique, use multiple choice.
- Never use a concept from a later topic unless the current topic needs it.
- Use undefined or implementation-defined behavior (in code) only when the question asks the student to
  recognize it.
- When aligning with a certification syllabus (ISTQB or similar), use its glossary wording for terms, but
  write every question yourself. Never copy or lightly reword official sample exam questions.

**Language**
- For non-native readers: short sentences, no idioms, no double negatives, one idea per stem. Define a term
  in the stem only if the question is not testing that term.
- Case-insensitive short-answer matching follows the server's case folding, which can fail for some letters
  (e.g. Turkish İ/ı). Avoid such letters in typed answers, or list every spelling as a correct answer.

**Feedback (this is the lesson)**
- Each wrong option names its misconception: what the student probably thought and why it is wrong. Never
  write just "Incorrect".
- The correct option explains why it is right. Never write just "Correct".
- The general feedback starts with `<p><strong>Learning outcome:</strong> …</p>` and then gives a short worked
  explanation. For a coding question, it lists the common pitfalls.

**Distractors**
- Base each distractor on a real, typical mistake (off-by-one, wrong precedence, confusing two terms) and
  compute it from that mistake. Make sure it differs from the key.
- Make the options similar in length and form, and grammatical with the stem. The correct option must not be
  the longest or the only precise one. Use 4 options (3 when only 3 make sense).

**Variety, order and vocabulary**
- Order the questions of a quiz in the order of its learning outcomes, so the quiz walks through the topic
  step by step. Every outcome is checked by at least two questions. (The quiz may still shuffle questions in
  Moodle; the order is for the bank and the review.)
- Test each outcome in several ways: recall a term, trace or predict, spot the error, fill in the missing
  part, translate between forms (words, formula, code, diagram), apply, and write code. Never repeat an idea
  with only the numbers changed.
- About 25–30% of each quiz practices vocabulary. Ask about each term from several directions (definition to
  term, term to example, find the term in context). Tag these questions `terminology`.

**Hidden difficulty, names, tags, categories, files**
- Name each question `<QuizPrefix>_<code><NN>`, where the prefix has no spaces, for example
  `Quiz1Fundamentals_K01` or `Fractions_K01`. Number each code from 01 with no gaps, restarting for every
  quiz. A rough guide: K = recall or one step; T = apply, or trace several steps; M = multi-step reasoning,
  subtle cases, error analysis, writing programs.
- The K/T/M codes are this skill's own. Do not confuse them with a syllabus's cognitive levels (ISTQB K1–K3).
  Record the syllabus link as a separate tag, for example `istqb-FL-1.2.3`.
- Never use words that reveal difficulty in names, tags, stems, options or feedback: easy, hard, medium,
  simple, simply, basic, advanced, difficult, tricky, trivial, level, beginner, intermediate, expert,
  challenging, elementary (and their forms). A word may appear only where it is the subject's own term, such
  as "level" in a tree topic or "test level" in testing, and only when the teacher agrees.
- Tags on each question: the quiz prefix, the week (e.g. `week06`) if used, the code letter, the syllabus
  objective if used, and `terminology` where it applies.
- **One category per quiz** (default `$course$/top/<QuizPrefix>`, e.g. `$course$/top/Quiz1Fundamentals`).
  Only that quiz's questions go in it, so the teacher can build the quiz by adding the whole category or
  random questions from it. Use `$course$/top/General` only if the teacher asks.
- Use one file per quiz per type, named `<quiz_file>_<type>.xml` (types: `multiple_choice`, `true_false`,
  `short_answer`, `numerical`, `matching`, `cloze`, `drag_drop`, `select_missing_words`, `coderunner`), e.g.
  `quiz1_fundamentals_multiple_choice.xml`. Above the per-file limit, split the file evenly into `_1`, `_2`, …
  **Every file of one quiz starts with the same category entry**, so all of them land in one category.

## Verify every answer key

- Compute each key and each "mistake" distractor with a tool: run the code snippet, evaluate the arithmetic
  in Python, trace the pseudocode with a small interpreter. Never type a program's output from memory.
- Check every syllabus-based key against the syllabus text itself (section number in the decisions log).
- Compile code the way the grading server will. Jobe compiles C with `gcc -Wall -Werror -std=c99`, so every
  warning fails (an unused variable, `if (x = 0)`, `1 <= x <= 10`). Also check with strict flags
  (`-std=c11 -pedantic -Wall -Wextra`). For C++, set the standard explicitly (see CodeRunner below).
- For a CodeRunner question, run the reference solution on every test. Also write 1–2 typical wrong
  solutions and confirm that each one fails at least one test.
- Parse every XML file before you deliver it (for example `python3 -c "import xml.dom.minidom,sys;
  xml.dom.minidom.parse(sys.argv[1])" file.xml`).
- If you cannot run code in your environment, say so plainly, and mark the affected keys as hand-checked. Do
  not call them verified.

## Choosing a question type

| content | type |
|---|---|
| vocabulary, definitions | matching, cloze dropdowns, true/false, multiple choice, drag and drop / select missing words |
| one exact number | numerical (with tolerance), cloze NUMERICAL blank |
| a word or symbol with one spelling | short answer (state the format) |
| rules, reasons, which one is wrong | multiple choice with feedback on each misconception |
| several steps of one situation | cloze, one blank per step |
| writing a program | CodeRunner: exact input/output spec, at least 4 tests including edge cases, 1–2 shown as examples, at least 1 hidden |
| code that needs a browser, network or third-party package (UI automation, scraping, API calls) | code reading: multiple choice, cloze or fill-in-the-missing-line — not CodeRunner |
| reading a diagram | multiple choice or numerical with an image |

## Moodle XML

**File.** Each file is one document. The first "question" sets the category, so every file imports into the
right place. Save files as UTF-8. Put all HTML in CDATA, and put code in `<pre><code>…</code></pre>` with
`< > &` escaped.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<quiz>
<question type="category"><category><text>$course$/top/Quiz1Fundamentals</text></category>
  <info format="html"><text><![CDATA[Quiz 1: Fundamentals of Testing]]></text></info><idnumber></idnumber></question>
<!-- questions -->
</quiz>
```

**Common head and tail** of every question (`TYPE`: multichoice, truefalse, shortanswer, numerical, matching,
cloze, ddwtos, gapselect, coderunner). Leave out `defaultgrade` for cloze, because its blanks carry the marks
(1 per blank). Use penalty `0.0000000` for self-study and, for example, `0.3333333` for graded quizzes. If you
fill `idnumber`, make it unique within the category (the question name is a good choice); otherwise leave it
empty.

```xml
<question type="TYPE">
  <name><text>Quiz1Fundamentals_K01</text></name>
  <questiontext format="html"><text><![CDATA[<p>Stem…</p>]]></text></questiontext>
  <generalfeedback format="html"><text><![CDATA[<p><strong>Learning outcome:</strong> …</p><p>Explanation…</p>]]></text></generalfeedback>
  <defaultgrade>1.0000000</defaultgrade><penalty>0.0000000</penalty><hidden>0</hidden><idnumber></idnumber>
  <!-- type-specific part -->
  <tags><tag><text>Quiz1Fundamentals</text></tag><tag><text>week01</text></tag><tag><text>K</text></tag><tag><text>istqb-FL-1.2.3</text></tag></tags>
</question>
```

**Multiple choice** (one correct option, fraction 100; the others 0):
```xml
<single>true</single><shuffleanswers>true</shuffleanswers><answernumbering>abc</answernumbering>
<showstandardinstruction>0</showstandardinstruction>
<correctfeedback format="html"><text></text></correctfeedback>
<partiallycorrectfeedback format="html"><text></text></partiallycorrectfeedback>
<incorrectfeedback format="html"><text></text></incorrectfeedback>
<answer fraction="100" format="html"><text><![CDATA[operands]]></text>
  <feedback format="html"><text><![CDATA[Why this is right…]]></text></feedback></answer>
<answer fraction="0" format="html"><text><![CDATA[operators]]></text>
  <feedback format="html"><text><![CDATA[The misconception…]]></text></feedback></answer>
```

**True/false** (both answers present, each with feedback):
```xml
<answer fraction="0" format="moodle_auto_format"><text>true</text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback></answer>
<answer fraction="100" format="moodle_auto_format"><text>false</text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback></answer>
```

**Short answer.** The response is trimmed before matching. `*` is a wildcard, so write a literal star as
`\*`. Put the correct answer first and end with a `*` catch-all worth 0. Set `usecase` to 1 for
case-sensitive matching.
```xml
<usecase>0</usecase>
<answer fraction="100" format="moodle_auto_format"><text><![CDATA[C]]></text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback></answer>
<answer fraction="0" format="moodle_auto_format"><text><![CDATA[67]]></text>
  <feedback format="html"><text><![CDATA[misconception…]]></text></feedback></answer>
<answer fraction="0" format="moodle_auto_format"><text><![CDATA[*]]></text>
  <feedback format="html"><text><![CDATA[hint for any other answer…]]></text></feedback></answer>
```

**Numerical.** Answers are plain numbers. Give each answer a `<tolerance>`, after its feedback. End with a `*`
catch-all. Units are off.
```xml
<answer fraction="100" format="moodle_auto_format"><text><![CDATA[7]]></text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback><tolerance>0</tolerance></answer>
<answer fraction="0" format="moodle_auto_format"><text><![CDATA[7.25]]></text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback><tolerance>0</tolerance></answer>
<answer fraction="0" format="moodle_auto_format"><text><![CDATA[*]]></text>
  <feedback format="html"><text><![CDATA[…]]></text></feedback><tolerance>0</tolerance></answer>
<unitgradingtype>0</unitgradingtype><unitpenalty>0.1000000</unitpenalty><showunits>3</showunits><unitsleft>0</unitsleft>
```

**Matching** (at least 3 pairs). The stems are HTML, so code and images go there. The choices are plain text
and must not contain `< > &`. Add an extra wrong choice as a subquestion with an empty stem. Matching has no
per-pair feedback, so the partially correct and incorrect feedback must explain every pair.
```xml
<shuffleanswers>true</shuffleanswers>
<correctfeedback format="html"><text><![CDATA[<p>All pairs are correct.</p>]]></text></correctfeedback>
<partiallycorrectfeedback format="html"><text><![CDATA[<ul><li>each pair explained</li></ul>]]></text></partiallycorrectfeedback>
<incorrectfeedback format="html"><text><![CDATA[<ul><li>each pair explained</li></ul>]]></text></incorrectfeedback>
<shownumcorrect/>
<subquestion format="html"><text><![CDATA[<p><code>%</code></p>]]></text>
  <answer><text><![CDATA[remainder operator]]></text></answer></subquestion>
<subquestion format="html"><text></text>
  <answer><text><![CDATA[distractor choice]]></text></answer></subquestion>
```

**Cloze** (`type="cloze"`, no type-specific part, no `defaultgrade`). The blanks go in the question text:
- Dropdown: `{1:MCS:=right#why right~wrong#misconception~wrong2#misconception}` (`MCS` shuffles the options;
  `MC` keeps their order).
- Number: `{1:NUMERICAL:=7:0#why~7.25:0#misconception~*#hint}` (the form is `value:tolerance`).
- Word: `{1:SA:=word#why~wrongword#misconception~*#hint}` (`SAC` is case-sensitive).
- Inside a blank, write `}` as `\}` and `#` as `\#`. A `~` can never appear inside a blank. An answer must
  not start with `=` or end with `&`. The text inside a blank is HTML-decoded once, so a visible `<` in its
  feedback is written `&amp;lt;`. Tags such as `<code>` can be used in a blank's feedback. Keep dropdown
  options plain words, and put options that contain `< > &` (such as `&&`) in normal multiple choice.
- Give every option feedback, use exactly one correct option per dropdown (no partial credit), and end every
  NUMERICAL and SA blank with a `*` catch-all.

**Drag and drop into text** (`ddwtos`) and **select missing words** (`gapselect`). The text contains `[[n]]`,
where n is the 1-based number of the correct choice in the order the choices are listed. Choices are plain
text without `< > &`, and each one has a `<group>`. For `gapselect`, each gap's dropdown shows its group, so
every group needs at least 2 options. For `ddwtos`, a choice that fills several gaps needs `<infinite/>`.
There is no per-choice feedback, so list each distractor's misconception in the partially correct and
incorrect feedback. Include at least one distractor.
```xml
<shuffleanswers>1</shuffleanswers>
<correctfeedback format="html"><text><![CDATA[<p>…</p>]]></text></correctfeedback>
<partiallycorrectfeedback format="html"><text><![CDATA[<ul><li><code>self</code>: misconception…</li></ul>]]></text></partiallycorrectfeedback>
<incorrectfeedback format="html"><text><![CDATA[same list]]></text></incorrectfeedback>
<shownumcorrect/>
<dragbox><text>this</text><group>1</group></dragbox>        <!-- gapselect: <selectoption> … </selectoption> -->
<dragbox><text>self</text><group>1</group></dragbox>
```

**Images.** Embed each image as a base64 PNG inside the element whose text references it. Moodle serves SVG
as a download instead of showing it, and inline SVG breaks when a teacher edits the question. Always give alt
text, and when the picture is the question, make the alt text describe the picture without giving the
answer away. Draw the image from the same data you used to compute the key. Keep each file under about
1.5 MB (many sites refuse uploads over 2 MB).
```xml
<questiontext format="html"><text><![CDATA[<p><img src="@@PLUGINFILE@@/Topic_K09_fc.png" alt="…" width="225" height="426"></p>]]></text>
  <file name="Topic_K09_fc.png" path="/" encoding="base64">iVBORw0…</file></questiontext>
```

**CodeRunner.** When a field is empty, Moodle takes its value from the prototype on import. The fields
below must still be present. Prototypes: `c_program`, `cpp_program`, `python3` (whole programs, stdin to
stdout), and `cpp_function` (the answer is functions or classes, and each test has `testcode`).
```xml
<coderunnertype>c_program</coderunnertype><prototypetype>0</prototypetype><allornothing>1</allornothing>
<penaltyregime>0</penaltyregime><precheck>0</precheck><hidecheck>0</hidecheck><showsource>0</showsource>
<answerboxlines>18</answerboxlines><answerboxcolumns>100</answerboxcolumns>
<answerpreload><![CDATA[#include <stdio.h>

int main(void)
{
    
    return 0;
}
]]></answerpreload>
<globalextra></globalextra><useace></useace><resultcolumns></resultcolumns><template></template>
<iscombinatortemplate></iscombinatortemplate><allowmultiplestdins></allowmultiplestdins>
<answer><![CDATA[reference solution]]></answer><validateonsave>1</validateonsave>
<testsplitterre></testsplitterre><language></language><acelang></acelang><sandbox></sandbox><grader></grader>
<cputimelimitsecs></cputimelimitsecs><memlimitmb></memlimitmb><sandboxparams></sandboxparams>
<templateparams></templateparams><hoisttemplateparams>1</hoisttemplateparams><extractcodefromjson>1</extractcodefromjson>
<templateparamslang>twig</templateparamslang><templateparamsevalpertry>0</templateparamsevalpertry>
<templateparamsevald>{}</templateparamsevald><twigall>0</twigall><uiplugin></uiplugin><uiparameters></uiparameters>
<attachments>0</attachments><attachmentsrequired>0</attachmentsrequired><maxfilesize>10240</maxfilesize>
<filenamesregex></filenamesregex><filenamesexplain></filenamesexplain><displayfeedback>1</displayfeedback>
<giveupallowed>0</giveupallowed><prototypeextra></prototypeextra>
<testcases>
  <testcase testtype="0" useasexample="1" hiderestiffail="0" mark="1.0000000">
    <testcode><text></text></testcode>
    <stdin><text><![CDATA[17 5
]]></text></stdin>
    <expected><text><![CDATA[Quotient: 3
Remainder: 2]]></text></expected>
    <extra><text></text></extra>
    <display><text>SHOW</text></display>   <!-- HIDE for hidden tests -->
  </testcase>
</testcases>
```
- The stem gives the exact input and output format, says "no prompts", and shows a sample. The default
  grader ignores trailing spaces on each line and trailing blank lines, and nothing else.
- **The Jobe sandbox has no browser and no network, and usually only the standard library** (no pytest,
  requests, Selenium, BeautifulSoup). Ask the teacher what is installed. Questions that need those go to the
  code-reading types in the table above. For testing courses, a CodeRunner task can still ask the student to
  write test functions with plain `assert` or `unittest` against a given function.
- Every warning is a compile error on Jobe (see Verify). For C++, set
  `<sandboxparams>{"compileargs": ["-Wall", "-Werror", "-std=c++17"]}</sandboxparams>` so the standard is
  fixed. The `cpp_function` template already includes iostream, fstream, string, cmath, vector and algorithm,
  with `using namespace std;`. Any other header must go in the answer.
- `cpp_function` (like other combinator templates) runs **all tests in one program**, so static or global
  state carries over between tests. Check the combined program as well as each test alone.
- Java: Jobe treats any javac output, warnings included, as a compile error. `java_class` turns
  `public class` into `class` but leaves `public interface` and `public abstract class` public, so tell
  students to leave out `public`. `java_method` runs inside a test class, so the answer cannot have imports.
- Python runs on whatever python3 the server has, so use only features of that version.
- With `allornothing` 1, one failing test scores 0. That is fine for practice. For a graded exam, use 0 and
  give each test a `mark`, then state in the stem that code that does not compile scores 0 and partly working
  code earns partial marks.

## Graded exams

- Use a separate category, so the exam stays out of the practice pool. Set the marks in `defaultgrade`
  (each cloze blank is worth 1).
- Do not reuse practice-bank stems. Read every question for clues that give away another question's answer.
- Keep a coding exam question small: few variables, short code, plain output with no fiddly formatting.

## Self-check before each delivery

- [ ] Each file parses as XML, is UTF-8, starts with the category entry, and holds 1–10 questions (or the
      agreed limit) of a single type.
- [ ] All files of one quiz use the same category, and no other quiz uses it. The quiz has the agreed number
      of questions (default 10–25) in outcome order, and every outcome is checked at least twice.
- [ ] Each name follows the pattern, with numbering per code that has no gaps or duplicates. Each tag is
      right. Every filled `idnumber` is unique. No difficulty word appears anywhere.
- [ ] Each multiple choice question has exactly one 100% option and at least 3 options. Every option has
      feedback that explains something. Every short answer and numerical question ends with a `*` catch-all.
- [ ] Every general feedback starts with "Learning outcome:".
- [ ] No matching, drag or select choice contains `< > &`. Every cloze blank follows the cloze rules.
- [ ] Code in the HTML is escaped (`&lt;iostream&gt;`, not `<iostream>`). Every image is an embedded PNG
      with alt text.
- [ ] Every key was computed or checked against its source, and every CodeRunner reference passes its tests
      with the server's flags. No question is copied from an official sample exam.
- [ ] You read every question as a student would: is the stem unambiguous, does each feedback match its
      option, is nothing from a later topic used?

## Importing (tell the teacher)

Go to Question bank → Import, choose the format "Moodle XML format", keep "Get category from file" checked,
and upload one file at a time. All files of one quiz land in that quiz's category. Several files can be
merged into one: a single category entry followed by all the questions, kept under the upload limit. On a
new site, first import one file of each type (especially CodeRunner and image questions) and preview a few
questions. Re-importing a file creates duplicates, so when adding questions later, deliver a file with only
the new ones.

To build the quiz: create the Quiz activity titled `Quiz <N>: <Topic>`, then Add → from question bank →
select the quiz's category → select all (or Add → a random question, from that category, N questions).

## Recommended quiz settings (tell the teacher)

For self-assessment quizzes:
- Attempts allowed: unlimited. Grading method: highest grade.
- Question behaviour: "Interactive with multiple tries" (feedback after each try; penalty 0 means no
  deduction), or "Immediate feedback" if one try per question per attempt is wanted.
- Shuffle within questions: yes. Question order: as in the bank (outcome order) unless the teacher prefers
  shuffled.
- Review options: show whether correct, marks, specific feedback, general feedback and right answer —
  immediately after the attempt and later.
- Time limit: none. New page: every 5 questions (or every question on mobile-heavy courses).