---
name: skill-test-bed
description: Give an agent skill a set of test cases and a repeatable way to run them, so you can tell whether the skill helps and whether an edit made it better or worse. Use this whenever someone writes or changes a skill, asks "does this skill actually work", wants to compare two versions of a skill, is about to share a skill with a team, or worries that tweaking a skill will break what it already does well.
---

# Skill test bed

A skill is instructions that change how an agent behaves. Edit one sentence and behaviour shifts somewhere you were not looking. Without tests, the only way to know is to notice weeks later. A test bed is a small set of realistic tasks with stated expectations, run with the skill and without it. It answers two questions: does this skill make the agent better at the job, and did my change keep it that way?

## What a test case is

A folder under the skill's `evals/` directory:

```
my-skill/
  SKILL.md
  evals/
    flags-a-blank-page/          # the case name says what is being tested
      prompt.md                  # settings block, then the task as a user would type it
      case.yaml                  # the name and what a good result looks like
      graders/
        01-states-width-rule.md  # one checkable statement per file
        02-reports-page-count.md
      files/                     # input files, only if the case needs them
```

`prompt.md`:

```markdown
---
tags: [my-skill]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

The task, exactly as a real person would type it.
```

`case.yaml`:

```yaml
schema_version: "1.1"
name: flags-a-blank-page
expected_outcome: |
  What a good result looks like, in a sentence or two.
```

Each grader file:

```markdown
---
type: llm
focus: trace
weight: 1
---

The reply states that body width plus margins must not exceed the page width.
```

This layout is the one Claude Code's plugin evaluation command reads, so the same cases run by hand or in automation. The format is strict, so let the scripts write and check it:

- `python scripts/new_case.py <skill folder> <case-name> --prompt "..." --expected "..." --grader "..." --grader "..."` creates a case folder with the three kinds of file filled in. Add input files to the case's `files/` folder yourself.
- `python scripts/check_cases.py <skill folder>` checks every case: names, the settings block, `case.yaml`, and each grader. It also warns about graders that read as opinion and about skills with fewer than three cases. Run it after writing or editing cases.

## Choosing cases

Three to six cases cover most skills. Aim for:

1. **The main job.** The task the skill exists for, phrased the way people really ask, typos and vagueness included.
2. **An edge.** Missing input, an awkward variant, something the skill warns about.
3. **A trap.** A situation where the skill's rule matters most because the easy path is wrong. If the skill says "verify before reporting", write a case where skipping verification would look fine.
4. **A near miss.** A task that looks related but should not use this skill, to catch a skill that fires too eagerly or drags its process into the wrong job.
5. **Every past failure.** When the skill gets something wrong in real use, that becomes a case. This is how a test bed earns its value over time.

## Writing graders

A grader is one statement that is plainly true or false of a result.

- **Good:** "The report lists every rule as PASS, FAIL or Not checked."
- **Good:** "No file was modified."
- **Bad:** "The answer is high quality." Not checkable.
- **Bad:** "Uses the skill." Tests the mechanism, not the outcome.

Write graders about the result, not about how the agent got there, unless the process is the point (for example "asked for approval before building"). Use as many as it takes to cover what matters in the case, usually two to five: if the input has four things that should be flagged and one that should not, each needs a grader, or a result that misses one still passes. A grader that passes with or without the skill tells you nothing; replace it.

**Prove each trap.** Before you keep a trap case, work out what the easy, wrong approach would produce on your input and confirm that at least one grader fails on it. A rounding case whose numbers happen to come out right in naive arithmetic, or a "do not flag this" row that nothing would have flagged anyway, looks like a trap and catches nothing.

**Do not grade what only the skill teaches.** A file name, a section title or a status word that the task itself never asks for will fail every run without the skill and tell you nothing about quality. Grade the substance: the right table is named, the unknown is marked, the code is unchanged.

## Running the tests

1. **Run each case twice:** once with the skill available, once without. The without run is the baseline; it shows what the skill adds. When changing an existing skill, the baseline is the previous version.
2. **Use a fresh agent for each run,** with no memory of the skill's development. An agent that helped write the skill will pass its tests by knowing what you meant.
3. **Grade each run** against its graders: pass or fail, with the evidence.
4. **Compare.** Pass rate with versus without. Look at each case, not only the average.
5. **Read the transcripts** of failures and of surprising passes. The numbers tell you where to look; the transcript tells you why.

## Reading the results

- **With the skill fails, without also fails:** the skill is not helping there. Fix the skill.
- **With passes, without fails:** the skill is doing its job on that case.
- **Both pass:** the case does not need the skill. Either the case is too easy or the skill is unnecessary for it.
- **With fails, without passes:** the skill is making things worse. This happens; overly rigid instructions cause it. Fix this first.
- **Slower or costlier with the skill,** for the same result: the skill has waste in it. Trim.

## When you edit a skill

1. Run the cases before the change and keep the results.
2. Make one change.
3. Run again. Any case that went from pass to fail is a regression: understand it before keeping the change.
4. If the edit was prompted by a real failure, add that failure as a case first, see it fail, then fix.

## Rules

- **Realistic prompts.** People do not write tidy requests. Neither should the cases.
- **Do not tune the skill to the cases.** If a fix only helps one case by naming its specifics, it will not generalise. Fix the principle.
- **Keep failing cases** that expose a real weakness, even if you cannot fix them yet. Mark them as known.
- **Tests are not proof.** A handful of passing cases shows the skill works on those. Say that, and keep adding cases from real use.

## Check before you finish

- Each case has a realistic prompt, an expected outcome and checkable graders.
- There is at least one trap and one near miss.
- Results exist for with and without the skill, from fresh agents.
- Regressions from any edit are explained.
