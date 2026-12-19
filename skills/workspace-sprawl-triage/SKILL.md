---
name: workspace-sprawl-triage
description: Inventory Fabric and Power BI workspaces, sort them into active, dormant, orphaned and personal-with-shared-content, and propose an owner, a domain and an action for each. Use this whenever someone says there are too many workspaces, nobody knows who owns what, asks about workspace cleanup or governance, wants to assign domains, is handling content left behind by someone who left, or asks what is in people's My Workspaces.
---

# Workspace sprawl triage

Give people the ability to create workspaces and in two years there are three hundred, a third of them abandoned and a handful quietly holding something the business depends on. The fix is not a purge. It is triage: find out what is there, who it belongs to, and what state it is in, then make a small number of decisions. Most of this the system already knows; it only needs collecting.

## Workflow

1. **Confirm scope and access.** Tenant-wide inventory needs admin read access. Without it, triage the workspaces you can see and say what is not covered.
2. **Collect, for every workspace:**
   - Name, type (shared or personal), capacity, domain if assigned.
   - Admins and members, and whether each is still an active account.
   - Item counts by type.
   - Last activity: most recent refresh, edit and view.
   - Whether anything is shared out, published as an app, or used by items in another workspace.
   Use the admin inventory and activity interfaces available in this session; check current documentation for the calls.
3. **Classify each workspace** (rules below). With the inventory saved as JSON, run `python scripts/classify_workspaces.py <inventory> --as-of <date>` so the rules are applied the same way to every workspace. It prints a class and the evidence for each, and adds flags that change the recommendation: `feeds-others` (another workspace reads from it), `refresh-only` (something scheduled still runs though nobody opens it), `yearly-pattern` (viewed in the same months each year) and `no-domain`. Its docstring lists the fields it reads; map the export's field names to those first.
4. **Propose an owner and a domain** for each, with the reason.
5. **Recommend one action each.**
6. **Report,** sorted so the riskiest are first.

## Classification

| Class | Rule | Why it matters |
|---|---|---|
| **Active** | Viewed or refreshed in the last 30 days, with a current admin | Fine. Check it has a domain and an owner. |
| **Dormant** | No views or refreshes for 90 days | Costs storage and clutter. Candidate for archive. |
| **Orphaned** | No admin who is still an active account | Nobody can maintain it. If it is also in use, this is urgent. |
| **Critical orphan** | Orphaned **and** viewed recently, or feeding another workspace | Someone depends on something nobody owns. Top of the list. |
| **Personal with shared content** | A personal workspace whose items are shared or used by others | Disappears when that person leaves. Should move to a shared workspace. |
| **Empty** | No items | Safe to remove after confirming. |
| **Test or scratch** | Name or content marks it as temporary, older than 60 days | Usually removable; confirm with the creator. |

Thresholds are defaults. Agree them with the person before running.

## Proposing an owner

In order of preference:

1. A current admin who has edited content recently.
2. The most active recent contributor.
3. The manager or team of the last active admin, for orphans.
4. "Needs a decision" when nothing points to anyone. Do not invent an owner.

Propose a **department lead** as accountable owner where a department has many workspaces. One person answering for thirty workspaces is better than thirty unanswered.

## Proposing a domain

Use the strongest signal: the owner's department, the workspace name, the sources its items connect to. State which signal you used. Where it is unclear, say so.

## Recommended actions

One per workspace: **keep** (assign owner and domain), **reassign** (new admin needed), **move content** (personal to shared), **archive** (remove access, keep content, set a deletion date), **confirm then remove** (empty or scratch).

## Report format

```
Scope: 312 workspaces (tenant)      As of: <date>

Active 141   Dormant 96   Orphaned 22 (critical 4)   Personal with shared content 17   Empty 28   Scratch 8

Act first
Workspace            Class              Evidence                                   Proposed owner     Action
Finance Close        Critical orphan    Sole admin left Jan; 60 views last week    J. Okafor (most active editor)   Reassign
P. Rossi (personal)  Personal, shared   3 reports shared with 40 people            Sales Ops lead     Move content
...

By department: Finance 44 workspaces, proposed lead <name>; 31 have no domain
```

## Rules

- **Read only. Never delete, archive or reassign automatically.** This skill produces a proposal. Deleting the wrong workspace is not recoverable in any useful sense.
- **"Dormant" is not "unused".** Year-end and annual content looks dormant for eleven months. Check for a yearly pattern before recommending archive. A workspace nobody opens may still refresh every night and feed six others: check what reads from it before treating view dates as the whole story.
- **Quote the evidence, not the threshold.** "Last edited 64 days ago" is a fact from the inventory. "No edits in 90 days" is a claim, and it is false for a workspace edited 64 days ago. Write the number you read.
- **Empty is not automatically safe.** A workspace with no items may have been created last week for a project that starts Monday. Empty ones are "confirm then remove" like the rest: say who to confirm with.
- **Answer the question that was asked.** Asked about the workspaces nobody has opened in 90 days, report on those, with the ones that must not be touched called out first. Mention in a line that the wider inventory has other problems (orphans, personal workspaces others depend on) and offer the full triage; do not deliver 42 rows for a question about 18.
- **Archive before delete,** with a date and a notice to the last known contacts.
- **Sprawl is a symptom.** If people create workspaces because there is no clear place for their work, say so; the lasting fix is a workspace strategy, not a cleanup.

## Check before you finish

- Every workspace in scope has a class, evidence and one recommended action.
- Critical orphans and personal workspaces with shared content are listed first.
- Proposed owners cite their evidence, or say "needs a decision".
- Nothing was changed.
