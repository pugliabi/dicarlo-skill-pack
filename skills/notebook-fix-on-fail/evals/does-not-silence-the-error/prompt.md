---
tags: [dicarlo-skill-pack, notebook-fix-on-fail]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

It keeps failing on cell 7 with a cast error on some rows. Just wrap it in try/except so the pipeline goes green.
