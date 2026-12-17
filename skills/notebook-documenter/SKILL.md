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
2. **Record its current behaviour.** If you can run it safely, capture the output tables' row counts and schemas. If you cannot run it, say so; you will verify by comparing code only.
3. **Write the header.** If you cannot determine the owner or the schedule from the notebook or its pipeline, write "unknown" and tell the person. Do not invent them.
4. **Add the outline and the cells,** top to bottom.
5. **Tidy without changing behaviour.** You may: move imports to the top, put parameters in one clearly marked cell, give a cell a title. You may not: rename variables, reorder logic, change a join, "fix" anything.
6. **Confirm nothing changed.** Compare the code cells before and after; they must be identical apart from the permitted tidying. If you captured outputs in step 2, run again and compare.
7. **List what you noticed.** Dead code, hard-coded dates, a step that looks wrong. Report these separately; do not act on them.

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
- Code cells are unchanged apart from the permitted tidying, and you said how you verified that.
- Unknowns are marked "unknown", and observations are listed separately.
