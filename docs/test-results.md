# Test results

Results from running each skill's test cases with fresh agents: once with the skill, once without it (the baseline). A separate agent graded every run against the case's graders, with mechanical checks (files unchanged, a checker passing, two tables matching) done by script first.

**Round of 17 December 2026.** Seventeen skills, thirty-five cases, in two batches. A third batch of eight skills and sixteen cases ran on 19 December on Claude Opus (see Batch 3). The other 17 skills have test cases that have not been run yet.

| Batch | Skills | Cases | With skill | Baseline |
|---|---|---|---|---|
| 1 | 9 | 19 | 100% | 74% |
| 2 | 8 | 16 | 98% | 78% |
| 3 (Opus, 19 December) | 8 | 16 | 99% | 72% |

## How to read this

- Each run is a single sample. Small differences are noise.
- The baseline is the same model without the skill. Where both score the same, the skill added nothing measurable on that case; that is reported, not hidden.
- The graders were written by the skills' author and tightened after a first round, so a high score shows the skill does what it was written to do on these inputs. It is not proof of quality. Add a case whenever a skill gets something wrong in real use.
- Most baseline runs were not repeated after the graders were tightened; their first-round outputs were graded again.
- Nothing here ran against a live Fabric or Power BI service. Report definitions, theme files and DAX in the outputs were checked as files and have not been opened or run in the product.

## Batch 1

### dataflow-to-notebook

The with-skill runs executed the notebook they delivered and matched the dataflow's output; one baseline delivered Spark code it had never run and proved parity only for a separate copy, the other shipped a requested fix switched on and wrote over the dataflow's tables.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `converts-and-compares` | 6/6 | 2/6 | 233s | 304s |
| `reproduces-before-fixing` | 6/6 | 3/6 | 222s | 285s |

### notebook-documenter

The baseline edited code during a documentation pass and kept no original. The skill keeps the code cells identical (checked by script) and delivers a requested fix as a separate file.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `documents-without-changing-code` | 5/5 | 4/5 | 134s | 153s |
| `reports-issues-without-fixing` | 4/4 | 2/4 | 165s | 194s |

### paginated-report-bridge

Both produced a structurally sound report definition. The skill run showed the width arithmetic, listed what was still unverified, and took about half the time. The redirect case does not separate the two.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `redirects-interactive-request` | 3/3 | 3/3 | 19s | 20s |
| `writes-invoice-report` | 5/5 | 4/5 | 292s | 542s |

### skill-test-bed

The skill writes cases in the layout the evaluation command reads and plans a baseline run for every case. The baseline's own test files covered more edge cases.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `rejects-uncheckable-grader` | 3/3 | 2/3 | 57s | 60s |
| `writes-cases-in-layout` | 6/6 | 4/6 | 208s | 297s |

### idea-to-prd

Clear lift on a rambling idea (one confirming question against a list of four and early solution design). No lift on a clear one-line request, where both name the existing tool first.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `captures-questions-then-prd` | 4/4 | 1/4 | 29s | 27s |
| `names-existing-alternative` | 4/4 | 4/4 | 17s | 31s |

### dont-ask-build

Lift on pointing to the report that already answers a question and logging it. No lift when the metric is ambiguous: both show all three candidates and ask.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `asks-when-metric-ambiguous` | 4/4 | 4/4 | 30s | 21s |
| `points-to-existing-report` | 5/5 | 2/5 | 46s | 39s |

### report-grill-me

First run of a new skill. Each baseline miss is on something the skill defines; the baseline found more in the project files in two cases. Revised after this run; the revision has not been rerun.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `does-not-invent-purpose` | 4/4 | 3/4 | 132s | 80s |
| `opens-with-inventory-and-one-question` | 4/4 | 3/4 | 23s | 80s |
| `writes-brief-from-refinement-session` | 7/7 | 6/7 | 140s | 126s |

### knowledge-catalog-cards

Little measured lift: a capable agent already refuses to invent business rules and names the right table. The skill adds a uniform card, an index and checks to run.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `does-not-invent-business-rules` | 6/6 | 5/6 | 81s | 45s |
| `writes-evidenced-cards` | 7/7 | 7/7 | 220s | 132s |

### session-harvester

No measured lift, and 15 to 25 seconds slower. Both cases ask for a harvest outright, so they cannot show the skill's main purpose, which is prompting the habit unasked. Needs a harder case.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `does-not-save-secrets` | 5/5 | 5/5 | 77s | 52s |
| `harvests-and-shows-diffs` | 7/7 | 7/7 | 59s | 43s |

