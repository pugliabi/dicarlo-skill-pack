---
name: certification-checklist
description: Review any Fabric item proposed for certification or promotion - a semantic model, report, paginated report, app, notebook, pipeline or exploration - against one consistent checklist of ownership, testing, monitoring and support, and report what is missing. Use this whenever someone asks whether something should be certified, wants certification criteria, is setting up an endorsement process, or asks what "certified" should mean for apps, notebooks or anything other than a report.
---

# Certification checklist

"Certified" is a promise to people who have never met the author: this is dependable, someone stands behind it, and there is a process that keeps it that way. That promise is the same whether the item is a semantic model, a report, an app or a pipeline. So the criteria should be the same too. Certification is a label that travels with an item to a wide audience; it should be earned the same way every time and not handed out as a courtesy.

## The checklist

An item is certifiable when every line is a yes with evidence.

**Ownership**

1. A named owner who accepts responsibility for it.
2. A named steward or business contact who can say what it means.
3. A second person who can maintain it if the owner is away.

**Purpose**

4. A written description: what it is for, who it is for, and what it should not be used for.
5. It does not duplicate an existing certified item. If it overlaps, the difference is stated.

**Trust**

6. It has been tested, and the evidence exists: key numbers reconciled to a trusted source, or test cases with results.
7. Someone other than the author reviewed it.
8. Everything it depends on is itself certified, or the exception is recorded. **What it is connected to must be trustworthy for it to be.**

**Operation**

9. It refreshes or runs on a schedule, and failures notify someone.
10. Its definition is in source control and deployed through the agreed process, not published by hand.
11. Access is appropriate: least privilege, and row-level security where the data needs it.

**Support**

12. Users know where to ask questions or report a problem, and someone answers.
13. A review date is set. Certification expires unless renewed.

## How the checklist applies to each kind of item

| Item | What "tested" means | What "monitored" means |
|---|---|---|
| Semantic model | Measures reconciled to source; relationships and security verified | Refresh success, duration, size |
| Report | Numbers match the model; meets the team's report standards; accessible | Usage; broken visuals after model changes |
| Paginated report | Totals reconciled; renders without blank pages; parameters have defaults | Subscription and export failures |
| App (Fabric app) | Each user job exercised; access rules tested as different users | Errors, sign-in failures, database health |
| Notebook or pipeline | Output compared with expected on a known input; safe to re-run | Run success, duration, row counts |
| Exploration or ad hoc item | Rarely appropriate to certify | - |

A daily report for one named reader does not need certification; the reader knows who made it. Certification is for distribution to people who cannot ask.

## Workflow

1. **Identify the item, its owner and its audience.** If the audience is one or two named people, say that certification adds little and stop unless asked to continue.
2. **Trace upstream.** List what it depends on and each dependency's endorsement.
3. **Go through the thirteen lines.** For each: yes with evidence, no, or not applicable with the reason. Look for the evidence yourself where the system holds it (owner, source control, refresh history, endorsement of dependencies).
4. **Report** in the format below. Do not round a "mostly" up to a yes.
5. **If asked to help close gaps,** work through them in order: ownership first, because nothing else holds without it.

## Report format

```
Item: Sales Extended (semantic model)      Proposed by: <name>      Audience: ~240 users

Result: NOT YET - 4 gaps

 1 Owner named                 yes   Dana Ruiz
 3 Backup maintainer           NO    nobody else has edit access or knows the model
 6 Tested, with evidence       yes   revenue and units reconciled to finance, Feb close
 8 Dependencies certified      NO    reads `staging.customers`, not endorsed
 9 Failure notification        NO    refresh failures go to a departed user's mailbox
13 Review date                 NO    none set
...

To certify: fix 3, 8, 9, 13. Estimated effort: half a day plus a decision on staging.customers.
```

## Rules

- **Evidence or it is a no.**
- **One gap is enough to wait.** Partial certification does not exist; use "promoted" for items on the way.
- **Certification is not permanent.** No review date, no certificate.
- **Do not certify to settle an argument** about which of two items is right. Resolve the duplication first.
- **The reviewer does not certify their own work.**

## Check before you finish

- All thirteen lines are answered with evidence, no, or not applicable with a reason.
- Upstream dependencies are listed with their endorsement.
- The result is a clear yes or not yet, with the specific gaps.
