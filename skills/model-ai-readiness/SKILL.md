---
name: model-ai-readiness
description: Review a Power BI semantic model for whether an AI agent, a data agent or Copilot can use it reliably, and produce a scored list of what to fix first. Use this whenever someone asks "is my model AI ready", is about to connect a data agent or Copilot to a model, complains that an agent gives wrong or inconsistent answers from a model, or wants to "prep data for AI".
---

# Model AI readiness

An agent reads a semantic model the way a new analyst does on their first day, with no hallway conversations to fill the gaps. If a capable person could not work out from the model alone which table to use and what a measure means, an agent will not either. It will guess, and guess differently each time. So the test is plain: **can someone who has never seen this business answer questions from this model without asking anyone?**

Fix the model before adding instructions on top of it. Instructions that explain a confusing model are a patch; a clear model needs few instructions.

## What to check

Score each area 0 (absent), 1 (partial) or 2 (good), with evidence.

1. **Shape.** Star schema: facts in the middle, dimensions around. Flag snowflaked dimensions, bidirectional relationships, many-to-many relationships and inactive relationships. Each one is a place where the same question can produce two numbers.
2. **Names.** Tables, columns and measures use the words the business says out loud. No prefixes, abbreviations or source-system names. No two objects with near-identical names ("Sales", "Sales Amount", "Total Sales").
3. **Descriptions.** Every measure and every visible column and table has a description that says what it is, how it is calculated in words, and when not to use it.
4. **One way to do each thing.** One measure per business concept. If there are three revenue measures, the descriptions must make the choice obvious, or two should go.
5. **Hidden plumbing.** Keys, sort-by columns and technical columns are hidden. Raw numeric columns that should only be used through a measure are hidden.
6. **Scope.** A model with dozens of unrelated fact tables is too wide for an agent. Look for perspectives, an AI-specific schema selection, or smaller purpose-built models.
7. **Dates.** One marked date table, used by every fact.
8. **Verified questions.** Is there a list of real business questions with their correct answers and the measures that produce them? Without it, nobody can tell whether the agent is right.

## Workflow

1. **Read the model definition,** not just the diagram. Count objects with and without descriptions; list relationship types.
2. **Run the stranger test.** Take five real business questions (ask for them, or derive them from report titles). For each, try to answer using only names and descriptions. Note where you had to guess.
3. **Score** the eight areas with evidence.
4. **Rank the fixes.** Order by how much each fix reduces guessing, not by how easy it is. Ambiguous measures and missing descriptions on the most-used measures usually come first.
5. **Report.** Do not change the model unless asked.

## Report format

```
Model: <name>      Readiness: 9 / 16

Area            Score   Evidence
Shape           1       2 bidirectional relationships (Sales-Customer, Sales-Product)
Descriptions    0       14 of 212 measures described
...

Stranger test:  2 of 5 questions answerable without guessing
  Q3 "Margin by region last quarter": three margin measures, no description distinguishes them

Fix first:
1. Describe the 20 most-used measures (list attached)
2. Collapse or clearly distinguish the three margin measures
3. Make Sales-Customer single direction; move the reverse filter into a measure
```

## Rules

- **Evidence, not opinion.** Every score cites objects by name.
- **Do not recommend agent instructions as the first fix** for something the model should say itself.
- **Be honest about scope.** If the model is fundamentally the wrong shape for agent use, say that a smaller purpose-built model is the answer, instead of listing forty repairs.

## Check before you finish

- All eight areas are scored with named evidence.
- The stranger test used real questions.
- The fix list is ranked and the top three are specific enough to act on today.