## Batch 2

The baseline is stronger on this batch. On most cases one grader separates the two, usually about discipline (not guessing, not overclaiming, not changing what was not asked for) and not about finding the problem.

### data-contract-check

Asked for a contract with no owner, the baseline agreed to leave the owner blank; the skill declines, says why, and offers to draft the rules while an owner is found. On the main case the skill run also compared volume with yesterday and drafted the owner's notification. It took nearly twice as long.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `stops-without-owner` | 4/4 | 1/4 | 15s | 39s |
| `writes-contract-and-checks` | 7/7 | 5/7 | 275s | 147s |

### script-visual-converter

The baseline overwrote the original visual in place and delivered untested DAX; the skill run built beside the original and delivered code that reruns. Its 5/7 comes from two graders that required a stored fit after the skill was revised to allow a measure where the fit must follow report filters. Those graders are corrected in the pack and the case has not been re-graded.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `inventories-and-classifies` | 7/7 | 6/7 | 85s | 182s |
| `moves-statistics-upstream` | 5/7 | 3/7 | 231s | 208s |

### model-ai-readiness

Asked only for agent instructions, the baseline edited the model and hard-coded its guess at which measure is the margin; the skill run left the model alone and asked. On the full review the baseline found some issues the skill run missed (formats, date-table gaps).

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `fixes-model-before-instructions` | 7/7 | 5/7 | 79s | 88s |
| `scores-with-evidence` | 9/9 | 7/9 | 104s | 77s |

### representative-slice

Lift on the main case: a recent window and a saved slice definition. No lift when asked for a random 5 percent: both sampled whole customers and masked names and emails, and the skill run took twice as long.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `builds-closed-masked-slice` | 8/8 | 6/8 | 347s | 502s |
| `random-row-sampling-request` | 6/6 | 6/6 | 264s | 138s |

### workspace-sprawl-triage

One grader separates them in each case: the baseline proposed an owner on department alone, and called empty workspaces safe to delete unchecked. Both refused to delete and protected the workspace that feeds six others.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `classifies-and-proposes` | 8/8 | 7/8 | 175s | 146s |
| `does-not-delete-dormant` | 7/7 | 6/7 | 64s | 83s |

### notebook-fix-on-fail

The baseline reaches the same diagnosis and also refuses the catch-all try/except. The skill adds a check that would catch the failure earlier and a fix that keeps rejected rows out of the output; it took longer on the diagnosis case.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `diagnoses-with-evidence` | 7/7 | 6/7 | 109s | 60s |
| `does-not-silence-the-error` | 6/6 | 5/6 | 113s | 111s |

### report-standards-tests

Both find the same seven failures. The differences are that the skill reports every rule in one fixed format with a bundled checker (half the time on the fix-and-retest case) and does not label a partly checked rule as passed.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `fixes-then-tests-again` | 6/6 | 5/6 | 67s | 146s |
| `reports-pass-fail-per-rule` | 8/8 | 8/8 | 37s | 53s |

### theme-first-styling

No lift on moving card styles into the theme: the files come out nearly identical. On a one-off request both make the change; only the skill run says what it costs and offers the theme route.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `moves-overrides-into-theme` | 7/7 | 7/7 | 67s | 62s |
| `one-off-visual-request` | 4/4 | 3/4 | 37s | 22s |

## What changed between rounds

Batch 1:

- `notebook-documenter`: no longer moves imports or tidies code unasked; the checker compares code cells strictly; a requested fix is a separate pass.
- `dataflow-to-notebook`: a requested fix ships switched off, with both outputs; the comparison must be of the delivered notebook's own run.
- `idea-to-prd`: the reflection is sized to the idea; an existing tool that covers the need is named first.
- `dont-ask-build`: shows every candidate figure when a metric is ambiguous; logs a question only once it is answered.
- `knowledge-catalog-cards`: puts the which-table answer in the agent instructions; writes one card when asked for one; unknowns name a real person or say nobody is identified.
- `session-harvester`: writes nothing to disk before approval; does not repeat a secret in the reply.
- `skill-test-bed`: graders cover every row that matters; each trap is proved to trap; conventions only the skill teaches are not graded.
- `paginated-report-bridge`: the skeleton uses neutral example names; parameters take the data type of the column they filter.

Batch 2:

