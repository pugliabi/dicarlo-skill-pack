---
name: deploy-with-data
description: Plan and run a Fabric deployment that moves infrastructure, code and data in the right order, with a pre-flight check that every shortcut and connection resolves in the target environment. Use this whenever someone deploys Fabric items between dev, test and prod, sets up a deployment pipeline, deployment plan or GitHub Action for Fabric, has a deployment that "succeeded" but left empty tables or reports pointing at dev, or asks how to get data into a new environment.
---

# Deploy with data

Deployment tools move items: the lakehouse, the notebook, the model. They do not move the data inside them. A deployment can report success and leave a test environment with empty tables, or worse, with shortcuts quietly pointing back at development. Think of every deployment as three layers, and plan all three:

1. **Infrastructure:** the items exist in the target workspace.
2. **Code:** each item holds the right definition.
3. **Data:** the tables are populated with the right data for that environment.

## Workflow

1. **Map the environment.** List the items, and for each one its dependencies: which notebook writes which table, which shortcut points where, which model reads which lakehouse, which report binds to which model. Lineage shows item-to-item links; it does not show that a table must be populated before a view over it works. Add those by hand.
2. **Write the plan in dependency order.** A typical order:
   1. Lakehouses and warehouses (empty)
   2. Connections and variable values for the target
   3. Shortcuts
   4. Notebooks, dataflows, pipelines (child pipelines before the parents that call them)
   5. **Hydration:** run the loads that fill the tables
   6. Views and objects that need the tables to exist
   7. Semantic models, then a refresh
   8. Reports, bound to the target's model
3. **Run the pre-flight.** Before deploying anything, check in the target environment:
   - **Every shortcut's target exists and is reachable.** A missing upstream table is the classic silent failure.
   - Every connection the items need exists, and the deploying identity may use it.
   - Every environment-specific value has an entry for this stage.
   - The capacity has room for the hydration run.
   Stop on any failure. Deploying past a failed pre-flight is how environments end up half-pointed at dev.
4. **Deploy infrastructure and code** with the team's tool: deployment pipelines, deployment plans, or an action calling the Fabric interfaces. Check current documentation for what each supports; do not assume.
5. **Hydrate.** Run the loads in order. For test, load a deliberate, smaller data set, not whatever happens to be there.
6. **Verify each layer,** not just the exit code:
   - Items: all present.
   - Code: definitions match the source commit.
   - Data: each key table has rows, a plausible count, and a recent load time.
   - Bindings: every shortcut, model and report points at **this** environment. Search for the dev workspace's identifiers in the target; there should be none.
   - A smoke test: one report page renders with numbers.
7. **Record** what was deployed, from which commit, and the verification results.

## Rules

- **Fail loudly on a broken shortcut.** If a shortcut cannot resolve in the target, the deployment stops. Do not let it fall back to the source environment's path; a test report showing dev data looks like success.
- **Developers deploy to dev. Promotion to test and prod is a separate, deliberate step,** ideally by a pipeline identity, not a person's account.
- **Never publish straight to prod outside the pipeline.** It breaks the link between report and model and nobody can say what is running.
- **Environment values live in one place** (a variable library or parameter file), never typed into notebooks.
- **Have a way back.** Before deploying to prod, state how to return to the previous version of code and what happens to data written since.
- **Data for test should be representative, small and safe.** A recent slice with sensitive fields masked.

## The deliverables

- The dependency map and the ordered plan.
- The pre-flight script, runnable on its own.
- The deployment automation.
- A verification report per run.

## Check before you finish

- The plan covers all three layers explicitly.
- Pre-flight passed, and its output is attached.
- No identifier from another environment appears in the target.
- Key tables have rows and a report page renders.
- The way back is written down.
