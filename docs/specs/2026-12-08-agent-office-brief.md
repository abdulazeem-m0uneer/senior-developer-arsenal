# Agent Office Design Brief

**Intent**: A watch-only pixel-art office showing the agents: each has its own desk, wanders the workspace when it has no work, and sits at the desk while working. Same UI style as the reference screenshot (office floor on the left, side panel on the right, roster cards along the bottom), with better animation.
**Success**: The user types the office slash command in Claude Code, the page opens, and within 2 seconds of a subagent starting or stopping the matching character heads to or leaves its desk.

## Goals / Non-goals / Anti-goals
- Goal: show who is working, on what, and who is idle.
- Goal: richer animation than the reference.
- Non-goal: chat, message box, terminal, or any control of agents from the page.
- Non-goal: Codex, Antigravity or other CLIs in version 1.
- Anti-goal: the office slows down or breaks Claude Code sessions.
- Anti-goal: overlapping, unreadable name labels.

## Constraints
- Part of this repository (the arsenal plugin). Claude Code sessions on this machine.
- Python standard library plus plain HTML, CSS and canvas. No npm, no build step, no network assets.
- Reachable only from this computer.
- Repo standards: tests with every change, 1000-line file cap, WCAG 2.2 AA, no emoji in UI.

## Decided by the user
- Opened by a slash command sent to Claude; Claude opens the UI.
- Typing `/arsenal:office` in any session opened on the project in VS Code shows the live UI.
- One PM, responsible for the engineers. Only the PM has a session.
- Watch only.
- Arsenal subagents are permanent staff with their own desks.
- Click an agent to see current task, recent tool calls, time spent.
- Local web page, standard library, plain canvas.
- Animation: walks around furniture; walks back to desk when work arrives; distinct poses for reading, typing, running tests, waiting for approval; idle coffee, chats in pairs, meeting room; non-overlapping labels.
- Original characters and furniture in a retro pixel style; no copied art or TV-show cast.

## Agent's calls (check these)
- Command: a new skill `office`, typed as `/arsenal:office`.
- One office per project (the git repository, worktrees included; otherwise the folder). Every session of that project feeds it, and running the command again opens the same page.
- One PM character stands for the project's sessions: it works when any of them is working. Subagents from any of them are the engineers. The detail view lists the live sessions. No setup step.
- Data: Claude Code hooks (SessionStart, SessionEnd, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, Notification, Stop, SubagentStart, SubagentStop), registered async in `hooks/hooks.json`. Subagent events carry `agent_id` and `agent_type`. A hook does nothing unless an office is open for its project.
- Nothing before the office opens is replayed. A subagent already running appears at its next event.
- Stored per event: time, agent id and type, tool name, and a short label (the tool's `description`, or a file name). Never prompts, command text, file contents or tool output. Files live in a user-only folder and are deleted when the office closes.
- An engineer's "current task" is the description the PM gave when starting it.
- Desks: one PM office and the 18 agents in `agents/`. Other agent types, and a second copy of a busy type, use temp desks as visitors.
- Pose mapping: Read/Grep/Glob and search tools read; Edit/Write type; Bash runs (test pose when the label mentions tests); PermissionRequest raises a hand with an "awaiting you" bubble.
- Look of the reference screenshot (not committed, third-party art): top-down view with slightly front-facing sprites; sage tiled floor, cream walls, wooden desks with monitors, a meeting table, a kitchen corner, plants; speech bubbles and dark name tags; cream side panel and bottom cards with square borders and pixel headings. Floor takes about 70% of the width. Each card shows name, role, model when known, status and time in that status.
- Tasks tab: one row per piece of work the PM handed to an engineer (description, who, running or done, duration). The PM's own todo list is not captured. The PM shows its latest tool label as its current task.
- Side panel: tabs for activity, tasks and agent detail. The reference's terminal, queue, triggers, memory, graph, skills and temps controls are left out.
- Server: one per project, binds 127.0.0.1 on a free port, serves read-only requests, rejects foreign Host headers, requires a random token in the URL, and exits when the project's last session ends or after 30 minutes with no page open and no events.
- Opens in the default browser; prints the URL if no browser can open.
- Accessibility: the roster is a keyboard-usable text equivalent of the canvas; reduced-motion setting stops wandering.

## Left to the builder
Floor layout, sprite design, colours, pathfinding method, transport between server and page, file layout.

## Open questions
None.