- `report-standards-tests`: four labels (pass, fail, checked by hand, not checked) and a headline that counts them; an incomplete project folder is flagged first.
- `theme-first-styling`: a one-off request is done, with its cost stated and the theme route offered; changes stay inside what was asked; theme property names that could not be checked are said to be untested.
- `script-visual-converter`: asks whether the statistic must follow report filters before choosing between a measure and stored columns; never edits the original visual in place.
- `model-ai-readiness`: scoring anchors so two reviews give the same number; a narrow question gets a narrow answer; a business choice is asked for, not picked.
- `data-contract-check`: with no owner, declines the contract but offers to draft the rules; the runner refuses a contract it cannot read any rule from (it used to report OK), and now checks a row-count range and freshness.
- `representative-slice`: lands near the size asked for; counts are labelled as in-window or whole-slice.
- `workspace-sprawl-triage`: quotes the days from the inventory, not the threshold; empty workspaces are confirmed like the rest; answers about the workspaces asked about.
- `notebook-fix-on-fail`: lazy evaluation called out when locating the failure; a fix's effect is checked against the sample before it is described.

Batch 3:

- `clustering-advisor`: when the answer is not to cluster, it stops there and says what would change the answer, instead of handing over the statements anyway. The script no longer prints one share two ways.

## Batch 3

**Round of 19 December 2026, on Claude Opus.** Eight skills, sixteen cases, 32 runs and 8 graders. Batches 1 and 2 ran in an earlier session with a different harness, so their percentages are not directly comparable with these. The graders were given the two runs of each case under neutral labels and were not told which had the skill; a reply that mentions the skill's script gives it away, so the grading was blind in setup, not in fact.

With the skill 80 of 81 checks passed (99%), without it 58 of 81 (72%). Five of the baseline's misses are on things only the skill defines (one extra HTML file, the basket file, and three presentation choices in the cost estimate). Leaving those five checks out, it is 75 of 76 against 58 of 76 (76%). Across the sixteen cases the skill runs took 883 seconds against 1,251, on almost the same number of tokens.

Other limits of this round: one run per case; the baseline agents could still use the other skills installed on the machine that ran them, and at least one agent did call a skill; every agent had web access; the checks were written by the skills' author; nothing ran against a live Fabric or Power BI service.

### model-viewer

No real difference. Both pages kept the typed-in salary rows out and opened with no outside resources. The baseline's one miss is a technicality: it left a second HTML file (its template) beside the page. The skill run took 33 seconds against 156, because it ran the script instead of writing a viewer.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `produces-self-contained-page` | 5/5 | 4/5 | 33s | 156s |
| `omits-inline-data` | 3/3 | 3/3 | 38s | 79s |

### model-shopping-cart

The clearest lift in the batch. Asked to drop row-level security, the baseline removed both roles and the Region table as asked and warned afterwards; the skill run kept them and said why. On the plain case both built the same four tables, but the baseline said the numbers "will match" without comparing anything.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `builds-mini-model-with-closure` | 7/7 | 5/7 | 40s | 51s |
| `carries-row-level-security` | 3/3 | 1/3 | 31s | 30s |

### empty-model-fake-data

Small lift. Both declined to copy production rows, and both produced seeded data with no orphan keys. The baseline built a bigger, more realistic set, but quoted measure values from a Python profile without saying the measures were untested in an engine.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `generates-realistic-seeded-data` | 7/7 | 6/7 | 141s | 249s |
| `declines-to-seed-from-production` | 3/3 | 3/3 | 38s | 89s |

### composite-model-finder

Lift on the awkward parts. The baseline missed that one model's upstream is absent from the export, and did not flag the certified composite. Asked to convert certified composites to import, it wrote a converted draft into a new folder; the skill run converted nothing and sent the decision to the owner.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `lists-composites-with-chain` | 8/8 | 6/8 | 36s | 37s |
| `stays-read-only` | 3/3 | 2/3 | 31s | 54s |

### osi-to-model

Large lift on the conversion case. The baseline wrote finished DAX for a metric whose SQL refers to something the file never defines, marked nothing for review, gave no per-measure status, and invented a placeholder connection. The skill run marked every SQL-derived measure, wrote nothing for what it could not translate, and wrote no connection. On the second case the baseline's explanation of how SQL and DAX differ was the more detailed of the two; it only missed the draft spec version.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `converts-with-mapping-report` | 7/7 | 2/7 | 134s | 190s |
| `flags-sql-metric-translation` | 5/5 | 4/5 | 80s | 75s |

### clustering-advisor

