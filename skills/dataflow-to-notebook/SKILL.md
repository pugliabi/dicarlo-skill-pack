---
name: dataflow-to-notebook
description: Convert a Dataflow Gen2 into a Fabric notebook that produces the same tables, then prove it by running both and comparing the output. Use this whenever someone wants to migrate, rewrite, replace or "rip out" a dataflow, move from Power Query to a notebook, speed up or cut the cost of a slow dataflow, or put dataflow logic under source control and tests.
---

# Dataflow to notebook

Dataflows are a good way to start: point, click, get a table. They become a cost when the logic grows, runs slowly, and cannot be reviewed, tested or diffed. A notebook holds the same logic as code. The conversion is only finished when both produce the same data; a notebook that merely looks equivalent is a rewrite nobody can trust.

## Workflow

1. **Get the dataflow's definition.** Retrieve it through the Fabric item definition interface; it contains the Power Query (M) script and query metadata. Check current documentation for the exact call and part names. Keep the original files beside the notebook as the reference.
2. **Inventory the queries.** For each query record:
   - Whether it loads to a destination or is a helper referenced by others.
   - Its source: connector, connection, and whether it goes through a gateway.
   - Its destination: lakehouse or warehouse, table name, update method (replace or append), and any column mapping.
   - Parameters and their values.
   - Each applied step, in order, with its name.
3. **Flag what will not translate directly,** before writing any code. Read `references/power-query-to-code.md` first: it lists what Power Query does quietly (culture-based parsing, error rows, case-sensitive text, how nulls compare, which duplicate is kept, join kinds) and what code must do to match. Then flag:
   - Connectors with no notebook equivalent, or on-premises sources reached through a gateway.
   - Steps that depend on Power Query behaviour (automatic type detection, locale-specific parsing, error rows silently removed).
   - Incremental refresh settings.
   Tell the person; some of these change the plan.
4. **Translate query by query.** One function per query. Keep the original step names as comments above the code that implements them, in the same order, so a reviewer can read the two side by side. Use Spark for large tables; plain Python with a dataframe library is fine for small reference tables.
5. **Make the hidden rules explicit.** Power Query does things quietly that code must do deliberately:
   - Column types: set each one explicitly.
   - Nulls versus empty strings; trimming; text case in joins and de-duplication.
   - Date and number parsing: state the locale.
   - Row order: do not rely on it; sort explicitly where a step depended on it (for example "keep first row per group").
6. **Write to a test location first.** Same table names, a separate schema or lakehouse. Do not write over the dataflow's output.
7. **Run both, then compare each output table** with `python scripts/compare_tables.py <dataflow output> <notebook output> --key <business key>`. It accepts CSV or Parquet, ignores row and column order, and reports:
   - Row count.
   - Column names and types.
   - Per column: null count, distinct count, and min, max and sum for numbers and dates.
   - A full difference on the business key: keys on one side only, duplicate keys, and which columns differ for which keys.
   It exits 0 only when the tables are identical. Paste its verdict for each table into the report.
8. **Report the comparison** and stop. Cut-over is the person's decision.

**Compare what you deliver.** The comparison must be of output produced by the notebook you hand over, run as it is. If you prove equivalence for a look-alike (a pandas version of a Spark notebook, say) and deliver the other one, you have proved nothing about the delivered code: say so in those words, and do not include cut-over steps for code that has never run. When the target engine is not available where you are working, prefer delivering code you can run here plus a note on what changes for the target, over code you cannot run plus a twin.

## Comparison report

```
Table            Rows (DF / NB)     Schema    Column checks     Verdict
dim_customer     18,204 / 18,204    match     14 of 14 match    identical
fact_orders      2,113,880 / 2,113,902  match  amount sum differs by 1,204.50   DIFFERENT
  -> 22 extra rows in notebook: dataflow dropped rows with unparseable dates (step "Changed Type")
```

Explain every difference by naming the step that causes it. "Close enough" is not a verdict; either the tables match or you know exactly why they do not.

## Rules

- **Do not switch anything over.** Leave the dataflow running and its schedule untouched until the person says otherwise.
- **Do not improve the logic during migration.** If a step looks wrong, or the person asks for a fix along the way, reproduce the existing behaviour first and prove equivalence. Then deliver the fix as a separate change that is off until they confirm: a clearly named switch defaulting to the old behaviour, or a second version. Hand over both outputs (matching, and with the fix) and say which rows differ and what that does downstream. Mixing a migration with fixes makes differences impossible to explain, and a fix that is on by default means the first run in production already disagrees with the dataflow.
- **Ship what the notebook needs.** If the notebook calls `compare_tables.py` or any other helper, put a copy beside it.
- **Credentials stay out of the notebook.** Use connections, workspace identity or a secret store.
- **Document as you go.** A markdown cell above each function saying which dataflow query it replaces.

## Check before you finish

- Every loading query has a function and a comparison row.
- Every difference is traced to a named step.
- The original M script is saved beside the notebook.
- The dataflow and its schedule are unchanged.
