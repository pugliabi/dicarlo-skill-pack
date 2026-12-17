---
name: app-star-schema
description: Design the database tables for an application and the star schema its reports will use at the same time, so the app stores data correctly and the analytics come out clean. Use this whenever someone is designing tables for a new app, tracker or write-back solution, asks "how should I structure this data", is building on Fabric SQL or a Fabric app, or has an operational database and needs reports from it.
---

# App star schema

An app and its reports want different shapes. The app wants many narrow tables that make each fact stored once, so edits are safe. Reports want a few wide tables, facts and dimensions, so questions are easy. Teams usually design one and bolt on the other, and then either the app stores duplicated data or every report needs heroic queries. Design both at once and write down how one becomes the other.

## Workflow

1. **List the nouns and the events.** Nouns are things that exist (customer, employee, project, rate). Events are things that happen (a time entry, an order, an approval). Nouns become dimensions; events become facts.
2. **Design the app tables (operational shape).**
   - One table per noun and per event, each with a single generated key.
   - Store each fact once. A customer's name lives in the customer table only.
   - Many-to-many relationships get their own joining table.
   - Add to every table: created at, created by, updated at, updated by, and a soft-delete flag. Reports and audits need these, and they are painful to add later.
   - Decide what history matters. If a rate changes and old time entries must keep the old rate, either store the rate on the entry or keep dated rate rows. Decide now; this is the question that cannot be fixed after go-live.
3. **Design the star (reporting shape).**
   - **Declare the grain of each fact in one sentence:** "one row per employee per project per day". If you cannot say it, the fact is not designed yet.
   - Facts hold keys and numbers. Dimensions hold the descriptive text.
   - One date dimension, used by every fact.
   - Dimensions shared between facts are built once and reused.
   - For anything that changes over time and matters historically, choose: overwrite (keep only current), or keep versions with valid-from and valid-to dates. State the choice per attribute.
4. **Write the mapping.** For each star table, the app tables it comes from, the joins, the filters (exclude soft-deleted rows), and any derived columns. Build these as views first; materialise only if volume demands it.
5. **Test with questions.** Take five questions the business will ask and write the query against the star. If any needs more than the fact, its dimensions and simple filters, the star is wrong.

## Worked example: time cards

App tables: `employee`, `customer`, `project` (belongs to a customer), `rate` (customer, role, amount, valid from, valid to), `time_entry` (employee, project, date, hours, note, status).

Star: `fact_time` at one row per employee per project per day, with hours, billable amount and cost amount. Dimensions: `dim_employee`, `dim_project` (carrying customer attributes), `dim_date`.

The decision that matters: billable amount is computed from the rate **valid on the entry date**, in the mapping, so a rate change next month does not rewrite last month's revenue.

## Rules

- **Do not point reports at the app tables directly** once there is more than a handful of them. Every report author will write the joins differently.
- **Do not store derived totals in the app tables** unless performance forces it. Derived values drift from their inputs.
- **Text keys are a trap.** Join on generated keys, show names.
- **Name for readers.** App tables in the app's convention; star tables and columns in business words, because report authors and agents read those.

## Deliverables

1. A diagram of the app tables and one of the star.
2. A table of entities: fields, types, keys, history decision.
3. The grain sentence for each fact.
4. The mapping, as view definitions.
5. The five test questions with their queries.

## Check before you finish

- Every fact has a one-sentence grain.
- Every attribute that changes over time has an explicit history decision.
- All five questions are answerable with simple queries.
- Soft-deleted rows are excluded in the mapping.
