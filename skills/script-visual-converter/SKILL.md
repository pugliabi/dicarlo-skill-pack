---
name: script-visual-converter
description: Find the R and Python script visuals in Power BI reports and convert each one to a supported replacement - a core visual, a Vega-Lite spec, a custom visual, or a calculation moved upstream. Use this whenever someone mentions R visuals, Python visuals, script visuals, ggplot or matplotlib in Power BI, the retirement or deprecation of R and Python visuals, or asks what will break when they go away.
---

# Script visual converter

Microsoft has announced the retirement of R and Python script visuals in Power BI. Confirm the current date and scope in Microsoft's documentation before quoting them to anyone; announcements move. Reports that rely on these visuals need a replacement, and the replacement is usually better: script visuals render a static picture, while every option below is interactive and filters with the rest of the page.

## Workflow

1. **Inventory.** Search the report project files for script visuals across every report in scope. For each one record: report, page, visual name, language, the fields bound to it, and the script itself.
2. **Read each script and say what it really does.** Two separate questions:
   - **What does it draw?** A chart type, its encodings, any annotations.
   - **What does it compute?** Often the reason a script was used was not the chart but a calculation: a regression line, a clustering, a forecast, a correlation matrix.
3. **Choose the replacement,** cheapest first:

   | The script... | Replace with |
   |---|---|
   | Draws a chart a core visual can draw | A core visual with theme styling |
   | Draws a chart Power BI lacks (ridgeline, violin, small-multiple heatmap) | A Vega-Lite spec in a Vega host visual, or a custom visual |
   | Computes statistics, then draws something simple | Move the computation upstream (a notebook, Power Query or a measure), store the result as columns, draw with a core visual |
   | Does both, with a bespoke chart | Computation upstream plus a custom visual |
   | Exists only to export an image | A paginated report or an export, not a visual |

4. **Convert.** Build the replacement beside the original on the same page first, bound to the same fields.
5. **Compare.** Same filters, same numbers, same shape. For computed values, compare the new columns against the script's output on a fixed sample.
6. **Swap and record.** Replace the original only when the person agrees the new one matches. Add a line to the migration table.

## Rules

- **Do not translate the script line by line.** The goal is the same insight, not the same code. A forty-line plotting script usually becomes a core line chart with two settings.
- **Statistics move upstream, once.** A calculation inside a visual re-runs on every interaction and cannot be reused by another report. Computed once in a notebook, it is a column anyone can use.
- **Say what is lost.** Some script output has no exact equivalent (a specific statistical plot, a particular library's styling). Name it and offer the closest option instead of pretending it matches.
- **Random seeds and sampling.** If the script sampled or used randomness, the new numbers will differ unless you fix a seed upstream. Flag this before the comparison confuses anyone.

## Migration table (the deliverable)

```
Report | Page | Visual | Language | Draws | Computes | Replacement | Status | Notes
```

One row per script visual, including the ones you have not converted yet, so the remaining work is visible.

## Check before you finish

- Every script visual in scope is in the table.
- Each converted visual was compared with the original under at least two filter states.
- Computations moved upstream are documented where they now live.
