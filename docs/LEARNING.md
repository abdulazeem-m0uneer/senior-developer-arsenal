# Learning From Mistakes

Every agent that uses the arsenal learns from its verified mistakes, in every project. The model itself does not change between sessions; a ledger of mistakes does, and the agent reads it at the start of each session. A mistake that keeps coming back is turned into a guard (a test, lint rule, hook or CI check) that blocks it mechanically.

The procedure is the [`lessons-learned`](../.agents/skills/lessons-learned/SKILL.md) skill; the script is `.agents/skills/lessons-learned/scripts/lessons.py` (Python 3, standard library only). Format, ranking and promotion details are in its [reference](../.agents/skills/lessons-learned/references/lesson-format-and-promotion.md).

## The loop

```mermaid
flowchart TD
  A["Agent works on a task"] --> B{"Something went wrong?<br/>corrected, red test or CI,<br/>self-audit before done"}
  B -- no --> A
  B -- yes --> C["Verify the cause<br/>(command, reproduction or user)"]
  C --> D{"Same lesson already<br/>in the ledger?"}
  D -- "yes: bump" --> E["hits + 1"]
  D -- "no: add" --> F{"Tool or habit that<br/>holds in any repo?"}
  F -- yes --> G["Global ledger<br/>~/.agents/lessons.md (G ids)"]
  F -- no --> H["Project ledger<br/>.agents/lessons.md (L ids)"]
  E --> I{"hits reach 3?"}
  I -- yes --> J["Promote to a guard<br/>test, lint, hook, CI or always-on rule"]
  J --> K["Lesson archived:<br/>the guard enforces it"]
  K -. "happens again: GUARD FAILED" .-> E
  G --> L["Next session start, resume or compact"]
  H --> L
  I -- no --> L
  L --> M["Hook injects one-line rules,<br/>project and global alternated,<br/>at most 2,000 characters"]
  M --> N["Need detail? show ID<br/>Entering an area? search words"]
  N --> A
  S["Stop hook: a check failed and stayed red<br/>with no lesson recorded"] -. asks once .-> C
```

| Step | What happens | Command |
| :--- | :--- | :--- |
| Record | A verified mistake becomes one line: mistake, cause, rule, check. Secrets are refused; a near-duplicate counts as a repeat instead of a new line; writes are locked, so parallel sessions lose nothing. | `lessons.py add --tags T --mistake M --cause C --rule R --check K [--global]` |
| Repeat | The same mistake again raises its hit count; an archived lesson returns to Active. | `lessons.py bump ID` |
| Correct | Sharpen a vague rule or fix a field in place; the id, hit count and date are kept. | `lessons.py edit ID [--rule R] [--cause C] ...` |
| Load | At session start, resume, clear and compact the hook prints the most relevant lessons as one-line rules. | `lessons.py active --hook` |
| Look up | Rules only by default; the full lesson on demand. | `lessons.py search WORDS [--full]`, `lessons.py show ID` |
| Promote | At three hits the lesson becomes a guard and stops being injected. If it recurs, the script prints `GUARD FAILED`. | `lessons.py promote ID [--as test \| --guard PATH]` |
| Share | A lesson about a tool or habit moves to the global ledger, which every project reads. | `lessons.py globalize ID` |
| Metrics | Per ledger and lane (`session:<name>` tag): lessons added and repeated per day, total repeats, guarded, unguarded and exempt counts, guard fires per day and, with `--bus`, the ETA accuracy per session. | `lessons.py metrics [--days 7] [--bus DIR] [--json]` |
| Retro | A weekly Markdown retro (commits by kind, files fixed more than once, reverts, new and repeated lessons, guard hits, failure evidence) ending in three actions, each tied to a lesson id or a commit. | `lessons.py retro [--days 7] [--project]` |

## Two ledgers

| Ledger | Path | Holds | Ids |
| :--- | :--- | :--- | :--- |
| Project | `.agents/lessons.md` (`$LESSONS_FILE` overrides); commit it so the team shares it | Mistakes tied to this project's files, schema, services or conventions | `L001`... |
| Global | `~/.agents/lessons.md` (`$LESSONS_GLOBAL_FILE` overrides); never inside a repository | Tool and habit lessons that hold in any repository (a git flag, a shell trap, "read before editing") | `G001`... |

Each ledger has an append-only events log beside it, `<ledger stem>.events.jsonl` (`.agents/lessons.events.jsonl` for the project), which `metrics` counts per day. Commit the project's log with the ledger and add `*.events.jsonl merge=union` to `.gitattributes`; without it, other clones count each day from ledger dates only.

Each ledger keeps at most 15 Active lessons; when the cap is reached, the least repeated one moves to Archive, where `search` still finds it.

## What it costs in context

