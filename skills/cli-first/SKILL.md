---
name: cli-first
description: Build a tool in the order command line first, then one markdown file of commands for agents, then an API, and a user interface last, so that agents can operate everything a person can. Use this whenever someone starts building a tool, app, internal utility or integration, asks how to make software "agent-ready" or usable by AI agents, is about to start with the UI, or wants an agent to be able to drive something that currently only has screens.
---

# CLI first

Software used to have one kind of user: a person looking at a screen. Now it has two, and the second, an agent, cannot click. If the only way to do something is through the interface, an agent cannot do it, cannot test it, and cannot be put to work on it. A tool with a command line can be driven by anything. So the order of construction changes: build the part agents can use first, and treat the screen as one more client of it.

The test for the finished tool: **anything a person can do in the interface, an agent can do from the command line.**

## The build order

1. **Core library.** The logic, with no input or output assumptions. Functions that take data and return data.
2. **Command line.** A thin layer over the core. Every capability is a command.
3. **One markdown file of tools.** A single page that tells an agent what the commands are and when to use them.
4. **API,** if other programs need it. Often the command line is enough for a long time.
5. **User interface.** Last, calling the same core. By now the behaviour is settled and tested.

Each layer is usable on its own. You can stop after step 3 and have a real tool.

## Command line design rules

These are what make a command line usable by an agent, not just by its author.

- **Every command has `--json`.** Machine-readable output with a stable shape. Human-readable output is the default; agents ask for JSON. Never make an agent parse a table.
- **No prompts.** Anything the tool would ask interactively can be given as a flag. If it must confirm something destructive, provide `--yes`, and refuse to prompt when there is no terminal attached.
- **Meaningful exit codes.** Zero for success, non-zero for failure, and distinct codes for distinct kinds of failure where it helps.
- **Errors say what to do.** "Workspace not found: Sales. Run `tool list-workspaces` to see available names." An agent reads the error and recovers; a bare stack trace stops it.
- **A `doctor` command.** Checks every prerequisite and reports exactly what is missing. This removes most support questions, human or agent.
- **Dry run.** Anything that changes state supports `--dry-run`, showing what it would do.
- **Safe to repeat.** Running a command twice gives the same result as once. Agents retry.
- **Small verbs, composable.** `list`, `get`, `create`, `update`, `delete`, `validate`, `run`. One command does one thing.
- **Help is the documentation.** `--help` on every command, with an example. If the help is wrong, the tool is wrong.
- **Secrets from the environment or a store,** never as flags that end up in shell history or logs.

## The one markdown file

Call it `AGENTS.md` or put it in the tool's skill. One page:

- What the tool is for, in two sentences.
- The commands, each with a one-line purpose and one example.
- The usual sequence for the common jobs.
- What to run when something fails (`doctor`).
- What the tool must not be used for.

Keep it to what an agent needs to choose and call the right command. The details live in `--help`.

## Workflow when starting a new tool

1. **List the jobs** the tool does, as verbs: "create a project", "validate it", "publish it".
2. **Write the command list first,** before any code: names, flags, the JSON each returns. This is the design. Review it with the person.
3. **Build the core and the commands together,** one job at a time, each with a test that runs the command and checks its JSON.
4. **Write the markdown file** and test it the honest way: give it to a fresh agent with no other context and ask it to do one of the jobs.
5. **Only then** consider an interface, and build it on the same core.

## Workflow for an existing tool that only has a UI

1. List every action the interface offers.
2. Find the function behind each one; extract it from the interface code if it is tangled in.
3. Expose them as commands, most-used first.
4. Write the markdown file.

## Rules

- **Never put logic in the interface layer.** If a rule lives only in a button handler, the command line does not have it and the two will disagree.
- **The interface gets no private powers.** If the UI can do it and the command line cannot, that is a bug.
- **Do not design the JSON as an afterthought.** Other programs depend on its shape. Changing it later breaks them.
- **Resist the screen.** People ask for the interface first because it is what they can picture. Show them the command working; build the screen when the behaviour is right.

## Check before you finish

- Every job is a command with `--json`, help text and an example.
- No command prompts when run without a terminal.
- `doctor` exists and reports missing prerequisites clearly.
- The markdown file fits on one page, and a fresh agent completed a job using only it.
