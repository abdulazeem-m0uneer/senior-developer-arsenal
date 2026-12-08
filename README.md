# 🚀 Senior Developer Arsenal

[![CI](https://github.com/abdulazeem-m0uneer/senior-developer-arsenal/actions/workflows/ci.yml/badge.svg)](https://github.com/abdulazeem-m0uneer/senior-developer-arsenal/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/abdulazeem-m0uneer/senior-developer-arsenal?style=flat)](https://github.com/abdulazeem-m0uneer/senior-developer-arsenal/stargazers)
[![Forks](https://img.shields.io/github/forks/abdulazeem-m0uneer/senior-developer-arsenal?style=flat)](https://github.com/abdulazeem-m0uneer/senior-developer-arsenal/network/members)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

An enterprise-grade, polyglot AI engineering toolkit for **Senior Software Engineers**, **System Architects**, and **Fullstack Leaders** working with **Python (FastAPI / SQLAlchemy 2.0)**, **React (18/19)**, **Angular (17/18/19)**, **Node.js / TypeScript**, **C# / .NET 8/9**, **PostgreSQL**, **MSSQL**, **SQLite**, and **Git**.

One source of truth (`.agents/`), usable from **any AI coding agent**: Claude Code, Codex CLI, OpenCode, Cursor, Windsurf, GitHub Copilot, Gemini CLI, and Google Antigravity. Deploy it per project or globally with strict **Token Conservation Protocols**, **Applied Rationality**, and **Context Engineering Guardrails**.

**Measured, not claimed.** In 55 paired runs on 11 real tasks (Sonnet, with and without the plugin), every run with the arsenal that had to prove its change shipped a test that fails on the untouched code and passes on the final code (30 of 30), and no run without it did (0 of 30); hidden acceptance tests passed equally in both arms. The cost is about twice the tokens per task. Every number, run and cost is in [docs/EVALS.md](docs/EVALS.md#proof-160-2026-11-17).

---

## 🏁 Start Here: Five Skills

You do not need all 61. Install (see [Installation](#️-installation)), then use these five; the rest load only when a task needs them.

| When you... | Skill | What you get |
| :--- | :--- | :--- |
| hit a bug | `investigate` | Root cause from competing hypotheses and evidence, before any fix |
| change code | `test-every-change` | A test in the same change; a fix gets a regression test that fails first |
| want a review | `code-review` | Correctness, security, performance and test findings at file:line |
| are finishing | `definition-of-done` | Each done item proven with evidence, then DONE or NOT DONE |
| are ready to ship | `ship` | Gate, commit, push, PR, and a bounded wait for CI |

---

## 📈 GitHub Trending Rank

<!-- BEGIN trending -->
| Period | Rank on [GitHub Trending](https://github.com/trending) |
| :--- | :--- |
| Today | Not trending |
| This week | Not trending |
| This month | Not trending |

_Last change detected: 2026-10-04 (UTC). Checked daily by `.github/workflows/trending.yml`._
<!-- END trending -->

GitHub offers no trending API, so [`scripts/trending_rank.py`](scripts/trending_rank.py) reads the public trending page once a day and rewrites this table only when a rank changes.

## 📊 Real Usage

What the arsenal did in the maintainer's own Claude Code sessions, from the local store of the `usage-stats` skill. Each number states its base; they are counts, not a comparison with sessions without the arsenal (that is what [docs/EVALS.md](docs/EVALS.md) is for).

<!-- BEGIN usage -->
| Measure | Value |
| :--- | :--- |
| Sessions with the arsenal active | 115 (2026-10-04 to 2026-11-16) |
| Code-changing sessions that also changed tests | 12 of 14 (85.7%) |
| Missing-test blocks followed by a test | 0 of 1 (0.0%) |
| Failed checks that later passed | 3 |
| Destructive commands denied | 5 |
| Repeat mistakes denied by lesson guards | 0 |
| Code-changing sessions where a skill fired | 4 of 14 (28.6%) |
| Lessons recorded / later enforced | 54 / 5 |

_From the maintainer's own sessions, generated 2026-11-16 by `usage_stats.py report --readme`. Counts, not proof of cause._
<!-- END usage -->

---

## 🎯 What This Toolkit Provides

| Component | Quantity | Purpose |
| :--- | :---: | :--- |
| **Rules** | 13 | Enforce senior engineering standards: SOLID, a 1000-line file cap, mandatory tests with every change, minimal-change ladder, plus Python, Node.js, C#, Frontend, UI/UX, Databases, Git, Token Frugality, and Defensive Epistemology. |
| **Specialized Skills** | 61 | Actionable runbooks following the Agent Skills standard (`SKILL.md` + progressive `references/`) with slash commands and negative triggers. |
| **Autonomous Subagents** | 18 | Dedicated personas (`code-reviewer`, `code-explorer`, `qa-engineer`, `test-engineer`, `security-auditor`, `devops-engineer`, `epistemic-debugger`, `spec-reviewer`, `infra-reviewer`, `legacy-analyst`, `risk-manager`, and stack specialists). |
| **Supported Agents** | 8 | Claude Code (plugin), Codex CLI, OpenCode, Cursor, Windsurf, GitHub Copilot, Gemini CLI, Antigravity. |
| **Installers** | 2 | PowerShell (`install.ps1`) and Bash (`install.sh`) with identical options, non-destructive installs, and clean uninstall. |
| **Learning from mistakes** | 2 ledgers | Every agent records its verified mistakes, loads them as one-line rules at session start (project and global, about 500 tokens at most), and turns repeats into guards. See [docs/LEARNING.md](docs/LEARNING.md). |

---

## 🔥 Token Conservation & Defensive Epistemology Protocol

The arsenal operates with strict **Token Frugality & Epistemic Hygiene Guardrails** built into every rule, skill, and subagent:

### 1. Applied Rationality & Rule 0 on Failure
- **Rule 0 on Failure**: When a tool, script, or test fails unexpectedly, the agent **STOPS immediately**. No silent retries, no guessing, no speculative tool chaining. It outputs the raw error, current hypothesis, proposed action, and confirms before touching code.
- **Make Beliefs Pay Rent (Prediction Protocol)**: Before executing non-trivial actions, the agent states its expected outcome (`EXPECT`). Immediately after execution, it verifies reality (`MATCHES: yes/no`). If reality diverges, the agent **debugs its mental model**, not reality.
- **Notice Confusion & Epistemic Hygiene**: Surprise is proof that the mental model is flawed. The agent distinguishes verified facts (`"I verified X"`) from theories (`"I believe X"`). *"I don't know"* is a first-class, valid output.
- **Anti-Sycophancy & Pushback**: Zero conversational filler, zero apologetic text, and zero brown-nosing (*"You're absolutely right"*). Conflicting user instructions are surfaced explicitly rather than quietly guessing.
- **Chesterton's Fence**: Before modifying or removing code, the agent articulates *why* it exists.

### 2. The Context Engineering Pipeline
- **Surgical Diffs Only**: Never print full unchanged files or classes. Output only the modified lines or functions (2–5 lines of context) using unified diff syntax.
- **Dense, Severity-Ranked Reporting**: Findings are delivered in compact tables with explicit severity tags: `[Blocker]`, `[Perf]`, `[Arch]`, `[Nit]`.
- **Zero File Echoing**: When creating or editing files, the agent provides only the file link and a single-line summary—never reprinting the file body into chat.
- **Progressive Disclosure**: Bulky manuals and guidelines are isolated into `references/*.md` subdirectories and read only on-demand when relevant. The part that is always loaded is measured in [docs/BENCHMARK.md](docs/BENCHMARK.md).

### 3. What Is Measured
- **Fixed cost per session** ([docs/BENCHMARK.md](docs/BENCHMARK.md), generated by `scripts/token_benchmark.py` from the files in this repository, tokens estimated as characters / 4): the Claude Code plugin adds about 7,100 tokens to every session (skill and subagent listings plus the session-start hooks); with the installer's rules about 11,500; with the project `AGENTS.md` block about 14,300. A full lessons ledger adds up to about 700 more. One live run on a no-tool prompt measured 9,584 added input tokens for the plugin alone.
- **Behaviour** ([docs/EVALS.md](docs/EVALS.md), 2 runs per arm): with the plugin, code changes shipped with tests. Correctness was not better than the no-plugin baseline on those small tasks. With-plugin runs cost about 1.5 to 2 times the baseline (observed, per-arm usage not saved).
- **Not measured**: any net token saving. Savings can plausibly come from read discipline (search first, bounded reads), subagents that run on cheaper models, and the snapshot that survives compaction, but none of these has been measured end to end. An earlier "86% token reduction" figure in this README had no reproducible source and was removed.

---

## 📁 Repository Structure

```text
senior-developer-arsenal/
├── .agents/                     # Single source of truth (edit here only)
│   ├── rules/                   # 13 rules with trigger/description/globs frontmatter
│   ├── skills/<name>/           # 62 skills: SKILL.md + references/ (+ scripts/ where bundled)
│   ├── subagents/               # subagent-definitions.json + prompts/<name>.md
│   └── mcp/servers.json         # Canonical MCP server definitions (CodeGraph, Hindsight)
├── dist/                        # GENERATED per-agent output (do not edit)
│   ├── <agent>/agents|rules/    # Native subagent and rule formats for each agent
│   ├── mcp/<flavor>/            # MCP server entries in each client's config shape
│   └── manifest.tsv             # What each installer copies where
├── .claude-plugin/              # GENERATED Claude Code plugin + marketplace manifests
├── agents/                      # GENERATED subagents for the Claude Code plugin (its default agents directory)
├── hooks/hooks.json             # Claude Code plugin hooks: operating core and lessons ledger at session start, task and git snapshot across compaction, test and lesson gate at stop, destructive-command and run-limit guard before tool calls (hooks/guard.py)
├── assets/icon.png              # Plugin icon (source: assets/icon.svg)
├── evals/                       # claude plugin eval cases: skill triggering and real tasks vs a no-plugin baseline (docs/EVALS.md)
├── plugins/                     # GENERATED opt-in Claude plugins for the MCP servers
├── lite/                        # GENERATED text-only edition for the Claude plugin directory (scripts/build_lite.py)
├── scripts/
│   ├── build.py                 # Generator: --validate, --check, or write dist/
│   ├── build_lite.py            # Generator for lite/: writes it, or --check
│   ├── mcp_merge.py             # Safe JSON merge for MCP configs (used by install.sh)
│   ├── trending_rank.py         # Updates the trending table in this README
│   ├── token_benchmark.py       # Measures per-session context overhead: writes docs/BENCHMARK.md, --check, --json, --live
│   ├── eval_outcomes.py         # Outcome checks for the task evals: runs hidden and added tests on each kept eval run
│   ├── eval_report.py           # Records eval cost, tokens and verdicts in docs/eval-results.json; renders the docs/EVALS.md table, --check
│   ├── eval_test_runner.py      # Stdlib test runner used by eval_outcomes.py when pytest is not installed
│   ├── arsenal                  # CLI wrapper over install.sh
│   └── arsenal.ps1              # CLI wrapper over install.ps1
├── tests/                       # smoke.sh / smoke.ps1 installer tests, unittest suites for the bundled scripts
├── .github/workflows/           # ci.yml (lint + smoke tests), trending.yml, evals.yml (paid real-task evals: weekly and on demand)
├── .githooks/commit-msg         # Conventional Commits validator hook
├── docs/                        # TARGETS.md, LEARNING.md, UBUNTU-INTEGRATION.md, EVALS.md, BENCHMARK.md (GENERATED context overhead report)
├── AGENTS.md                    # Root instruction file read by every agent
├── GEMINI.md                    # Imports AGENTS.md for Gemini CLI / Antigravity
├── install.sh / install.ps1     # Installers (same options on both)
├── CHANGELOG.md, CONTRIBUTING.md, LICENSE, PRIVACY.md, VERSION
└── README.md
```

---

## 🛠️ Installation

### Two editions

| | Full (this repository root) | Lite (`lite/`) |
| :--- | :--- | :--- |
| Where | This marketplace, below | The Claude plugin directory, as `arsenal-lite` |
| Skills | 62 | 51: the 11 built around their scripts are left out (ship, ci-wait, quality-gate, lessons-learned, usage-stats, multi-session-delivery, autonomous-run, agent-memory, repo-scan, shared-infra-changes, office) |
| Subagents | 18 | 18 |
| Hooks and guards | Yes | No |
| Bundled scripts | Yes | No: a step that runs one says to do it by hand or skip it |
| Stores or sends data | See [PRIVACY.md](PRIVACY.md) | Nothing |

The directory accepts hooks and scripts only from Verified organizations, so the lite edition is Markdown only. Its text is reworded where the directory's scanner flags it: no `curl` commands, no `npx` downloads, and fake values for credential names. Use the full edition for the guards, the lessons ledger and the ship and CI skills.

### Claude Code (plugin)

```text
/plugin marketplace add abdulazeem-m0uneer/senior-developer-arsenal
/plugin install arsenal@senior-developer-arsenal
```

Inside the plugin every skill is namespaced: type `/arsenal:code-review`, not `/code-review` (a bare name runs whatever else owns it, or nothing). Subagents appear as `arsenal:<name>`. A plugin cannot ship rules, so add them with the installer: `./install.sh --global --target claude`. The plugin ships hooks (`hooks/hooks.json`). The first injects a 1,000-character operating core (`hooks/core.md`) at session start: use the matching skill before any engineering task, ship a test with every change, smallest change, no "done" without evidence, ask when ambiguous. Without it a plugin-only install never invokes the skills on a plain task (measured with `claude plugin eval`). The second: at session startup, resume, clear and compact it prints the project's `lessons-learned` ledger (the most relevant lessons as one-line rules, at most 2,000 characters; about 110 tokens of instructions when the ledger is empty) so the agent obeys past lessons and records its own mistakes; it prints nothing project-specific until a lesson exists. Three more hooks keep the task and the work state across compaction with no model tokens: a `UserPromptSubmit` command silently records the first user prompt and the last three, `PreCompact` writes a deterministic snapshot (original request, latest instructions, open todos, pointers to plan ledgers and handoff documents, branch, uncommitted files, last commits, diff stat; at most 4,000 characters), and `SessionStart` on compact shows it. The files live per session in the OS temp dir (never inside the project); the todo list is best effort because it is read from the session transcript. The last group (`hooks/guard.py`) enforces instead of reminding: a `Stop` hook blocks the end of a turn once when source files changed in the session and no test file did, or when a test, build, lint or CI command failed, the same check never passed again in the session, and no lesson was recorded after it (red-first TDD is not interrupted); the model must add the test or the lesson, or say in one sentence why none applies. The same `Stop` hook names dead code this session's changes add or leave behind (commented-out code, debugger leftovers, file-local names defined once, imports orphaned by a removed call; `file:line`, any language, git only, never edits a file): the model removes it or says in one sentence why it stays (`ARSENAL_GUARD_DEADCODE=off` turns off only that check). Each recorded lesson also stores the failed commands that preceded it in a local evidence file (`~/.agents/lessons-evidence.jsonl`, at most 5 MB; credential values masked or the line withheld; `LESSONS_EVIDENCE=off` turns it off), the labelled data a future failure-to-lesson matcher needs; see [docs/LEARNING.md](docs/LEARNING.md#evidence-for-a-trained-matcher). A `UserPromptSubmit` hook (`hooks/skill_router.py`) names up to two arsenal skills whose triggers match the prompt, in one line of at most 160 characters, so the model invokes them first; it stays silent for questions without a bug or change, slash commands, prompts under four words, compaction summaries, task notifications, briefs over 4,000 characters and a repeat of the previous suggestion, keeps its cache in a private per-user folder, and costs about 45 ms a prompt (`ARSENAL_ROUTER=off` turns it off).  A missing or broken hook helper costs only its own check, never every gate. An edit-scope lock keeps a session inside the folders it owns: `scope.py set src/billing tests/billing` (in the `parallel-sessions` skill) writes `.claude/arsenal-scope.json`, and the `PreToolUse` hook then denies any Write, Edit, MultiEdit or NotebookEdit outside those folders; a malformed lock denies every write and names the fault; Bash is not covered; `ARSENAL_GUARD_SCOPE=off` turns it off. A subagent cost guard stops an arsenal subagent from running on a dearer model than its tier (for example `arsenal:node-specialist` with `model: opus`, built for sonnet): it asks where a human approves each call and denies where nobody does, and `ARSENAL_SUBAGENT_MODEL=any` allows overrides. One variable sets how strict the hooks are: `ARSENAL_PROFILE=minimal` keeps the destructive-command gate, the cost guard and the opt-in files (edit-scope lock, run limits) and turns off the Stop gate, the dead-code check, the lesson guards and the router; `standard` (the default) is everything above; and `strict` also denies a destructive command where it would otherwise ask; a switch set explicitly (for example `ARSENAL_GUARD_STOP=off` for the Stop gate alone) always wins over the profile. A `PreToolUse` hook stops destructive shell commands (force push, `git reset --hard`, `git clean -f`, `rm -rf` on a root, home or repository path, `rm` of the top level of the session scratchpad that parallel subagents share, `DROP`/`TRUNCATE` through a database client, `terraform destroy` and the like): denied with the safer alternative when no human approves each call (`bypassPermissions`, `dontAsk`, `auto`), asked about otherwise; `ARSENAL_GUARD_DESTRUCTIVE=allow` turns only that off. It also denies a Bash command that repeats a recorded habit mistake (a `pgrep -f` wait loop, a git hook bypass, a `--help` probe of a local script, a secret in a message command, chaining on a check piped into `tail` or `grep` without pipefail, a wrong weekday or a guessed time in a message being sent, and when switched on a rerun of a failed check before its cause is recorded, a command the shell cannot parse or a commit hash in a message that nothing outside the model showed in the session), with rules tied to lesson ids and extended in `.agents/lesson-guards.json`; each refusal is logged without the command, and `lessons.py hits` and `lessons.py unguarded --min 2` report which guards fire and which repeats still have none (`ARSENAL_LESSON_GUARDS=off` turns only that off; see the `lessons-learned` skill). The same hook enforces the limits of an unattended run (tool calls, minutes, deadline) when the project holds `.claude/arsenal-run-limits.json`; see the `autonomous-run` skill. A `SessionEnd` hook adds counts from each finished session (skills used, blocks and what followed them, denials, checks, lessons; never a prompt, command or path) to the local `~/.agents/arsenal-usage.jsonl`, which the `usage-stats` skill reports on (`ARSENAL_USAGE=off` turns it off). A turn with nothing to enforce prints nothing (the router's one line is the only per-prompt text), the same files, failures or findings are never asked about twice, and `ARSENAL_GUARD=off` turns every gate and the router off (the usage counts have their own switch, `ARSENAL_USAGE=off`); details and limits are in [docs/TARGETS.md](docs/TARGETS.md#hooks). The installer can register only the session-start and stop gate for Codex, Gemini CLI, Cursor, Copilot and Antigravity with `--hooks` (`-Hooks` on Windows); none of those was run inside its tool, see the table in [docs/TARGETS.md](docs/TARGETS.md#hooks-for-the-other-agents---hooks). For any other route see `.agents/skills/lessons-learned/references/lesson-format-and-promotion.md` §5 to wire it by hand. Optional MCP servers: `/plugin install arsenal-codegraph@senior-developer-arsenal` and `/plugin install arsenal-hindsight@senior-developer-arsenal`. The Hindsight plugin asks for its memory bank in `/config` (`bank_id`, default `default`); it no longer reads `HINDSIGHT_BANK_ID`.

If adding the marketplace fails:

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `Permission denied (publickey)` or a clone that hangs | The short `owner/repo` form is cloned over SSH when an SSH key for GitHub is configured, and that key is locked, missing from the agent, or belongs to another account. | Add it by HTTPS instead: `/plugin marketplace add https://github.com/abdulazeem-m0uneer/senior-developer-arsenal.git` |
| The command is not recognised | The client is older than the plugin system, or the surface in use has no `/plugin` command. | Update Claude Code, or run it from a terminal: `claude plugin marketplace add <url>` then `claude plugin install arsenal@senior-developer-arsenal`. |
| Installed, but skills or subagents are missing | An old copy is cached. | `/plugin marketplace update senior-developer-arsenal`, then reinstall the plugin and restart the session. |

To see the real error, run `claude --debug` and repeat the command.

### Every other agent (installer)

```bash
git clone https://github.com/abdulazeem-m0uneer/senior-developer-arsenal.git
cd senior-developer-arsenal

# Linux / macOS / WSL
./install.sh --global --target all                              # every supported agent, user-wide
./install.sh --project ~/code/my-api --target cursor,copilot    # one repository
./install.sh --project ~/code/my-api --target codex --link      # live symlinks

# Windows PowerShell (5.1 or 7+)
.\install.ps1 -Global -Target all
.\install.ps1 -Project "C:\repos\my-api" -Target cursor,copilot
```

`--target` accepts `antigravity` (default, so existing commands behave as before), `gemini`, `claude`, `codex`, `opencode`, `cursor`, `windsurf`, `copilot`, or `all`.

| Agent | Skills | Subagents | Rules |
| :--- | :--- | :--- | :--- |
| **Claude Code** | plugin | plugin | `.claude/rules/arsenal/` |
| **Codex CLI** | `.agents/skills/` | `.codex/agents/*.toml` | `AGENTS.md` index + `.agents/rules/` |
| **OpenCode** | `.agents/skills/` | `.opencode/agents/*.md` | `AGENTS.md` index + `.agents/rules/` |
| **Cursor** | `.agents/skills/` | `.cursor/agents/*.md` | `.cursor/rules/*.mdc` |
| **Windsurf** | `.agents/skills/` | not supported by the agent | `.windsurf/rules/*.md` |
| **GitHub Copilot** | `.agents/skills/` | `.github/agents/*.agent.md` | `.github/instructions/*.instructions.md` |
| **Gemini CLI** | `.agents/skills/` | `.gemini/agents/*.md` | `GEMINI.md` importing `AGENTS.md` |
| **Antigravity** | `.agents/skills/` (`~/.gemini/config/skills/` globally) | `.agents/agents/*.md` | `.agents/rules/` |

Global and project paths for every agent are listed in [docs/TARGETS.md](docs/TARGETS.md).

### Orca

[Orca](https://github.com/stablyai/orca) runs a fleet of coding agents (Claude Code, Codex and others) with your own subscriptions. It starts those agents as they are, so the arsenal works inside Orca exactly as it does outside it: install the plugin into Claude Code, or run the installer for each other agent, and every agent Orca launches loads the skills, rules and hooks. Nothing in Orca needs to change.

The arsenal is not listed in Orca's plugin directory yet: Orca's plugin manifest keeps `skills` reserved (it must stay empty until Orca defines a format for agent skills). The arsenal will be listed once that format ships; until then no `orca-plugin.json` is shipped here.

### Installer behavior

**Health check.** `arsenal doctor [--project PATH] [--fix]` (or `scripts/arsenal.ps1 doctor` on Windows) checks the Python version, the strictness profile (an unknown `ARSENAL_PROFILE` warns, since the hooks would treat it as standard), the Claude Code plugin (installed, enabled, version against this checkout, older cached versions no install uses, hooks that parse and compile), every installer target that is only partly present, the lessons ledgers, and whether CodeGraph and Hindsight are configured. It prints the exact repair command for each problem. It changes nothing without `--fix`, and `--fix` only re-runs the installer for the targets with missing files. Older plugin versions are reported, never deleted.

**Update running sessions.** A Claude Code session fixes its plugin folder at start (`~/.claude/plugins/cache/senior-developer-arsenal/arsenal/<version>`) and runs every hook as a new process that reads files from it, so after a plugin update open sessions keep running the old hook code until restart. `arsenal repoint [--dry-run] [--undo]` (or `scripts/arsenal.ps1 repoint`) turns each older cached version folder into a relative symlink to the newest version an install references, so open sessions run the new hook code from their next hook call. It moves the old folder aside to `.<version>.repointed-<UTC stamp>` (kept; delete by hand when no session needs it), creates the link under a temporary name first so the version path is missing only for two adjacent renames, and rolls back on any failure. A version is skipped, never changed, when a script its `hooks.json` runs is missing in the newest version. `--dry-run` prints the plan; `--undo` restores the newest backup beside each linked version. Limits, printed on every run: open sessions keep the skill and agent lists and the hook event list they loaded at start (a new skill is not listed until restart, though its files are readable), tools a session already imported in process are not affected, and hook command-line arguments are not verified (only that each script an old `hooks.json` runs, and each skill and agent, exists in the newest version; a version that would lose one is skipped). A run first repairs what a killed run left behind (a version path missing, or a temporary `.<version>.link-*` link) by restoring the version from its newest backup; delete a version's backups together with the version when you remove it by hand. On Windows a symlink needs Developer Mode or administrator rights; without it nothing is changed and the version is reported as failed. Exit codes: 0 done or nothing to do, 1 a version skipped or failed, 2 no installed version found. `arsenal doctor` treats such a link as fine and suggests this command for older versions.

| Option (`install.sh` / `install.ps1`) | Effect |
| :--- | :--- |
| `--link` / `-Symlink` | Link each item to this repository instead of copying. |
| `--force` / `-Force` | Replace files the installer did not create. Without it, your own files are skipped and reported. |
| `--uninstall` / `-Uninstall` | Remove exactly what the installer created for the chosen targets. |
| `--dry-run` / `-DryRun` | Print the plan without touching anything. |
| `--status` / `-Status` | Show how many items are present per agent. |
| `--cli` / `-Cli` | Put the `arsenal` command on your PATH (`arsenal sync`, `arsenal link .`, `arsenal remove .`). |

- **Non-destructive**: installs item by item, never deletes a directory it does not own, and adds a marked block to an existing `AGENTS.md` instead of replacing it (line endings, encoding, and permissions are kept).
- **Skips what it cannot change safely**: instruction files that are symlinks, are not UTF-8, or have damaged block markers are reported and left untouched, as is any destination whose parent folder links back into the arsenal.
- **Project paths**: any folder except your home directory (use `--global` for that) and the arsenal repository itself.
- **Upgrading from a pre-1.0 install**: files copied by the old installer are not recognized as owned; run once with `--force`.

### Scan a repository to pick the right skills

After installing into a project, ask the agent to run the `repo-scan` skill, or run its script directly:

```bash
python .agents/skills/repo-scan/scripts/detect_stack.py /path/to/project
```

It detects the stack (Node.js, React, Angular, .NET, Python, SQL, Docker, CI, tests) and reports which skills, rules, and subagents apply, plus gaps such as missing tests or files over 1000 lines.

### Conventional Commits hook

```bash
git config core.hooksPath .githooks
```

### MCP servers (optional)

| Server | Flag | Requirement |
| :--- | :--- | :--- |
| [CodeGraph](https://github.com/colbymchenry/codegraph) AST intelligence | `--codegraph` / `-CodeGraph` | `npm install -g @colbymchenry/codegraph`, then `codegraph init` in each project. |
| [Hindsight](https://github.com/vectorize-io/hindsight) long-term memory | `--hindsight` / `-Hindsight` (`--bank <id>`; the Claude Code plugin takes `bank_id` from `/config` instead) | A Hindsight server on `http://localhost:8888`. |

```bash
./install.sh --global --target cursor,codex --codegraph --hindsight
```

The server entry is merged into each agent's MCP config. Existing entries are preserved, a timestamped backup is written, and a config that cannot be parsed is left untouched. CodeGraph also ships its own `codegraph install`, which additionally writes agent instructions.

Memory helper bundled with the `agent-memory` skill:

```bash
python .agents/skills/agent-memory/scripts/memory.py retain --bank "my-project" --content "We enforce UUIDv7 and WAL mode on SQLite."
python .agents/skills/agent-memory/scripts/memory.py recall --bank "my-project" --query "What are our SQLite settings?"
```

---

## 📐 Engineering Standards & Rules (Always-On)

Five rules are always on (core, minimal-change, token-conservation, defensive-epistemology, testing); the rest load by file glob or by relevance (see each rule's frontmatter). Claude Code has no load-by-relevance mode for rule files, so there the two relevance rules (fullstack, git) are scoped by file path instead (so on Claude Code and Copilot the Conventional Commits rule does not load for a plain `git commit`, rebase or pull request, only when a matching file such as `CHANGELOG.md` or a commit-lint config is touched; the `git-workflow-master` skill carries it there, and a feature that spans client and server under other folder names misses the fullstack rule the same way) and only the five load every session ([docs/BENCHMARK.md](docs/BENCHMARK.md)):

| Rule File | Scope & Mandate | Red Flags / Forbidden Patterns |
| :--- | :--- | :--- |
| **[`token-conservation.md`](.agents/rules/token-conservation.md)** | Strict token economy: zero fluff, surgical diffs, tool read/write discipline (grep then bounded reads, `Edit` over `Write`, quiet test output, `code-explorer` delegation), progressive reference loading. | Full-file reprinting, conversational filler, broad un-targeted file reads, re-reading after own edits. |
| **[`minimal-change.md`](.agents/rules/minimal-change.md)** | Smallest complete change: the lazy-senior ladder (need to exist? already in repo? stdlib? installed dep? one line?), `shortcut:` comments, one test per non-trivial branch. Adapted from Ponytail (MIT). | Unrequested options, wrappers, config, "for later" code; new dependency for a few lines; cutting validation, error handling, security, a11y. |
| **[`defensive-epistemology.md`](.agents/rules/defensive-epistemology.md)** | Applied rationality, Rule 0 failure stop, prediction protocol (`EXPECT`/`MATCHES`), Chesterton's Fence, anti-sycophancy. | Silent tool retries, "this should work" traps, deleting ununderstood code, blind flailing. |
| **[`senior-engineer-core.md`](.agents/rules/senior-engineer-core.md)** | **SOLID always**, **1000-line file cap**, tests with every change, Clean Architecture, Result pattern error handling, defensive boundary validation. | SOLID violations, files over 1000 lines, framework bleed into Domain, silent exception swallowing. |
| **[`testing-standards.md`](.agents/rules/testing-standards.md)** | Every feature, bug fix, refactor, or other change ships with tests; regression test first for bug fixes; deterministic, behavior-focused tests. | Untested changes, skipped or deleted tests, vacuous assertions, flaky tests. |
| **[`python-standards.md`](.agents/rules/python-standards.md)** | Python 3.11+, FastAPI, SQLAlchemy 2.0 async, Pydantic v2, asyncio TaskGroup, strict Ruff/Mypy typing. | Blocking sync calls in async event loop, `pickle.loads` on untrusted data, missing eager loading (N+1). |
| **[`frontend-standards.md`](.agents/rules/frontend-standards.md)** | React 18/19 (RSC, leaf `"use client"`, Zustand), Angular 17/18/19 (Signals, Standalone, OnPush, @defer), WCAG AA a11y. | Unmemoized loop props, `useEffect` for derived state, manual RxJS subscriptions without `toSignal`/async pipe. |
| **[`ui-ux-standards.md`](.agents/rules/ui-ux-standards.md)** | DTCG 3-tier tokens, state completeness (6 states), WCAG 2.2 AA (4.5:1/3:1), target sizes (>=24px/>=44px/>=48px), Lucide SVG (currentColor). | Emoji in UI/labels, em-dashes in copy, blue Delete buttons, 3 equal stat cards, pure #000 on #fff, generic muddy drop shadows, missing focus rings. |
| **[`fullstack-standards.md`](.agents/rules/fullstack-standards.md)** | End-to-end type safety, OpenAPI/Zod contract synchronization, optimistic UI mutations with rollback snapshot, SSE streams. | Disconnected duplicate client types, token storage in `localStorage` (XSS risk), unhandled mutation rollbacks. |
| **[`csharp-dotnet-standards.md`](.agents/rules/csharp-dotnet-standards.md)** | .NET 8/9, EF Core (`AsNoTracking`, `AsSplitQuery`, batch updates), Dapper, `ValueTask` hot paths, `CancellationToken` flow. | Sync-over-async (`.Result`/`.Wait()`), untracked EF entities in mutation paths, unparameterized raw SQL. |
| **[`nodejs-standards.md`](.agents/rules/nodejs-standards.md)** | TypeScript Strict mode, Fastify/Express/NestJS, non-blocking event loop, stream backpressure (`stream.pipeline`), Zod, Helmet. | Synchronous FS/crypto in request cycle, unhandled promise rejections, mutable global state, `any` abuse. |
| **[`database-standards.md`](.agents/rules/database-standards.md)** | PostgreSQL primary (`EXPLAIN (ANALYZE, BUFFERS)`, `CREATE INDEX CONCURRENTLY`), MSSQL (RCSI, covering indexes), SQLite (WAL mode). | Unindexed foreign keys, table-locking DDL in peak traffic, `SELECT *` across large joins, non-sargable queries. |
| **[`git-standards.md`](.agents/rules/git-standards.md)** | Conventional Commits (`feat`, `fix`, `perf`, `refactor`), atomic single-purpose commits, linear rebase, semantic release tags. | Vague commits ("fix bug"), committing secrets or binaries, unreviewed force-pushes to shared branches. |

---

## ⚡ Active Skills & Capabilities

The arsenal includes 61 specialized skills conforming to the Agent Skills standard (agentskills.io), featuring isolated progressive disclosure references (`references/`), slash commands, and negative triggers:

### 1. code-review (/code-review)
- **When to use**: Auditing pull requests, reviewing recent commits, inspecting staged diffs, or evaluating branch code quality. Each change gets a risk class (High, Standard, Low) from the files it touches, and the class sets the review depth.
- **Includes**:
  - [review-checklist.md](.agents/skills/code-review/references/review-checklist.md): Exhaustive 20-point checklist covering SQLi, IDOR, N+1 queries, async safety, and test coverage.
  - [feedback-rubric.md](.agents/skills/code-review/references/feedback-rubric.md): Standardized review report template categorizing findings into [Blocker], [Performance], [Architecture], and [Suggestion].
  - [second-opinion.md](.agents/skills/code-review/references/second-opinion.md), bundled `scripts/second_opinion.py`: read-only second review by an installed Codex or Gemini CLI; secret files left out, credential lines redacted, nothing sent when no CLI is installed.

### 2. investigate (/investigate)
- **When to use**: Diagnosing elusive bugs, intermittent test failures, unexplained crashes, production outages, or confusing regressions.
- **Includes**:
  - [investigation-template.md](.agents/skills/investigate/references/investigation-template.md): Structured artifact template with Facts vs. Assumptions, 5+ Competing Hypotheses, 5-Whys causal tree, and Chesterton's Fence audit.
  - [epistemic-checklist.md](.agents/skills/investigate/references/epistemic-checklist.md): Sanity checklist for hypothesis rigor, discriminative test isolation, and blast radius verification.

### 3. create-skill (/create-skill)
- **When to use**: Interactively interviewing the user to architect, scaffold, and generate new skills.
- **Includes**:
  - [skill-template.md](.agents/skills/create-skill/references/skill-template.md): Canonical skill structure with YAML frontmatter, execution steps, and token guardrails.
  - [interview-guide.md](.agents/skills/create-skill/references/interview-guide.md): Structured 4-question interview framework minimizing interaction rounds.

### 4. api-design (/api-design)
- **When to use**: Designing RESTful or RPC API contracts, input validation schemas, DTO models, and RFC 7807 error representations.
- **Includes**:
  - [api-standards.md](.agents/skills/api-design/references/api-standards.md): RESTful URI design, RFC 7807 problem details, pagination standards, and schema validation.

### 5. architecture-design-adr (/architecture-design-adr)
- **When to use**: Authoring Architecture Decision Records (ADRs), designing subsystems, evaluating technology choices, or defining service boundaries.
- **Includes**:
  - [adr-template.md](.agents/skills/architecture-design-adr/references/adr-template.md): Production-ready ADR template with evaluation matrix and consequence tracking; new records default to Proposed, name their author and deciders, and state whether the decision is a one-way or two-way door.

### 6. csharp-dotnet-expert (/csharp-dotnet-expert)
- **When to use**: Writing or optimizing C# (.NET 8/9), ASP.NET Core, EF Core, or Dapper code.
- **Includes**:
  - [efcore-performance.md](.agents/skills/csharp-dotnet-expert/references/efcore-performance.md): No-tracking reads, selective projections, split queries (AsSplitQuery), batch updates (ExecuteUpdateAsync), and Dapper integration.
  - [dotnet-async-best-practices.md](.agents/skills/csharp-dotnet-expert/references/dotnet-async-best-practices.md): Eliminating sync-over-async (.Result/.Wait()), CancellationToken flow, ValueTask hot paths, and SemaphoreSlim.

### 7. database-architect (/database-architect)
- **When to use**: Profiling queries, designing schemas, choosing indexes, or planning zero-downtime migrations.
- **Includes**:
  - [postgres-tuning.md](.agents/skills/database-architect/references/postgres-tuning.md): EXPLAIN (ANALYZE, BUFFERS) analysis, composite B-Tree ordering, GIN for JSONB, BRIN for time-series, SKIP LOCKED queues, and CREATE INDEX CONCURRENTLY.
  - [mssql-guidelines.md](.agents/skills/database-architect/references/mssql-guidelines.md): Covering indexes with INCLUDE, READ_COMMITTED_SNAPSHOT (RCSI), sargable queries, and parameter sniffing fixes.
  - [sqlite-production.md](.agents/skills/database-architect/references/sqlite-production.md): WAL mode (PRAGMA journal_mode=WAL;), synchronous pragmas, 64MB cache tuning, and bulk transaction batching.

### 8. database-migration (/database-migration)
- **When to use**: Designing, reviewing, or applying non-blocking database migrations with safe rollback scripts.
- **Includes**:
  - [migration-safety.md](.agents/skills/database-migration/references/migration-safety.md): Safe migration checklist, lock timeout configuration, concurrent indexing, and column addition safety.

### 9. e2e-feature (/e2e-feature)
- **When to use**: Implementing fullstack end-to-end features bridging database migrations, backend endpoints, and frontend UI views.
- **Includes**:
  - [vertical-slice.md](.agents/skills/e2e-feature/references/vertical-slice.md): Vertical slice architecture, migration safety, type synchronization, and optimistic mutation workflow.

### 10. frontend-architecture-expert (/frontend-architecture-expert)
- **When to use**: Designing React (18/19) or Angular (17/18/19) applications, debugging re-render churn, or auditing a11y.
- **Includes**:
  - [react-performance.md](.agents/skills/frontend-architecture-expert/references/react-performance.md): RSC leaf boundaries, Zustand selective subscriptions, list virtualization (@tanstack/react-virtual).
  - [angular-signals-best-practices.md](.agents/skills/frontend-architecture-expert/references/angular-signals-best-practices.md): Angular Signals (signal, computed), Standalone components, OnPush, @defer (on viewport).

### 11. frontend-audit (/frontend-audit)
- **When to use**: Auditing frontend performance, re-render bottlenecks, bundle size, change detection, and web accessibility.
- **Includes**:
  - [render-profiling.md](.agents/skills/frontend-audit/references/render-profiling.md): React DevTools / Angular DevTools profiling guides, memoization rules, and a11y audit steps.

### 12. fullstack-integration-master (/fullstack-integration-master)
- **When to use**: Designing end-to-end features bridging UI and Backend, synchronizing API types, or implementing optimistic UI.
- **Includes**:
  - [e2e-type-safety.md](.agents/skills/fullstack-integration-master/references/e2e-type-safety.md): OpenAPI -> TypeScript client generation (openapi-typescript), shared Zod contracts.
  - [realtime-optimistic-ui.md](.agents/skills/fullstack-integration-master/references/realtime-optimistic-ui.md): TanStack Query optimistic mutation with rollback snapshot, Server-Sent Events (SSE).

### 13. git-release (/git-release)
- **When to use**: Preparing software releases, verifying test suites, bumping versions according to SemVer, and authoring release notes.
- **Includes**:
  - [release-guide.md](.agents/skills/git-release/references/release-guide.md): Pre-release verification checklist, SemVer bump rules, Conventional Commits changelog generation, and tag creation.
  - Bundled `scripts/doc_drift.py <base-ref> [--docs PATH] [--json]`: flags, environment variables, routes, exports and config keys the release adds that no README or `docs/` page mentions, and documented ones the code no longer has.

### 14. git-workflow-master (/git-workflow-master)
- **When to use**: Git operations, interactive rebases, atomic commits, conflict resolution, or release tagging.
- **Includes**:
  - [conventional-commits.md](.agents/skills/git-workflow-master/references/conventional-commits.md): Conventional Commits standard matrix (feat, fix, perf, refactor, breaking change) and SemVer impact guide.

### 15. nodejs-backend-expert (/nodejs-backend-expert)
- **When to use**: Developing Fastify, Express, or NestJS services, configuring connection pools, or profiling latency.
- **Includes**:
  - [event-loop-perf.md](.agents/skills/nodejs-backend-expert/references/event-loop-perf.md): Event loop latency monitoring, worker threads for CPU tasks, stream processing with backpressure (stream.pipeline), and memory leak prevention.
  - [node-security.md](.agents/skills/nodejs-backend-expert/references/node-security.md): Zod schema validation, Helmet security headers, rate limiting, and prototype pollution defenses.

### 16. perf-audit (/perf-audit)
- **When to use**: Performance auditing to detect database query bottlenecks, event loop lag, memory leaks, and thread pool starvation.
- **Includes**:
  - [perf-profiling.md](.agents/skills/perf-audit/references/perf-profiling.md): Profiling procedures for Node.js event loop, .NET thread pool, and PostgreSQL query execution.

### 17. python-audit (/python-audit)
- **When to use**: Auditing Python codebases for type safety, lint compliance (Ruff), and asyncio concurrency hazards.
- **Includes**:
  - [python-rules.md](.agents/skills/python-audit/references/python-rules.md): Ruff configuration rules, Mypy strict type checking guidelines, and async event loop safety checklist.

### 18. python-backend-expert (/python-backend-expert)
- **When to use**: Designing or optimizing modern Python services (FastAPI, Django, Flask), asyncio TaskGroup pipelines, or SQLAlchemy 2.0 async queries.
- **Includes**:
  - [asyncio-perf.md](.agents/skills/python-backend-expert/references/asyncio-perf.md): Non-blocking asyncio patterns, TaskGroup structured concurrency, thread pool offloading (asyncio.to_thread).
  - [pydantic-fastapi.md](.agents/skills/python-backend-expert/references/pydantic-fastapi.md): Pydantic v2 schemas, lifespan context managers, and dependency injection patterns.

### 19. ui-ux-architect (/ui-ux-architect)
- **When to use**: Architecting design systems, DTCG tokens, state-complete components, or ensuring WCAG 2.2 AA compliance.
- **Includes**:
  - [dtcg-tokens.md](.agents/skills/ui-ux-architect/references/dtcg-tokens.md): Three-tier DTCG architecture, color/typography/spacing tokens, and zero-runtime CSS compilation.
  - [anti-slop-gates.md](.agents/skills/ui-ux-architect/references/anti-slop-gates.md): The 10 objective verification gates (Zero-Emoji, Intent Tokens, Contrast, States, Target Size, Overflow, Focus Trap, Copy, Hierarchy, Theme).

### 20. ui-ux-audit (/ui-ux-audit)
- **When to use**: Auditing UI templates, components, and stylesheets against anti-slop gates, contrast ratios, and touch targets.
- **Includes**:
  - [audit-matrix-template.md](.agents/skills/ui-ux-audit/references/audit-matrix-template.md): Compact Markdown audit matrix template and surgical 2-5 line diff remediation workflow.

### 21. agent-memory (/agent-memory)
- **When to use**: Saving durable architectural decisions, recording resolved bug patterns from root-cause debugging, or retrieving project rules across sessions using Hindsight.
- **Includes**:
  - [memory-architecture.md](.agents/skills/agent-memory/references/memory-architecture.md): Biomimetic memory concepts (Facts, Observations, Mental Models) and hybrid search ranking (Vector, BM25, Graph, Temporal).
  - Bundled `scripts/memory.py` for retain, recall, and reflect without the MCP server.

### 22. codegraph (/codegraph)
- **When to use**: Navigating codebases, finding callers/callees, assessing refactoring blast radius, or jumping to symbol definitions without full-file reading.
- **Includes**:
  - [codegraph-guide.md](.agents/skills/codegraph/references/codegraph-guide.md): AST knowledge graph structure, SQLite FTS5 index details, and why a graph query needs fewer file reads.

### 23. security-audit (/security-audit)
- **When to use**: Security audits, vulnerability hunts, and pre-release hardening (OWASP Top 10, injection, IDOR/BOLA, secrets, SSRF, supply chain).
- **Includes**: [vulnerability-patterns.md](.agents/skills/security-audit/references/vulnerability-patterns.md), [audit-checklist.md](.agents/skills/security-audit/references/audit-checklist.md), [agent-config-rules.md](.agents/skills/security-audit/references/agent-config-rules.md), [scanner-tooling.md](.agents/skills/security-audit/references/scanner-tooling.md) (optional graudit, semgrep, sqlmap, sslscan, vulnhuntr), bundled `scripts/agent_config_scan.py [--user]` (agent hooks, MCP servers, permissions and settings: remote code piped into a shell, plaintext secrets, bypass defaults, broad allow rules, unpinned or plain-HTTP MCP servers).

### 24. test-strategy (/test-strategy)
- **When to use**: Designing a test suite, choosing unit vs integration vs end-to-end scope, test doubles, and fixing flaky tests.
- **Includes**: [test-layering-and-doubles.md](.agents/skills/test-strategy/references/test-layering-and-doubles.md), [edge-cases-and-flakiness.md](.agents/skills/test-strategy/references/edge-cases-and-flakiness.md), [test-audit.md](.agents/skills/test-strategy/references/test-audit.md), [fuzzing-tooling.md](.agents/skills/test-strategy/references/fuzzing-tooling.md) (optional libFuzzer, AFL++, honggfuzz), bundled `scripts/test_audit.py` (tests with no assertion, skipped or focused tests, duplicate bodies, tests that only grep the source; Python, JavaScript/TypeScript, C#, Java, Kotlin, Go, Rust, PHP, Ruby).

### 25. test-every-change (/test-every-change)
- **When to use**: Every code change. Maps each changed behavior to required tests: regression test first for bug fixes, happy/error/edge cases for features, characterization tests before refactors.
- **Includes**: [change-to-test-matrix.md](.agents/skills/test-every-change/references/change-to-test-matrix.md), [bootstrap-and-exemptions.md](.agents/skills/test-every-change/references/bootstrap-and-exemptions.md), [red-run-and-ci.md](.agents/skills/test-every-change/references/red-run-and-ci.md), bundled `scripts/tdd.py` (`red -- <test command>`: runs the tests and prints a `Test-Red` commit trailer only when they really fail; `check --base <ref> [--verify] [--json]`: refuses a feature or fix branch whose first commit adds no test or records no red run, for CI).

### 26. qa-engineer (/qa-engineer)
- **When to use**: Acceptance criteria, test plans and test cases, exploratory testing charters, bug reports, and release sign-off.
- **Includes**: [test-design-techniques.md](.agents/skills/qa-engineer/references/test-design-techniques.md), [bug-report-and-signoff.md](.agents/skills/qa-engineer/references/bug-report-and-signoff.md).

### 27. definition-of-done (/definition-of-done)
- **When to use**: Before reporting any feature complete. Builds the per-feature Definition of Done and verifies every item with evidence, ending in a DONE / NOT DONE verdict.
- **Includes**: [dod-checklist.md](.agents/skills/definition-of-done/references/dod-checklist.md), [evidence-and-verdict.md](.agents/skills/definition-of-done/references/evidence-and-verdict.md).

### 28. deep-review (/deep-review)
- **When to use**: Exhaustive, multi-pass, evidence-verified review of a whole change or subsystem, with a false-positive elimination pass and a re-review loop after fixes.
- **Includes**: [review-passes.md](.agents/skills/deep-review/references/review-passes.md) (nine passes; Pass 8 includes reliability: cold-start timeouts, cheap refusals before slow calls, cache size caps, probes that never restart on slowness), [finding-verification.md](.agents/skills/deep-review/references/finding-verification.md).

### 29. repo-scan (/repo-scan)
- **When to use**: Onboarding the arsenal into a repository. Detects the stack and reports which skills, rules, and subagents apply, plus gaps.
- **Includes**: [signal-mapping.md](.agents/skills/repo-scan/references/signal-mapping.md), bundled `scripts/detect_stack.py`.

### 30. devops-ci (/devops-ci)
- **When to use**: Dockerfile hardening, GitHub Actions pipelines, caching, secrets handling, deploy strategies, and rollback.
- **Includes**: [dockerfile-hardening.md](.agents/skills/devops-ci/references/dockerfile-hardening.md), [pipeline-and-deploy.md](.agents/skills/devops-ci/references/pipeline-and-deploy.md), [host-hardening-tooling.md](.agents/skills/devops-ci/references/host-hardening-tooling.md) (optional Lynis, sslscan, trivy).

### 31. ci-wait (/ci-wait)
- **When to use**: Waiting for a pull request's checks, telling an outside failure (rate limit, runner, network) from a failure of the change, and merging only the tested commit.
- **Includes**: [outside-failures.md](.agents/skills/ci-wait/references/outside-failures.md), bundled `scripts/ci_wait.py` and `scripts/ci_learn.py` (classify a red run, count its wasted minutes, record the lesson).

### 32. quality-gate (/quality-gate)
- **When to use**: Building or running one local command that equals CI, with checks that prove they bite and coverage of changed lines.
- **Includes**: [gate-check-catalogue.md](.agents/skills/quality-gate/references/gate-check-catalogue.md), [checks-that-bite.md](.agents/skills/quality-gate/references/checks-that-bite.md), bundled `scripts/gate_lock.py` (one gate at a time per machine), `scripts/changed_coverage.py` (`--report <lcov|cobertura> --base <ref> [--min 90]`: refuses when the changed lines are under-covered) and `scripts/push_once.py` (pre-push: refuses a push that would start a second CI run on a branch while one is going, except a pure rebase), and the [pre-push](.agents/skills/quality-gate/templates/pre-push) hook template that runs affected tests, then both.

### 33. smoke-test (/smoke-test)
- **When to use**: Proving a deployed API works after every release with a suite that creates its own data through the API.
- **Includes**: [smoke-suite-design.md](.agents/skills/smoke-test/references/smoke-suite-design.md), [verdicts-and-fix-loop.md](.agents/skills/smoke-test/references/verdicts-and-fix-loop.md).

### 34. provider-sdk (/provider-sdk)
- **When to use**: Integrating a third-party provider (payments, SMS, maps, identity) as one package with mock and live modes chosen by configuration.
- **Includes**: [package-layout.md](.agents/skills/provider-sdk/references/package-layout.md), [live-mode-hardening.md](.agents/skills/provider-sdk/references/live-mode-hardening.md).

### 35. decision-log (/decision-log)
- **When to use**: Recording a decision in one numbered log, sweeping every document that states the old rule, and parking open questions with an owner.
- **Includes**: [entry-formats-and-sweep.md](.agents/skills/decision-log/references/entry-formats-and-sweep.md).

### 36. parallel-sessions (/parallel-sessions)
- **When to use**: Several agents or people working in one repository at once without duplicating or overwriting each other.
- **Includes**: [worktrees-and-collisions.md](.agents/skills/parallel-sessions/references/worktrees-and-collisions.md).

### 37. delivery-board-sync (/delivery-board-sync)
- **When to use**: Keeping a task board in any tracker in step with the plan document, with evidence on every status move.
- **Includes**: [board-config-and-evidence.md](.agents/skills/delivery-board-sync/references/board-config-and-evidence.md).

### 38. autonomous-run (/autonomous-run)
- **When to use**: A long unattended agent run: scoped authority that expires, a measured usage budget, proof the application starts, and an end report.
- **Includes**: [authority-budget-and-report.md](.agents/skills/autonomous-run/references/authority-budget-and-report.md), bundled `scripts/usage_report.py`.

### 39. shared-infra-changes (/shared-infra-changes)
- **When to use**: Changing live infrastructure that other systems depend on: additions only, a reviewed plan, a no-changes re-plan, and a rollback written first.
- **Includes**: [additions-only-guardrails.md](.agents/skills/shared-infra-changes/references/additions-only-guardrails.md), [plan-apply-and-rollback.md](.agents/skills/shared-infra-changes/references/plan-apply-and-rollback.md).

### 40. legacy-parity (/legacy-parity)
- **When to use**: Rebuilding or migrating a legacy system while keeping its behaviour, and a frozen interface, the same.
- **Includes**: [behaviour-answer-template.md](.agents/skills/legacy-parity/references/behaviour-answer-template.md), [parity-checklist.md](.agents/skills/legacy-parity/references/parity-checklist.md).

### 41. payments-integrity (/payments-integrity)
- **When to use**: Anything that moves money: charges, refunds, payouts, wallet balances, gateway webhooks.
- **Includes**: [money-traps.md](.agents/skills/payments-integrity/references/money-traps.md), [ledger-postings.md](.agents/skills/payments-integrity/references/ledger-postings.md), bundled `scripts/confirm_status.py`.

### 42. data-privacy (/data-privacy)
- **When to use**: Reviewing a change for personal-data leaks into logs, traces, stored copies, responses, outside services, exports, and backups.
- **Includes**: [data-sink-matrix.md](.agents/skills/data-privacy/references/data-sink-matrix.md), [redaction-patterns.md](.agents/skills/data-privacy/references/redaction-patterns.md).

### 43. observability (/observability)
- **When to use**: Instrumenting a service with correlated logs, metrics, and traces, defining SLO alerts, and querying telemetry with bounded questions.
- **Includes**: [naming-sheet.md](.agents/skills/observability/references/naming-sheet.md), [query-cookbook.md](.agents/skills/observability/references/query-cookbook.md).

### 44. incident-response (/incident-response)
- **When to use**: Running a production incident: severity, roles, mitigation first, timed status updates, and a blameless postmortem.
- **Includes**: [severity-matrix.md](.agents/skills/incident-response/references/severity-matrix.md), [incident-templates.md](.agents/skills/incident-response/references/incident-templates.md).

### 45. dependency-upgrade (/dependency-upgrade)
- **When to use**: Upgrading a library, runtime, base image, or CI action safely, one step at a time, with licence and supply-chain checks.
- **Includes**: [ecosystem-commands.md](.agents/skills/dependency-upgrade/references/ecosystem-commands.md), [risk-triage.md](.agents/skills/dependency-upgrade/references/risk-triage.md).

### 46. docs-writer (/docs-writer)
- **When to use**: Writing a README, runbook, or API reference, keeping one home per fact, and checking docs in CI.
- **Includes**: [templates.md](.agents/skills/docs-writer/references/templates.md), [review-checklist.md](.agents/skills/docs-writer/references/review-checklist.md).

### 47. handoff (/handoff)
- **When to use**: Context is nearly full or work moves to another session, agent, or machine: compact the conversation into one short document the next session reads instead of the history.
- **Includes**: [handoff-template.md](.agents/skills/handoff/references/handoff-template.md).

### 48. requirements-grilling (/requirements-grilling)
- **When to use**: A request leaves a non-trivial choice open: interrogate it in frontier-driven rounds with a recommended answer per question, look facts up yourself, write a design brief with your own calls marked, run a builder check, and build nothing until the brief is approved.
- **Includes**: [question-ladder-and-brief.md](.agents/skills/requirements-grilling/references/question-ladder-and-brief.md).

### 49. implementation-plan (/implementation-plan)
- **When to use**: An approved brief spans more than one task: write bite-sized tasks naming exact files, signatures, and test assertions, self-review for coverage and type drift, then execute inline or with one fresh implementer and reviewer per task behind a ledger that survives context loss.
- **Includes**: [plan-format.md](.agents/skills/implementation-plan/references/plan-format.md), [execution-loop.md](.agents/skills/implementation-plan/references/execution-loop.md).

### 50. mcp-server (/mcp-server)
- **When to use**: An outside API, database, or internal service must become callable by agents as tools: service-prefixed names, strict schemas, pagination and a response cap, result-level errors, behaviour annotations, then ten read-only evaluation questions an agent must answer through the tools alone.
- **Includes**: [tool-design-checklist.md](.agents/skills/mcp-server/references/tool-design-checklist.md), [evaluation-questions.md](.agents/skills/mcp-server/references/evaluation-questions.md).

### 51. reverse-engineer (/reverse-engineer)
- **When to use**: Understanding how one feature of a third-party application works (native binary, Electron, .NET, APK, website) with the REA MCP server, then rebuilding it clean-room with oracle tests: authorization gate, observe before reading, surface map, evidence-log rows graded proven/probable/assumed, behaviour spec as the only bridge, drift control on target updates.
- **Includes**: [legal-boundaries.md](.agents/skills/reverse-engineer/references/legal-boundaries.md), [target-playbooks.md](.agents/skills/reverse-engineer/references/target-playbooks.md), [evidence-and-report-template.md](.agents/skills/reverse-engineer/references/evidence-and-report-template.md), [verification-checklist.md](.agents/skills/reverse-engineer/references/verification-checklist.md).

### 52. lessons-learned (/lessons-learned)
- **When to use**: The agent erred, was corrected, or caught its own mistake in a pre-done self-audit, and the cause is verified: record it as one capped, deduplicated line (mistake, cause, rule, check) in a project ledger, or in a global ledger (`~/.agents/lessons.md`) when it is about a tool or habit rather than the project; writes are locked, so parallel sessions lose nothing. At every session start (plugin `SessionStart` hook in `hooks/hooks.json`, also after compaction) the lessons most relevant to the changed files are loaded as one-line rules (project and global alternated), at most 2,000 characters; `show <id>` prints one in full. `promote` turns a repeated mistake into a rule stub or a test stub and stops injecting it; a lesson that recurs after being archived or promoted comes back. How the whole loop works, what it costs and how each agent loads it: [docs/LEARNING.md](docs/LEARNING.md).
- **Includes**: [lesson-format-and-promotion.md](.agents/skills/lessons-learned/references/lesson-format-and-promotion.md), [lessons.py](.agents/skills/lessons-learned/scripts/lessons.py), [ledger_store.py](.agents/skills/lessons-learned/scripts/ledger_store.py), [relevance.py](.agents/skills/lessons-learned/scripts/relevance.py), bundled `scripts/retro.py` (`lessons.py retro [--days 7] [--project]`: weekly retrospective from git history, the ledgers, the failure evidence and guard hits, with the top 3 actions tied to a lesson id or commit). Bundled `scripts/metrics.py` (`lessons.py metrics [--days 7] [--bus DIR] [--json]`: per ledger and lane, lessons added and repeated per day from an append-only events log, guard coverage, guard fires and the bus ETA accuracy).

### 53. accessibility-audit (/accessibility-audit)
- **When to use**: WCAG 2.2 AA conformance audit of a running page, app, or screen: scoped states, automated axe pass, keyboard-only pass, screen reader scripts (NVDA, VoiceOver, TalkBack), and a severity-ranked report with fixes.
- **Includes**: [audit-report-template.md](.agents/skills/accessibility-audit/references/audit-report-template.md), [screen-reader-scripts.md](.agents/skills/accessibility-audit/references/screen-reader-scripts.md), [wcag22-test-matrix.md](.agents/skills/accessibility-audit/references/wcag22-test-matrix.md).

### 54. refactor-legacy (/refactor-legacy)
- **When to use**: Change untested existing code safely in place: pin current behaviour with characterization tests, cut a seam, then make small reversible steps (strangler-fig for larger moves).
- **Includes**: [safe-step-checklist.md](.agents/skills/refactor-legacy/references/safe-step-checklist.md), [seams-and-characterization.md](.agents/skills/refactor-legacy/references/seams-and-characterization.md), [strangler-fig-playbook.md](.agents/skills/refactor-legacy/references/strangler-fig-playbook.md).

### 55. threat-model (/threat-model)
- **When to use**: Design-time threat modelling before building: data-flow diagram with trust boundaries, STRIDE per element, abuse cases, rated risks, and mitigations that become tests.
- **Includes**: [stride-catalogue.md](.agents/skills/threat-model/references/stride-catalogue.md), [threat-model-template.md](.agents/skills/threat-model/references/threat-model-template.md).

### 56. kubernetes-ops (/kubernetes-ops)
- **When to use**: Author, review, and debug Kubernetes workloads: manifest checklist (resources, probes, securityContext, PDB, HPA, shutdown), Helm and schema validation, and a rollout-debugging runbook.
- **Includes**: [debugging-runbook.md](.agents/skills/kubernetes-ops/references/debugging-runbook.md), [helm-and-validation.md](.agents/skills/kubernetes-ops/references/helm-and-validation.md), [manifest-checklist.md](.agents/skills/kubernetes-ops/references/manifest-checklist.md).

### 57. mobile-expert (/mobile-expert)
- **When to use**: React Native (Expo and bare) and Flutter work: project shape, navigation, state, offline sync, performance, mobile security, and store release pipelines.
- **Includes**: [flutter-guide.md](.agents/skills/mobile-expert/references/flutter-guide.md), [mobile-security-checklist.md](.agents/skills/mobile-expert/references/mobile-security-checklist.md), [mobile-scan-tooling.md](.agents/skills/mobile-expert/references/mobile-scan-tooling.md) (optional MobSF, QARK, drozer), [react-native-guide.md](.agents/skills/mobile-expert/references/react-native-guide.md), [release-pipeline.md](.agents/skills/mobile-expert/references/release-pipeline.md).

### 58. multi-session-delivery (/multi-session-delivery)
- **When to use**: Several long-running agent sessions deliver one product: a coordinator that writes no code (plan, tracker, questions, watches, reports) plus build lanes with fixed names and owned modules, a pulled priority queue, contract first, one agent per story, a file message bus, a guarded merge and timed routines. `repo-scan` offers it when it finds two or more app folders.
- **Includes**: [routines.md](.agents/skills/multi-session-delivery/references/routines.md), [OPERATING-MODEL.md](.agents/skills/multi-session-delivery/templates/OPERATING-MODEL.md), [SESSION-RULES.md](.agents/skills/multi-session-delivery/templates/SESSION-RULES.md), [bus/](.agents/skills/multi-session-delivery/templates/bus/README.md), [merge_green.py](.agents/skills/multi-session-delivery/scripts/merge_green.py).

### 59. dead-code (/dead-code)
- **When to use**: A repository-wide sweep for unused functions, classes, imports, exports, dependencies and commented-out code: the stack's own tool, CodeGraph or the bundled detector, every candidate verified against reflection, DI, serialization, framework conventions and string references, removed in small batches with the tests green after each.
- **Includes**: [language-tools.md](.agents/skills/dead-code/references/language-tools.md), bundled `scripts/dead_code.py` (also run by the `Stop` hook on each session's own diff).

### 60. usage-stats (/usage-stats)
- **When to use**: Numbers on how the arsenal helped in your own sessions (tests with code changes, blocks followed by a fix, failed checks turned green, destructive commands and repeat mistakes stopped, skills used, lessons enforced), for a README, a post or a talk. Local only: counts and names, never prompts, commands or paths.
- **Includes**: [usage_stats.py](.agents/skills/usage-stats/scripts/usage_stats.py) (`record` as the `SessionEnd` hook, `backfill`, `report --markdown | --json | --readme`, `diagnose --last | --session ID`: missed skills and operating-core gaps in one session; subagent transcripts credit their skills to the session; `ci --repo OWNER/NAME [--days N] [--json] [--max-runs N]`: one CI-cost line per day, red attempts (re-runs included) classified by `ci_learn.py`, wasted minutes per class, repeats without a guard), `diagnose.py`, `ci_cost.py`, `skill_triggers.py`.

### 61. ship (/ship)
- **When to use**: A finished branch goes out: the repository's local gate and a runtime proof (the changed behaviour run once the way a user would, or "not run" with the reason), commits staged by explicit path, a push without force, the pull request opened or updated with the verification evidence, CI awaited with `ci-wait` and a fix loop of at most 3 real-fix rounds, then a hand-off; merging waits for the user's explicit approval. Babysits a pull request too: unresolved review threads and failed checks become one classified worklist (fix / question / out-of-scope), worked through the receiving-review protocol until green.
- **Includes**: bundled `scripts/ship_plan.py` (ordered plan, or every refusal: default branch, detached HEAD, no remote, conflicts, secret-looking files), `scripts/pr_feedback.py` (read-only feedback worklist), `scripts/ghcli.py` (bounded gh calls).

### 62. office (/office)
- **When to use**: Watch the agents of a project live. `/arsenal:office` in any session on the project opens a local pixel-art office: the PM and engineers sit at their desks while working and take coffee, chat and meeting breaks while free. Watch-only; Claude Code plugin only.
- **Includes**: [office.py](.agents/skills/office/scripts/office.py) (`open`, `close`), a loopback-only server, async hooks that record nothing unless an office is open, and a page with no dependencies.

---

## 🤖 Autonomous Subagents

The arsenal defines 18 specialized subagent profiles in `.agents/subagents/subagent-definitions.json`; `scripts/build.py` converts them into each agent's native format:

| Subagent Name | Role | Focus Area & Capabilities |
| :--- | :--- | :--- |
| **`code-reviewer`** | Senior Staff Code Reviewer | Multi-pass reviews focusing on security, performance, correctness, and architecture. Read-only: it reports findings and never edits. |
| **`code-explorer`** | Read-Only Repository Explorer | Cheap (`haiku`-tier) localization: where does X live, as `path:line` citations only; its reads never enter the caller's context. |
| **`epistemic-debugger`** | Epistemic Debugger & Root Cause Specialist | Applied rationality, 5+ competing hypotheses, 5-Whys causal tree, Rule 0 failure stop. |
| **`python-specialist`** | Principal Python Systems Engineer | Modern Python 3.11+, FastAPI, SQLAlchemy 2.0 async, Pydantic v2, and asyncio event loops. |
| **`frontend-architect`** | Senior Frontend Architect | React 18/19 (RSC, Zustand), Angular 17/18/19 (Signals, OnPush, @defer), a11y. |
| **`ui-ux-architect`** | Senior Design System & UI/UX Architect | DTCG tokens, state completeness (6 states), WCAG 2.2 AA compliance, and 10 anti-slop gates. |
| **`fullstack-architect`** | Principal Fullstack Architect | E2E type-safety (OpenAPI/Zod), optimistic UI mutations, SSE/WebSocket streams. |
| **`db-architect`** | Senior Database Architect | Query execution plan tuning, index strategy, and zero-downtime migrations (PostgreSQL/MSSQL/SQLite). |
| **`dotnet-specialist`** | Principal .NET & C# Engineer | .NET 8/9, Clean Architecture, EF Core profiling, Dapper, and zero-allocation async programming. |
| **`node-specialist`** | Principal Node.js Engineer | Non-blocking event loop optimization, streams, Fastify/Express, and runtime resilience. |
| **`security-auditor`** | Application Security Auditor | OWASP Top 10, SQLi, BOLA/IDOR, secrets audit, secure cryptographic comparisons, and personal-data flow. Read-only. |
| **`test-engineer`** | Senior Test Engineer (SDET) | Test strategy, unit/integration/e2e authoring, edge cases, flaky-test diagnosis. |
| **`qa-engineer`** | Senior QA Engineer | Acceptance criteria, test plans, exploratory and regression testing, release sign-off. |
| **`devops-engineer`** | Senior DevOps & Platform Engineer | Dockerfiles, GitHub Actions, caching, secrets, deploy and rollback strategies. |
| **`spec-reviewer`** | Senior Specification Reviewer | Document changes against the decision log: contradictions, leftover old rules, invented rules, wrong citations. Read-only. |
| **`infra-reviewer`** | Principal Infrastructure Reviewer | Infrastructure as code, Kubernetes, and deploy workflows: broken first apply, shared resources touched, holes, data loss. Read-only. |
| **`legacy-analyst`** | Senior Legacy Systems Analyst | What a legacy system does, with `file:line`, who can reach it, and what was not found. Read-only. |
| **`risk-manager`** | Senior Delivery Risk Manager | Checks a coordinator's sent reports, tracker changes and instructions against their sources, watches milestone risk, finds the biggest code-to-staging delay (`RISK:` / `SPEED:` lines). Read-only. |

### How to Invoke Subagents
In any agent chat, invoke subagents using natural language:
```text
"Invoke epistemic-debugger to find why the payment queue intermittently deadlocks."
"Invoke python-specialist to refactor the database access layer to async SQLAlchemy 2.0."
"Invoke ui-ux-architect to audit the checkout screen against anti-slop gates and contrast."
"Invoke code-reviewer to audit unstaged git changes."
"Launch db-architect to analyze this slow query execution plan."
```

---

## 📋 Unified Agent Skills & Slash Commands

All workflows have been consolidated into first-class skills under `.agents/skills/` adhering to the Agent Skills standard (`agentskills.io`). Each skill provides a slash command (prefixed `arsenal:` in the Claude Code plugin) and natural language triggers:

| Skill | Slash Command | Focus Area & Trigger | Primary Deliverable |
| :--- | :--- | :--- | :--- |
| **Code Review** | `/code-review` | Inspects git diffs, runs test suites, checks security/performance checklists. | Ranked review table (`[Blocker]`, `[Perf]`, `[Arch]`, `[Nit]`). |
| **Investigate** | `/investigate` | Gathers ground truth, tests 5+ competing hypotheses, performs 5-Whys causal tree. | Formal investigation report + surgical regression fix. |
| **Create Skill** | `/create-skill` | Interactively interviews user to generate a new skill. | Scaffolds `.agents/skills/<name>/SKILL.md` + references. |
| **API Design** | `/api-design` | Designs RESTful contracts, DTO records, schema validation, RFC 7807 problem details. | API specification, DTOs, and route handlers. |
| **Architecture ADR** | `/architecture-design-adr` | Authors Architecture Decision Records (ADRs) and evaluates system trade-offs. | Formal ADR document with trade-off matrix. |
| **C# / .NET Expert** | `/csharp-dotnet-expert` | Writes or optimizes ASP.NET Core, EF Core queries, Dapper, async/await pipelines. | High-performance .NET code and query refactors. |
| **Database Architect** | `/database-architect` | Profiles query execution plans, indexes, connection pools, and non-blocking DDL. | Index strategy and query execution tuning. |
| **DB Migration** | `/database-migration` | Pre-migration lock safety check, non-blocking DDL (`CONCURRENTLY`), rollback script. | Safe migration script + rollback companion. |
| **E2E Feature** | `/e2e-feature` | Guides end-to-end delivery: DB migration -> backend API -> optimistic UI. | Fullstack integrated feature implementation. |
| **Frontend Architecture** | `/frontend-architecture-expert` | Designs React RSC/Zustand, Angular Signals/OnPush, eliminates re-renders. | Optimized component trees and state architecture. |
| **Frontend Audit** | `/frontend-audit` | Audits re-render churn, OnPush detection, lazy loading, and WCAG a11y. | Frontend optimization recommendations with code snippets. |
| **Fullstack Integration** | `/fullstack-integration-master` | Synchronizes contracts (OpenAPI/Zod), optimistic UI mutations, SSE/WebSocket streams. | End-to-end type-safe contract synchronization. |
| **Git Release** | `/git-release` | Verifies tests, analyzes Conventional Commits, calculates SemVer bump, checks docs against the change, writes notes. | Git tag, changelog release draft, doc-drift list. |
| **Git Workflow** | `/git-workflow-master` | Git operations, interactive rebases, atomic commits, conflict resolution, SemVer tags. | Clean rebased branches, conflict resolutions. |
| **Node.js Expert** | `/nodejs-backend-expert` | Develops Fastify/Express/NestJS, event loop latency, streams backpressure, security. | Non-blocking server handlers and security middleware. |
| **Perf Audit** | `/perf-audit` | Scans for query bottlenecks, event loop blocking, memory leaks, thread starvation. | Targeted latency and throughput optimization plan. |
| **Python Audit** | `/python-audit` | Runs Ruff linter, Mypy strict type checks, inspects asyncio blocking calls. | Static analysis report and surgical fixes. |
| **Python Expert** | `/python-backend-expert` | FastAPI, asyncio TaskGroup pipelines, SQLAlchemy 2.0 async queries, Pydantic v2. | Production-grade async Python endpoints and models. |
| **UI/UX Architect** | `/ui-ux-architect` | Architecting design systems, DTCG tokens, state-complete components, WCAG 2.2 AA. | Token-driven CSS, complete component states. |
| **UI/UX Audit** | `/ui-ux-audit` | Executes 10 anti-slop gates, checks contrast ratios, target sizes, and state completeness. | Compact audit matrix (`[Gate]`, `[Target]`, `[Status]`, `[Fix]`) + surgical diffs. |
| **Agent Memory** | `/agent-memory` | Retains and recalls architectural decisions through Hindsight. | Stored and recalled project memory. |
| **CodeGraph** | `/codegraph` | Structural code navigation: callers, callees, impact, symbol lookup. | Precise `file:line` pointers instead of file reads. |
| **Security Audit** | `/security-audit` | OWASP Top 10, injection, authz, secrets, SSRF, supply chain, agent configuration. | Severity-ranked vulnerability table with fixes. |
| **Test Strategy** | `/test-strategy` | Test pyramid, layering, doubles, flaky-test diagnosis, suite audit. | Test plan, authored tests, audit findings. |
| **Test Every Change** | `/test-every-change` | Derives and writes the tests each change requires. | Tests for the diff plus a green full suite. |
| **QA Engineer** | `/qa-engineer` | Acceptance criteria, test cases, exploratory testing, sign-off. | Test plan, bug reports, release sign-off. |
| **Definition of Done** | `/definition-of-done` | Builds and verifies the per-feature Definition of Done. | Evidence-backed DONE / NOT DONE verdict. |
| **Deep Review** | `/deep-review` | Multi-pass, evidence-verified review with a re-review loop. | Verified, severity-ranked findings. |
| **Repo Scan** | `/repo-scan` | Detects the stack and maps it to arsenal skills, rules, subagents. | Applicability report plus gaps. |
| **DevOps & CI** | `/devops-ci` | Dockerfiles, pipelines, deploy and rollback strategies. | Hardened Dockerfile and workflow changes. |
| **CI Wait** | `/ci-wait` | Waits for checks, classifies a red run, reruns only outside failures. | Exit code with the tested commit and the pinned merge command. |
| **Ship** | `/ship` | Gate, commit by path, push, open the PR, CI fix loop, PR babysitting. | PR link, tested commit and CI run; merge waits for approval. |
| **Quality Gate** | `/quality-gate` | One local command equal to CI; smallest check first; planted bad inputs. | Gate command, stage results, check-to-fix table. |
| **Smoke Test** | `/smoke-test` | Layered API smoke suite run locally and after each release. | PASSED / FAILED / PARTIAL verdict with a layer table. |
| **Provider SDK** | `/provider-sdk` | One package per provider, mock and live modes, one contract test through both. | Provider package, contract test, adapter and mode selector. |
| **Decision Log** | `/decision-log` | Records decisions, propagates them, tracks open questions. | Log entry, corrected documents, open-question rows. |
| **Parallel Sessions** | `/parallel-sessions` | Remote-first reads, one worktree per task, staging by path, numbers taken at commit time. | Isolated branch and worktree; collision report. |
| **Multi-Session Delivery** | `/multi-session-delivery` | Coordinator plus build lanes, pulled queue, one-line events on a file bus, guarded merge, timed routines. | Lane table, rules files, bus, readiness table. |
| **Delivery Board Sync** | `/delivery-board-sync` | Mirrors the plan on the board; search before create; no done on a claim. | Updated tasks with evidence; end-of-session table. |
| **Autonomous Run** | `/autonomous-run` | Rules, budget and merge conditions for unattended work. | Merge list, parked questions, usage against budget. |
| **Shared Infra Changes** | `/shared-infra-changes` | Additions-only changes to shared DNS, cloud accounts and clusters. | Approved plan, applied change, drift-free re-plan, rollback step. |
| **Legacy Parity** | `/legacy-parity` | Legacy behaviour with `file:line`, characterisation tests, parity audit, legacy sync. | Behaviour answer and difference table. |
| **Payments Integrity** | `/payments-integrity` | Minor units, double-entry ledger, idempotency, verified webhooks, reconciliation. | Trap findings with the test that proves each fix. |
| **Data Privacy** | `/data-privacy` | Traces each personal-data item to seven sinks; access, retention, redaction. | Data-to-sink matrix and findings table. |
| **Observability** | `/observability` | Structured logs, RED/USE metrics, OpenTelemetry traces, SLO alerts, bounded queries. | Instrumentation changes and a findings table. |
| **Incident Response** | `/incident-response` | Declares, mitigates, communicates, and closes an incident. | Timeline, status updates, postmortem with owned actions. |
| **Dependency Upgrade** | `/dependency-upgrade` | Official notes at exact versions, one upgrade per change, full suite plus a real start. | Upgrade change with lockfile, risk table, rollback. |
| **Docs Writer** | `/docs-writer` | Document type by reader need; per-endpoint reference with the why. | Finished document and CI doc checks. |
| **Dead Code** | `/dead-code` | Finds unused code with the stack's tool, verifies each candidate, removes in batches. | Verdict table: removed or kept with the evidence. |
| **Reverse Engineer** | `/reverse-engineer` | REA-backed feature trace of a third-party app: authorization gate, oracle cases, graded evidence log, clean-room rebuild. | Evidence log, behaviour spec, oracle tests, fixed report. |

---

## ✍️ Meta-Skill: Authoring New Skills (`create-skill`)

Need to create custom skills for internal proprietary tools or new frameworks? The toolkit includes a built-in interactive meta-skill:

1. Type `/create-skill` or prompt:
   > *"Help me create a new skill for Docker container hardening."*
2. The agent runs a structured 4-step interview:
   - **Goal & Scope**: Defines exact triggers and boundaries.
   - **Step-by-Step Procedure**: Establishes commands, verification, and fallbacks.
   - **References & Heavy Documentation**: Extracts bulky manuals into `references/`.
   - **Token Economy Guardrails**: Applies surgical diff and anti-reprint constraints.
3. Automatically scaffolds the directory, `SKILL.md`, references, and registers it globally or locally.

---

## 🔄 Updating & Synchronization

```bash
arsenal update --target all          # git pull, then reinstall globally
# or
git pull && ./install.sh --global --target all
```

Claude Code plugin users: `/plugin marketplace update senior-developer-arsenal`.

Contributors edit `.agents/` only, then run `python3 scripts/build.py` and commit the regenerated `dist/`. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 💼 Available for Work

I build and ship AI-powered software end to end, in whatever language the project runs on: Node.js/TypeScript, C#/.NET, Python, React/Angular, React Native, SQL, and native code (C++/N-API).

This arsenal is how I work: every change tested, every claim backed by evidence, measured results instead of promises. I take on the hard projects: legacy rebuilds, payment systems, security-critical apps, multi-agent delivery, and AI integrations that have to work in production.

📩 [eng.abdul.azeem@gmail.com](mailto:eng.abdul.azeem@gmail.com) · [LinkedIn](https://www.linkedin.com/in/abdelazeemmohammed/)

---

## 📄 License & Attribution

Crafted for high-performance software engineering teams. Released under the [MIT License](LICENSE): free to use, customize, and extend across all personal and enterprise repositories.