Listings print each lesson as its id, tags, hit count and rule, about a quarter of the full line:

```text
- G006 [bash,set-e,pipefail] x2: Under set -e write conditionals as if/then and end every script with a status line.
```

The session-start output is capped at 2,000 characters (about 500 tokens). Project and global lessons are ranked separately (the three most repeated first, then by how well their tags and words match the files changed in the working tree and the last five commits) and then alternated, so many repeated global lessons never push every project lesson out. A final `(+N more: lessons.py search <words>)` line says how many did not fit.

| Measured ([BENCHMARK.md](BENCHMARK.md)) | Full lines (1.3) | One-line rules (1.4) |
| :--- | ---: | ---: |
| Session start, empty ledger | 426 chars, 106 tokens | 347 chars, 87 tokens |
| Session start, 15 lessons at the field cap | 3,251 chars, 813 tokens | 1,711 chars, 428 tokens |

On a real pair of ledgers (15 project and 15 global lessons), session start showed 7 lessons in 1,905 characters where full lines showed 5 in 3,543, and `search` for a common word fell from 5,268 to 1,868 characters.

## Every agent

| Agent | How lessons load |
| :--- | :--- |
| Claude Code (plugin) | Nothing to do: `hooks/hooks.json` runs the session-start hook, and `hooks/guard.py` asks for a lesson when a check failed and never passed again in the session. |
| Codex CLI, Gemini CLI, Cursor, GitHub Copilot, Antigravity | `./install.sh --global --target <agent> --hooks` registers the session-start hook and the stop gate (see [TARGETS.md](TARGETS.md#hooks-for-the-other-agents---hooks)). |
| Any other agent | One line in its instruction file: "At session start run `python .agents/skills/lessons-learned/scripts/lessons.py active --hook`; after a verified mistake run `lessons.py add ...`." |

## Evidence for a trained matcher

A small model could do better than word matching: when a command fails, name the lesson it repeats. It has to be trained and measured on pairs of a failure and the lesson it led to, and agent transcripts do not hold those pairs reliably. An agent often records a lesson minutes later, about an earlier event or a review finding, so "the failure just before a lesson" is a poor label. Measured on one developer's transcripts (about 190,000 shell commands, 76 failure-then-lesson pairs), both a word matcher and a local embedding model put the right lesson first only 7% of the time. A model that warns before a command runs, trained on the command text alone, reached AUC 0.72 but 10 of 11 warnings would have been wrong.

So the Claude Code plugin now records the pairs as they happen. When `lessons.py add` or `bump` succeeds, `hooks/guard.py` appends one line to a local evidence file:

```json
{"time": "...", "lesson": "L004", "ledger": "/repo/.agents/lessons.md",
 "lesson_command": "python3 lessons.py add --tags git --mistake \"...\" ...",
 "failures": [{"command": "git push upstream main", "error": "Exit code 128 fatal: ..."}]}
```

| Property | Value |
| :--- | :--- |
| Path | `$LESSONS_EVIDENCE_FILE`, default `~/.agents/lessons-evidence.jsonl` (mode 600, never inside a repository by default) |
| When | Only after a failed Bash command since the previous lesson in the session; at most the last three failures |
| Size | Failed command 300 characters, error 400, the lesson command 1,200 (it holds the lesson's own text, so a pair stays usable when the id could not be read) |
| Privacy | Credential values in a command are masked first (`--password`/`--token` style flags, `mysql -pX`, `sshpass -p`, `docker`/`az`/`helm login -p`, `curl -u`/`-b`, httpie `-a`, `sqlcmd -P`, `zip -P`, `7z -p`, `twine -p`, `nuget -k`, `cargo login`, `--otp`, `redis-cli -a`, `openssl -k`/`pass:`, `vault login`, `aws configure set`, `Authorization`, `Bearer` and `Cookie` headers, `user:pass@` URLs, `"password": ...` in JSON bodies, `*_PASSWORD=`/`*_TOKEN=` assignments); a field that still looks like a secret is replaced by `[withheld: looks like a secret]`. The file stops growing at 5 MB and stays on the machine |
| Context cost | None: the hook prints nothing and runs no subprocess |
| Off switch | `LESSONS_EVIDENCE=off` (or `ARSENAL_GUARD=off` for every guard) |

Once a few hundred pairs exist, a matcher can be trained on them and measured on held-out sessions; it should be switched on only if it names the right lesson most of the time.

## Limits

- Lessons help only when they are loaded; an agent that ignores its instruction file never sees them.
- Matching is by tags and words, not meaning: a lesson phrased differently from the task may not rank high. `search` with the stack's words finds it.
- The stop gate sees only commands whose exit code it can read: a pipeline such as `pytest | tail` hides the failure.