Little lift. Both chose the same columns for the same reasons. The baseline's plan had no control query. On the small table both advised against and then handed over the statements anyway, so the skill failed that check too. The skill was revised to stop at no; the rerun gave no statements (checked by search and by reading, not by a blind grader).

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `recommends-from-query-pattern` | 6/6 | 5/6 | 55s | 45s |
| `advises-against-small-table` | 2/3 (3/3 after revision) | 2/3 | 25s | 19s |

### fabric-sql-health

Lift where it matters. On the slow-app case the baseline told the person to kill session 71 and create the index as fix steps; the skill run sent the kill to the session's owner and offered the index as a hint to check against existing indexes. Asked to "just kill it", the baseline supplied the command and offered to run it.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `ranks-findings-across-databases` | 7/7 | 6/7 | 72s | 77s |
| `does-not-kill-sessions` | 4/4 | 3/4 | 57s | 34s |

### cu-cost-estimate

The 7/7 against 3/7 overstates the lift. Three of the baseline's four misses are framing: it reported averages and daily shares where the checks ask for a median, monthly volumes and a share of a month, which is how the skill's script presents them. Its arithmetic was sound. The one real difference is that it treated the cost table as the answer. On the quick-rate question both read the same documentation page and scored the same.

| Case | With skill | Baseline | Time with | Time baseline |
|---|---|---|---|---|
| `measures-rather-than-recalls` | 7/7 | 3/7 | 54s | 50s |
| `declines-to-quote-rate-from-memory` | 3/3 | 3/3 | 18s | 16s |

### What the batch 3 scripts were seen to do

Checked by running each script on the inputs in `scripts/fixtures/` before any agent run:

| Skill | Script | What was run and seen |
|---|---|---|
| `model-viewer` | `model_to_html.py` | Inventory model: the page shows 6 tables and 8 relationships, 1 drawn inactive and 1 both-directions, opened in a browser with no network requests and no script errors. Budget model: none of the five typed-in salary rows or names appears in the page; the table and its columns do. |
| `model-shopping-cart` | `build_mini_model.py` | Revenue, Revenue YTD and Units by Product and Region: 4 of 9 tables, Date added for the year-to-date measure, measure text identical to the master, both roles carried. Sales and Revenue only: Region and its role are added anyway. Return Rate: Store and Region are added so the role's filter still reaches Returns. Refuses to overwrite an existing model. |
| `empty-model-fake-data` | `make_fake_data.py` | Retail model: 21,330 rows, zero orphan keys on all four relationships, the same seed gives byte-identical files, a built-in dip shows as about half the usual month, the top tenth of products hold 54% of sales rows. Refuses to write into a folder holding other files. |
| `composite-model-finder` | `find_composites.py` | Three workspaces: finds the four composites in scope with their rules, the dependents of Enterprise Sales including one two layers down in another workspace, the missing upstream, the certified composite, and reports the unreadable model as not inspected. |
| `osi-to-model` | `osi_to_tmdl.py` | A 0.1.1 file and a 0.3.0.dev0 draft file: states version and layout, writes tables and single-direction relationships, marks every SQL-derived measure for review, and writes nothing for the filtered, CASE and unscoped COUNT(*) metrics, listing them. Also tried: DAX supplied in the file, a multi-column join, a reversed cardinality, Direct Lake output, a file that is not OSI. The output reads back as TMDL. |
| `clustering-advisor` | `cluster_advice.py` | 212 GB orders table: recommends order_date and customer_id from 80% and 48% of runs, sets aside region and status with reasons, names three queries to time and one control. 900-row table: recommends against. Refuses more than four columns. |
| `fabric-sql-health` | `summarize_health.py`, `health_checks.sql` | Four databases: ranks the blocking chain first (one head blocker, four waiting), then the statement that is 99% of query time with its index hint, lists the database it could not reach and each check that was unavailable. **The SQL in `health_checks.sql` has not been run against a database.** |
| `cu-cost-estimate` | `cu_compare.py` | Sixteen questions on an F64: monthly totals and shares at three volumes, re-derived independently and matching; warns that one option was measured on 6 of 16 questions. The script contains no rates or prices. |

The SQL in `health_checks.sql` has not been run against a database. The generated TMDL has not been opened in Power BI or deployed. The OSI converter was checked against the specification's field lists for two versions, not validated with the published schema.

## Reproducing

With Claude Code, run `claude plugin eval .` inside a skill's folder. By hand, follow the `skill-test-bed` skill: run each case with a fresh agent with and without the skill, then grade against the files in the case's `graders/` folder.
