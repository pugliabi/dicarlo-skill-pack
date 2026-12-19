---
name: osi-to-model
description: Convert an Open Semantic Interchange file (OSI, now Apache Ossie) into a Power BI semantic model written as TMDL, with a report of what translated cleanly and what needs review. Use this whenever someone has an OSI or Ossie YAML file, a Snowflake semantic view or dbt semantic layer exported to OSI, mentions "OSI", "Ossie", "open semantic interchange" or "semantic interchange", or wants a Power BI model generated from a vendor-neutral semantic definition.
---

# OSI to model

Open Semantic Interchange is a vendor-neutral YAML format for semantic models: datasets, fields, keys, relationships and metrics. The project now lives at Apache as **Apache Ossie**; the names OSI and Ossie mean the same specification. This skill reads such a file and writes a Power BI semantic model in TMDL.

## Before you start

**Read the current specification.** The spec is young and still changing. Fetch the core specification and schema from the Apache Ossie repository and note the spec version of the input file. Map against what the spec says today, not against memory. If the file's version is newer than what you can find documented, say so.

Run `python scripts/osi_to_tmdl.py inspect <file>` first. It states the version written in the file, which layout the file uses, the counts, and which expression dialects are present. The layout has already changed between versions (a `semantic_model` list in the first release, the model at the root of the document in later drafts, with different keys for expressions and extensions), which is why the version is the first thing to establish. The script needs PyYAML to read YAML.

## Workflow

1. **Validate the input** against the published schema. Stop on errors; a model built from an invalid file hides the problem.
2. **Map structure.** `python scripts/osi_to_tmdl.py convert <file> --out <folder>` does the mechanical part and writes the model and `mapping-report.md`. These translate mechanically:

   | OSI / Ossie | Power BI (TMDL) |
   |---|---|
   | Dataset | Table, with a partition pointing at the dataset's physical source |
   | Field (dimension-like) | Column, with data type and format |
   | Key | Key column; mark hidden if it is technical |
   | Relationship | Relationship, single direction, with the stated cardinality |
   | Metric | Measure |
   | Descriptions, synonyms, AI context | Descriptions and annotations on the same object |

3. **Translate metrics carefully.** This is where meaning is lost.
   - If the metric carries a DAX expression, use it.
   - If it carries only SQL or another dialect, translate it and **mark the measure as needing review**. The script translates only plain aggregates and ratios of them, marks each one, and writes no measure at all for anything with a filter clause, a CASE, a window, or a `COUNT(*)` that does not say which dataset: it lists those with their SQL for you to write. Write them, mark them the same way, and add them to the report. SQL aggregates over rows it is given; DAX evaluates in a filter context. A translation can be syntactically right and return a different number once slicers are involved.
   - Ratios, distinct counts, and anything with a window or a filter clause need the closest attention.
4. **Choose the storage mode.** If the datasets are Delta tables reachable from OneLake, use Direct Lake so no data is copied. Otherwise use import and write the source expression. Ask if it is unclear where the data physically lives; the OSI file describes meaning, not always location. By default the script writes no partitions and says so. `--storage directlake --sql-endpoint <host> --database-id <id>` writes Direct Lake partitions; never guess those two values.
5. **Write the TMDL** as a model folder. Keep each object's OSI identifier in an annotation so the model can be traced back and re-synced later.
6. **Prove it.** Deploy or open the model, then for every measure run one query and compare it with the same metric computed from the source by its reference SQL. Record match, mismatch or not tested.
7. **Write the mapping report** (below).

## Rules

- **Never invent a relationship or a metric** that the file does not define. If the model needs a date table and the file has none, propose it separately and label it as added.
- **One direction.** Create single-direction relationships. If the file implies many-to-many or bidirectional filtering, flag it for a person to decide.
- **Do not drop what you cannot map.** List it.
- **Names.** Use the file's display names where given; otherwise turn technical names into readable ones and record the mapping.

## Mapping report (the deliverable, alongside the model)

```
Spec version: <x>      Datasets: n      Fields: n      Relationships: n      Metrics: n

Translated cleanly:   <counts>
Needs review:         <measure> - translated from SQL; filter-context behaviour unverified
Could not map:        <item> - <reason>
Added by converter:   <item> - <reason>
Verification:         <measure> matches reference SQL | differs by <x> | not tested
```

## Check before you finish

- The input validated against the current schema, and you stated the spec version.
- Every measure translated from another dialect is marked for review.
- Every measure has a verification result, even if it is "not tested".
- Nothing from the file vanished silently.
