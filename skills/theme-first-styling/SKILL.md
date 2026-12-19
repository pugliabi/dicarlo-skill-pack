---
name: theme-first-styling
description: Style a Power BI report entirely through its theme file so that no visual carries its own colours, fonts or borders. Use this whenever someone asks to restyle or rebrand a report, make visuals consistent, fix "every card looks slightly different", apply a brand, add dark mode, or when you are about to set formatting on an individual visual.
---

# Theme-first styling

Every formatting choice typed onto a single visual is a choice someone has to repeat on the next visual and remember on the next report. Put the choice in the theme and it applies everywhere, changes in one place, and survives a rebrand. The rule is simple: **style lives in the theme; visuals carry none.**

## Workflow

1. **Audit what is there.** Run `python scripts/audit_visual_formatting.py <Name>.Report`. It walks the report's visual files and lists every literal colour, font, size, border, shadow and background set on a visual, then shows the spread for each setting (four cards, four label sizes). It ignores theme colour references and anything driven by a measure or a rule. Group them: how many distinct card styles, how many title sizes. This list is usually longer than anyone expects; show it.
2. **Decide the system, small.** Agree with the person:
   - A colour palette (data colours, plus foreground, background, and good/bad/neutral).
   - A type scale: two or three sizes for titles, labels and callouts.
   - Container style: background, border, radius, shadow, padding.
   - Any named variants, for example a "hero" card and a "plain" card.
3. **Write it into the theme file.** Global defaults first (applies to all visuals), then per-visual-type defaults, then named style presets for the variants if the report format supports them. Check the current theme schema for the property names rather than recalling them. If you cannot reach the schema where you are working, say in your reply that the property names are from memory and untested: a misspelt theme property is ignored without an error, so the cards would silently fall back to defaults.
4. **Strip the overrides.** Remove the literal formatting from each visual so it inherits from the theme. Where a visual needs a variant, apply the named preset instead of typing values.
5. **Run the audit again, then reload and compare.** The audit should now report nothing; anything it still lists is an override you missed or a deliberate exception to name. Then open the report and check each page against the first audit. If you cannot open the report where you are working, say so: the files being clean does not show the pages look right. Anything that changed unexpectedly was an override doing real work; decide whether it becomes a variant or goes away.
6. **Add the second theme if wanted.** Light and dark should be the same structure with different colour values. If the visuals carry no colours, switching themes just works.

## What is allowed on a visual

- **Conditional formatting driven by a measure or rule.** That is data, not style.
- **Position and size.**
- **Which preset it uses.**
- **Content settings:** which axis is shown, whether labels are on.

Everything else belongs in the theme.

## Rules

- **Do not fix a styling problem on one visual by default.** If one card looks wrong, the theme is wrong or the card has an override. Fix the cause.
- **When someone asks for a one-off on one visual, do it.** It is their report. Make the change on that visual only, then say in a sentence or two what it costs (one more value typed on a visual, which the theme will not carry and a rebrand will miss) and offer the alternative: a named variant in the theme, or the same change for every visual of that kind. Do not refuse, and do not make them choose first.
- **Stay inside what was asked.** Asked to make the cards consistent, style the cards. If the brand colours suggest changing the data palette, the page background or other visual types too, list those as proposals; do not make them. The "decide the system" step is an agreement with the person, and without their answer the system is the part they named.
- **Name colours by role, not by value.** "accent", "negative", "muted". A palette called "blue1, blue2" makes the next rebrand a search-and-replace.
- **Fewer variants.** Each named preset is something authors must choose between. Three card styles is plenty.
- **Do not hide inconsistency with the theme.** If two pages use different title sizes for a reason, keep two sizes and name them.

## Check before you finish

- No visual file contains a literal colour or font, apart from conditional formatting.
- Switching to the alternate theme leaves every page readable.
- You can state the whole style in a few lines: palette, type scale, container, variants.
