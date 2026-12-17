---
name: right-model-for-task
description: Choose which AI model and effort level to use for each part of a job - planning, building, reviewing, bulk work - and set up a simple routing table, so that hard thinking gets a strong model and routine work does not burn premium usage. Use this whenever someone asks which model to use, complains about running out of usage, credits or tokens, is setting up agents or sub-agents for a project, asks about cost versus quality of models, or is using the strongest model for everything.
---

# Right model for the task

Using the most capable model for everything feels safe and is wasteful: most of the work in a project is routine, and a strong model does routine work no better, only slower and at several times the cost. Using the cheapest model for everything fails the other way, on the few steps where judgement matters. Think of models as roles on a team. You would not have your principal architect rename files, or ask an intern to design the system.

**Do not rely on a remembered list of models.** Names, prices and relative strengths change every few months. Ask which models the person has access to, check current documentation or their tool's model picker, and fill in the table with what is true today.

## The tiers

Sort the work, then assign whatever models are available to each tier.

| Tier | The work | What it needs |
|---|---|---|
| **High** | Planning and architecture. Ambiguous requirements. Debugging something subtle. Reviewing for correctness and security. Decisions that are expensive to reverse. | The strongest reasoning available, with extended thinking. Few calls, high stakes. |
| **Medium** | Building to a clear plan. Writing code, queries, measures, documents. Refactoring. Most day-to-day work. | A capable, fast general model. The default. |
| **Low** | Bulk and mechanical work. Renaming, reformatting, classification, extraction, summarising many files, simple lookups. | A small, fast, cheap model. Many calls, low stakes. |

A purpose-built small model or classifier is often the best choice for the low tier: cheaper and more consistent than a general model at one narrow job.

## How to route

1. **Break the job into steps** and label each with a tier. Most jobs are: one high step (plan), many medium steps (build), a few low steps (bulk), one high step (review).
2. **Plan with the strongest, build with the default.** A good plan from a strong model lets a cheaper model execute well. This single habit saves the most.
3. **Review with a different model than the builder** where you can. A second model catches what the first is blind to, including its own style of mistake.
4. **Send bulk work down.** Fifty files to summarise is fifty small calls, not one enormous premium one.
5. **Escalate on evidence.** Start at the tier the task looks like. If the model fails twice on the same step, move up a tier instead of rephrasing a third time. If a strong model is doing something trivially, move down.

## Things that change the calculation

- **Cached context does not transfer between models.** Switching model mid-session means the new one pays to read everything again. Switch at natural boundaries (plan done, build starts), not in the middle of a task.
- **Output per cost, not price per token.** A model that costs twice as much per token but finishes in a third of the turns is cheaper. Measure what it takes to get a finished, correct result.
- **Effort settings matter as much as model choice.** Many models let you raise or lower thinking effort. Lowering effort on routine steps is often a better saving than changing model.
- **Latency is a cost.** For interactive work, a fast model that keeps you in flow can beat a stronger one that makes you wait.
- **Harness and skills matter more than the model.** A mid-tier model with good instructions and tools regularly beats a top-tier model with none. Fix the setup before paying for a bigger model.
- **Data rules come first.** If the data may only go to certain providers or deployments, that constraint narrows the choice before cost or quality does.

## The routing table (the deliverable)

Fill this in with the person's actual models and keep it in the project's agent instructions:

```markdown
| Step | Tier | Model | Effort | Why |
|---|---|---|---|---|
| Plan and design | High | <strongest available> | high | Decisions here are expensive to undo |
| Implement to plan | Medium | <default> | medium | Clear instructions, volume of work |
| Bulk edits, summaries | Low | <small/fast> | low | Mechanical, many calls |
| Review | High | <strong, ideally different from builder> | high | Independent check |

Escalate after two failed attempts at a step. Switch models only between steps.
Reviewed: <date>. Re-check when a new model is released.
```

## Rules

- **Date the table.** A routing decision is stale within months.
- **Do not name a winner from memory.** If asked "which model is best", answer with how to decide and check what is current.
- **Do not downgrade the review to save money.** It is the cheapest insurance in the job.
- **Measure before optimising.** Look at where usage actually goes. Often one habit, such as re-sending large files or screenshots, accounts for most of it.

## Check before you finish

- The models in the table are ones the person confirmed they have, checked against current information.
- Each step has a tier and a reason.
- There is an escalation rule and a review date.
