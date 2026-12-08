# Agent Office Plan

Spec: [brief](../specs/2026-12-08-agent-office-brief.md). Execution: inline, one fresh whole-branch review at the end. Base: `.agents/skills/office/`.

## Files
| File | Responsibility |
| :--- | :--- |
| `scripts/office_store.py` | project key, per-project state folder, server record, event file |
| `scripts/office_event.py` | hook entry: sanitize one payload, append; no-op without an open office |
| `scripts/office_state.py` | `Office.apply(event)`, `Office.snapshot(now)` |
| `scripts/office_server.py` | loopback read-only server, idle exit, cleanup |
| `scripts/office.py` | `open`: reuse or start the server, open the browser, print the URL |
| `web/world.mjs` | floor plan, walkable grid, pathfinding |
| `web/actors.mjs` | behaviour: desk when working, wander, coffee, chat, meeting |
| `web/labels.mjs` | name tags that do not overlap |
| `web/sprites.mjs` | original pixel art |
| `web/main.mjs`, `web/panel.mjs`, `web/index.html`, `web/office.css` | polling, drawing, side panel, roster |

### Task 1: events and state
Tests (`tests/test_office.py`): command text, prompts, file contents and MCP `description` never reach the event file; no office open means nothing is written; a worktree maps to its repository; a dispatch description reaches the right engineer; two sessions drive one PM; approval wait, stop, session end, silent engineer expiry; bad JSON exits 0.

### Task 2: server, launcher, hooks
Tests: wrong token and foreign Host get 403; unknown path 404; POST refused; second `open` reuses the server; folder removed on exit; hooks registered and not ported to other targets.

### Task 3: page
Tests (`tests/office_web.test.mjs`, run by `tests/test_office.py` through `node --test`): every desk reachable; paths avoid furniture; a working actor ends seated at its own desk; an idle actor leaves it; reduced motion never wanders; labels never overlap.

### Task 4: skill, eval case, docs, version 1.49.0
Verify: `build.py --validate`, `build.py --check`, `token_benchmark.py --check`, full unit tests, `tests/smoke.sh`, then run the office and look at it in a headless browser.
