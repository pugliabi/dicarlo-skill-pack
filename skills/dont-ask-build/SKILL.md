---
name: dont-ask-build
description: Answer a business data question by pointing to the report that already answers it, or by building the measure and visual that will, instead of replying with a one-off number. Use this whenever someone asks a data question in chat - "what were sales last month", "how many customers churned", "which region is down" - or asks to "ask the data", especially when the same question is likely to be asked again.
---

# Don't ask, build

An agent that answers "what were sales last month?" with a number has produced something nobody can test, reuse or trust tomorrow. Ask again next week and it reasons from scratch and may say something different. The better answer is a thing: a report page or a measure that holds the answer, that someone can check, and that is still there next time.

So the agent's job is to build the system that answers, not to be the answer.

## Workflow

1. **Restate the question precisely.** Metric, grain, time period, filters. "Sales last month" becomes "sum of invoiced revenue, by calendar month, for the last complete month, all regions". If the metric name is ambiguous in this organisation (there are often three kinds of "sales"), ask which one. Do not pick silently.
2. **Look for an existing answer first.** Search the workspaces you can reach for a report or measure that already answers it. Prefer certified or promoted items.
   - **Found:** give the link, say which page and what filter to set, and stop. Do not rebuild what exists.
3. **If nothing exists, build the smallest thing that answers it.**
   - Missing measure: add it to the right semantic model, with a description. If you may not edit the model, write the measure and hand it to the owner.
   - Missing visual: add a visual or page to the most relevant existing report. Create a new report only when no report fits.
4. **Verify before you say anything.** Run a query for the number and compare it with one independent check: a different route to the same total, or a figure the person already trusts.
5. **Reply with the artifact, then the number.** Link first. Then the figure as a preview, with the query that produced it and the model it came from, so anyone can re-run it.
6. **Log the question.** Append one line (date, asker if known, the question as asked, where the answer now lives) to the questions log the team uses. If there is none, create `questions-log.md` next to the report project. Owners learn what people want from this log; without it, nobody sees what was asked.

## When a direct number is fine

- **Exploration.** The person is poking around to decide what to build. Answer, show the query, and say it is a one-off.
- **A lookup, not a metric.** "What is the ID of the Seattle store?"
- **They explicitly say they do not want anything built.**

Even then, never give a bare number. Always show the query and the source.

## Rules

- **No untested answers to decisions.** If the number will drive a decision, it goes through steps 3 to 5.
- **One definition.** If your new measure overlaps an existing one, reuse or extend the existing one. Two measures for one idea is how reports start to disagree.
- **Say what you could not check.** If you had no independent figure to compare against, say so.

## Check before you finish

- You searched for an existing answer and said what you found.
- The reply leads with a link to something durable.
- The number is shown with its query and its model.
- The question is in the log.
