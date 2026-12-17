---
name: custom-visual-forge
description: Build a Power BI custom visual (.pbiviz) from a description, a sketch or a picture by driving the Power BI Visual Forge command line. Use this whenever someone asks for a visual Power BI does not have, says "custom visual", "pbiviz", "build me a chart that...", wants a slicer and chart combined, or asks for something the core visuals cannot do, even if they do not mention Visual Forge.
compatibility: Requires the `visual-forge` command (Power BI Visual Forge) and Node.js. Testing needs Power BI Desktop or a Fabric workspace.
---

# Custom visual forge

Turn a request for a chart into a packaged custom visual, without hand-writing a visual project. You write a small layout file; Visual Forge draws it, tests it and packages it.

## First, decide whether a custom visual is the right answer

A custom visual is the most expensive rung. Climb only as far as the request needs, and say which rung you chose and why.

1. **A core visual plus theme styling.** Most "it should look like this" requests end here.
2. **An SVG measure** in a table, card or image. Good for small inline graphics.
3. **A Vega-Lite spec in an existing Vega host visual**, if the report already uses one.
4. **A custom visual.** When the shape, the interaction or the combination does not exist.
5. **A Fabric app.** When it needs to write data back or behave like an application.

If rung 1 to 3 does the job, say so and stop. People ask for custom visuals when they mean "make this card look right".

## Workflow

1. **Pin down the fields.** List each field with a kind (`category` or `measure`) and a type (text, date, number). One to three categories, one to eight measures. Ask if this is unclear; a wrong field list wastes every later step.
2. **Start a project:** `visual-forge new <name> --fields "Date:date,Value:number"`.
3. **Write `spec.json`.** Follow the layout rules below. If the person gave a picture, describe it to yourself as regions first, then write the spec. Do not keep working from the image.
4. **Validate:** `visual-forge validate --json`. Fix every error before going on. Do not build an invalid spec to "see what happens".
5. **Show it before building.** Tell the person to open `visual-forge studio` and look at the Test view, or describe the layout region by region and ask "is this what you meant?". Revise the spec until they say yes.
6. **Build:** `visual-forge build --json`.
7. **Test for real:** `visual-forge test --desktop`, or `--service --workspace <id>`. Confirm three things: it draws, clicking a mark filters the other visuals, and it shows the empty state with no fields.
8. **Hand over** `dist/<name>.pbiviz` with a two-line note on what fields to add.

## Layout rules

- **Regions are boxes with relative sizes.** `x`, `y`, `w`, `h` run from 0 to 1, so the visual scales. Keep every box inside the canvas.
- **Region types:** `chart`, `text`, `kpi`, `shape`, `custom`. Prefer `chart` with the small chart object (`mark`, `encoding`, `interactions`). Use a full `vegaLite` object only when the chart object cannot say it. Use `custom` (a hand-written D3 module) only when Vega-Lite cannot.
- **Colours come from the theme.** Write `{ "theme": "accent1" }`, not a hex code, unless the person gave a brand colour. A visual with hard-coded colours ignores the report theme and looks wrong in dark mode.
- **Everything a report author might change is a setting.** Title on or off, label size, accent colour. Settings become the format pane.
- **Interactions are explicit.** `"select": "point"` makes marks clickable. `"brush": { "axis": "x", "asFilter": true }` makes a drag filter the page.
- **KPI regions total the rows the visual receives.** That is wrong for averages, ratios and distinct counts. For those, bind a measure that already holds the right number.

## When something fails

- `visual-forge doctor --json` reports what is missing: Node, the build tools, Desktop, sign-in, or the tenant setting that allows custom visuals.
- A region that errors draws a small message in its own box. Read it; fix that region; the rest of the visual is fine.
- If the command is not installed, say so and point to the Power BI Visual Forge repository. Do not fall back to hand-writing a visual project unless the person asks for that.

## Check before you finish

- The spec validates and the build succeeded.
- You saw it draw with data and with no data.
- A click in the visual filtered another visual.
- No hex colours you were not given.
