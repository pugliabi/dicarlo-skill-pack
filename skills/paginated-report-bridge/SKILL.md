---
name: paginated-report-bridge
description: Write a Power BI paginated report (an .rdl file) from a semantic model and a plain-English description, then publish and check it. Use this whenever someone needs a printable, exportable or pixel-perfect report - invoices, statements, long tables that run over many pages, "export to PDF", "Report Builder", "paginated", "SSRS", "RDL" - so that nobody has to learn Report Builder by hand.
---

# Paginated report bridge

Paginated reports are the right tool for anything that prints: many pages, exact layout, every row. Almost nobody wants to learn the tool that makes them. You write the report definition directly and prove it renders.

## When a paginated report is the right answer

Use one when the output is a document: it will be printed, emailed as a PDF, or must show every row of a long table. If the person wants to explore and click, build a normal report instead and say why.

## Workflow

1. **Get the spec in plain words.** Ask only for what is missing:
   - What is one row? What are the groups and subtotals?
   - Page size and orientation. Portrait Letter and A4 are different widths.
   - Parameters the reader picks (date range, customer) and their defaults.
   - Where pages must break (per customer? per region?).
   - Header and footer content.
2. **Read the model.** List the tables, columns and measures you will use. Use measures that already exist; do not re-derive a number the model already defines.
3. **Write the query first, and look at the result.** Write the DAX query that returns exactly the rows the report shows, with parameters, and run it. Check the row count and two or three totals against a number the person trusts. A report built on an unchecked query is a well-formatted wrong answer.
4. **Write the .rdl.** It is XML. It needs: a data source pointing at the semantic model, a dataset holding the query from step 3, report parameters wired to the query parameters, a table (tablix) with the groups, and page setup. Start from `assets/skeleton.rdl`, which already has one group per page, a repeating column header, a group total, a "Page X of Y" footer and Letter portrait page setup that satisfies the width rule. Replace its query, fields and columns; read the comment at the top for what still needs confirming.
5. **Check the file** with `python scripts/check_rdl.py <report>.rdl`. It confirms the XML is well formed, does the width arithmetic per section, and checks that every parameter has a default and every dataset has a query. Paste its width line into your reply. It cannot tell you how the report renders.
6. **Publish it** to the workspace with whatever Fabric access this session has. Look up the current upload method in the Fabric documentation before you call it; do not guess the endpoint.
7. **Render to PDF and inspect it.** Export through the service, then check the page count and look for the defects below. Fix and render again.
8. **Hand over** the .rdl, the report link, and a short note listing the parameters.

## When you cannot publish or render here

Some sessions have the model's files but no connection to the service. Then you cannot run the DAX query, publish, or export a PDF. Do the parts you can and be exact about the rest:

- Check the query's logic against the data you do have (for example, total the source rows for one customer and one month by another route) and say that this is what you did.
- Run `scripts/check_rdl.py` and report its result.
- Hand over the .rdl with a short "not yet verified" list: the query has not run against the model, the report has not been published, no PDF has been rendered or page-counted. Say who needs to do each.

Never describe a render you did not perform. A reply that says "renders one customer per page" when nothing was rendered is worse than no report, because someone will print it on that assurance.

## Layout rules that prevent the usual defects

- **Blank pages every other page.** The body width plus the left and right margins must be less than or equal to the page width. This single rule causes most "why is there a blank page" complaints. Do the arithmetic and state it.
- **Repeat column headers** on every page, and keep header rows with their group.
- **Keep groups together** where a group is short; force a page break between groups where the person asked for one.
- **Page numbers go in the footer** as "Page X of Y". Put the run date and the parameter values in the header or footer so a printed copy explains itself.
- **One font family, two or three sizes.** Numbers right-aligned with a consistent format. Dates in one format.
- **Parameters need defaults**, or the report cannot run unattended or be scheduled.
- **A parameter has the data type of the column it filters.** A customer key is an integer, a month start is a date. A text parameter compared with a numeric key fails or silently returns nothing. Show the reader a name and pass the key.
- **No white space left over.** Shrink the body to fit the content; trailing space becomes extra pages.

## What not to do

- Do not paste thousands of rows into the chat to "check" them. Compare counts and totals.
- Do not invent a measure that restates business logic. If the model lacks the measure, say so and ask whether to add it to the model.
- Do not report success from the XML alone. A file that validates can still render blank pages.

## Check before you finish

- The query's row count and totals match a trusted number.
- Width arithmetic is shown and holds.
- The PDF page count is what the data implies, with no blank pages.
- Every parameter has a default and appears on the printed page.
