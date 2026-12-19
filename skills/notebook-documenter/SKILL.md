---
name: notebook-documenter
description: Add clear, consistent documentation to an existing data notebook - a header, an outline, and a short explanation before every function and step - without changing what the code does. Use this whenever someone inherits a notebook, hands one over, says a notebook has no documentation or "nobody knows what this does", asks to document or annotate a notebook, or after an agent has written a notebook whose prompts were not saved.
---

# Notebook documenter

When an agent writes a notebook, the prompts that explain it are usually gone by the next day. The code is all that remains, and the next person, or the next agent, has to reverse-engineer intent from it. Documentation written into the notebook travels with the code. The aim is that someone opening it cold can say within a minute what it reads, what it writes, and why each part exists.

## The structure

Every documented notebook has the same shape, so people learn where to look.

**One H1 at the very top:** the notebook's name, followed by a short header block:

```markdown
# Load customer orders

**Purpose:** Builds `silver.orders` from the raw order export, one row per order line.
**Reads:** `bronze.orders_raw`, `bronze.currency_rates`
**Writes:** `silver.orders` (overwrite), `silver.orders_rejected` (append)
**Runs:** Daily at 05:00 from `Orders_Daily_PL`; safe to re-run.
**Owner:** <name or team>
**Parameters:** `run_date` (defaults to yesterday)
```

**H2 for each stage,** in running order: Setup, Read, Clean, Transform, Validate, Write. Use the stages the notebook really has; do not add empty ones.

**H3 only where a stage has distinct parts.** Never deeper than three levels. A deeper outline means the notebook should be split.

**A markdown cell before every function and every significant step,** saying:

- What it does, in one sentence.
- **Why** it exists or why it is done this way, if that is not obvious. This is the part code cannot tell you.
- Anything surprising: an assumption, a business rule, a known quirk in the source.

## Workflow

1. **Read the whole notebook first.** Work out the flow: what comes in, what goes out, in what order. Note parameters, hard-coded values and side effects.
2. **Keep an untouched copy of the original** (for example `<name>.original.ipynb`) before you change anything; step 7 compares against it. Tell the person where the copy is and that it can be deleted once they are happy, so it is not deployed by accident.
3. **Record its current behaviour.** If you can run it safely, capture the output tables' row counts and schemas. If you cannot run it, say so; you will verify by comparing code only.
4. **Write the header.** If you cannot determine the owner or the schedule from the notebook or its pipeline, write "unknown" and tell the person. Do not invent them.
5. **Add the outline and the cells,** top to bottom.
6. **Leave the code cells alone.** Add markdown cells around them; do not edit, merge, split or reorder them. Moving an import or gathering parameters into one cell looks harmless, but it makes the before-and-after comparison harder to trust and helps no reader as much as a sentence saying where the parameters are. Tidy code only if the person asks for it, and then say exactly what moved.
7. **Confirm nothing changed.** Run `python scripts/check_notebook_docs.py <documented>.ipynb --original <original>.ipynb`. It checks the structure (one H1 in the first cell, the header block, nothing deeper than H3, a markdown cell above every function) and that the code cells are the same cells in the same order. Fix what it reports and run it again until it passes, then say in your reply that it passed. (If the person asked you to tidy the code as well, add `--allow-tidy`: it then accepts lines that moved between cells and still lists any line added, removed or edited.) If you captured outputs in step 3, run the notebook again and compare those too.
8. **List what you noticed.** Dead code, hard-coded dates, a step that looks wrong. Report these separately; do not act on them in this pass.

## When they ask you to fix things too

"Document it, and fix the bugs while you're in there" is two jobs, and they are done in order so each can be checked on its own.

1. Finish the documentation pass and verify it against the original (step 7). Keep that version.
2. Then make the fixes as a second pass, in a separate copy or commit: one change at a time, each listed with the line before and after and what it changes in the output.
3. Fix what they named. For anything else you noticed, list it and ask; a "bug" you inferred from reading may be a rule you do not know about.
4. If you cannot run the notebook here, say each fix is untested and what would test it.
5. Update the documentation for whatever the fix changed.

Why not one pass: a reviewer looking at a diff that mixes forty new markdown cells with three changed code lines cannot see the three lines, and "the documentation changed nothing" stops being checkable.

## Writing the explanations

- **Explain intent, not syntax.** "Remove test orders, which the source marks with customer 9999" is useful. "Filter the dataframe" is not.
- **Write business rules as rules.** "An order counts as late if it ships more than 2 days after the promised date."
- **Name the tables and columns** as they are in the code, so search works.
- **Short.** One to three sentences per cell. A wall of text before each cell is skipped by everyone.
- **Say when you are inferring.** "Appears to deduplicate on order id; the reason is not stated in the code."

## Check before you finish

- Exactly one H1, with the full header block.
- No heading deeper than H3.
- Every function has a cell above it.
- Code cells are unchanged, and you said how you verified that.
- Any fix the person asked for is a separate pass, listed line by line, and marked untested if it could not be run.
- Unknowns are marked "unknown", and observations are listed separately.
- Your reply matches the notebook: do not say something is marked or explained in it unless it is.
