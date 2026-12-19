---
name: empty-model-fake-data
description: Generate realistic synthetic data for a semantic model so its reports render and can be demonstrated without any real data. Use this whenever someone has a model definition but no data access, needs demo or training data, wants to design reports before the pipeline exists, needs test data that is safe to share, or says "fake data", "sample data", "dummy data", "synthetic data" or "a model without data".
---

# Empty model, fake data

A semantic model is a design: tables, keys, relationships, measures. You should be able to see that design working before the real data arrives, and show it to people who must never see the real data. This skill fills a model with data that is invented but behaves like the real thing.

## What "realistic" means here

Random numbers in every column make every chart flat and every relationship pointless. Realistic synthetic data has:

- **Referential integrity.** Every fact row points at a dimension row that exists.
- **Skew.** A few customers buy a lot; most buy a little. A few products dominate. Uniform data hides every design problem that real data would expose.
- **Time shape.** A trend, a weekly rhythm, a season, and a gap or two.
- **Plausible measures.** Quantities are small integers; prices sit in bands by product; margins are positive more often than not.
- **Mess, on purpose.** A few nulls, one long name, a category with a single row, one outlier. Reports must survive these.

## Workflow

1. **Read the model.** List tables, columns with types, keys, relationships with cardinality, and the measures. From the measures, work out which columns must hold sensible values for the measures to return something meaningful.
2. **Classify tables.** Dimensions first, then facts. Find the date table, or note that one is needed.
3. **Agree the size and the story.** Default to small: hundreds of rows per dimension, tens of thousands per fact, two years of dates. Ask whether there is a story to tell ("sales dip in March", "one region underperforms") and build it in. A demo with a visible story lands better than noise.
4. **Generate, seeded.** For a model saved as TMDL: `python scripts/make_fake_data.py generate <Name>.SemanticModel --out <folder> --seed 42 [--dip 2026-03]`. It writes one CSV per table, dimensions first, then facts that sample dimension keys with skewed weights and dates with a trend, a weekly rhythm and a season. Same seed, same files. `--dip` builds a visibly weak month for the story. Column values are chosen from each column's name and type, so read a few rows per table and fix anything implausible for this business before anyone builds on it.
5. **Land it where the model reads.** Delta tables in a lakehouse for Direct Lake, or files for import. Use a separate, clearly named location such as a `synthetic` schema.
6. **Check the keys.** `python scripts/make_fake_data.py check <Name>.SemanticModel <folder>` reads the files back and reports orphan keys per relationship (must be zero) and how skewed each one is. It runs automatically after `generate`.
7. **Bind and refresh,** then check every measure returns a non-blank, plausible value and every relationship filters as expected. The script cannot do this part; if you have no engine to load into, say the measures are untested.
8. **Label it.** The script writes `SYNTHETIC-DATA.md` beside the files. Also put "Synthetic data" in the table descriptions and tell the person to watermark any report built on it.

## Rules

- **Never mix synthetic and real data** in one table or one model that anyone could mistake for production.
- **No real identities.** Invent names, companies, emails and addresses. The script builds every name from made-up syllables and every email ends in `example.invalid`; it reads nothing but the model's structure, and it refuses to write into a folder that already holds other files. Do not copy a few "example" rows from production to seed the generator; structure and statistics are enough.
- **Do not reverse-engineer real distributions from production** unless the person confirms that is permitted. Aggregate shapes can leak information.
- **Keep the generator.** The script copies itself and its settings, seed included, into `<folder>/generator/`. Keep that folder beside the model. Data that cannot be regenerated cannot be fixed when the model changes.
- **Match types exactly.** A key generated as text against a numeric column fails quietly as an empty relationship.

## Check before you finish

- Every relationship has zero orphan keys.
- Every measure returns a plausible, non-blank number at the total level and for at least one slice.
- At least one chart shows visible skew or trend.
- The data is labelled synthetic and the generator script is saved with its seed.
