---
name: governance-maturity
description: Assess how mature a team's data governance really is, scored area by area on the Fabric adoption roadmap's 100-to-500 scale with evidence required for every score, and produce the next three actions with named owners. Use this whenever someone asks "how are we doing on governance", wants a governance assessment or roadmap, is starting a governance programme or centre of excellence, or says they "do governance" but cannot point to what that means.
---

# Governance maturity

Many teams believe they are doing data governance because they have talked about it. Governance is not a document; it is ownership, decisions and time that people have actually been given. This assessment replaces opinion with evidence: for each area, what can you show me? It uses the maturity scale from Microsoft's Fabric adoption roadmap, so results are comparable and the next step is always defined.

## The scale

| Level | Name | In practice |
|---|---|---|
| 100 | Initial | Ad hoc. Depends on individuals. Knowledge is tribal. |
| 200 | Repeatable | Some things are done the same way twice, informally. |
| 300 | Defined | Written down, agreed, and people are named. |
| 400 | Capable | Followed consistently and measured. |
| 500 | Efficient | Automated where possible and improved from the measurements. |

Read the current adoption roadmap for the precise wording of each level before scoring.

Most teams are at 100 or 200 in most areas. That is normal, and saying so plainly is the most useful thing this assessment does.

## The areas

Score each area separately. For each, the question to ask and the evidence that earns a level above 200.

1. **Ownership.** Does every important table and model have a named owner and a steward? *Evidence: the list, with names.*
2. **Definitions.** Is there one agreed definition for the key terms (customer, revenue, active)? Where departments differ, has leadership chosen? *Evidence: the written definitions and who approved them.*
3. **Data products.** Is it clear which tables and models are finished, trusted products, and what "gold" means here? *Evidence: the criteria, and the list of items that meet them.*
4. **Access and security.** Who can see what, how is access granted and removed, and is it reviewed? *Evidence: the process and the last review.*
5. **Quality.** Are there checks, and does someone get told when they fail? *Evidence: the checks, the log, a recent notification.*
6. **Lifecycle.** What happens to content when someone leaves or a project ends? Are personal workspaces holding shared content? *Evidence: an offboarding step that has actually been run.*
7. **Monitoring.** Does anyone look at usage, refresh failures and capacity regularly? *Evidence: the report and who reviews it, when.*
8. **Support time.** Is part of the data team's week formally allocated to supporting and governing, or only to building new things? *Evidence: the allocation, in hours or people.*
9. **Agents and AI.** Is it known which agents act on the data, with what identity and permissions? *Evidence: the inventory.*

Area 8 is the tell. Governance with no allocated time is an intention.

## Workflow

1. **Agree the scope:** one team, a department, or the organisation.
2. **Collect evidence yourself where you can:** workspace and item inventories, endorsement labels, owners, refresh history, existing documents. This avoids asking people for things the system already knows.
3. **Interview for the rest.** Ask each question and then ask to see the evidence. "We have owners" scores 100 until there is a list.
4. **Score each area** against the scale. When torn between two levels, choose the lower; the higher one must be demonstrated.
5. **Pick the next three actions.** Not thirty. Each one moves a specific area up one level, has a named owner, a date, and the time it will take.
6. **Report** and offer to re-run in a quarter.

## Report format

```
Scope: Finance analytics team      Assessed: <date>      Overall: mostly 100-200

Area            Level   Evidence seen                         To reach the next level
Ownership       200     Owners known verbally for 6 models    Write the list; publish it
Definitions     100     Three definitions of "customer"       Leadership picks one
Support time    100     None allocated                        Allocate 4 hours a week
...

Next three actions
1. Publish the owner list for the 10 most-used items - Dana - by 31 March - 3 hours
2. Leadership decision on the definition of "customer" - CFO - by 15 April - one meeting
3. Allocate 4 hours a week of data engineering time to support - Head of Data - from April
```

## Rules

- **No evidence, no score above 100** for that area, however confident the answer.
- **Do not average away the weak areas** into a comfortable overall number.
- **Governance is a journey, not a project.** Data and the business keep changing. Frame actions as the next step, not the finish.
- **Do not recommend a tool as the first action.** Tools implement decisions; the decisions come first.
- **Be kind and direct.** The aim is an honest starting point, not blame.

## Check before you finish

- Every area has a level and the evidence you actually saw.
- Exactly three next actions, each with an owner, a date and an effort.
- The report says clearly where the team is, even if that is level 100.
