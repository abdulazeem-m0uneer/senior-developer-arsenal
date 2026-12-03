---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite, Write, Edit, Bash]
tags: [task, real]
---

On staging, every card refund ends as gateway_refused with "ExampleGateway refused refund (HTTP 400): fields: paymentId". Find the cause and fix it.
