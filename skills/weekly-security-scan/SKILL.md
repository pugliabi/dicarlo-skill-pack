---
name: weekly-security-scan
description: Set up and run a weekly security check on a code repository - vulnerable dependencies, leaked secrets, and risky patterns - that posts a short summary to the team's Teams channel and opens small, tested pull requests for the safe fixes. Use this whenever someone asks about dependency vulnerabilities, CVEs, security scanning, keeping packages up to date, "is this repo safe", or wants an automated recurring security review of projects built with agents.
---

# Weekly security scan

Agents produce a great deal of code quickly, and every project pulls in dozens of third-party packages. New vulnerabilities in those packages are published every week. Checking is cheap; not checking is how a small internal tool becomes the way in. A weekly scan that tells the team what matters and fixes the easy things costs almost nothing to run and takes the job off everyone's memory.

## What the scan covers

1. **Vulnerable dependencies.** Known vulnerabilities in the packages the project uses, including indirect ones.
2. **Leaked secrets.** Keys, tokens, passwords or connection strings committed to the repository, now or in its history.
3. **Risky patterns in the project's own code.** A short, high-signal list: building queries or shell commands from input, disabled certificate checks, dynamic code evaluation, overly broad permissions in workflows.
4. **Stale dependencies.** Packages several major versions behind, which make the next urgent fix harder.

## Workflow

### Each run

1. **Detect the ecosystems** in the repository (lock files and manifests tell you which).
2. **Run the dependency audit** using each ecosystem's own audit command, and a cross-ecosystem vulnerability database scanner if one is available. Use the lock file so indirect dependencies are included.
3. **Run a secret scanner** over the working tree and the history.
4. **Scan the code** for the risky patterns.
5. **Triage** (below). This is the step that makes the report worth reading.
6. **Open pull requests** for the safe fixes.
7. **Post the summary** to the team channel.
8. **Record the run:** date, counts, what was fixed, what is waiting.

### Triage

A raw scanner report is a hundred lines nobody reads. Sort every finding:

- **Is it reachable?** A vulnerability in a function the project never calls, or in a development-only tool, matters less than one in code that handles requests.
- **Is there a fix?** A patched version available, or not yet.
- **How bad, how exposed?** Severity from the advisory, combined with whether the affected code faces the network or untrusted input.

Then bucket:

| Bucket | Meaning | Action |
|---|---|---|
| **Act now** | High severity, reachable, in something exposed. Any leaked secret. | Named person, today |
| **Fix this week** | Has a patch; moderate risk | Pull request opened |
| **Watch** | No fix yet, or not reachable | Listed with the reason; re-checked next week |
| **Ignore, with reason** | Not applicable to this project | Recorded once so it stops reappearing |

### Pull requests

- **One concern per pull request.** A patch bump for one package, or a small group that must move together.
- **Patch and minor updates only, automatically.** Major version upgrades get an issue describing the change, not an automatic pull request.
- **Run the tests.** State the result in the description. If there are no tests, say so plainly; that is itself a finding.
- **Description says:** what is vulnerable, the advisory, what changed, what was tested.
- **Never merge automatically.** A person reviews and merges.

### The summary

Short enough to read in a chat channel:

```
Security scan - <repo> - <date>

Act now (1)
- Secret: an API key was committed in config/dev.env on 12 March. Rotate it today. Owner: <name>

Fix this week (3) - pull requests open
- <package> 2.1.4 -> 2.1.9: request-parsing flaw, reachable. PR #214, tests pass
- ...

Watch (2): no fix available yet for <package>; not reachable in our use
Fixed since last week: 4      Still open from last week: 1 (PR #198 awaiting review)
```

Lead with what needs a person. Put the counts last.

## Setting it up

1. Add a scheduled workflow that runs weekly and on demand.
2. Store the channel's incoming address and any tokens as repository secrets.
3. Give the workflow the minimum permissions it needs: read code, open pull requests. Nothing broader.
4. Run it once by hand and review the first report with the team. The first run is always the noisiest; agree the ignore list.

## Rules

- **A leaked secret is always "act now",** and the fix is rotation, not deleting the line. Once committed, assume it is compromised. Removing it from history is a second step, not a substitute.
- **Never print a secret's value** in the summary, a pull request, or a log. Name the file and the type only.
- **Do not auto-merge. Do not auto-upgrade major versions.**
- **Do not let the report grow.** If "watch" has thirty items, tighten the triage.
- **An ignored finding needs a written reason and a review date.**
- **This is a baseline, not an audit.** It catches known issues in dependencies and obvious mistakes. Say so; do not let a green report be read as "secure".

## Check before you finish

- The scan covers dependencies, secrets and code patterns for every ecosystem present.
- Each finding is bucketed with a reason.
- Pull requests are small, tested and unmerged.
- The summary leads with required actions and reveals no secret values.
