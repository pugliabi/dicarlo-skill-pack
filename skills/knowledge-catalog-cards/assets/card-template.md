---
table: <schema.table>
kind: <fact | dimension | reference | staging>
owner: <a person, by name, or "Unknown - ask <who>">
steward: <team or person who decides what values mean, or "Unknown - ask <who>">
updated: <YYYY-MM-DD>
status: <trusted | use with care | do not use>
---

## What it is
One line.

## Grain
Exactly what one row is, and the key that makes it unique.
If not established: "Unknown - ask <who would know>".

## Use this for / not for
- Use for:
- Not for:

## Which copy to use
If this table exists in more than one place, say which one to build from and what the others are.
If it is the only copy, say so.

## Freshness
When it loads, from what, and how recent the latest data is.

## How it is built
Source systems, the pipeline or notebook that writes it, and the main transformations in two or three lines.

## Business rules
Plain-language rules baked into the data. Only rules with a source.

## Known quirks
What trips people up.

## Key columns
Only those that need explaining.

## Questions it answers
Three to five real questions, each with the measure or column that answers it.

## Sources
Links or paths to the notes, tickets, code and people this card draws on.
