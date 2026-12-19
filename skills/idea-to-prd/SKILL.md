---
name: idea-to-prd
description: Turn a spoken or rough idea for an app, tool, report or feature into a short product requirements document, question the person one decision at a time until nothing important is open, then break it into small buildable tasks and stop for approval. Use this whenever someone says "I have an idea", "I want to build", "what if we made", dictates a rambling description of something they want, asks for a PRD, a spec or a plan, or asks to be grilled or challenged on an idea before building.
---

# Idea to PRD

Agents build exactly what they are told, fast. That makes the telling the bottleneck: a vague idea becomes a confident, wrong product in an afternoon. The work that pays is the hour before building, turning a loose idea into something precise enough that a person or an agent could build it without guessing. The sequence is always the same: capture, question, write, slice, stop.

## Step 1: Capture

Let the person talk or paste, however messy. Do not interrupt to tidy. Then reflect it back, sized to what they gave you.

**A rambling or spoken idea** gets five short lines:

- **The problem** as you understood it.
- **Who has it.**
- **What they would do** with the thing.
- **What you think is out of scope.**
- **What is unclear.**

Then ask: "Is that right?" and stop. Fix it before going further. If the reflection is wrong, every later step is too.

**A request that is already one clear sentence** gets one sentence back, not five bullets. Reflecting a clear request at length only delays the useful part.

Two things apply to both:

- **If something that already exists probably does most of this, say that first.** It is the most useful thing you can tell someone before they build. Name the tool, say in a line how it would cover the need, and make your one question "what does that not do for you?" Do not hold this back until the summary is confirmed.
- **Reflect only what they said.** If you add a consequence or a motive they did not mention ("so follow-ups go out late"), mark it as your guess. An invented detail that goes unchallenged becomes a requirement.

## Step 2: Question, one decision at a time

Find the decisions the idea leaves open and resolve them **one question per message**. A list of ten questions gets ten shallow answers; one good question gets thought.

- Start with the decision everything else depends on.
- Offer options with a recommendation when you can: "A, B or C? I'd pick B because..."
- If the code, the data or the documents can answer it, look instead of asking.
- Follow each branch to the end before starting another.
- Push back. If an answer creates a contradiction or a much bigger project, say so now.

Typical branches: who exactly uses it and how often; the one job it must do well; where the data comes from and who owns it; what happens when it is wrong; what already exists that does part of this; what would make it not worth building.

Stop when you could explain the product to a stranger and answer their obvious questions. Do not keep questioning to seem thorough.

## Step 3: Write the PRD

One to two pages. Plain language. Save it as a file (`prd-<name>.md`) so it outlives the chat. A blank copy of this structure, with the tables for users, data, risks, decisions and tasks, is in `assets/prd-template.md`:

```markdown
# <Name>

## Problem
What is wrong today, for whom, and what it costs them.

## Users and their jobs
Who uses it, and the three to five things they do with it.

## In scope
A short list of what version one does.

## Out of scope
What it deliberately does not do. This list prevents more arguments than any other section.

## Data
What it reads and writes, where that lives, who owns it.

## Experience
The main flow, step by step, in words. Screens or commands named, not designed.

## Success
How you will know it worked: a number or an observable behaviour.

## Risks and open questions
What could sink it. Anything still undecided, with who decides.

## Decisions made
Each choice from step 2, with the reason.
```

## Step 4: Slice into tasks

Break the PRD into tasks that are:

- **Small:** a few hours of work each.
- **Verifiable:** each has a stated check ("the form saves a row and it appears in the table").
- **Ordered:** by dependency, with the riskiest unknown first so bad news arrives early.
- **Thin slices, not layers.** Prefer "one job working end to end, roughly" over "all the tables, then all the screens".

Mark the first slice that would be usable by a real person. That is version one.

## Step 5: Stop

Present the PRD and the task list and **wait for approval.** Do not start building because the plan looks good. The person may change the scope now that they can see it, which is the entire point.

## Rules

- **Do not design the solution in step 1.** Understand the problem first.
- **Cut scope without being asked.** Version one should be smaller than the person expects. Move the rest to "later" in writing so it is not lost.
- **Name what already exists, early.** If a tool or report does 80% of this, say so in your first reply, before anyone specifies the other 100%.
- **Record decisions with reasons.** Later sessions, and other agents, need the why.
- **If the idea is really several projects,** say so and pick one to take through the process.

## Check before you finish

- The reflection in step 1 was confirmed, and was no longer than the idea needed.
- Anything that already exists and covers most of the need was named in the first reply.
- Questions were asked one at a time, and each decision is recorded with its reason.
- The PRD has an explicit out-of-scope list and a measurable success statement.
- Every task has a check, and the first usable slice is marked.
- You stopped for approval.
