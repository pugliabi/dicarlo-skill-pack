---
name: notebook-fix-on-fail
description: Diagnose a failed Fabric notebook run by pulling the failing cell and its error, finding the real cause, and proposing the smallest fix as a reviewable change. Use this whenever someone says a notebook failed, a pipeline's notebook activity failed, "it broke on cell 3", pastes a Spark or Python error from Fabric, or asks why last night's run did not finish.
---

# Notebook fix on fail

The usual way to fix a failed notebook is to open it, scroll to the red cell, read a wall of stack trace and start guessing. The work is mechanical and an agent can do most of it: fetch the run, isolate the failure, classify it, and come back with a cause and a small fix. Use the agent you already have for this; the failure details are available through Fabric's interfaces.

## Workflow

1. **Get the facts of the run.** Which notebook, which run, when, triggered by what (schedule, pipeline, person), with which parameters. Use the Fabric notebook tooling available in this session to fetch the run, the notebook content, and the failing cell's output. If a dedicated Fabric notebook skill or toolkit is installed, use it for these calls.
2. **Find the failing cell and the first real error.** Stack traces bury the cause. Read from the bottom of the Python or Spark trace for the originating exception, and ignore wrapper layers that only say a job failed. `python scripts/first_error.py <trace file>` does this for a saved trace: it prints the wrapper, the originating error, any structured error class, and the first frame in the notebook's own code.
   - **The failing cell is where Spark ran, not always where the mistake is.** Transformations are lazy: a bad cast or join defined in one cell fails several cells later, at the first write, count or show. Trace the failing action back to the transformation that produced the error.
3. **Read upstream.** The failing cell is often where a problem surfaces, not where it starts. Read the cells that built its inputs.
4. **Classify the failure.** The class decides the fix:

   | Class | Signs | Typical fix |
   |---|---|---|
   | Data | A value that cannot be parsed, a null where none was expected, a duplicate key | Handle the case explicitly; quarantine bad rows; fix at source |
   | Schema drift | Column missing, renamed or retyped upstream | Update the mapping; add a schema check that fails early with a clear message |
   | Access | Permission denied, expired credential, missing connection | Fix the permission or secret; not a code change |
   | Environment | Missing library, changed runtime, wrong default lakehouse | Pin or install; correct the binding |
   | Capacity | Out of memory, executor lost, timeout, throttling | Reduce data per step, repartition, avoid collecting to the driver; or schedule differently |
   | Logic | The code is wrong for a case that finally occurred | Correct the logic, with a test for that case |
   | Transient | Network or service blip, succeeds on retry | Retry policy; do not change code |

5. **Confirm the cause** with evidence before proposing anything: the offending rows, the actual versus expected schema, the missing permission. A diagnosis without evidence is a guess.
6. **Propose the smallest fix** as a diff, with what it changes and what it does not. Check the fix against the evidence you have before describing its effect: if your fix fails the run above a 5% reject rate and half the sample rows are rejects, do not tell them the pipeline will go green. Say what will happen on the data you saw. If there are two reasonable fixes (handle the bad rows versus fail loudly), state the trade-off and recommend one.
7. **Apply only with approval,** and only where it is safe: a development copy or a branch, not the production notebook. Run the failing cell, then the whole notebook.
8. **Close out.** State the cause in one sentence, what was changed, and what would catch this earlier next time. Use the report format once; do not write a prose summary and then repeat it as a status block.

## Rules

- **Never edit the production notebook directly** or re-run a production load without being asked. A half-finished re-run can duplicate or corrupt data.
- **Check whether a re-run is safe.** Does the notebook append? Has part of it already written? Say so before anyone presses run.
- **Do not hide errors.** Wrapping the failing line in a catch-all so the run goes green is not a fix. If rows are skipped, they are counted and written somewhere visible.
- **Do not retry your way out of a non-transient failure.**
- **Access and capacity problems are not code problems.** Say who needs to act.
- **Stop after two failed fixes.** If your second fix does not work, your diagnosis is wrong. Go back to step 3.

## Report format

```
Run: <notebook>, <time>, triggered by <pipeline>, parameters <...>
Failed at: cell 7 "Join orders to rates"
Error: <the originating exception, one line>
Class: Schema drift
Cause: bronze.currency_rates no longer has column `rate_date`; it arrived as `date` from 14 March (evidence: schema diff attached)
Fix proposed: map `date` to `rate_date` on read; add a schema check in cell 3 (diff attached)
Safe to re-run: yes, the notebook overwrites its output
Prevention: schema check now fails in cell 3 with a clear message
```

## Check before you finish

- The originating error is quoted, not the wrapper.
- The cause has evidence attached.
- The fix is a diff, minimal, and not applied to production without approval.
- You stated whether a re-run is safe.
