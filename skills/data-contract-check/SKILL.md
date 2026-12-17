---
name: data-contract-check
description: Write a data contract for a table - who owns it, what values and freshness are promised - and the daily checks that enforce it and notify the named owner when it breaks. Use this whenever someone wants data quality checks, a data contract, an agreement between the team that produces a table and the team that uses it, alerts when unexpected values or late data appear, or asks how to stop bad data reaching reports and agents.
---

# Data contract check

A data contract is a handshake between whoever produces a table and whoever consumes it: this table will have these columns, these values, by this time. Most data quality problems are a broken promise nobody wrote down. Write it down, check it every day with plain queries, and tell a named person the moment it breaks.

The contract and its checks contain **no AI**. They are deterministic: a rule and a query. An agent's job is to help write them, keep them current, and explain failures. That separation matters, because a check that reasons differently each day is not a check.

## The contract

One file per table, kept in source control beside the pipeline:

```yaml
table: gold.sales
owner: Dana Ruiz                # a person, by name
steward: Sales Operations        # who decides what values mean
consumers: [Sales model, Forecast notebook]
freshness:
  loaded_by: "09:00"             # local time, every business day
  column: load_timestamp
schema:
  required_columns: [order_id, order_date, region, amount]
  no_new_columns_without_notice: true
rules:
  - column: region
    allowed: [North, South, East, West, Central, Export, Online]   # exactly seven; no "Unknown"
  - column: order_id
    unique: true
    not_null: true
  - column: amount
    min: 0
  - table: row_count
    change_vs_yesterday_pct: [-30, 50]
on_breach:
  notify: owner
  quarantine: false
```

## Workflow

1. **Find the owner first.** If nobody will put their name on the table, stop and say so. A contract without an owner notifies no one. This is usually the real finding.
2. **Draft from evidence.** Profile the table: distinct values and counts for categorical columns, null rates, ranges, load times over the last month. Propose rules from what you see.
3. **Agree the rules with the owner and a consumer.** The profile shows what is; only people know what should be. "Is `Unknown` a valid region, or a defect we have been living with?" Each allowed-values list is a business decision. Record who decided.
4. **Write the checks.** One query per rule, returning the offending rows or values. Keep them simple enough that the owner can read them.
5. **Schedule them** after the load, before consumers read the table.
6. **Write results to a log table:** date, table, rule, pass or fail, count, a sample of offenders.
7. **Notify on breach** in the format below.
8. **Review quarterly.** Rules go stale as the business changes.

## The checks that earn their keep

- **Allowed values.** Compare distinct values with the list. Report every new value and how many rows carry it. This catches the upstream system adding a category nobody mapped.
- **Freshness.** Has today's load arrived by the promised time?
- **Uniqueness and nulls** on keys.
- **Volume.** Row count versus yesterday and versus the same weekday last week. A table that is 40% smaller than usual is usually a failed upstream job that "succeeded".
- **Schema.** Missing, renamed or retyped columns.
- **Referential.** Keys in this table that have no match in the table they refer to.

## The notification

Sent to the owner by name, readable without opening anything:

```
Dana - gold.sales broke its contract this morning.

Rule: region must be one of 7 allowed values
Found: 1,204 rows with region = "EMEA-Online" (new since yesterday)
Impact: Sales model and Forecast notebook read this table; those rows will show as blank region
Action needed: map "EMEA-Online" to an allowed region, or agree to add it to the contract
```

What broke, the evidence, who is affected, what to do.

## Rules

- **Start with five rules, not fifty.** A contract that fires every day is ignored within a week.
- **A new value is a question, not automatically an error.** Report it; let the steward decide whether to map it or extend the list.
- **Never fix the data silently** to make a check pass.
- **Quarantine is a decision.** Holding back a bad load protects consumers and delays them. Set it per table, deliberately.
- **Use the platform's own data quality features** where they exist; this skill defines what to check and who to tell, whichever engine runs it.

## Check before you finish

- A named owner and steward are on the contract.
- Every rule has a query and was agreed by a person.
- A deliberately broken test row triggers a notification with all four parts.
- Results are written to the log.
