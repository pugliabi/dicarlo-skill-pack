---
name: model-shopping-cart
description: Assemble a small, focused semantic model by picking tables and measures from a larger model or catalog and automatically pulling in everything they depend on. Use this whenever someone wants a "mini model", a subset or slice of an enterprise model for one team or one agent, a thin model for a specific report, says the main model is too big or confusing, or describes choosing tables and measures off a list and getting a model built.
---

# Model shopping cart

Large models overwhelm people and agents alike: eighteen fact tables, thirty dimensions, and no clue which belong together. The answer is a small model for a specific purpose that still agrees with the big one. Think of it as shopping: walk the catalog, put a few measures and tables in the basket, check out, and receive a model that contains those items and exactly what they need to work.

**Check first** whether the organisation already has a tool that carves mini models from a master model. If it does, use that; this skill is for when it does not.

## Workflow

1. **Show the catalog.** From the source model (or an OSI file), list measures grouped by folder and tables grouped by role (fact, dimension), each with its description. Offer search; do not dump four hundred measures.
2. **Fill the basket.** The person picks measures and, optionally, tables. Start from measures: people know which numbers they want long before they know which tables hold them.
3. **Compute the closure.** For everything in the basket, pull in what it depends on:
   - Measures referenced by the chosen measures, recursively.
   - Columns and tables those measures read.
   - Relationships between included tables, and any dimension needed to connect them.
   - The date table, if any time intelligence is used.
   - Calculation groups, format strings and security roles that apply to included tables.
4. **Show the receipt before building.** List what was chosen, what was added and why ("Date added: Sales YTD uses it"). Flag anything large pulled in by a single small dependency; the person may prefer to drop the measure.
5. **Build the model.** Write TMDL containing only the closure. Point the tables at the **same physical source** as the master (Direct Lake onto the same Delta tables where possible) so no data is copied and nothing can drift.
6. **Carry the definitions, do not rewrite them.** Measure expressions, descriptions and formats are copied exactly. Annotate each object with the master model and object it came from.
7. **Verify.** For each chosen measure, run the same query against master and mini and compare.

## Rules

- **The master owns the definitions.** If a measure is wrong, it is fixed in the master and the mini is rebuilt. Editing a copied measure in the mini model is how two versions of "revenue" start.
- **Security comes along.** If a table has row-level security in the master, the mini model must carry the same roles. Never produce a subset that exposes more than the original.
- **Keep the basket.** Save the list of chosen items as a small file beside the model. Rebuilding after the master changes is then one command, and drift can be checked by diffing.
- **Say what was left out.** If a chosen measure behaves differently without a table that was excluded (for example a filter through a dimension not included), warn before building.
- **Small on purpose.** If the closure approaches the size of the master, the request is not a mini model. Say so.

## The deliverables

- The mini model as TMDL.
- `basket.json`: the chosen items and the source model.
- A short receipt: chosen, added by dependency, security carried, verification results.

## Check before you finish

- Every chosen measure returns the same value in master and mini for at least two filter states.
- Security roles on included tables are present.
- No table was copied; all point at the master's source.
- The basket file is saved.
