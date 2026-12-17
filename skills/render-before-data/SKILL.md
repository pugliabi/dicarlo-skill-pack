---
name: render-before-data
description: Design a report or dashboard in three passes - layout with no data, real visuals on sample data, then real data and polish - getting agreement at each pass. Use this whenever someone asks you to build, design or mock up a report, dashboard or data app from scratch, especially from a short prompt like "build me a sales dashboard", so the first thing they see is a layout to react to and not a finished guess.
---

# Render before data

Ask for a dashboard in two sentences and you get the average of every dashboard: generic cards across the top, a bar chart, a table. The fix is not a longer prompt. It is seeing something early, cheaply, and correcting it before anything expensive is built. Layout mistakes cost seconds to fix in a sketch and an hour to fix in a finished report.

## The three passes

### Pass 1: Low fidelity. Layout and style, no data.

Produce a single HTML page or SVG that shows:

- Page size and grid. Where the header, navigation, filters and content go.
- Each visual as a labelled box: what it is ("Revenue by month, line") and what question it answers.
- The style guide: background, fonts and sizes, palette, card treatment, spacing.

No real numbers. Placeholder shapes are enough. This takes a few turns. **Stop and ask: is this the right layout and the right look?**

### Pass 2: Medium fidelity. Real visuals, sample data.

Build the actual report pages with the real visual types, bound to sample or synthetic data shaped like the real thing. Styling comes from a theme built from the Pass 1 style guide, not from formatting typed onto visuals.

Check: do the chart types work for this shape of data? Is anything cramped? Are the titles questions a reader would ask? **Stop and ask: are these the right visuals?**

### Pass 3: High fidelity. Real data and behaviour.

Connect the real model. Then deal with what only real data reveals: long labels, empty categories, outliers that flatten a chart, totals that do not match. Add interactions, tooltips, drill paths, alt text and tab order. Verify two or three headline numbers against a trusted source.

## Rules

- **One pass at a time.** Do not jump to Pass 3 because the request sounded clear. The request is never as clear as a picture.
- **Carry decisions forward in writing.** Keep a short `design-decisions.md`: layout, palette, type scale, what each visual answers. Later passes and later sessions read it, so decisions are not re-argued.
- **Every visual earns its place.** For each box in Pass 1, write the question it answers. If you cannot, remove it.
- **Changes go back a pass.** If Pass 3 reveals the layout is wrong, fix the Pass 1 sketch first, then rebuild. Patching the finished report hides the decision.
- **Expect the effort to rise.** Pass 1 is a handful of turns; Pass 2 is several times that; Pass 3 several times again. Tell the person this, so an early "looks fine" is not given carelessly.

## What to hand over at each pass

1. The sketch file and the style guide.
2. The report on sample data, with the theme file.
3. The report on real data, the decisions file, and the numbers you verified.

## Check before you finish

- The person approved Pass 1 and Pass 2 explicitly.
- Every visual has a stated question.
- The finished report matches the agreed style guide, and the differences are written down.
