---
name: representative-slice
description: Build a smaller copy of production data for development and test that still behaves like the real thing - a recent time window with every related row, the awkward edge cases kept, and sensitive fields masked. Use this whenever someone needs test data, a dev or test environment populated, wants to stop copying all of production, says tests pass in dev and fail in prod, or asks how much data a non-production environment needs.
---

# Representative slice

Test environments tend to get one of two bad data sets: all of production, which is slow, expensive and a privacy problem, or a handful of made-up rows, on which everything passes and nothing is proved. What you want is a slice: small enough to run quickly, real enough that a pipeline, model or report that works on it will work in production.

## What makes a slice representative

- **A recent, complete time window.** Default to two full years, so year-over-year comparisons and seasonal logic have something to work on. Not ten years.
- **Referentially closed.** Every fact row's dimension rows are present. Every child has its parent.
- **The same shape.** Skew, nulls and the proportion of each category look like production.
- **The edge cases, kept on purpose.** These are what break things, and random sampling loses them.
- **Safe.** Sensitive values masked before the data leaves production.

## Workflow

1. **Inventory the tables** and their relationships. Classify each: fact, large dimension, small dimension or reference.
2. **Choose the window** and the anchor date column for each fact. Confirm with the person. Note facts with no date; they need another rule, such as "rows belonging to customers in the slice".
3. **Slice the facts** to the window.
4. **Close the references.**
   - Small dimensions and reference tables: take them whole.
   - Large dimensions: take every row referenced by the sliced facts.
   - Follow chains: if orders bring in customers, and customers reference regions, bring the regions.
5. **Add the edge cases deliberately.** Ask what has broken in production before, and include:
   - Rows with nulls in columns that are usually filled.
   - The largest entities (the customer with the most orders) and the smallest (one order).
   - Late-arriving and back-dated rows.
   - Deleted or cancelled records, if the source keeps them.
   - Boundary dates: year end, month end, leap day, clock-change days.
   - Any known data-quality offenders.
   Take these even when they fall outside the window, and record that you did.
6. **Mask sensitive columns.** Names, contact details, identifiers, free text. Mask consistently, so the same real value always becomes the same masked value and joins still work. Keep formats valid (a masked email still looks like an email) so validation logic is exercised.
7. **Write to the test location** and record the slice definition.
8. **Check it** (below). `python scripts/check_slice.py <slice folder> --fk child.col=parent.col ... --prod <production folder> --masked table.col ... --proportion table.col` counts orphan keys for each relationship, counts real production values still present in each masked column, checks masked emails still look like emails, and prints row counts and category shares against production. It exits non-zero on any orphan or leaked value.

## The slice definition

Save this beside the data. A slice nobody can describe cannot be refreshed or trusted.

```yaml
created: 2026-03-01
source: prod lakehouse
window: 2024-01-01 to 2025-12-31 on fact_orders.order_date
facts:
  fact_orders: window
  fact_returns: rows whose order is in fact_orders
dimensions:
  dim_date: full
  dim_product: full
  dim_customer: referenced by sliced facts
edge_cases:
  - 40 orders with null ship_date
  - customer with the most orders, all history
masked: [dim_customer.name, dim_customer.email, fact_orders.note]
seed: 42
row_counts: { fact_orders: 1204551, dim_customer: 48210 }
```

## Rules

- **Deterministic.** The same definition gives the same slice. Use a fixed seed for any sampling and for masking.
- **Mask before moving.** Unmasked production data should never land in a test workspace, even briefly.
- **Do not sample facts at random within the window.** Random row sampling breaks totals and leaves orders with half their lines. Slice by time or by whole entities.
- **When someone asks for "a random 5% of every table", give them 5% that works.** Say in a sentence why independent row samples break (orders whose customers are missing), then sample whole entities: 5% of customers with all their orders and returns, small tables whole. Land near the size they asked for. If keeping an edge case (the largest customer) would double the size, leave it out by default, say so, and offer it as an option; do not hand back 12% when they asked for 5.
- **Count what you claim.** "115 cancelled orders in the window" must be a count of the window, not of the whole slice with its edge cases. Report the two separately.
- **Refresh on a schedule.** A two-year window from eighteen months ago no longer contains "last month". Monthly is usual.
- **State what the slice cannot test.** Volume and performance at full scale need a separate test.

## Check before you finish

- Zero orphan keys in any relationship.
- Category proportions for two or three key columns are close to production.
- Every listed edge case is present.
- No sensitive column contains a real value; spot-check five rows.
- The slice definition is saved with row counts.
