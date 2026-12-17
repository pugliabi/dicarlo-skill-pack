---
name: clustering-advisor
description: Recommend whether and how to apply liquid clustering to Delta tables in a Fabric lakehouse - which columns, how to apply it, and how to measure that it helped - based on how the table is actually queried. Use this whenever someone asks about liquid clustering, CLUSTER BY, partitioning versus clustering, Z-order, slow queries on a large Delta table, OPTIMIZE, or how to lay out a big lakehouse table.
---

# Clustering advisor

Liquid clustering arranges a Delta table's files so that rows with similar values in chosen columns sit together. Queries that filter on those columns can then skip most files. It replaces partitioning and Z-ordering for most tables, and unlike partitioning the choice can be changed later without rewriting the design. It is not free and not automatic: the wrong columns give you maintenance cost with no benefit.

**Check current Fabric documentation first** for which runtime versions support liquid clustering, the exact syntax, and any limits. The feature has moved quickly; do not rely on memory for syntax or defaults.

## Decide whether to cluster at all

Cluster a table when most of these are true:

- It is large enough that queries read many files. A few gigabytes or more is a reasonable starting point; a small table gains nothing.
- Queries usually filter or join on the same few columns.
- Those columns have many distinct values, or the filters are selective.

Do not bother when the table is small, is always read in full, or has no consistent filter pattern.

## Choose the columns

1. **Look at how the table is really queried.** Gather the common filter and join columns from the notebooks, pipelines, SQL endpoint queries and semantic model that read it. Ask the person; do not guess from column names.
2. **Rank by how often and how selectively** each column is filtered.
3. **Pick one to four.** Each added column weakens the others. Two is typical.
4. **Prefer:**
   - Columns that appear in most filters: a date or timestamp, a tenant or customer key.
   - High-cardinality columns, which partitioning handles badly.
5. **Avoid:**
   - Columns rarely used in filters, however important they seem.
   - Combining partitioning and clustering on the same table. Choose one.
   - Very long text columns.

The order in which you list clustering columns does not change the layout, unlike a sort.

## Apply it

1. **New table:** declare the clustering columns when creating it.
2. **Existing table:** alter the table to set the clustering columns. This changes metadata only; **existing data is not rearranged until you optimise.**
3. **Run optimise** to cluster the data. A normal optimise clusters incrementally: new and unclustered data. After changing the clustering columns on a table that already has data, run a full optimise once so everything is rearranged to the new keys. A full run on a large table is expensive; schedule it.
4. **Keep it clustered.** Run optimise on a schedule after loads; otherwise new data arrives unclustered and the benefit decays.

## Measure it

Do not declare success from the syntax having run.

1. **Before:** for three to five real queries, record duration and how much data was read (files or bytes scanned).
2. **After:** confirm the table reports the clustering columns in its details, then run the same queries.
3. **Report** both sets. Expect a large drop in data scanned for queries that filter on the clustering columns, and no change for queries that do not.

If nothing improved, the columns are wrong for the workload, or the table is too small to care. Say so.

## Also consider

- **Direct Lake models** read the same files. Clustering that helps SQL queries on a column also helps a model filtered on that column skip data. Check after clustering that the model's behaviour and load times have not regressed.
- **Write cost.** Clustering makes writes and optimise runs do more work. For a table written constantly and read rarely, it may cost more than it saves.
- **Vacuum and retention** still apply; optimise rewrites files and the old ones remain until cleaned up.

## Recommendation format

```
Table: silver.orders (212 GB, 3.1B rows)
Query pattern: 80% of reads filter on order_date; 60% also on customer_id
Recommendation: cluster by (order_date, customer_id)
Why not region: low cardinality, filtered in under 10% of queries
Apply: alter table, then one full optimise (est. heavy; run off-hours), then optimise after each daily load
Measured: Q1 scanned 212 GB -> 6 GB, 94s -> 7s; Q4 (no filter on keys) unchanged
```

## Check before you finish

- The column choice cites the actual query pattern.
- No more than four columns, and no partitioning on the same table.
- A full optimise was run or scheduled after changing keys on existing data.
- Before and after measurements are shown for real queries.
