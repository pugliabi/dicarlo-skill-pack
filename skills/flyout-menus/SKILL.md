---
name: flyout-menus
description: Build slide-out panels, pop-up filter panes, info overlays and menu flyouts in a Power BI report using bookmarks generated directly in the report files, with a naming scheme that keeps them maintainable. Use this whenever someone wants a filter panel that opens and closes, a hamburger menu, a help or info overlay, a slide-out drawer, or says bookmarks have become a mess.
---

# Flyout menus

Slide-out panels make a report feel like an app, and they are built from bookmarks: one bookmark where the panel is hidden, one where it is shown, and buttons that switch between them. Done by hand this turns into dozens of bookmarks nobody dares touch. Done in the report files with a strict naming scheme, it is cheap and repeatable.

## How a flyout works

- A **panel group**: a background shape, the controls inside it (slicers, text, buttons) and a close button, grouped together.
- An optional **scrim**: a semi-transparent shape behind the panel, covering the page, that also closes the panel when clicked.
- Two **bookmarks** that capture only whether the panel group and scrim are visible.
- An **open button** on the page and a **close button** in the panel, each with a bookmark action.

## Workflow

1. **List the panels.** For each: which page, what it holds, where it slides from, what opens it.
2. **Build the panel group** on the page and name every element. Names are what makes this maintainable:
   - Group: `fly.<panel>` (for example `fly.filters`)
   - Members: `fly.<panel>.bg`, `fly.<panel>.close`, `fly.<panel>.<control>`
   - Scrim: `fly.<panel>.scrim`
   - Opener: `btn.open.<panel>`
3. **Create the two bookmarks** per panel, named `<page> / <panel> / open` and `<page> / <panel> / closed`, inside a bookmark group named for the page.
4. **Set what each bookmark captures.** This is the step that goes wrong:
   - **Display: on.** Visibility is what you are saving.
   - **Data: off.** Otherwise opening the panel resets every slicer and filter the reader has set.
   - **Current page: off** unless the bookmark is meant to navigate.
   - **Selected visuals only**, applied to the panel group and the scrim. Otherwise the bookmark also freezes the visibility of everything else on the page.
5. **Wire the buttons.** Opener goes to `open`; close button and scrim go to `closed`.
6. **Set the starting state.** Save the report with every panel closed.
7. **Test each panel** in reading view: set a slicer, open the panel, change something inside, close it. The slicer and the change must both survive.

## Rules

- **More than one panel on a page:** each panel's bookmarks touch only that panel's group. If panels must be mutually exclusive, the `open` bookmark of one also hides the others, and you list all panel groups in its selected visuals.
- **Layer order matters.** Scrim above the page content, panel above the scrim.
- **Accessibility.** Give the opener and close button alt text ("Open filters", "Close filters"). Put the panel's controls in the tab order directly after the opener. Hidden elements should not be reachable by tab.
- **Do not use a flyout to hide required filters.** If a reader must set something to get a correct number, it belongs on the page.
- **Keep the count down.** Two bookmarks per panel. If you find yourself making a bookmark per combination of states, the design needs a different approach, such as a separate page.

## Check before you finish

- Every element follows the naming scheme.
- Every bookmark has Data off and applies to selected visuals only.
- Opening and closing a panel changes nothing the reader had selected.
- The report is saved with all panels closed.
