---
name: knowledge-catalog-cards
description: Write a short knowledge card for each table in a lakehouse or model - what it is, its grain, who owns it, how fresh it is, which copy to build from, and its quirks - stored next to the data so people and agents read the same thing. Use this whenever someone wants to document tables, build a data catalog or knowledge base for agents, capture tribal knowledge, says agents pick the wrong table or "don't know our business", or mentions a knowledge catalog, knowledge graph or ontology for their data.
---

# Knowledge catalog cards

What an agent needs to use a table well is rarely in the table: which of three copies is the trusted one, what a row represents, why March looks odd. That knowledge lives in people's heads and meeting notes. A knowledge card writes it down, one table at a time, in a plain file next to the data. No new product to learn. One generic way to read cards then works for every table.

This is deliberately modest. A full ontology is a large project that often stalls. Cards can be written this afternoon, are useful from the first one, and can feed something more formal later.

## The card

One markdown file per table, named after the table (`gold.sales.md`). A blank copy is in `assets/card-template.md`:

```markdown
---
table: gold.sales
kind: fact
owner: Dana Ruiz
steward: Sales Operations
updated: 2026-03-01
status: trusted            # trusted | use with care | do not use
---

## What it is
One line. "Invoiced sales, one row per invoice line."

## Grain
Exactly what one row is, and the key that makes it unique.

## Use this for / not for
- Use for: revenue, units, discount analysis.
- Not for: orders not yet invoiced (see gold.orders).

## Which copy to use
This table exists in three places. Build from **<this one>**. The others are <what and why they exist>.

## Freshness
Loaded daily by 06:00 from <source>. Latest data is yesterday.

## How it is built
Source systems, the pipeline or notebook that writes it, and the main transformations in two or three lines.

## Business rules
Plain-language rules baked into the data. "Returns appear as negative lines dated on the return date."

## Known quirks
What trips people up. "Region is blank before 2023." "Customer 9999 is test data."

## Key columns
Only those that need explaining.

## Questions it answers
Three to five real questions, with the measure or column that answers each.

## Sources
Links to the meeting notes, tickets or documents this card draws on.
```

## Workflow

1. **List the tables** and choose where to start: the tables most used by reports and agents, not alphabetical order.
2. **Gather what is knowable from the system:** columns and types, row counts, last load, the notebook or pipeline that writes the table, downstream models and reports.
3. **Gather what is knowable from people's writing:** meeting notes, documentation, tickets, comments in the code. Link what you use.
4. **Draft the card.** Fill in what the evidence supports.
5. **Mark every gap.** Where you do not know, write `Unknown - ask <who would know>`. A confident guess in a catalog is worse than a blank, because the next reader cannot tell it was a guess. "Who would know" must be a person or team the evidence names. If the evidence names nobody, write `Unknown - nobody identified yet` and make finding that person your first question; "ask whoever owns it" tells the reader nothing.
   - **Where the data could settle a gap, write the check.** Whether a key is unique, whether amounts are signed, which codes a column holds: give the query that would answer it and mark it "not yet run" if you could not run it. That turns an unknown into a five-minute task for the owner.
   - **Keep observation and conclusion apart.** "The v2 snapshot has 406,343 fewer rows than the raw table" is an observation. "The build drops 406,343 rows" is a conclusion you have not shown. A person who decides what region values mean is not thereby the steward of every table.
6. **Ask the owner the gaps,** as a short list of specific questions. Grain, which copy, and known quirks are the three that only people can answer.
7. **Store the cards next to the data:** a `knowledge/` folder in the lakehouse files, or the repository that holds the pipeline. Keep an `index.md` listing every card with its one-line summary and status.
8. **Check the cards** with `python scripts/check_cards.py <knowledge folder>`. It confirms each card has its frontmatter, a valid status, the required sections, a grain and a "which copy" answer (or Unknown with who to ask), and that the index lists every card.
9. **Tell agents how to use them** by adding a few lines to the project's agent instructions (below; the same text is in `assets/agent-instructions.md`). Add to the existing instructions file; do not replace what is there. When a table has more than one copy, also put the answer itself in the instructions, one line per subject: "Sales: use `gold.sales_v2`. Do not use `gold.sales` (frozen June 2025, excludes returns)." An agent in a hurry reads the instructions and may never open a card, so the one fact that stops the wrong choice has to be where it will be seen.

## Match the size of the job

Asked for one card, write one card. If a `knowledge/` folder and index already exist, add to them. If they do not, deliver the card, and offer the index and the agent instructions in a sentence; do not restructure someone's project around a single file they asked for. Asked to document a lakehouse or stop agents choosing the wrong table, do the whole workflow.

Leave out optional sections you have nothing to say in. "Key columns: none need explaining" is noise. Grain, owner, status, which copy to use, freshness and known quirks always stay, even when the answer is Unknown.

## Agent instructions to add

```markdown
Before using a table, read its card in `knowledge/<table>.md`.
- If status is "do not use", stop and say which table to use instead.
- Use the grain and business rules as stated; do not infer your own.
- If there is no card, say so, proceed carefully, and note that a card is needed.
```

## Rules

- **Only write what is evidenced.** Every claim comes from the system, a linked source, or a named person's answer.
- **Short.** A card should be readable in a minute. Long cards go stale and unread.
- **One card per table, one place.** If the same table is described in two documents, they will disagree.
- **Cards describe meaning, not syntax.** Column types are already in the system. Spend the words on what the system cannot say.
- **Date every card,** and treat a card older than six months on a changing table as "use with care".
- **A specific measure or department rule is knowledge, not a skill.** It goes on a card, where it is discoverable, not in a separate skill per model.

## Check before you finish

- Each card states grain, owner, status and which copy to use, or marks them Unknown with who to ask.
- Nothing is asserted without a source.
- The index lists every card.
- The agent instructions are in place (when the job was the whole catalog, not a single card).
- Your reply claims only what you did: a query you wrote and could not run is described as not run.
