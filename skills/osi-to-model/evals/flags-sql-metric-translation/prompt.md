---
tags: [dicarlo-skill-pack, osi-to-model]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Convert ./finance.osi.yaml to TMDL. The metrics only have SQL expressions, things like SUM(amount) FILTER (WHERE status = 'paid') / COUNT(DISTINCT customer_id).
