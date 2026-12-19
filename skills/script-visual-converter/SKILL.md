---
name: script-visual-converter
description: Find the R and Python script visuals in Power BI reports and convert each one to a supported replacement - a core visual, a Vega-Lite spec, a custom visual, or a calculation moved upstream. Use this whenever someone mentions R visuals, Python visuals, script visuals, ggplot or matplotlib in Power BI, the retirement or deprecation of R and Python visuals, or asks what will break when they go away.
---

# Script visual converter

Microsoft has announced the retirement of R and Python script visuals in Power BI. Confirm the current date and scope in Microsoft's documentation before quoting them to anyone; announcements move. Reports that rely on these visuals need a replacement, and the replacement is usually better: script visuals render a static picture, while every option below is interactive and filters with the rest of the page.

## Workflow

1. **Inventory.** Run `python scripts/find_script_visuals.py <folder> --scripts-to <folder>` to search the report project files for script visuals across every report in scope. For each one it records the report, page, visual name, language, the fields bound to it and the libraries it loads, saves the script as its own file, and flags scripts that fit a model, cluster, forecast or use randomness with no seed. That flag is a keyword scan to tell you where to look; read every script yourself.
2. **Read each script and say what it really does.** Two separate questions:
   - **What does it draw?** A chart type, its encodings, any annotations.
   - **What does it compute?** Often the reason a script was used was not the chart but a calculation: a regression line, a clustering, a forecast, a correlation matrix.
3. **Ask whether the numbers must follow the report's filters.** A script visual runs on whatever rows the page's filters and slicers leave, so its regression line or clusters are recomputed for every selection. A result computed once upstream and stored is fixed: it describes all the data, whatever the reader filters to. Neither is wrong, but they are different reports.
   - The statistic should move with the filters (a trend for the selected plant, a correlation for the selected year): keep it in the model as a measure, or use the core visual's own analytics (a trend line), and say that this is a calculation in the model, not upstream.
   - The statistic is a property of the whole data set (customer segments, a forecast, a fitted model that should not change when someone clicks): compute it upstream once and store it as columns.
   - If you cannot tell which the readers rely on, say which you chose and ask. Do not let the title quote a stored slope while the chart draws a filtered trend line; they will disagree the first time someone uses a slicer.
4. **Choose the replacement,** cheapest first:

   | The script... | Replace with |
   |---|---|
   | Draws a chart a core visual can draw | A core visual with theme styling |
   | Draws a chart Power BI lacks (ridgeline, violin, small-multiple heatmap) | A Vega-Lite spec in a Vega host visual, or a custom visual |
   | Computes statistics, then draws something simple | Put the computation where step 3 says (a measure if it must follow filters; upstream in a notebook or Power Query, stored as columns, if it is fixed), then draw with a core visual |
   | Does both, with a bespoke chart | Computation upstream plus a custom visual |
   | Exists only to export an image | A paginated report or an export, not a visual |

5. **Convert.** Build the replacement beside the original on the same page first, bound to the same fields. Never edit the original visual's file in place, and do not remove it: until the person has seen the two side by side, the original is the only record of what the report is supposed to show. Convert the visuals you were asked about; do not re-inventory the rest of the estate for a one-visual request.
6. **Compare.** Same filters, same numbers, same shape. For computed values, compare the new columns against the script's output on a fixed sample.
7. **Swap and record.** Replace the original only when the person agrees the new one matches. Add a line to the migration table.

## Rules

- **Do not translate the script line by line.** The goal is the same insight, not the same code. A forty-line plotting script usually becomes a core line chart with two settings.
- **Statistics leave the visual.** A calculation inside a script visual cannot be reused by another report or tested. It belongs in the model as a measure, or upstream as stored columns, according to step 3. Code you deliver for it must have been run; untested DAX is a proposal, and you say so.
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
