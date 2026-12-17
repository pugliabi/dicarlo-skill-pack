---
name: fabric-app-factory
description: Take an app idea from one paragraph to a working Fabric app with its database, data model, security, semantic model and starter report, in gated phases. Use this whenever someone wants to build an internal tool, a write-back app, a tracker, a form with a database behind it, or "an app on Fabric", mentions Rayfin or Fabric Apps, or describes a process they currently run in Excel or SharePoint lists and want turned into an application.
compatibility: Building and deploying needs Node.js, the Rayfin command line, a Fabric capacity, and the Fabric Apps workload enabled in the tenant.
---

# Fabric app factory

Fabric can be the whole backend of an application: a SQL database for the rows people enter, an API, sign-in, and the same data immediately available to a semantic model and reports. That means an app and its analytics are one project, not two. This skill runs that project in phases, with a stop after each so nothing expensive is built on a misunderstanding.

**Fabric Apps and Rayfin are in preview and change often.** Before Phase 3, read the current Rayfin documentation for commands, decorators and limits. Treat anything in this skill about exact syntax as a pointer, not a reference.

## Phase 0: Can this be built here?

Check and report before any design work:

- A Fabric capacity is assigned to the target workspace.
- The Fabric Apps workload is enabled by a tenant admin. This approval can take days; raise it first.
- The person has Contributor or higher on the workspace.
- Every user will sign in with the organisation's identity, unless current documentation confirms the anonymous access option fits this case.

Also say plainly when this is the wrong tool: heavy multi-step transactions, stored-procedure-centred logic, or users outside the organisation.

## Phase 1: The brief

Turn the idea into one page: the problem, who uses it, the three to five things they do in it, what is out of scope, and how you will know it worked. Ask one question at a time until there are no open decisions. **Stop for approval.**

## Phase 2: The data design

Design the app's tables and the reporting shape together (the `app-star-schema` skill covers this in depth if installed):

- Entities, their fields, and how they relate.
- Who may read and write each entity and each row.
- The facts and dimensions the reports will need, and how they derive from the app tables.

Deliver a diagram and a table of entities with their access rules. **Stop for approval.** Changing the data design after people have entered data is the expensive mistake.

## Phase 3: Build the app

1. Scaffold the project with the Rayfin command line.
2. Define the entities in code. The schema is owned by code: **never edit the app's database directly in the Fabric portal**, because the next deploy will conflict with it.
3. Put an access rule on every entity. An entity with no rule is a decision nobody made. Default to "owner only, plus an admin role" and widen deliberately.
4. Build the screens from the brief: one per job, nothing extra.
5. Run locally and walk through each job from the brief.
6. Preview the deployment as a dry run, read what it will change, then deploy.

## Phase 4: Wire the analytics

The app's database is a Fabric item, so its data is already reachable.

1. Expose the app tables to a lakehouse or query them directly, depending on volume.
2. Build the star from Phase 2 as views or tables.
3. Create the semantic model and a starter report answering the success question from the brief.

## Phase 5: Hand over

- The app link, the report link, and who has which permission.
- How to change the schema safely (in code, then deploy).
- What was left out and why.

## Rules

- **Gate every phase.** Do not start Phase 3 because the idea sounded simple.
- **Destructive schema changes need a human.** Dropping or retyping a column loses data; show exactly what would be lost and get an explicit yes.
- **Smallest useful app first.** Ship the three core jobs. Extras wait until someone uses it.
- **Do not build what a form and a table would solve.** If the idea is one form, say so.

## Check before you finish

- Phase 0 results are stated.
- The brief and the data design were each approved.
- Every entity has an access rule.
- Each job in the brief was exercised in the deployed app.
- The report shows data entered through the app.
