---
name: report-grill-me
description: Interview the person behind a Power BI report, one question at a time, about why the report exists, who reads it, what decisions it drives and which questions it must answer from the data, then save the answers as a brief and a small report-specific skill that live next to the report. Use this whenever someone says "grill me about this report", starts or refines a report, hands one over, reviews one with a colleague, or when an agent is about to change a report that has no written context.
---

# Report grill-me

A report's files say what is on each page. They do not say why the report exists, who opens it on a Monday, what they decide from it, or why the third page was rebuilt twice. That knowledge is in the heads of the two people who argued it out, and it is gone the next time an agent, or a new colleague, opens the report and "improves" it.

Grilling gets it out. You ask the owner hard, specific questions about this report, one at a time, and write the answers where the report lives. The result is a brief people can read and a small skill that any agent working on this report loads first. One per report: context this specific does not belong in a general skill.

## Workflow

1. **Read the report before asking anything.** For a report saved as project files, run `python scripts/report_inventory.py <folder>`. It lists each report's pages and visuals with their titles and fields, and the model's measures with their descriptions. Asking the owner what is on page two wastes their time and tells them you have not looked.
   - While you are in the files, note what the owner would want to know and may not: a measure no visual uses, a title that does not say which definition the number uses, where the data stops, a date table that ends soon, a source path that will not survive a move. These go in the brief under "What the files show", and they make good questions.
   - If you quote a number, say how you got it. "The card would show 40,580.50 (computed from the source file; I have not opened the report)" is honest. "The card reads 40,580.50" is not, unless you saw it.
2. **Open with what you saw and one question.** Two or three lines on what the report contains, then the first question. Start at the root: why the report exists, or who opens it and what they decide from it. Everything else depends on those. Ask one thing, not two joined by "and".
3. **Grill, one question per message.** A list of eight questions gets eight thin answers. One good question gets thought. Work through the branches below, in whatever order the answers lead.
   - Ask about this report, not reports in general. "The Monthly Sales page has a 'Sales last month' card and a column chart by month. Who looks at that card, and what do they do when it drops?"
   - Offer your guess when you have one: "I'd assume this is for regional managers checking against target. Right, or is it finance?" A guess is quicker to correct than a blank is to fill.
   - If the files can answer it, look. Do not ask.
   - Push on vague answers. "Leadership uses it for visibility" is not an answer. Who, how often, to decide what?
   - Follow each branch to the end before starting another.
4. **Stop when the brief would have no guesses in it.** You should be able to tell a stranger why the report exists and what each page is for. Do not keep going to seem thorough, and do not stop while a section would have to be invented.
5. **Map the questions to the report.** For every question the owner said the report must answer, name the page, visual and measure that answers it. Then list both kinds of gap: questions nothing on the report answers, and visuals that answer no stated question. Those two lists are usually the most useful thing the session produces.
6. **Write the brief** to `report-brief.md` beside the report's project folder, from `assets/report-brief-template.md`. Use the owner's words. Where they did not know, write "Open:" and who could answer. Never fill a section with something plausible. Drop template sections and table rows you have nothing for, except the "Open" list: an empty table is clutter, and a short brief gets read.
7. **Write the report's own skill** from `assets/report-skill-template.md`, as `skills/<report-name>-context/SKILL.md` in the same project (or wherever the project keeps its skills). It is short: when to load it, the purpose, the audience, the questions the report must keep answering, the rules that must not be broken, and a pointer to the brief. This is what makes the next agent ask "does this change still serve the Monday review?" before it rearranges a page.
   - Write it only when the purpose, the readers and the questions are known. A skill whose sections say "Open" teaches the next agent nothing and looks like context. Until then, deliver the brief and say the skill comes once the open questions are answered.
8. **Read the brief back** in a few lines and ask what is wrong. Fix it. The owner reading their own reasoning written down is where the last corrections come from.

## What to grill about

- **Why it exists.** What happened that made someone ask for this? What were people doing before it? What would break if it were deleted tomorrow?
- **Who reads it, and when.** Names or roles, how often, in which meeting or moment, on what device. Who is it explicitly not for?
- **Decisions.** What does a reader do differently because of what they see? If nothing, say so; that is a finding.
- **The questions it must answer.** In the reader's words: "are we on track this month?", not "show revenue by month". Which matter most?
- **Definitions.** For each headline number: which definition, and is there another version of it people confuse it with?
- **What it is not for.** The requests that were refused, and the questions that belong to another report.
- **Refinement history.** What changed between the first version and this one, and why. This is the part nobody writes down and everybody needs.
- **Trust and freshness.** How current the data has to be. What the reader checks it against. What has gone wrong before.
- **Done.** How the owner will know the report is finished, or working.

## When the owner is not there to answer

Sometimes you are asked to "just fill it in from the files". The files support some sections and not others, and the brief has to show the difference.

- From the files you can state: pages, visuals, fields, measures and their descriptions, data sources, obvious gaps. Mark these "From the files".
- You cannot know from the files: why it exists, who reads it, what they decide, what was refused, why it changed. Leave these as "Open:" with the question you would ask.
- Do not write an audience or a purpose because one seems likely. A confident guess in a brief is worse than a blank: the next reader cannot tell it was a guess, and an agent will optimise the report for a reader who does not exist.
- Say plainly in your reply which sections are open. If they told you they have no time for questions, respect that: do not make the reply a questionnaire. Name the one question whose answer would unlock the most, for when they have a minute.

## When two people refine a report together

A working session between two people is the richest source there is. If you are given the conversation (a transcript, notes, a chat export):

- Pull out each decision with its reason and who made it.
- Pull out each disagreement and how it was settled. Unsettled ones go under "Open".
- Do not smooth it into agreement that did not happen.
- Then grill on what the conversation left out. People who know a report well skip the obvious, and the obvious is what the next person lacks.

## Rules

- **One question per message.**
- **The owner's words, not yours.** Do not upgrade "the ops guys check it" into "operational stakeholders monitor performance".
- **Evidence or "Open".** Every line in the brief comes from the files, the owner, or a named source.
- **Do not redesign while grilling.** Note ideas under "Ideas raised"; changing the report is a separate job, after the brief is agreed.
- **Keep the report's skill small.** Purpose, audience, questions, rules, pointer. The detail stays in the brief.
- **Date it.** A brief older than the report's last big change is a warning, not a guide.

## Check before you finish

- You read the report before asking, and asked one question at a time.
- Your reply claims only what you did: numbers say how they were obtained, and nothing is described as checked or opened that was not.
- Every question the report must answer is mapped to a page and visual, or listed as a gap.
- Visuals that answer no stated question are listed.
- Nothing in the brief is a guess; unknowns say "Open:" and who to ask.
- The brief and the report's own skill are saved beside the report, and the owner has read the summary back.
