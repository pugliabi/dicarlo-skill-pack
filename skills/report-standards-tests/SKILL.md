---
name: report-standards-tests
description: Test a Power BI report against a written standards file and report pass or fail per rule - font sizes, titles, alt text, tab order, theme overrides, page size, visual counts. Use this whenever someone asks "does this report meet our standards", wants a report reviewed before publishing, wants CI checks on report files, or asks how to tell whether an agent-built report is acceptable, regardless of who or what built the report.
---

# Report standards tests

Whether a report is acceptable should not depend on which person, skill or agent built it. Write the standard down once, then test every report against it the same way. The test is separate from the build on purpose: a skill that builds reports and also grades them will always pass itself.

## What you need

- **The report as project files** (PBIR format: a `definition/` folder with `pages/<page>/visuals/<visual>/visual.json`). If you only have a published report, export its definition first.
- **A standards file.** If the team has none, offer the starter set below (a copy is in `assets/report-standards.yaml`) and ask what to change. Do not enforce your own taste.

## Starter standards file

```yaml
page:
  size: [1280, 720]
  max_visuals: 12
text:
  min_font_size: 10
  title_required: true          # every data visual has a title or is explicitly exempt
accessibility:
  alt_text_required: true
  tab_order_set: true           # tab order follows reading order, no gaps
theme:
  no_visual_level_colours: true # colours come from the theme, not typed into a visual
  no_visual_level_fonts: true
naming:
  page_names_not_default: true  # no "Page 1"
  visual_names_not_default: false
filters:
  no_hidden_filters_without_note: true
```

## Workflow

1. **Load the standards, and check the project is whole.** Read the file. If a rule is ambiguous, ask once rather than guess. Look for the report's own top-level files (`definition.pbir`, `definition/report.json`) as well as its pages: a folder missing them cannot be published whatever the rules say, and report-level settings such as filters cannot be tested. Say so at the top of your reply, not in a late bullet.
2. **Prefer an existing rules engine.** If PBI Inspector or Fab Inspector is installed, express the rules in its format and run it; it is built for this and runs in CI. Otherwise run the bundled checker: `python scripts/check_report_standards.py <Name>.Report <standards file>`. It evaluates the starter rules against the report's files, prints PASS, FAIL or Not checked for every rule in the standards file, and names the page, visual and value for each failure. It treats a colour driven by a measure or a rule as conditional formatting, not an override. Rules it has no test for are listed as Not checked; check those by reading the files, and say that you did.
3. **Run every rule on every page and visual.** Collect the evidence: page name, visual name, the property and the value found.
4. **Report.** Use the format below. Do not soften failures.
5. **Do not fix anything unless asked.** This skill measures. If asked to fix, make the changes, then run the tests again and report the second result.

## What to look at in the files

- **Titles and alt text** live in each visual's container objects. A missing key is a failure, not a pass.
- **Theme overrides** are literal colour or font values written on a visual. A reference to a theme colour is fine; a typed hex value is an override.
- **Tab order** is a number on each visual. Sort by it and compare with top-to-bottom, left-to-right position.
- **Conditional formatting driven by a measure is not an override.** Do not flag it.

## Report format

```
Report: <name>     Standards: <file>     Result: FAIL (3 of 9 rules)

FAIL  text.min_font_size        Sales Overview / Top customers table: 8pt (minimum 10)
FAIL  accessibility.alt_text    Sales Overview / 4 visuals have no alt text: <names>
FAIL  theme.no_visual_colours   Trends / Revenue by month: #1F77B4 set on the visual
PASS  page.size                 3 pages at 1280x720
...
Not checked: naming.visual_names_not_default (disabled in standards)
```

One line per failure with the page, the visual and the value found. List rules you could not evaluate under "Not checked" with the reason. A rule you skipped silently looks like a pass.

Every rule gets exactly one of four labels:

- **PASS** or **FAIL**: the rule was tested everywhere it applies.
- **Checked by hand**: no tool tests it, so you read the files yourself. Say what you read and what you found ("no filter on any page or visual; report-level filters could not be read because report.json is missing"). If you could only read part of what the rule covers, it is still "Checked by hand" with the gap named, never PASS.
- **Not checked**: disabled in the standards, or you could not test it at all. Give the reason.

The headline counts only PASS and FAIL and says how many rules are in the other two groups: "FAIL: 6 of 9 tested rules failed; 1 checked by hand, 1 not checked". Do not write "PASS" or "all rules pass" over a report that has rules in those groups without saying so in the same line.

## Check before you finish

- Every rule in the standards file appears once, as PASS, FAIL, Checked by hand or Not checked, and the headline says how many are in each.
- Every failure names a page and a visual.
- You changed nothing unless asked.
