---
name: session-harvester
description: At the end of a working session, pull out what was learned - corrections the person made, instructions they repeated, commands that worked, dead ends - and turn each into a lasting improvement to a skill or project instructions, shown as a change for approval. Use this whenever a session is wrapping up, someone says "what did you learn", "remember this for next time", "save that", "update the skill", after the same correction has been made more than once, or after a long refinement of small tweaks.
---

# Session harvester

A first attempt gets you most of the way. The rest is a long tail of small corrections: this colour, that naming rule, do not use that function. Each correction is knowledge. If it stays in the chat, it is paid for again next session. Harvesting means stopping at the end, asking "what did we learn?", and writing the answer where the next session will read it.

## What to look for

Read back through the session and collect:

- **Corrections.** Anything the person changed or rejected: "no, not like that", "use X instead".
- **Repeats.** An instruction given more than once. The second time is the signal it should be written down.
- **Preferences stated as rules.** "We always...", "never...", "our convention is...".
- **What worked.** The command, query or sequence that finally succeeded, especially after failed attempts.
- **Dead ends.** Approaches that failed and why, so they are not tried again.
- **Missing knowledge.** Facts about the environment you had to discover: where things live, what is named what.

## Decide where each item belongs

| The lesson is... | It goes in... |
|---|---|
| About how to do a kind of task, reusable anywhere | The skill for that task |
| About this project: its names, paths, conventions | The project's agent instructions |
| About a specific table, model or business rule | That table's knowledge card or documentation |
| A new kind of task with its own workflow | A new skill (propose it; do not create it unasked) |
| True only for this one piece of work | Nowhere. Let it go. |

The last row matters most. Most one-off tweaks should not be saved. A skill bloated with every past preference becomes noise, and the agent starts applying yesterday's exception to today's unrelated task.

## Workflow

1. **List the lessons** in plain language, each with the moment in the session it came from.
2. **Filter.** For each, ask: will this be true next time, for a different task? Drop the ones that will not. Say what you dropped and why.
3. **Generalise.** Rewrite each kept lesson as a principle, with its reason. "Use the brand teal for the header" becomes "take colours from the theme file; never type a colour onto a visual, because it breaks rebranding". If you cannot state the general rule, it is probably a one-off.
4. **Place it.** Find the right file and the right section. Prefer editing an existing instruction to adding a new one; check whether the skill already says something that this contradicts or duplicates.
5. **Draft the change** as a small diff. Keep it short: one or two sentences per lesson.
6. **Check for secrets, when there is something to check.** If credentials, keys or tokens came up in the session, or you are about to write to a file, run `python scripts/scan_for_secrets.py <files you would change>` and, if the person typed a secret during the session, add `--also <value>` on the command line. A session with no secrets in it does not need the scan or a line about it in your reply. It reports the file and line of anything that looks like a credential and never prints the value. Remove what it finds from the proposal.
7. **Show the person** the lessons, where each would go, and the diffs. Ask before saving. Until they answer, write nothing to disk: no edits, and no patch or report file either. The proposal lives in your reply. (`assets/harvest-report.md` is a layout for a longer harvest, to use if they ask for it as a file.)
8. **Apply what they approve,** then run the scan once more on the files you changed. If the skill has tests, add a test case for the lesson so a future edit cannot silently undo it.

## How to write a lesson into a skill

- **Explain why.** An instruction with its reason generalises; a bare rule gets applied in the wrong place.
- **Say when it applies.** "When building a report for print..." beats an unconditional rule.
- **Write it for a reader with no memory of today.** No "as we discussed", no reference to this session's files.
- **Replace, do not pile up.** If the new lesson supersedes an old instruction, edit the old one.

## The three-times rule

During the session, not just at the end: if you make the same kind of small fix three times, stop and say so. "This is the third spacing fix. Shall I write the spacing rule into the skill now?" It is cheaper to fix the instruction than to keep fixing the output.

## Rules

- **Never save secrets,** credentials, tokens or personal data into a skill or instruction file, even when the person asks you to. Instruction files are read by every agent and usually committed to source control. Say where the secret should live instead (a secret store, an environment variable, a connection), record only the pointer ("the service principal secret is in the team vault under <name>"), and do not repeat the value in your reply. If a secret was pasted into the session, suggest rotating it.
- **Never save unverified claims as facts.** If something worked once and you are not sure why, record it as an observation with the uncertainty stated.
- **Ask before changing a shared skill.** Other people rely on it. A change that helps this project can hurt theirs.
- **Do not harvest praise or complaint as instructions.** "That was great" is not a rule.
- **Keep the skill lean.** If adding a lesson makes the skill longer without making it clearer, reconsider.

## Output format

```
Learned this session
1. Colours must come from the theme, not typed on visuals  -> theme-first-styling skill, "Rules"
2. Dev lakehouse is named LH_Dev, not Lakehouse_Dev        -> project instructions, "Environment"
3. Brush filter needs the date column typed as date        -> custom-visual-forge skill, "When something fails"

Not saved
- "Make the title 14pt on this page": one-off for this report

Proposed changes: <diffs>
Save these?
```

## Check before you finish

- Every kept lesson is general, has a reason, and names its destination.
- Dropped items are listed with why.
- Changes are shown as diffs and nothing was saved without approval.
- No secrets or personal data in anything written.
