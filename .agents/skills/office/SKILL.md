---
name: office
description: 'Open a live pixel-art office page showing this project''s agents at work or on break. Use when asked to open or close the agent office or to watch the agents.'
---
<!-- routing (read by the skill router, not loaded into the skill listing): Live watch-only office page for the agents of this project. Triggers: "agent office", "open the office", "watch the agents", /office. Not for office documents, spreadsheets or slides, usage numbers (use usage-stats) or running a multi-session delivery (use multi-session-delivery). -->

# Agent Office Procedure

This skill opens a local web page where the project's PM and engineers sit at their desks while working and wander the office while free. It only watches: the page cannot message or control an agent.

---

## 1. When to Use This Skill

Activate this skill when:
- The user runs the `/office` slash command, or asks to open or watch the agent office.
- The user asks to close the office.

*Boundary*: For numbers about past sessions use `usage-stats`. For coordinating several sessions use `multi-session-delivery`.

---

## 2. Step-by-Step Execution Runbook

### Step 1: Open or Close
1. Resolve the script relative to the directory that contains this file: `<skill-dir>/scripts/office.py`.
2. From the project folder run `python3 <skill-dir>/scripts/office.py open` (or `close`). Add `--project <dir>` for another project.
3. Give the user the printed address. Opening again reuses the same page.

### Step 2: Say What It Shows, Once
- One office per repository, shared by every session on it, worktrees included. It shows what happens after it opens.
- Movement needs the plugin hooks. Sessions started before the plugin was installed or updated must be restarted to appear.
- One PM stands for all the sessions; subagents are the engineers.

---

## 3. Verification Protocol

1. `open` prints `Office for <project>: http://127.0.0.1:<port>/?token=...` and exits 0.
2. The page badge reads `live`. If a working session does not show, restart that session.

Privacy: events hold ids, tool names, poses and short labels (shell or subagent descriptions, skill and file names), never prompts, command text, file contents or output. They stay in `~/.agents/office/` and are deleted when the office closes, which it does by itself after 30 idle minutes.

---

## 4. ⚡ Token-Saving Execution Rule

- **Run and Report**: one command, then the address. Do not read the scripts or the page.
