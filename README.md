# DiCarlo Skill Pack

Forty-two agent skills for Microsoft Fabric and Power BI work.

Every skill here started as something Mike Carlo asked for, argued for or complained about on the [Explicit Measures Podcast](https://powerbi.tips/podcast) during 2026. Each one turns that idea into instructions an AI coding agent can follow.

Take the whole pack, one section, or a single skill. [Install](#install) is one command.

## The skills

| Section | Skills | For |
|---|---|---|
| [Reports and visuals](#reports-and-visuals) | 9 | Building, styling and checking Power BI reports |
| [Semantic models and OSI](#semantic-models-and-osi) | 6 | Creating, shrinking, viewing and checking models |
| [Fabric as a backend](#fabric-as-a-backend) | 5 | Apps, forms and incoming data that live in Fabric |
| [Data engineering and deployment](#data-engineering-and-deployment) | 6 | Notebooks, test data, table layout and promoting between environments |
| [Governance](#governance) | 7 | Knowing what you have, who owns it, what it costs and whether to trust it |
| [Working with agents](#working-with-agents) | 7 | Habits that make agent-built work better, whatever you are building |
| [For the show](#for-the-show) | 2 | Two for fun and for podcast chores |

Each table says what the skill does and gives one thing you could type to set it off. The last column is the episode the idea came from.

### Reports and visuals

Building report pages the way Mike argues for: agree the layout first, style from the theme, test against written standards, and build the report instead of answering the question.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`dont-ask-build`](skills/dont-ask-build) | Answers a data question by pointing to the report that already answers it, or by building the measure and visual that will, so the answer can be checked and is still there next week. | "What were total sales last month?" | 539, 566, 571, 574 |
| [`render-before-data`](skills/render-before-data) | Designs a report in three passes (layout, sample data, real data) with agreement at each, so the first thing you see is a sketch and not a finished guess. | "Build me a sales dashboard for the regional managers." | 556, 557 |
| [`theme-first-styling`](skills/theme-first-styling) | Moves every colour, font and border into the theme file so no visual carries its own formatting. | "Every card looks slightly different. Make them match our brand." | 576 |
| [`report-standards-tests`](skills/report-standards-tests) | Tests a report against a written standards file (font sizes, alt text, tab order, theme overrides) and gives pass or fail per rule, whoever or whatever built it. | "Check this report against our standards before we publish." | 576 |
| [`report-grill-me`](skills/report-grill-me) | Interviews a report's owner one question at a time about why it exists, who reads it and what it must answer, then saves a brief and a small report-specific skill beside the report so the next agent starts with the context. | "Grill me about this report before we change it." | 586 |
| [`flyout-menus`](skills/flyout-menus) | Builds slide-out panels and menus from bookmarks, with a naming scheme that keeps them maintainable. | "Add a filter panel that slides out from the left." | 556 |
| [`paginated-report-bridge`](skills/paginated-report-bridge) | Writes a paginated report from a semantic model and a plain-English description, then renders it to catch blank pages, so nobody has to learn Report Builder. | "I need a printable customer statement, one customer per page." | 552, 575 |
| [`script-visual-converter`](skills/script-visual-converter) | Finds R and Python script visuals and converts each to a supported replacement before they are retired. | "We have R and Python visuals. What do we need to do?" | 579 |
| [`custom-visual-forge`](skills/custom-visual-forge) | Builds a Power BI custom visual from a description, sketch or picture, after first checking whether a core visual would do. Needs [Power BI Visual Forge](https://github.com/pugliabi/powerbi-visual-forge). | "I need a line chart where dragging across dates filters the page." | 555, 574, 583 |

### Semantic models and OSI

Getting to a working model faster: from a vendor-neutral definition, from a slice of a bigger model, or with no data at all.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`osi-to-model`](skills/osi-to-model) | Converts an Open Semantic Interchange (Apache Ossie) file into a Power BI semantic model, with a report of what translated cleanly and what needs review. | "Turn this OSI file into a Power BI model." | 531, 574, 580 |
| [`empty-model-fake-data`](skills/empty-model-fake-data) | Generates realistic, seeded synthetic data for a model so reports render and can be demonstrated with no real data. | "I have the model but no data access yet. Fill it with fake data." | 531 |
| [`model-shopping-cart`](skills/model-shopping-cart) | Assembles a small, focused model from chosen measures and tables, pulling in everything they depend on and keeping security intact. | "My team only needs Revenue and Units by Product. Make us a small model." | 531, 551, 574 |
| [`model-viewer`](skills/model-viewer) | Turns model files into one self-contained HTML page showing tables, measures and relationships, with no data and no Power BI needed. | "I can't open this TMDL folder in Desktop. Show me what's in it." | 557, 572 |
| [`model-ai-readiness`](skills/model-ai-readiness) | Scores a model on whether an agent can use it reliably, with evidence, and ranks what to fix first. | "We're about to point a data agent at this model. Is it ready?" | 580 |
| [`composite-model-finder`](skills/composite-model-finder) | Lists every composite model in a workspace or tenant, what each is built on, who owns it and whether it is certified. | "Which models are built on Enterprise Sales? I need to change it." | 551 |

### Fabric as a backend

Fabric as the database, sign-in and reporting layer behind an app, so the app and its analytics are one project.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`fabric-app-factory`](skills/fabric-app-factory) | Takes an app idea from one paragraph to a working Fabric app with its database, security, semantic model and starter report, in gated phases. | "I want an app where field techs log inspections and managers see what's overdue." | 554, 574, 582 |
| [`app-star-schema`](skills/app-star-schema) | Designs an app's tables and the star schema its reports need at the same time, with the mapping between them. | "I'm building a time tracking app. How should I structure the tables?" | 554 |
| [`form-to-fabric`](skills/form-to-fabric) | Builds a styled form whose submissions write straight into a Fabric SQL database, with the protections a public form needs. | "I want a mailbag form on our site that saves to Fabric." | 544, 555 |
| [`webhook-inbox`](skills/webhook-inbox) | Builds one inbox that receives webhooks from third-party tools and lands them safely in Fabric, with signature checks, duplicate handling and replay. | "Our ticketing tool sends webhooks. Land them in our lakehouse." | 502, 578 |
| [`fabric-sql-health`](skills/fabric-sql-health) | Checks every SQL database in a workspace for long-running and blocked queries, costly statements, storage and pressure, and explains the findings in plain language. | "Our app on Fabric feels slow today. What's going on?" | 581 |

### Data engineering and deployment

Moving off dataflows, keeping notebooks understandable, and getting data, not only items, from dev to prod.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`dataflow-to-notebook`](skills/dataflow-to-notebook) | Converts a Dataflow Gen2 into a notebook and proves it by running both and comparing the output. | "This dataflow takes 40 minutes. Convert it to a notebook." | 570 |
| [`notebook-documenter`](skills/notebook-documenter) | Adds a header, an outline and an explanation before every function to an existing notebook, without changing what the code does. | "I inherited this notebook with no comments. Document it." | 585 |
| [`notebook-fix-on-fail`](skills/notebook-fix-on-fail) | Diagnoses a failed notebook run from the failing cell and its error, finds the cause with evidence, and proposes the smallest fix. | "This notebook failed in last night's run. Find out why." | 546, 571 |
| [`deploy-with-data`](skills/deploy-with-data) | Plans a deployment across infrastructure, code and data, with a pre-flight check that every shortcut resolves in the target environment. | "Promote our workspace from dev to test." | 573 |
| [`representative-slice`](skills/representative-slice) | Builds a smaller copy of production for test: a recent window, every related row, the awkward edge cases kept, sensitive fields masked. | "Our test lakehouse is a full copy of prod. Build a smaller one." | 580 |
| [`clustering-advisor`](skills/clustering-advisor) | Recommends whether and how to apply liquid clustering to a Delta table from how it is really queried, and measures whether it helped. | "This table is 200 GB and slow. Should I use liquid clustering?" | 559 |

### Governance

Seeing what is in the tenant, who owns it, what it costs and whether it deserves trust, with evidence instead of opinion.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`agent-ops`](skills/agent-ops) | Measures daily, weekly and monthly active agents in a Fabric tenant and what they touched. Needs [Agent Ops for Fabric](https://github.com/pugliabi/fabric-agent-ops). | "How many agents were active in our tenant this month?" | 567, 568, 569, 570, 576 |
| [`knowledge-catalog-cards`](skills/knowledge-catalog-cards) | Writes a short card per table (grain, owner, freshness, which copy to use, quirks) stored next to the data for people and agents. | "Agents keep picking the wrong sales table. Document the gold tables." | 570, 580, 585 |
| [`data-contract-check`](skills/data-contract-check) | Writes a data contract for a table and the daily checks that enforce it and notify the named owner. | "This table keeps arriving with bad region values. I want checks on it." | 545 |
| [`certification-checklist`](skills/certification-checklist) | Reviews any item proposed for certification (model, report, app, notebook) against one checklist of ownership, testing, monitoring and support. | "Should we certify this model? 240 people use it." | 579 |
| [`governance-maturity`](skills/governance-maturity) | Assesses governance area by area on the adoption roadmap's 100 to 500 scale, with evidence required, and gives the next three actions. | "Leadership thinks our governance is fine. Assess us honestly." | 577, 580 |
| [`workspace-sprawl-triage`](skills/workspace-sprawl-triage) | Inventories workspaces, classifies them as active, dormant, orphaned or personal-with-shared-content, and proposes an owner and action for each. | "We have 300 workspaces and don't know who owns half of them." | 501, 577 |
| [`cu-cost-estimate`](skills/cu-cost-estimate) | Compares the capacity cost of answering questions with a data agent or Copilot against a built report, using measured consumption. | "How much capacity will a data agent for 40 managers use?" | 550, 560, 568 |

### Working with agents

Not about Fabric at all. These are working habits for anyone building with an agent.

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`idea-to-prd`](skills/idea-to-prd) | Turns a rough or spoken idea into a short requirements document, questions you one decision at a time, slices it into tasks and stops for approval. | "OK so, idea. What if there was a thing that..." | 538, 580 |
| [`cli-first`](skills/cli-first) | Builds a tool command line first, then one page of commands for agents, with the user interface last. | "I want to build a little tool with a nice desktop UI." | 571, 572, 575 |
| [`right-model-for-task`](skills/right-model-for-task) | Routes planning, building, bulk work and review to different model tiers, with a dated routing table. | "I burn through my usage by Wednesday. How should I set this up?" | 567, 575 |
| [`shapes-not-screenshots`](skills/shapes-not-screenshots) | Works from diagrams-as-code and layout data instead of screenshots, converting an image to structure once. | "Here's a whiteboard photo. Turn it into a proper diagram." | 585 |
| [`skill-test-bed`](skills/skill-test-bed) | Gives a skill test cases and a repeatable way to run them, so you can tell whether it helps and whether an edit broke it. | "I wrote a skill. How do I know it works?" | 538 |
| [`session-harvester`](skills/session-harvester) | At the end of a session, turns corrections and discoveries into lasting improvements to a skill or project instructions, shown as changes for approval. | "We're done for today. What did you learn that we should keep?" | 552, 556 |
| [`weekly-security-scan`](skills/weekly-security-scan) | Runs a weekly check for vulnerable dependencies and leaked secrets, posts a triaged summary to Teams and opens small tested fixes. | "Set up a weekly security check on our tools repo." | 576, 584 |

### For the show

| Skill | What it does | Try saying | Episodes |
|---|---|---|---|
| [`eight-bit-game`](skills/eight-bit-game) | Designs and builds a small retro browser game from an idea, starting with a design session, with an optional shared leaderboard. | "Make me a retro game for our user group meetup." | 565, 578 |
| [`show-file-wrangler`](skills/show-file-wrangler) | Renames and files the recordings from a recurring show into a consistent scheme, with a preview first and nothing overwritten. | "After every recording I get three files with garbage names." | 551 |

## Install

The skills follow the open Agent Skills format (a folder with a `SKILL.md`), so they work in Claude Code, GitHub Copilot, Codex, Cursor, Grok and other agents that read skills.

One skill, or all of them, in any agent:

```
npx skills add pugliabi/dicarlo-skill-pack --skill dont-ask-build
npx skills add pugliabi/dicarlo-skill-pack --all
```

Start with the few you will use. An agent reads every installed skill's description at the start of every session, so forty-two at once can crowd out the rest of your skills.

<details>
<summary>Other ways to install</summary>

**Claude Code,** by section or everything:

```
/plugin marketplace add pugliabi/dicarlo-skill-pack
/plugin install dicarlo-reports@dicarlo-skill-pack
```

The sections are `dicarlo-reports`, `dicarlo-models`, `dicarlo-backend`, `dicarlo-engineering`, `dicarlo-governance`, `dicarlo-agents` and `dicarlo-show`. `dicarlo-all` is everything.

**GitHub CLI** (preview; needs a recent `gh`):

```
gh skill install pugliabi/dicarlo-skill-pack dont-ask-build
```

**See the list first:** `npx skills add pugliabi/dicarlo-skill-pack --list`

**By hand:** copy any folder from `skills/` into your agent's skills directory.

</details>

### A few skills need more

Most need only an agent with access to your files and, for Fabric work, whatever Fabric access you already use (the Fabric command line, a Fabric MCP server, or the REST interfaces).

| Skill | Also needs |
|---|---|
| `custom-visual-forge` | Power BI Visual Forge and Node.js |
| `agent-ops` | Agent Ops for Fabric, and read access to the Fabric activity log |
| `fabric-app-factory`, `form-to-fabric` | A Fabric capacity with the Fabric Apps workload enabled |
| `composite-model-finder`, `workspace-sprawl-triage` | Admin read access for tenant-wide scope |

Several skills bundle helper scripts and templates in their own `scripts/`, `assets/` or `references/` folder (a table comparer, a notebook documentation checker, a report definition checker and skeleton, a secrets scanner, a report standards checker, a formatting audit, a script-visual finder, a model inventory, a contract runner, a slice checker, a stack-trace reader, a workspace classifier, a model viewer page builder, a mini-model builder, a synthetic data generator, a composite model finder, an OSI converter, a clustering advisor, a SQL health summary and its read-only queries, a capacity cost calculator, and card, brief and contract templates). Each `SKILL.md` says when to use them. They need only Python 3, except that the table comparer and the slice checker need pandas, and the standards checker, the contract runner and the OSI converter need PyYAML to read `.yaml` files.

## How the skills are written

Each skill is one `SKILL.md`: a description that tells the agent when to use it, a short statement of why the approach matters, the steps, and the rules, each with its reason.

They share a few habits on purpose. They look up current documentation instead of trusting memory for anything that changes. They measure and compare instead of asserting. They stop for approval before anything expensive or hard to undo. And the diagnostic ones are read-only.

## Tests

Every skill has at least two test cases: one for its main job, and one trap or near miss where the easy path is wrong. All of them live in one file, [`scripts/eval_cases.json`](scripts/eval_cases.json). Cases that need input files name a fixture, a small invented project written by [`scripts/make_fixtures.py`](scripts/make_fixtures.py).

The folders a test runner reads are generated from those two files when you need them. They are not kept in the repository:

```
python scripts/make_fixtures.py          # write the input files under scripts/fixtures/
python scripts/build_evals.py            # generate skills/<skill>/evals/
python scripts/validate.py               # check the pack is consistent
```

With Claude Code you can then run a skill's cases with and without the skill:

```
cd skills/dont-ask-build
claude plugin eval .
```

The `skill-test-bed` skill explains the format and how to read the results.

**Status: version 0.4.** Twenty-five skills have been through a full test round, each case run by a fresh agent with the skill and without it, graded, and revised where a check failed. Seventeen ran on 17 December: `dataflow-to-notebook`, `notebook-documenter`, `paginated-report-bridge`, `skill-test-bed`, `idea-to-prd`, `dont-ask-build`, `report-grill-me`, `knowledge-catalog-cards`, `session-harvester`, `data-contract-check`, `script-visual-converter`, `model-ai-readiness`, `representative-slice`, `workspace-sprawl-triage`, `notebook-fix-on-fail`, `report-standards-tests` and `theme-first-styling`. Eight ran on 19 December on Claude Opus: `model-viewer`, `model-shopping-cart`, `empty-model-fake-data`, `composite-model-finder`, `osi-to-model`, `clustering-advisor`, `fabric-sql-health` and `cu-cost-estimate`. Scores, timings and where a skill added nothing measurable are in [`docs/test-results.md`](docs/test-results.md). The remaining 17 skills have test cases that have not been run. Run a skill's cases before you depend on it, and add a case whenever it gets something wrong.

## Contributing

1. Add or edit a folder under `skills/`.
2. Add at least two cases for it in `scripts/eval_cases.json`.
3. List it in this README and in `.claude-plugin/marketplace.json`.
4. If you changed a file in `scripts/shared/`, run `python scripts/sync_shared.py` to copy it into the skills that use it.
5. Run `python scripts/validate.py`.

## Credits

Ideas: Mike Carlo, on the Explicit Measures Podcast. Skills: Tommy Puglia, Puglia BI Consulting.

This is an independent community project. It is not affiliated with or endorsed by Microsoft. Power BI and Microsoft Fabric are trademarks of Microsoft.

## Licence

[MIT](LICENSE)
