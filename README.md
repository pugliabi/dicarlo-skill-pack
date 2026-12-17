# DiCarlo Skill Pack

Forty-one agent skills for Microsoft Fabric and Power BI work.

Every skill here started as something Mike Carlo asked for, argued for or complained about on the [Explicit Measures Podcast](https://powerbi.tips/podcast) during 2026. Each one turns that idea into instructions an AI coding agent can follow: when to use it, the steps, the rules that keep it honest, and what to check before calling the job done.

Install the whole pack, one group, or a single skill.

## Install

The skills follow the open Agent Skills format (a folder with a `SKILL.md`), so they work in Claude Code, GitHub Copilot, Codex, Cursor, Grok and other agents that read skills.

**Claude Code** (by group, or everything):

```
/plugin marketplace add pugliabi/dicarlo-skill-pack
/plugin install dicarlo-all@dicarlo-skill-pack
```

Or install one group in a single step (Claude Code 2.1.275 or later):

```
/plugin install dicarlo-reports --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-models --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-backend --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-engineering --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-governance --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-agents --marketplace pugliabi/dicarlo-skill-pack
/plugin install dicarlo-show --marketplace pugliabi/dicarlo-skill-pack
```

**Any agent, one skill or all of them,** with the open `skills` command line:

```
npx skills add pugliabi/dicarlo-skill-pack --list
npx skills add pugliabi/dicarlo-skill-pack --skill dont-ask-build
npx skills add pugliabi/dicarlo-skill-pack --all
```

**GitHub CLI** (preview; needs a recent `gh`):

```
gh skill install pugliabi/dicarlo-skill-pack
gh skill install pugliabi/dicarlo-skill-pack dont-ask-build
```

**By hand:** copy any folder from `skills/` into your agent's skills directory.

## The skills

### Reports and visuals

| Skill | What it does | From episodes |
|---|---|---|
| `custom-visual-forge` | Builds a Power BI custom visual from a description, sketch or picture, after first checking whether a core visual would do. Needs [Power BI Visual Forge](https://github.com/pugliabi/powerbi-visual-forge). | 555, 574, 583 |
| `paginated-report-bridge` | Writes a paginated report from a semantic model and a plain-English description, then renders it to catch blank pages, so nobody has to learn Report Builder. | 552, 575 |
| `dont-ask-build` | Answers a data question by pointing to the report that already answers it, or building the measure and visual that will, instead of replying with an untestable number. | 539, 566, 571, 574 |
| `report-standards-tests` | Tests a report against a written standards file (font sizes, alt text, tab order, theme overrides) and reports pass or fail per rule, whoever or whatever built it. | 576 |
| `theme-first-styling` | Moves every colour, font and border into the theme file so no visual carries its own formatting. | 576 |
| `render-before-data` | Designs a report in three passes (layout, sample data, real data) with agreement at each, so the first thing you see is a sketch and not a finished guess. | 556, 557 |
| `flyout-menus` | Builds slide-out panels and menus from bookmarks with a naming scheme that keeps them maintainable. | 556 |
| `script-visual-converter` | Finds R and Python script visuals and converts each to a supported replacement before they are retired. | 579 |

### Semantic models and OSI

| Skill | What it does | From episodes |
|---|---|---|
| `osi-to-model` | Converts an Open Semantic Interchange (Apache Ossie) file into a Power BI semantic model, with a report of what translated cleanly and what needs review. | 531, 574, 580 |
| `empty-model-fake-data` | Generates realistic, seeded synthetic data for a model so reports render and can be demonstrated with no real data. | 531 |
| `model-shopping-cart` | Assembles a small, focused model from chosen measures and tables, pulling in everything they depend on and keeping security intact. | 531, 551, 574 |
| `model-ai-readiness` | Scores a model on whether an agent can use it reliably, with evidence, and ranks what to fix first. | 580 |
| `composite-model-finder` | Lists every composite model in a workspace or tenant, what each is built on, who owns it and whether it is certified. | 551 |
| `model-viewer` | Turns model files into one self-contained HTML page showing tables, measures and relationships, with no data and no Power BI needed. | 557, 572 |

### Fabric as a backend

| Skill | What it does | From episodes |
|---|---|---|
| `fabric-app-factory` | Takes an app idea from one paragraph to a working Fabric app with its database, security, semantic model and starter report, in gated phases. | 554, 574, 582 |
| `app-star-schema` | Designs an app's tables and the star schema its reports need at the same time, with the mapping between them. | 554 |
| `fabric-sql-health` | Checks every SQL database in a workspace for long-running and blocked queries, costly statements, storage and pressure, and explains the findings in plain language. | 581 |
| `webhook-inbox` | Builds one inbox that receives webhooks from third-party tools and lands them safely in Fabric, with signature checks, duplicate handling and replay. | 502, 578 |
| `form-to-fabric` | Builds a styled form whose submissions write straight into a Fabric SQL database, with the protections a public form needs. | 544, 555 |

### Data engineering and deployment

| Skill | What it does | From episodes |
|---|---|---|
| `dataflow-to-notebook` | Converts a Dataflow Gen2 into a notebook and proves it by running both and comparing the output. | 570 |
| `notebook-documenter` | Adds a header, an outline and an explanation before every function to an existing notebook, without changing what the code does. | 585 |
| `notebook-fix-on-fail` | Diagnoses a failed notebook run from the failing cell and its error, finds the cause with evidence, and proposes the smallest fix. | 546, 571 |
| `deploy-with-data` | Plans a deployment across infrastructure, code and data, with a pre-flight check that every shortcut resolves in the target environment. | 573 |
| `representative-slice` | Builds a smaller copy of production for test: a recent window, every related row, the awkward edge cases kept, sensitive fields masked. | 580 |
| `clustering-advisor` | Recommends whether and how to apply liquid clustering to a Delta table from how it is really queried, and measures whether it helped. | 559 |

### Governance

| Skill | What it does | From episodes |
|---|---|---|
| `agent-ops` | Measures daily, weekly and monthly active agents in a Fabric tenant and what they touched. Needs [Agent Ops for Fabric](https://github.com/pugliabi/fabric-agent-ops). | 567, 568, 569, 570, 576 |
| `data-contract-check` | Writes a data contract for a table and the daily checks that enforce it and notify the named owner. | 545 |
| `knowledge-catalog-cards` | Writes a short card per table (grain, owner, freshness, which copy to use, quirks) stored next to the data for people and agents. | 570, 580, 585 |
| `governance-maturity` | Assesses governance area by area on the adoption roadmap's 100 to 500 scale, with evidence required, and gives the next three actions. | 577, 580 |
| `certification-checklist` | Reviews any item proposed for certification (model, report, app, notebook) against one checklist of ownership, testing, monitoring and support. | 579 |
| `workspace-sprawl-triage` | Inventories workspaces, classifies them as active, dormant, orphaned or personal-with-shared-content, and proposes an owner and action for each. | 501, 577 |
| `cu-cost-estimate` | Compares the capacity cost of answering questions with a data agent or Copilot against a built report, using measured consumption. | 550, 560, 568 |

### Working with agents

| Skill | What it does | From episodes |
|---|---|---|
| `idea-to-prd` | Turns a rough or spoken idea into a short requirements document, questions you one decision at a time, slices it into tasks and stops for approval. | 538, 580 |
| `session-harvester` | At the end of a session, turns corrections and discoveries into lasting improvements to a skill or project instructions, shown as changes for approval. | 552, 556 |
| `skill-test-bed` | Gives a skill test cases and a repeatable way to run them, so you can tell whether it helps and whether an edit broke it. | 538 |
| `cli-first` | Builds a tool command line first, then one page of commands for agents, with the user interface last. | 571, 572, 575 |
| `shapes-not-screenshots` | Works from diagrams-as-code and layout data instead of screenshots, converting an image to structure once. | 585 |
| `right-model-for-task` | Routes planning, building, bulk work and review to different model tiers, with a dated routing table. | 567, 575 |
| `weekly-security-scan` | Runs a weekly check for vulnerable dependencies and leaked secrets, posts a triaged summary to Teams and opens small tested fixes. | 576, 584 |

### For the show

| Skill | What it does | From episodes |
|---|---|---|
| `eight-bit-game` | Designs and builds a small retro browser game from an idea, starting with a design session, with an optional shared leaderboard. | 565, 578 |
| `show-file-wrangler` | Renames and files the recordings from a recurring show into a consistent scheme, with a preview first and nothing overwritten. | 551 |

## How the skills are written

Each skill is one `SKILL.md`:

- A **description** that says what it does and when to use it. Agents read this to decide whether the skill applies.
- A short statement of **why** the approach matters.
- A **workflow** in numbered steps.
- **Rules**, each with its reason.
- A **check before you finish** list.

They share a few habits on purpose. They look up current documentation instead of trusting memory for anything that changes. They measure and compare instead of asserting. They stop for approval before anything expensive or hard to undo. And the diagnostic ones are read-only.

## Tests

Every skill has two test cases: one for its main job, and one trap or near miss where the easy path is wrong. They are authored together in [`scripts/eval_cases.json`](scripts/eval_cases.json) and expanded into each skill's `evals/` folder:

```
python scripts/build_evals.py     # generate skills/<skill>/evals/
python scripts/validate.py        # check the pack is consistent
```

With Claude Code you can run a skill's cases with and without the skill:

```
cd skills/dont-ask-build
claude plugin eval .
```

The `skill-test-bed` skill explains the format and how to read the results.

**Status: version 0.1.** The test cases are written; they have not yet been run at scale. Run a skill's cases before you depend on it, and add a case whenever it gets something wrong.

## Requirements

Most skills need only an agent with access to your files and, for Fabric work, whatever Fabric access you already use (the Fabric command line, a Fabric MCP server, or the REST interfaces). A few need more:

| Skill | Also needs |
|---|---|
| `custom-visual-forge` | Power BI Visual Forge and Node.js |
| `agent-ops` | Agent Ops for Fabric, and read access to the Fabric activity log |
| `fabric-app-factory`, `form-to-fabric` | A Fabric capacity with the Fabric Apps workload enabled |
| `composite-model-finder`, `workspace-sprawl-triage` | Admin read access for tenant-wide scope |

## Contributing

1. Add or edit a folder under `skills/`.
2. Add at least two cases for it in `scripts/eval_cases.json`.
3. List it in this README and in `.claude-plugin/marketplace.json`.
4. Run `python scripts/build_evals.py` and `python scripts/validate.py`.

## Credits

Ideas: Mike Carlo, on the Explicit Measures Podcast. Skills: Tommy Puglia, Puglia BI Consulting.

This is an independent community project. It is not affiliated with or endorsed by Microsoft. Power BI and Microsoft Fabric are trademarks of Microsoft.
