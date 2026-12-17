---
name: agent-ops
description: Measure and explain AI agent activity in a Microsoft Fabric tenant - daily, weekly and monthly active agents, what they touched, what they did and where - by driving the Agent Ops command line. Use this whenever someone asks how many agents are active in Fabric, what agents or service principals are doing, "monthly active agents", which identities are agents versus scheduled jobs, or wants to set up or read the Agent Ops dashboard.
compatibility: Requires the `agent-ops` command (Agent Ops for Fabric) installed and initialised in a workspace, with read access to the Fabric activity log.
---

# Agent ops

Software used to be measured by monthly active users. More and more of the activity in a data platform now comes from agents acting for people, and nobody can see it. Agent Ops loads a tenant's Fabric activity log, helps a person say which identities are agents, and counts them. This skill drives its command line and, more importantly, reads the numbers correctly.

## The definitions you must use

- **Agent:** an identity a person has **verified** as an agent in the registry. Nothing counts until verified; suggestions are only suggestions.
- **Automation:** a verified identity that runs on a schedule (pipelines, flows). Reported separately, never in the agent count.
- **Active:** at least one recorded action in the period.
- **Daily, weekly, monthly active agents:** unique verified agents active on the last loaded day, in the last 7 days, and in the last 30 days.
- **Active principals:** every unique non-human identity, verified or not. The gap between this and active agents is the set of identities nobody has reviewed.
- **Surfaces:** semantic model, report, lakehouse, notebook, pipeline, and so on. **Actions:** looked, built, ran, wrote data.

Unique counts do not add up across slices. An agent that touched three surfaces is one active agent in the total and one in each of the three. Never sum the per-surface numbers and present it as a total.

## Workflow

### Setting up

1. `agent-ops doctor --json`. Fix what it reports first: usually the tenant setting that lets the identity read the activity log.
2. `agent-ops init --workspace <name>`. It creates the items, loads history and prints the app link.

### Verifying identities

1. `agent-ops candidates --json`. Each candidate has evidence: identity type, what it touched, and a rhythm score (high means it runs at fixed times, like a schedule).
2. Go through them **with the person.** For each, show the evidence and the suggested label, and ask. Do not verify on their behalf from the suggestion alone; a wrong label corrupts every number after it.
3. `agent-ops verify <principal> --label Agent --name "..." --owner <person> --tool "..."`, or `--label Automation`.
4. Where one identity appears under several IDs, confirm the merge the tool proposes, or use `agent-ops merge`.
5. `agent-ops refresh` so the dashboard picks up the changes.

### Answering questions

Use `agent-ops metrics --json`, with `--by surface,action,workspace` and `--period day,week,month` as needed. Quote numbers from its output; do not compute your own from raw events, or your figure and the dashboard's will disagree.

## Reading the numbers correctly

- **Mixed identities.** If one identity runs both scheduled jobs and agent sessions, its activity is inflated by the jobs. The tool flags these. Recommend splitting it into two identities, and caveat any number that includes it.
- **Agents signed in as a person** are logged as that person. They are mostly invisible here. Say so when someone asks why a known agent does not appear; the answer is to give each agent its own identity.
- **"Looked" is not "read the data".** The activity log records that an item was opened, queried or exported, not which rows were read.
- **The log lags.** Events can arrive up to an hour late, so today is incomplete. Prefer the last full day.
- **Unreviewed identities** are a finding in themselves. Report the count.

## Reporting format

```
As of <last loaded day>
Active agents:   daily 3   weekly 5   monthly 7      Active principals (30d): 12   Unreviewed: 4
By surface (30d): semantic model 5, notebook 4, lakehouse 3, report 1
By action (30d):  looked 7, built 3, ran 4, wrote data 2
Caveats: "Claude-Fabric" is mixed (scheduled loads + sessions); 4 identities unreviewed
```

## Rules

- **Do not label an identity without the person's confirmation.**
- **Do not present automations as agents,** or active principals as active agents.
- **Always state the as-of day and the caveats.**
- If the command is not installed, say so and point to the Agent Ops for Fabric repository.

## Check before you finish

- Numbers come from `agent-ops metrics`, with the as-of day.
- Agents, automations and unreviewed identities are reported separately.
- Mixed identities and sign-in-as-user blind spots are mentioned where relevant.
