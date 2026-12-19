# AGENTS.md

Guidance for coding agents working in this repository.

## What this is

A pack of agent skills. Each skill is a folder under `skills/` holding one `SKILL.md`. The pack installs through a Claude Code marketplace manifest, the open `skills` command line, or the GitHub CLI. See `README.md`.

## Rules

- **Keep this repository private until its owner makes it public.** It is a gift that has not been given yet. Do not publish it or post about it.
- **One skill, one folder, self-contained.** A skill must work when installed alone. Do not reference another skill's files. Mentioning that another skill exists, "if installed", is fine.
- **The folder name is the skill name.** Lowercase with hyphens, and equal to `name` in the frontmatter.
- **The description does the triggering.** It says what the skill does and when to use it, in under 1024 characters, with no angle brackets.
- **Explain why.** A rule with its reason generalises; a bare rule gets misapplied. Avoid shouting in capitals.
- **Do not hard-code facts that change.** Product names, commands, limits, prices, model names and retirement dates go stale. Tell the agent to check current documentation instead.
- **Diagnostic skills stay read-only.** A skill that inspects or reports must not change anything unless the person asks.
- **Keep each `SKILL.md` under 500 lines.** If it grows past that, move detail into a `references/` file inside the skill's folder and point to it.
- **No secrets, tenant identifiers or real names of private individuals** in skills, test cases or examples.

## Changing or adding a skill

1. Edit or create `skills/<name>/SKILL.md`.
2. Add or update its cases in `scripts/eval_cases.json`: at least two, one for the main job and one trap or near miss. Write prompts the way real people type.
3. Update the skill's row in `README.md` and its entries in `.claude-plugin/marketplace.json` (one group plugin, plus `dicarlo-all`).
4. Run:

   ```
   python scripts/make_fixtures.py
   python scripts/build_evals.py --prune
   python scripts/validate.py
   ```

   A case that needs input files names a fixture (`"files": "<folder under scripts/fixtures>"`). Fixtures are written by `scripts/make_fixtures.py`; add new ones there, invented data only.

5. If Claude Code is available, run `claude plugin validate .` on the marketplace and `claude plugin eval .` inside the skill's folder. Report what you ran and what it returned.

`skills/<name>/evals/` is generated from `scripts/eval_cases.json`. Edit the JSON, not the generated files.

Helper scripts, templates and reference files a skill needs live inside that skill's folder (`scripts/`, `assets/`, `references/`) so it still works when installed alone. Scripts use the Python standard library unless the skill says otherwise, read only, and print what they found.

When a round of test runs is done, update `docs/test-results.md`, including the cases where the skill added nothing.

## Before calling something done

`python scripts/validate.py` prints `OK`. For a changed skill, its test cases were run with and without the skill and the results are reported, including any that failed.
