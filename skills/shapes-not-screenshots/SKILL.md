---
name: shapes-not-screenshots
description: Work from structured representations of visual things - diagrams as code, layout files, design tool data, SVG - instead of screenshots, and convert an image to structure once when one is given. Use this whenever someone shares a screenshot, mockup, whiteboard photo or diagram and wants something built or changed from it, asks you to draw, diagram or lay something out, is iterating on a design with you, or when you are about to take or request a screenshot to check your work.
---

# Shapes, not screenshots

A screenshot is the most expensive and least precise way to tell an agent about something visual. A full-screen image costs thousands of tokens every time it is sent, and from it the agent must guess positions, sizes, colours and text. The same information as structure, "a rectangle at this position with this label", costs a fraction and has nothing to guess. Better still, a person and an agent can both edit structure: the person sees shapes, the agent sees the data behind them, and they are working on the same thing.

So: **prefer a shared surface that is graphics to the person and data to you.**

## Choose the right surface

| For | Use something stored as structure |
|---|---|
| Architecture, flows, sequences, entity diagrams | Diagram-as-code (Mermaid, Graphviz, PlantUML) |
| Free-form boards, brainstorms | A whiteboard or board tool with an API or connector you can read |
| Interface and report layouts | A design tool that exposes its shapes as data, or a layout file (JSON), or plain HTML and CSS |
| Icons and illustrations | SVG |
| Charts | A chart specification (for example Vega-Lite) |
| Report pages | The report's own project files |

If a connector to the person's design or board tool is available, read the board through it instead of asking for an export.

## When someone gives you an image

1. **Convert it once.** Read the image carefully and write down what it shows as structure: the regions, their approximate positions and sizes, the text, the relationships. Use the most fitting format from the table.
2. **Show the structure back.** "Here is what I read from your sketch" with the rendered result or the listing. Let them correct it. Errors in reading an image are common; catching them now is cheap.
3. **Work from the structure from then on.** Do not ask for a new screenshot after each change, and do not re-read the original. Edits go into the structured version.
4. **Offer to move to a shared surface** if you will iterate: "Shall I put this in a diagram file so we can both edit it?"

## When you produce something visual

- **Write it as code or data,** then render it. A diagram as Mermaid text can be changed with a one-line edit; a picture has to be redrawn.
- **Keep the source** in the project beside what it describes, so the next session starts from structure.
- **Make changes surgical.** Edit the one node or the one region. Regenerating the whole thing loses everything the person adjusted by hand.

## When a screenshot is the right tool

Sometimes only pixels will do. Use one when:

- You must verify how something really renders: overlap, clipping, alignment, a font that failed to load.
- The thing has no structured form you can reach.
- The person asks what something looks like.

Then keep the cost down:

- **Crop to the region in question.** Not the whole screen.
- **Use the lowest resolution that answers the question.**
- **Take one, not a series.** Decide what you are checking before capturing.
- **Describe before capturing where you can.** If you can state what you expect and check it from the files, do that first.

## Rules

- **Do not use an image as the working copy.** It is input, or a final check, never the thing you iterate on.
- **Do not send the same image repeatedly.** Once converted, refer to the structure.
- **Say what you could not read.** Blurry handwriting, a cropped edge, ambiguous arrows. Ask; do not fill in.
- **Positions from an image are approximate.** Snap to a grid and consistent sizes instead of reproducing a wobble.
- **Colour from an image is a guess.** Ask for the palette or take it from the theme.

## Check before you finish

- Visual work exists as code or data in the project, not only as an image.
- Any image the person gave was converted once and confirmed.
- Screenshots taken were cropped, few, and each for a stated reason.
