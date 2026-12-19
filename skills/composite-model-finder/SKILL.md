---
name: composite-model-finder
description: Find every composite semantic model in a workspace or tenant - models that combine DirectQuery to another model or source with imported or other data - and report what each depends on, who owns it and whether it is certified. Use this whenever someone asks which models are composite, which models are chained to or built on top of another model, what depends on a shared model before changing it, or why a certified model is slow.
---

# Composite model finder

A composite model mixes storage modes or sources: typically a live connection to a shared model plus some local tables, or DirectQuery beside import. They are useful and they hide risk. Filters cross between sources as lists of values, which is fine for a few countries and painful for a column of IDs. They also form chains: a model built on a model built on a model. The service gives no single list of them. This skill builds that list.

## What counts as composite

Mark a model composite if any of these is true:

- It has a DirectQuery connection to **another Power BI semantic model** (or Analysis Services) and also holds tables of its own.
- Its tables use **more than one storage mode** (import beside DirectQuery, or Direct Lake beside import).
- It has DirectQuery connections to **more than one source**.

Record which rule matched. They carry different risks.

## Workflow

1. **Set the scope.** One workspace, several, or the tenant. Tenant-wide needs admin read access; say so if you do not have it and offer the workspaces you can reach.
2. **Collect model metadata.** Use whichever route this session supports, and check the current documentation for the exact calls:
   - **Metadata scan** through the admin scanning interface, including data sources and table details. Fastest at tenant scale.
   - **Model definitions** read per model: look at each table's partition mode and source expression.
3. **Classify each model** against the three rules. When the definitions are on disk as TMDL, one folder per workspace (`<workspace>/<model>.SemanticModel`), run `python scripts/find_composites.py <export folder> --inventory inventory.json --scope <workspaces> --focus "<model about to change>"`. It reads every model's partitions and source expressions, applies the three rules, and resolves which model each connection points at. The inventory is a JSON list of every model with workspace, name, owner, endorsement and report count; build it from the scan or the workspace listing, and mark a model you could not export as `"readable": false` so it is reported, not skipped.
4. **Build the chain.** For every composite, follow the upstream model. Record depth: 1 if it sits on a plain model, 2 if it sits on another composite, and so on. `--focus` lists everything built on one model, directly or through another, including models outside the workspaces the person named. Someone about to change a shared model needs those most.
5. **Add context.** Owner or last modifier, endorsement (certified, promoted, none), number of reports using it, and last refresh.
6. **Flag the risky ones** (below) and report.

## What to flag

- **Certified and composite.** A certified model is promised to be dependable; composites are the hardest kind to keep fast. Worth a review.
- **Chain depth of 2 or more.** Every layer adds latency and another owner who can break it.
- **High-cardinality columns in cross-source relationships.** A relationship across the source boundary on a date-level or ID column sends very long filter lists.
- **Upstream owner differs from downstream owner,** with many downstream models. The upstream owner needs to know before changing anything.
- **Orphans:** upstream model missing or inaccessible.

## Report format

```
Scope: 14 workspaces, 212 models scanned      Composite: 9

Model              Workspace   Rule            Upstream            Depth  Endorsed   Reports  Flags
Sales Extended     Finance     DQ to model     Enterprise Sales    1      Certified  12       certified-composite
Region Targets     Sales Ops   mixed modes     -                   -      None       3
Exec Rollup        Exec        DQ to model     Sales Extended      2      Promoted   4       chain-depth

Dependents of Enterprise Sales: Sales Extended, Exec Rollup (via Sales Extended)
Could not read: 3 models (no permission) - listed below
```

## Rules

- **Read only.** This skill changes nothing.
- **List what you could not inspect.** A model you lacked permission to read is unknown, not clean.
- **Do not judge composites as bad.** Report the facts and the flags. Whether a given one is acceptable is the owner's call.

## Check before you finish

- Every model in scope is classified or listed as unreadable.
- Each composite shows which rule matched and its upstream.
- Chains are resolved to depth, and the dependents of each shared model are listed.
