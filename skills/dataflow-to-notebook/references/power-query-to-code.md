# Power Query behaviour that code must reproduce on purpose

Read this before translating. Each row is something a dataflow does quietly. A notebook that
ignores it will run, look right, and produce different rows. Where a row says "confirm", test it
on the real data with `scripts/compare_tables.py` instead of trusting this table.

## Contents

1. Types and parsing
2. Errors
3. Nulls and text comparison
4. Row order, duplicates and joins
5. Common step translations
6. How to find the cause of a difference

## 1. Types and parsing

| Dataflow behaviour | What the notebook must do |
|---|---|
| `Table.TransformColumnTypes(..., "en-US")` parses with a culture. `3/4/2024` is 4 March under en-US and 3 April under en-GB. | Parse with the same culture, explicitly. Never let the library guess: a guessing parser will read `13/4/2024` one way and `3/4/2024` the other. Accept each format the source really contains, in the culture's order. |
| Number parsing under a culture accepts group separators: `1,500.75` is 1500.75 under en-US. | Strip the culture's group separator before converting. A plain `float("1,500.75")` fails, and the row is lost or nulled. |
| `type number` is a double. `Currency.Type` is fixed decimal with four places. `Int64.Type` is a whole number. | Choose the matching type and say which. Sums of doubles and decimals differ in the last digits. |
| A "Changed Type" step added automatically by the editor reflects the columns as they were that day. | Keep exactly those columns and types. Do not re-infer from today's file. |
| Text columns keep leading and trailing spaces unless a `Text.Trim` step exists. | Trim only where the dataflow trims. |

## 2. Errors

| Dataflow behaviour | What the notebook must do |
|---|---|
| A value that cannot be converted becomes an error in that cell. The row stays. | Convert with errors turned into a marker (null plus a flag column), not an exception and not a silent drop. |
| `Table.RemoveRowsWithErrors(t, {cols})` drops rows with an error in the listed columns only. | Drop rows where conversion failed in those columns. A value that was empty to begin with is null, not an error, and is kept. Keep "failed to convert" and "was empty" apart. |
| `Table.ReplaceErrorValues` substitutes a value for errors. | Replace only the failed conversions. |
| Errors left in a column when the query loads are written to the destination as nulls (confirm for your destination). | If no step removes them, the rows survive with null in that column. |

## 3. Nulls and text comparison

| Dataflow behaviour | What the notebook must do |
|---|---|
| Text comparison is case-sensitive: `[status] <> "cancelled"` keeps `Cancelled`. | Compare case-sensitively. Do not "helpfully" lower-case. Watch the destination too: a warehouse with a case-insensitive collation will filter differently from the dataflow. |
| `null <> "x"` is `true` and `null = null` is `true`. A filter `each [status] <> "cancelled"` keeps rows where status is null. | In Spark and SQL, a comparison with null is null and the row is dropped. Add an explicit `or status is null`. This is the most common cause of a small unexplained row loss. |
| `null` in arithmetic gives null; `null >= 1000` gives null, and an `if` on null raises an error for that cell. | Decide and state what the notebook does for null inputs to a conditional column. |
| A blank field in a CSV arrives as an empty string in a text column and as null in a typed column. | Do not let the reader turn every blank into null for text columns unless a step does so. |

## 4. Row order, duplicates and joins

| Dataflow behaviour | What the notebook must do |
|---|---|
| `Table.Distinct(t, {key})` keeps the first row it meets for each key. With a file source this is file order in practice, though Power Query does not promise it. | Keep the first row in source order: carry a row number from the read and use it to choose. Never rely on a distributed engine's order. Say in the report that the dataflow's own behaviour is order-dependent. |
| `Table.Distinct` compares the key case-sensitively, and after any earlier trim or case step, not before. | Apply the same steps in the same order before removing duplicates. |
| `Table.NestedJoin` defaults to a left outer join. The kind is the last argument; read it. | Use the same join kind. An inner join silently drops rows with no match. |
| A join matches null keys to null keys (confirm on your data). | Spark and SQL do not match null to null. Handle null keys explicitly if they occur. |
| A join to a table with duplicate keys multiplies rows. | Check key uniqueness on the lookup side before joining and compare row counts after. |
| `Table.Sort` before `Table.Distinct` or `Table.FirstN` is doing real work. | Sort explicitly with the same keys and directions, with a tie-breaker. |

## 5. Common step translations

| M | pandas | PySpark |
|---|---|---|
| `Table.PromoteHeaders` | `read_csv(header=0)` | `option("header", True)` |
| `Table.SelectRows(t, each ...)` | boolean mask (mind nulls, section 3) | `filter` (mind nulls) |
| `Table.TransformColumns(t, {{"c", Text.Trim}})` | `df["c"].str.strip()` | `F.trim("c")` |
| `Text.Upper` / `Text.Lower` | `.str.upper()` / `.str.lower()` | `F.upper` / `F.lower` |
| `Table.AddColumn(t, "n", each if ... then ... else ...)` | `np.where` or `Series.map` | `F.when(...).otherwise(...)` |
| `Table.Distinct(t, {"k"})` | `drop_duplicates("k", keep="first")` on source order | `row_number()` over a window ordered by the carried row number |
| `Table.NestedJoin` + `Table.ExpandTableColumn` | `merge(how=...)`, selecting the expanded columns | `join(..., how=...)`, selecting the expanded columns |
| `Table.Group` | `groupby().agg()` | `groupBy().agg()` |
| `Table.RemoveColumns` / `Table.SelectColumns` | `drop` / `[[...]]` | `drop` / `select` |
| `Table.RenameColumns` | `rename(columns=...)` | `withColumnRenamed` |
| `Table.ReplaceValue` | `replace` (whole value) or `.str.replace` (within text): check which the step uses | `F.when` or `F.regexp_replace` |
| `Table.UnpivotOtherColumns` | `melt` | `unpivot` / `stack` |

## 6. How to find the cause of a difference

1. Compare with a key: `compare_tables.py LEFT RIGHT --key <business key>`. It lists keys on one side only and the columns that differ.
2. Take one differing key and follow it through the dataflow's steps in order. The first step where the two diverge is the cause.
3. Name that step in the report. "Rows differ" is not a finding; "the dataflow's Filtered Rows step is case-sensitive and keeps `Cancelled`" is.
