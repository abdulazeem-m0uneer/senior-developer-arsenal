#!/usr/bin/env python3
"""Mechanical gates for "a test with every change", "record the lesson from a failure", destructive shell
commands and the limits of an unattended run (Claude Code plugin).

Usage (hook input is JSON on stdin):
  guard.py baseline  # SessionStart startup|resume|clear: record HEAD and the already-dirty paths; prints nothing
  guard.py track     # PostToolUseFailure / PostToolUse on Bash: record failed and passed checks and recorded lessons;
                     # and kernel log reads (guard_oom.py, for the opt-in oom-first);
                     # a recorded lesson also appends its preceding failures to the local evidence file (save_evidence);
                     # a failed lesson command that printed ESCALATE or exited 3 (lessons.py's only exit 3: the
                     # repeat is saved) counts as recorded, whatever its redirection or `&&` position; when its step
                     # decided the exit 3, that is no failure, the checks before it are and the steps after its
                     # `&&` never ran (escalation_exit_prefix)
  guard.py pre       # PreToolUse, every tool: deny past a run limit (guard_limits.py); deny a file write outside
                     # the edit-scope lock (guard_scope.py); ask or deny an arsenal subagent call asking for a
                     # model above its tier (guard_models.py); deny a Bash command that
                     # repeats a recorded lesson (guard_lessons.py, hit logged by guard_hits.py; the opt-in rerun-after-red also reads
                     # this session's failed checks and pushes and the `lessons.py cause` notes, the opt-in oom-first
                     # its 134/137 failures, cause notes and kernel log reads, the opt-in
                     # unseen-hash and typed-sha read the session or subagent transcript: transcript_path,
                     # agent_id); ask or deny a
                     # destructive Bash command (guard_destructive.py)
  guard.py stop      # Stop: block once when source changed without a test, or a check failed, never passed
                     # again and no lesson followed, or this session's changes leave dead code (dead_code.py);
                     # silent once a run limit is reached
Output: the Stop block {"decision":"block","reason":...} and the PreToolUse decision {"hookSpecificOutput":
{"hookEventName":"PreToolUse","permissionDecision":"deny"|"ask","permissionDecisionReason":...}}; with nothing
to enforce a hook prints nothing, so it costs no context. A destructive command is denied in a permission
mode where no human approves each call (bypassPermissions, dontAsk, auto) and asked about in the others
(default, acceptEdits, plan; what an unanswered ask does in a -p run is undocumented and unobserved).
A failed check is forgotten when the same check passes later in the session (red-first TDD). "The same
check" is the recognised tool and subcommand, or the script path, without wrappers (env, timeout, uv run),
directory prefix, interpreter and flags: `cd api && python3 -m pytest -x tests/a.py` and `pytest -q` are one
check, `python3 tests/a.py` and `python3 tests/b.py` are two. A command that runs several checks is cleared
when each of them has passed. So a narrower passing run clears a wider failed one: that costs a missed
question, never a wrong block.
The Stop gate cannot loop: it does nothing while stop_hook_active is true, and every
block is written to the state file before it is printed, so the same files and the same failures never
block twice (an explicit "no test applies" or "nothing learned" answer ends it).
Switches: ARSENAL_GUARD=off disables every gate here. Each of these disables one check only:
ARSENAL_GUARD_DESTRUCTIVE=allow (destructive commands; =deny denies them in every mode), ARSENAL_GUARD_DEADCODE=off
(dead code), ARSENAL_GUARD_SCOPE=off (edit-scope lock), ARSENAL_GUARD_STOP=off (the whole Stop gate),
ARSENAL_SUBAGENT_MODEL=any (subagent cost guard), ARSENAL_LESSON_GUARDS=off (lesson guards).
ARSENAL_PROFILE=minimal|standard|strict sets them at once (PROFILES); a switch set explicitly wins over the profile.
A missing or broken optional helper (guard_destructive, guard_limits, guard_lessons) skips only its own check;
guard_lessons parses shell with guard_destructive, so losing that one costs both. Fails open: outside a git repository, when git fails or times out, without a session id, on any
exception, and whenever the diff could name work this session did not do: HEAD is no longer a descendant of
the baseline (checkout, rebase), a commit since the baseline is older than the session (pull, checkout of a
branch that was already ahead), or the stop runs in another working tree. Then it exits 0 silently.
A changed path is one added or modified since the baseline; deletions, pure renames and mode changes are not.
Observed on Claude Code 2.1.321, not documented: a Bash command with a non-zero exit arrives as
PostToolUseFailure (error "Exit code N", is_interrupt false) and never as PostToolUse, so failures are read
from that event only. A pass is recorded only when the check's exit status is the command's: a check followed
by a pipe, ||, ;, & or another command, or run with --version or --help, is not a pass (pytest | tail).
State: one JSON line per event in <snapshot file>.guard.jsonl, in the OS temp dir (see snapshot.py).
Time budget: baseline does at most four git reads and stop at most five, at 2 s each, plus the dead-code scan
(its git calls and scan share one 1.5 s budget); track and pre run no
subprocess. pre runs before every tool call: measured at 64 to 66 ms a call (median of 25, Read and Bash payloads)
on a busy Linux machine with Python 3.14, where an empty interpreter takes 13 ms; the rest is importing and compiling,
not the checks. The scope lock and the cost guard load their modules only for the tools they judge.
"""
import importlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Plugin and repository: <root>/hooks beside <root>/.agents/skills. Installer: <dir>/arsenal-hooks beside <dir>/skills.
SKILLS = next((path for path in (ROOT / ".agents" / "skills", ROOT / "skills") if path.is_dir()), ROOT / "skills")
LESSONS = SKILLS / "lessons-learned" / "scripts" / "lessons.py"
sys.dont_write_bytecode = True  # importing the helper must not leave __pycache__ in the plugin
sys.path.insert(0, str(SKILLS / "handoff" / "scripts"))
sys.path.insert(0, str(LESSONS.parent))  # guard_hits, ledger_store's secret check (guard_lessons, save_evidence)
sys.path.insert(0, str(SKILLS / "dead-code" / "scripts"))  # dead_code, imported by the stop gate only
try:
    import snapshot as hook  # hook input, session id, per-session file path, bounded git: every gate needs it
except Exception:  # a broken install must not break the session either
    sys.exit(0)


def optional(name):
    """The helper module, or None when it is missing or broken: only its own check is skipped."""
    try:
        return importlib.import_module(name)
    except Exception:
        return None


guard_destructive = optional("guard_destructive")
guard_limits = optional("guard_limits")
guard_lessons = optional("guard_lessons")
guard_oom = optional("guard_oom")
guard_ci_rerun = optional("guard_ci_rerun")
guard_commit_push = optional("guard_commit_push")
guard_unseen_time = optional("guard_unseen_time")

EVIDENCE_FAILURES = 3   # failed commands kept with a lesson: the last ones since the previous lesson
ERROR_CHARS = 400
FAILED_COMMAND_CHARS = 300
LESSON_COMMAND_CHARS = 1200  # the add command carries the lesson's own text: pairs stay usable without an id
WITHHELD = "[withheld: looks like a secret]"
MASK = "***"
REDACT_MARGIN = 512  # redaction reads only what is kept plus this: its cost is bounded whatever the command holds
EVIDENCE_MAX_BYTES = 5 * 1024 * 1024  # the evidence file stops growing here; it is training data, not a log
# Secrets that command lines carry as arguments: only the value is masked, so the command stays readable evidence.
# Rules are tied to the commands that take a password that way, so `gcc -pthread`, `ssh -p22` or `TOKENIZER=` stay.
VALUE = r"""('[^']*'|"[^"]*"|[^\s'"]+)"""
CLI_SECRETS = [
    re.compile(r"(?i)((?<!\S)--(?:password|passwd|pass|passphrase|token|auth|auth-token|with-token|secret|client-secret|"
               r"api-?key|access-?key|secret-?key|private-?key|http-password|proxy-password)(?:=|\s+))" + VALUE),
    re.compile(r"(\b(?:mysql|mysqldump|mysqladmin|mysqlimport|mysqlcheck|mysqlshow|mariadb|mariadb-dump)\b"
               r"[^;&|\n]*?(?<!\S)-p)" + VALUE),  # mysql -pSECRET, -p'SECRET' (never a separate word: that prompts)
    re.compile(r"(\bsshpass\s+-p\s*)" + VALUE),
    re.compile(r"(\b(?:docker|podman|nerdctl|buildah|skopeo|helm|oras|az|cf|oc)\s+(?:[^\s;&|]+\s+){0,3}?login\b"
               r"(?:\s+[^\s;&|]+){0,8}?\s+-p\s+)" + VALUE),  # bounded token counts: no rescanning lazy runs
    re.compile(r"(\bhtpasswd\s+(?:-\w+\s+)*-\w*b\w*\s+(?:-\w+\s+)*\S+\s+\S+\s+)" + VALUE),
    re.compile(r"(\bredis-cli\b[^;&|\n]*?(?<!\S)-a\s+)" + VALUE),
    re.compile(r"(\bopenssl\b[^;&|\n]*?(?<!\S)-(?:k|pass|passin|passout)\s+)" + VALUE),
    re.compile(r"(\bpass:)" + VALUE),  # openssl -passin pass:SECRET
    re.compile(r"(\bvault\s+login\s+(?:-\S+\s+)*)([^\s'\"-]\S*)"),
    re.compile(r"(?i)(\baws\s+configure\s+set\s+\S*(?:secret|token|key)\S*\s+)" + VALUE),
    re.compile(r"((?<!\S)(?:-u\s*|--user[=\s]+|-a\s+|--auth[=\s]+)['\"]?[^\s:'\"]+:)([^\s'\"]+)"),  # user:PASS
    re.compile(r"((?<!\S)(?:-b|--cookie)[=\s]+)('[^']*=[^']*'|\"[^\"]*=[^\"]*\"|[^\s'\"=]*=[^\s'\"]*)"),  # not a file
    re.compile(r"(?i)(\\?[\"'](?:\w*(?:password|passwd|secret|token|api_?key|access_?key|private_?key)\w*)\\?[\"']\s*:"
               r"\s*)(\\?\"[^\"\\]*\\?\"|'[^']*'|[^\s,}\]]+)"),  # JSON bodies, also with \"escaped\" quotes
    re.compile(r"(\b(?:sqlcmd|bcp|osql)\b[^;&|\n]{0,400}?(?<!\S)-P\s*)" + VALUE),
    re.compile(r"(\b(?:zip|unzip|7z|7za)\b[^;&|\n]{0,400}?(?<!\S)-[Pp](?:\s+|(?=[^\s-])))" + VALUE),
    re.compile(r"(\btwine\b[^;&|\n]{0,400}?(?<!\S)(?:-p|--password)\s+)" + VALUE),
    re.compile(r"(\bnuget\b[^;&|\n]{0,400}?(?<!\S)(?:-k|--api-key|-p|--password)\s+)" + VALUE),
    re.compile(r"(\bcargo\s+login\s+)([^\s'\"-]\S*)"),
    re.compile(r"((?<!\S)--otp[=\s]+)" + VALUE),
    re.compile(r"(?i)(\b(?:authorization|proxy-authorization|x-api-key|api-key|private-token)\s*[:=]\s*"
               r"(?:bearer\s+|basic\s+|token\s+)?)([^\s'\"]+)"),
    re.compile(r"(?i)(\b(?:set-)?cookie\s*:\s*)([^'\"]+)"),
    re.compile(r"(?i)(\bbearer\s+)([A-Za-z0-9._~+/=-]{6,})"),
    re.compile(r"(://[^/\s:@'\"]+:)([^@\s/'\"]+)(?=@)"),  # scheme://user:PASS@host
    re.compile(r"(\b[A-Za-z_][A-Za-z0-9_]*=)" + VALUE),  # NAME=value: masked only when the name says so (secret_name)
]
SECRET_WORDS = ("password", "passwd", "secret")  # anywhere in a name: PGPASSWORD, DB_PASSWORD, CLIENT_SECRET
KEY_PARTS = ("token", "apikey", "pwd")  # whole underscore-separated parts: GITHUB_TOKEN, not TOKENIZER
KEY_PAIRS = ("api_key", "access_key", "private_key", "secret_key", "auth_token")
# What lessons.py prints for the lesson it wrote or counted: "added L012", "duplicate of G003: ...", "L012 hits:3".
LESSON_ID = re.compile(r"\b(?:added|duplicate of) ([LG]\d{3,})\b|^([LG]\d{3,}) hits:\d+", re.M)
# lessons.py exits 3 after saving a repeat that still has no guard, with this line on stderr: recorded all the same.
ESCALATE_LINE = re.compile(r"^ESCALATE [LG]\d{3,} x\d+:", re.M)
ESCALATED_EXIT = re.compile(r"Exit code 3(?!\d)")
LINE_CONTINUATION = re.compile(r"\\\n")  # a backslash-newline joins one shell line: no separator
LEDGER_IN_COMMAND = re.compile(r"(?:LESSONS_FILE=|--file[=\s])(\"[^\"]+\"|'[^']+'|[^\s;&|]+)")

MAX_NAMED = 8
COMMAND_CHARS = 80
PACKAGE_RUNNERS = ("npm", "pnpm", "yarn", "bun")
UNATTENDED_MODES = frozenset(("bypassPermissions", "dontAsk", "auto"))  # no human approves each call
WRITE_TOOLS = frozenset(("Write", "Edit", "MultiEdit", "NotebookEdit"))  # judged by the edit-scope lock
CODE_EXTENSIONS = frozenset(
    "py js jsx mjs cjs ts tsx mts cts vue svelte cs fs vb go rs java kt kts scala groovy rb php swift dart "
    "c h cc cpp cxx hpp m mm ex exs lua".split())
IGNORED_DIRS = frozenset(
    "dist vendor node_modules third_party generated __generated__ __pycache__ obj coverage migrations "
    ".git .venv venv .storybook .vscode .idea .husky".split())
ROOT_BUILD_DIRS = frozenset("build out target".split())  # deeper down these are ordinary package names
GENERATED_NAME = re.compile(r"\.(min\.(js|css)|d\.ts|g\.cs|designer\.cs|pb\.go|generated\.\w+)$|_pb2(_grpc)?\.py$", re.I)
CONFIG_NAME = re.compile(r"^\.|\.(config|stories)\.\w+$|^(setup|conf|noxfile)\.py$|^(gulp|grunt)file\.\w+$", re.I)
TEST_DIR = re.compile(r"^(__tests__|__mocks__|e2e|cypress|playwright|testdata)$|(^|[._-])[Tt]ests?([._-]|$)|[a-z]Tests?$")
ROOT_TEST_DIRS = frozenset("spec specs".split())  # deeper down "spec" is as often an API specification
TEST_NAME = re.compile(
    r"^(test_.*|tests?|conftest)\.\w+$|[._-](test|spec)s?\.\w+$|\.cy\.\w+$"
    r"|[a-z0-9](Tests?|Spec|IT)\.(cs|fs|vb|java|kt|scala|groovy|swift|php)$|[a-z0-9](Test|Spec)\.[jt]sx?$")
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
OPTIONS = r"(?:\s+-[\w-]+(?:[=\s][^\s;&|-]\S*)?)*?"  # one way to read each option: no backtracking blow-up
INTERPRETER = r"(?:py(?:thon[\d.]*)?|bash|sh|zsh|node)"
# What may stand between the start of a shell command and the program it runs.
PREFIX = (r"(?:^|[;&|(\n])[^\S\n]*(?:(?:\w+=\S*|if|then|else|while|until|do|!|npx|bunx|time|sudo|env"
          r"|nice(?:\s+-n\s*\S+)?|timeout\s+\S+|uv\s+run|poetry\s+run|pipenv\s+run|bundle\s+exec|(?:pnpm|yarn)\s+(?:exec|dlx)"
          r"|docker(?:\s+|-)compose\s+(?:run|exec)" + OPTIONS + r"\s+\S+|py(?:thon[\d.]*)?\s+-m)\s+)*")
CHECK_COMMAND = re.compile(
    PREFIX + r"(?:\S*/)?(?P<check>"
    r"pytest|py\.test|unittest|tox|nox|vitest|jest|mocha|playwright|cypress|rspec|phpunit|ctest"
    r"|ruff(?!\s+(?:format|clean|server|rule|config|linter|version|help|analyze))(?:\s+check)?"
    r"|mypy|pyright|flake8|pylint|eslint|tsc|biome(?!\s+(?:format|init|migrate|search|explain))(?:\s+(?:check|lint|ci))?"
    r"|shellcheck|rubocop|golangci-lint"
    r"|pre-commit(?!\s+(?:install|uninstall|autoupdate|clean|gc|init-templatedir|migrate-config|sample-config|try-repo))(?:\s+run)?"
    r"|(?:npm|pnpm|yarn|bun)" + OPTIONS + r"(?:\s+workspace\s+\S+)?\s+(?:run\s+)?"
    r"(?:test|lint|build|check|typecheck|jest|vitest|eslint|tsc)\S*"
    r"|dotnet\s+(?:test|build)|go\s+(?:test|build|vet)|cargo\s+(?:test|build|check|clippy|nextest)"
    r"|swift\s+(?:test|build)|deno\s+(?:test|lint|check)|(?:php\s+)?artisan\s+test"
    r"|(?:mvn|mvnw|gradle|gradlew)\s[^;&|\n]*\b(?:test|build|verify|check|install|package)"
    r"|(?:make|rake|mix|just|rails)" + OPTIONS + r"\s+(?:test|check|lint|build)"
    r"|gh\s+(?:run\s+(?:watch|view)|pr\s+checks)"
    r"|" + INTERPRETER + r"\s+\S*(?<![A-Za-z])tests?(?![A-Za-z])\S*"  # a script in a test directory, or a test file
    # a script with --check (records_lesson takes out `lessons.py add ... --check K`)
    r"|" + INTERPRETER + r"\s+\S+\s[^;&|\n]*--(?:check|validate)"
    r")(?=$|[\s;&|)])")
# lessons.py (or the `lessons` PATH shim that runs it) as a command with the subcommand itself: not a word passed to
# "search", echo or grep, not --help.
LESSON_COMMAND = re.compile(
    PREFIX + r"(?:(?:\S*/)?py(?:thon[\d.]*)?(?:\s+-\S+)*\s+)?(?:\"[^\"\n]*lessons\.py\"|'[^'\n]*lessons\.py'"
    r"|[^\s\"';&|]*lessons\.py|(?:[^\s\"';&|]*/)?lessons)"
    r"(?:\s+--file[=\s](?:\"[^\"]*\"|'[^']*'|\S+))?\s+(?:add|bump)\b(?![^;&|\n]*\s(?:--help|-h)(?:\s|$))")
CAUSE_COMMAND = re.compile(  # `lessons.py cause <note>` run as a command, as LESSON_COMMAND does for add and bump
    PREFIX + r"(?:(?:\S*/)?py(?:thon[\d.]*)?(?:\s+-\S+)*\s+)?(?:\"[^\"\n]*lessons(?:\.py)?\"|'[^'\n]*lessons(?:\.py)?'"
    r"|[^\s\"';&|]*lessons(?:\.py)?)\s+cause\b(?![^;&|\n]*\s(?:--help|-h)(?:\s|$))")


def kind(path):
    """'test', 'source' or None (docs, config, lockfiles, generated or vendored files) for a repo-relative path."""
    *dirs, name = path.split("/")
    if any(part.lower() in IGNORED_DIRS for part in dirs) or dirs[:1] and dirs[0].lower() in ROOT_BUILD_DIRS:
        return None
    if any(TEST_DIR.search(part) for part in dirs) or dirs[:1] and dirs[0].lower() in ROOT_TEST_DIRS:
        return "test"  # whatever the extension: fixtures, shell and data-driven tests are test changes too
    if name.rpartition(".")[2].lower() not in CODE_EXTENSIONS or "." not in name:
        return None
    if GENERATED_NAME.search(name) or CONFIG_NAME.search(name):
        return None
    return "test" if TEST_NAME.search(name) else "source"


REDIRECT_FD = re.compile(r"\d*>&\d*|&>>?")  # 2>&1 and &> are not a background or a separator
SEPARATOR = re.compile(r"\|\||&&|\||&|;|\n")
NOT_A_RUN = re.compile(r"(?:^|\s)(?:--version|--help|-V|-h|--collect-only|--co)(?=\s|$)")
VARIABLE_ONLY = re.compile(r"(?:\$\{?\w+\}?)+")  # `bash ${test}`: names no check that a rerun could be matched by
CAUSE_NOTED = re.compile(r"^cause noted; rerun the failed command now\r?$", re.M)  # lessons.py cause's own line
SIMPLE_COMMAND = re.compile(r"(?:\\\n|[^;&|\n])*")  # up to its end, over line continuations
LESSON_CHARS = 2000  # of a command whose --check may be a lesson's text
SCAN_CHARS = 20000  # a longer command is read at its head and tail: the scan cost must not grow with hostile input


def bounded(command):
    return command if len(command) <= SCAN_CHARS else command[:SCAN_CHARS // 2] + "\n" + command[-SCAN_CHARS // 2:]


def decides_exit(text, end):
    """True when the exit status of the command's last step is the status of the check ending at `end`: nothing
    hides it behind a pipe, `||`, `;`, a background `&` or a later command, and it is not --version or --help."""
    rest = REDIRECT_FD.sub(" ", text[end:])
    separator = SEPARATOR.search(rest)
    if NOT_A_RUN.search(rest[:separator.start()] if separator else rest):
        return False
    if not separator or separator.group() == "&&":
        return True
    return separator.group() in (";", "\n") and not rest[separator.end():].strip()  # `pytest;` ends there; `&` never


def records_lesson(text):
    """True for `python3 lessons.py [--file F] add --mistake M ... --check K` (quoted words are '' here; the script may
    be a variable): its --check is the lesson's text, not a check that runs."""
    words = [word for word in SIMPLE_COMMAND.match(text).group().replace("\\\n", " ").split()[1:]]
    while words and words[0].startswith("-"):
        words.pop(0)  # interpreter options
    script = words.pop(0) if words else ""
    if not (script.endswith("lessons.py") or script == "''" or VARIABLE_ONLY.fullmatch(script)):
        return False
    if words[:1] == ["--file"]:
        words = words[2:]
    return words[:1] == ["add"] and any(word.split("=")[0] == "--mistake" for word in words)


def check_keys(command, decisive=False):
    """The checks a shell command runs, each named by tool and subcommand (or script path) without wrappers,
    directory, interpreter and flags, so the same check run with other flags or paths has the same name.
    decisive: only checks whose exit status decides the command's (see decides_exit)."""
    keys = set()
    text = QUOTED.sub("''", bounded(command))
    for match in CHECK_COMMAND.finditer(text):
        if decisive and not decides_exit(text, match.end()):
            continue
        if match.group("check").endswith("--check") and records_lesson(text[match.start("check"):][:LESSON_CHARS]):
            continue
        words = re.sub(r"^" + INTERPRETER + r"\s+", "", match.group("check")).split()
        if words[0] in PACKAGE_RUNNERS and "run" in words:
            words.remove("run")  # npm run test is npm test
        if words[0] == "pre-commit" and "run" in words:
            words.remove("run")
        if words == ["ruff"]:
            words.append("check")
        key = " ".join(w for w in words if not w.startswith("-") or w in ("--check", "--validate"))
        if not key:  # `node --test <file>`: only options after the interpreter; keep them with it
            key = " ".join(match.group("check").split())
        if not VARIABLE_ONLY.fullmatch(key):
            keys.add(key[:COMMAND_CHARS])
    return sorted(keys)


def is_check_command(command):
    """True when a shell command runs a test, build, lint, type check or CI check (quoted arguments are not read)."""
    return isinstance(command, str) and bool(check_keys(command))


# ARSENAL_PROFILE maps onto the per-check switches; an explicitly set switch always wins over its profile.
PROFILES = {
    "minimal": {"ARSENAL_GUARD_STOP": "off", "ARSENAL_GUARD_DEADCODE": "off",
                "ARSENAL_LESSON_GUARDS": "off"},  # the destructive-command gate and the subagent cost guard only
    "standard": {},
    "strict": {"ARSENAL_GUARD_DESTRUCTIVE": "deny"},  # a destructive command is denied even where a human approves
}


def setting(name):
    """The switch's explicit value, else what ARSENAL_PROFILE sets for it (unknown profile: standard), else ''."""
    value = os.environ.get(name, "").strip().lower()
    if value:
        return value
    return PROFILES.get(os.environ.get("ARSENAL_PROFILE", "").strip().lower(), {}).get(name, "")


def switched_off(name="ARSENAL_GUARD", value="off"):
    return setting(name) == value


def state_path(data):
    """The per-session event file, or None when nothing identifies the session."""
    if hook.session_id(data) or os.environ.get("HANDOFF_SNAPSHOT"):
        return hook.snapshot_path(data).with_suffix(".guard.jsonl")
    return None


def record(path, event, fresh=False):
    """Append one event line (O_APPEND, so parallel tool hooks cannot lose each other's lines); fresh restarts the file."""
    flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if fresh else os.O_APPEND) | getattr(os, "O_NOFOLLOW", 0)
    handle = os.open(path, flags, 0o600)
    try:
        os.write(handle, (json.dumps(event) + "\n").encode("utf-8"))
    finally:
        os.close(handle)


def load(path):
    """The recorded events, oldest first; a missing file or a damaged line reads as absent."""
    events = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return events
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def text_list(value):
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def git_fields(root, *args):
    """NUL-separated output fields of a git command run with -z (paths verbatim, never quoted); None on failure."""
    try:
        out = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=hook.GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    return [os.fsdecode(field) for field in out.stdout.split(b"\0") if field] if out.returncode == 0 else None


def edited_since(root, sha):
    """Tracked paths added or modified since the commit; a rename counts (as its new path) only when also edited."""
    fields = git_fields(root, "-c", "core.fileMode=false", "diff", "--name-status", "-M", "-z", sha)
    if fields is None:
        return None
    paths, fields = set(), iter(fields)
    for status in fields:
        path = next(fields, "")
        if status[:1] in "RC":
            path = next(fields, "")  # old path first, then the new one
        if status[:1] in "AM" or (status[:1] == "R" and status != "R100"):
            paths.add(path)
    return paths


def changed_paths(root, sha):
    """Paths added or edited since the commit (staged or not) plus untracked ones; None when git cannot say."""
    tracked = edited_since(root, sha) if sha \
        else git_fields(root, "ls-files", "--cached", "-z")  # no commit yet: every indexed file is new
    untracked = git_fields(root, "ls-files", "--others", "--exclude-standard", "-z")
    return None if tracked is None or untracked is None else set(tracked) | set(untracked)


def repo_root(data):
    root, is_repo = hook.workspace(hook.working_dir(data))
    return root if is_repo else None


def baseline():
    data = hook.hook_input()
    path, root = state_path(data), repo_root(data)
    if not path or not root or data.get("source") == "compact":  # the baseline must survive compaction
        return
    head = hook.git(root, "rev-parse", "--verify", "HEAD")
    sha = head[0] if head else ""
    dirty = changed_paths(root, sha)
    if dirty is not None:
        calls, started = guard_limits.usage(load(path)) if guard_limits else (0, 0)  # a resumed run keeps its count
        record(path, {"event": "baseline", "sha": sha, "dirty": sorted(dirty), "root": root, "time": int(time.time())},
               fresh=True)
        if calls:
            record(path, {"event": "run", "calls": calls, "time": started})


def pushes(command):
    """The `git push` operand keys in a command; none when the lesson guards are missing."""
    try:
        return guard_lessons.push_keys(bounded(command)) if guard_lessons else []
    except Exception:  # shell parsing must not break the tracker
        return []


def reads_kernel_log(command, error=None, response=None):
    """True when the call read the kernel log or a cgroup's OOM counters (oom-first); False without guard_oom.
    response: the hook input's tool_response, whose stdout and stderr show a read the kernel refused."""
    output = "\n".join(str(response.get(name) or "") for name in ("stderr", "stdout")) \
        if isinstance(response, dict) else ""
    return bool(guard_oom) and guard_oom.reads_kernel_log(bounded(command), error, output)


def red_checks(events):
    """Check and push keys that failed and neither passed nor got a cause note (`lessons.py cause`) since."""
    red = set()
    for event in events:
        kind_, key = event.get("event"), event.get("key")
        if kind_ == "fail":
            red |= set(text_list(event.get("checks")))
        elif kind_ == "pass":
            red -= set(text_list(event.get("checks")))
        elif kind_ == "push_fail" and isinstance(key, str):
            red.add(key)
        elif kind_ == "push_ok":
            red.discard(key)
        elif kind_ == "cause":
            red.clear()
    red.discard("")  # 1.38.0 recorded "" for `node --test <file>`; it matched every command that is not a push
    return red


def record_ci(path, data, command):
    """Record red CI output a gh command showed, and a rerun or dispatch that started (rerun-after-red, CI half)."""
    if not (guard_lessons and guard_ci_rerun and guard_ci_rerun.GH_WORD.search(command)):
        return
    failed = data.get("hook_event_name") == "PostToolUseFailure"
    response = data.get("tool_response")
    text = data.get("error") if failed else response.get("stdout") if isinstance(response, dict) else None
    for event in guard_ci_rerun.observe(command, text, guard_lessons.commands, not failed):
        record(path, {**event, "time": int(time.time())})


def record_commit_flow(path, data, command):
    """Record the commits, pushes, statuses and logs a call ran, failed or not, while the commit-then-push rule is on
    (a push in a later call is judged against them)."""
    if not (guard_lessons and guard_commit_push):
        return
    cwd = hook.working_dir(data)
    entry = next((entry for name, entry, _ in guard_lessons.rules(cwd) if name == "commit-then-push"), None)
    if entry:
        agent = {"agent": data["agent_id"]} if data.get("agent_id") else {}  # one flow per agent and repository
        for event, repo in guard_commit_push.observed(bounded(command), entry.get("programs"), guard_lessons.commands, cwd):
            record(path, {"event": event, **({"cwd": repo} if repo else {}), **agent})


def remember_seen_times(data):
    """Keep the times the transcript showed while the unseen-time rule is on, so they stay seen after they leave the
    rule's window (guard_unseen_time.remember: one bounded chunk per call)."""
    if guard_lessons and guard_unseen_time and any(
            name == "unseen-time" for name, _, _ in guard_lessons.rules(hook.working_dir(data))):
        guard_unseen_time.remember(data.get("transcript_path"), data.get("agent_id"))


def track():
    if switched_off():
        return  # ARSENAL_GUARD=off records nothing either
    data = hook.hook_input()
    path = state_path(data)
    tool_input = data.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not path or not isinstance(command, str):
        return
    checks = check_keys(command)
    record_ci(path, data, command)
    remember_seen_times(data)
    if data.get("hook_event_name") == "PostToolUseFailure":
        if data.get("is_interrupt") is not True:
            error = str(data.get("error") or "")
            before = escalation_exit_prefix(command, error)
            record_commit_flow(path, data, command if before is None else before)  # what ran before the failing step
            if before is None:
                if CAUSE_NOTED.search(error) and CAUSE_COMMAND.search(bounded(command)):
                    record(path, {"event": "cause"})  # the note was accepted; a later step of the list failed
                if escalated_lesson(command, error):  # the repeat was saved, then a later step failed
                    note_lesson(path, data, command, error)
                record_failure(path, command, error, checks)
                return
            checks = check_keys(before)  # the lesson's exit 3 is no failure, and the steps after its `&&` never ran
            if checks:  # recorded before the lesson, so the lesson covers it
                record_failure(path, command, error, checks, ran=before)
            note_lesson(path, data, command, error)
        return
    if LESSON_COMMAND.search(bounded(command)):  # PostToolUse: the command exited 0
        response = data.get("tool_response")
        note_lesson(path, data, command, response.get("stdout") if isinstance(response, dict) else None)
    if CAUSE_COMMAND.search(bounded(command)):
        record(path, {"event": "cause"})
    if reads_kernel_log(command, response=data.get("tool_response")):
        record(path, {"event": "klog"})
    for key in pushes(command):
        record(path, {"event": "push_ok", "key": key})
    record_commit_flow(path, data, command)
    checks = check_keys(command, decisive=True)  # a pass hidden by `| tail` or `|| true` proves nothing
    if checks:
        record(path, {"event": "pass", "checks": checks})


def record_failure(path, command, error, checks, ran=None):
    """ran: the part of the command that ran, when a lesson step's exit 3 stopped it (its pushes are the failed ones)."""
    failure = {"event": "error", "command": shown(command, FAILED_COMMAND_CHARS),
               "error": shown(error, ERROR_CHARS), "checks": checks}
    if guard_oom and guard_oom.KILLED.match(error):  # oom-first compares the command as it ran
        failure.update(guard_oom.facts(bounded(command)))
    record(path, failure)
    if reads_kernel_log(command, error):  # a grep of the log that matched nothing exits 1
        record(path, {"event": "klog"})
    for key in pushes(command if ran is None else ran):  # not a "fail": no failed check at the Stop gate
        record(path, {"event": "push_fail", "key": key})
    if checks:
        record(path, {"event": "fail", "command": shown(command, COMMAND_CHARS), "checks": checks})


def escalated_lesson(command, error):
    """A failed command whose lesson step saved the repeat: it printed ESCALATE, or the command exited 3, which is
    taken as lessons.py's only exit 3 whatever the step's redirection or position (another step exiting 3 before an
    `&&` that skipped the lesson is the one case this misreads)."""
    return bool(LESSON_COMMAND.search(bounded(command))) and (
        bool(ESCALATE_LINE.search(error)) or bool(ESCALATED_EXIT.match(error)))


def escalation_exit_prefix(command, error):
    """When the command's exit 3 is the lesson step's own: the text before that step whose checks may have failed
    ("" after an `&&`, which ran only on success), else None. The step decides the exit status: it ends the command
    or only `&&` follows, which then never ran (see escalated_lesson for why its exit 3 is taken as its own)."""
    if not ESCALATED_EXIT.match(error):
        return None
    text = LINE_CONTINUATION.sub("  ", bounded(command))  # same offsets
    masked = QUOTED.sub(lambda quoted: "'" + "x" * (len(quoted.group()) - 2) + "'", text)
    for match in LESSON_COMMAND.finditer(text):
        after_and = masked[:match.start() + 1].rstrip().endswith("&&")
        if decides_exit(masked, match.end()):
            return "" if after_and else text[:match.start()]
    return None


def note_lesson(path, data, command, output):
    """Record a lesson for the Stop gate, then its evidence pair; `output` is what lessons.py printed, or None."""
    before = load(path)
    record(path, {"event": "lesson"})
    try:
        save_evidence(data, command, before, output)
    except OSError:  # the evidence file is optional; the gate's own state is already written
        pass


def secret_name(name):
    """True for an environment-style name that holds a credential (a short value of a key-ish name stays)."""
    lower = name.lower().rstrip("=")
    parts = lower.split("_")
    return any(word in lower for word in SECRET_WORDS + KEY_PAIRS) or any(part in KEY_PARTS for part in parts)


def redact(text):
    """The text with the values of command-line credentials masked (flags, headers, URLs, NAME=value)."""
    for pattern in CLI_SECRETS:
        text = pattern.sub(lambda match: match.group(1) + MASK if match.re is not CLI_SECRETS[-1]
                           or secret_name(match.group(1)) and len(match.group(2).strip("'\"")) >= 3
                           else match.group(0), text)
    return text


def shown(text, limit):
    """One line of at most `limit` characters with command-line credentials masked, or a placeholder when it still
    looks like it holds a secret. Redaction runs before the cut, so a clipped value cannot escape it."""
    text = redact(" ".join(bounded(text).split())[:limit + REDACT_MARGIN])[:limit]
    try:
        from ledger_store import find_secret  # imported here: `pre` runs before every tool call and never needs it
    except ImportError:
        return WITHHELD
    return WITHHELD if find_secret(text) else text


def evidence_path():
    return Path(os.environ.get("LESSONS_EVIDENCE_FILE") or Path.home() / ".agents" / "lessons-evidence.jsonl")


def save_evidence(data, command, events, output):
    """Append {lesson, ledger, lesson command, the failures since the previous lesson} to the local evidence file,
    the labelled pairs a failure-to-lesson matcher can later be trained and measured on. Nothing when no command
    failed since the previous lesson. Never inside the transcript or the ledger; LESSONS_EVIDENCE=off disables it."""
    if switched_off("LESSONS_EVIDENCE") or switched_off():
        return
    failures = []
    for event in events:
        if event.get("event") == "error":
            failures.append({"command": str(event.get("command", "")), "error": str(event.get("error", ""))})
        elif event.get("event") == "lesson":
            failures = []
    if not failures:
        return
    found = LESSON_ID.search(output) if isinstance(output, str) else None
    lesson = (found.group(1) or found.group(2)) if found else None
    named = LEDGER_IN_COMMAND.search(command)
    ledger = named.group(1).strip("\"'") if named else os.environ.get("LESSONS_FILE") or ".agents/lessons.md"
    cwd = hook.working_dir(data)
    entry = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "lesson": lesson,
             "ledger": "global" if lesson and lesson.startswith("G") else str(Path(cwd, ledger)),
             "lesson_command": shown(command, LESSON_COMMAND_CHARS), "failures": failures[-EVIDENCE_FAILURES:]}
    target = evidence_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.stat().st_size > EVIDENCE_MAX_BYTES:
        return
    record(target, entry)


def decide(decision, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": text}}))


def run_limit(data, cwd, count):
    """(limits file, why the run must stop, report write) for this session; ('', '', False) without a limits file.
    report write: the limit is reached and this call is the handoff or report write it still allows. count records
    the call."""
    limits_file = guard_limits.find(cwd) if guard_limits else ""
    if not limits_file:
        return "", "", False
    path = state_path(data)
    why, damaged = guard_limits.status(limits_file, load(path) if path else [], time.time())
    if why and guard_limits.is_report_write(data, limits_file, damaged):
        return limits_file, "", True
    if count and path and not why:
        record(path, {"event": "call", "time": int(time.time())})
    return limits_file, why, False


def pre():
    data = hook.hook_input()
    if switched_off():
        return
    cwd = hook.working_dir(data)
    limits_file, why, report_write = run_limit(data, cwd, count=True)
    if why:
        return decide("deny", f"arsenal run limit ({limits_file}): {why}. Start nothing new and make no further tool "
                              "calls: write the handoff or end report (Write or Edit of a .md file still works) and "
                              "end the turn. Only the operator lifts the limit, by editing or deleting that file.")
    tool_input = data.get("tool_input")
    if data.get("tool_name") in WRITE_TOOLS and not switched_off("ARSENAL_GUARD_SCOPE"):
        refusal = scope_refusal(data.get("tool_name"), tool_input, cwd, report_write)
        if refusal:
            return decide("deny", refusal)
    if data.get("tool_name") != "Bash" and guard_lessons and not switched_off("ARSENAL_LESSON_GUARDS"):
        refusal = outbound_refusal(data.get("tool_name"), tool_input, cwd, data.get("transcript_path"),
                                   data.get("agent_id"))
        if refusal:
            return decide("deny", refusal)
    if data.get("tool_name") in ("Agent", "Task") and not switched_off("ARSENAL_SUBAGENT_MODEL", "any"):
        refusal = model_refusal(tool_input)
        if refusal:  # judged after the denies so an ask never hides one; attended: the user may want the dearer model
            return decide("deny" if data.get("permission_mode") in UNATTENDED_MODES else "ask", refusal)
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if data.get("tool_name") != "Bash" or not isinstance(command, str):
        return
    if guard_lessons and not switched_off("ARSENAL_LESSON_GUARDS"):
        refusal = lesson_refusal(command, cwd, data)
        if refusal:
            return decide("deny", refusal)
    destructive_mode = setting("ARSENAL_GUARD_DESTRUCTIVE")
    if not guard_destructive or destructive_mode == "allow":
        return
    danger = guard_destructive.destructive(command, cwd)
    if not danger:
        return
    if destructive_mode == "deny":
        return decide("deny", f"arsenal guard: {danger}. Denied by the strict profile (ARSENAL_PROFILE=strict or "
                              "ARSENAL_GUARD_DESTRUCTIVE=deny); if it is really needed, ask the user to run it.")
    if data.get("permission_mode") in UNATTENDED_MODES:
        return decide("deny", f"arsenal guard: {danger}. Denied because nobody approves each call in this "
                              "permission mode; if it is really needed, park it for the user.")
    decide("ask", f"arsenal guard: {danger}.")


def model_refusal(tool_input):
    """Why an arsenal subagent call asks for a dearer model than its tier, or ''; imported only for Agent calls."""
    try:
        import guard_models
    except Exception:  # a missing helper costs only this check
        return ""
    return guard_models.refusal(tool_input, str(ROOT))


def scope_refusal(tool_name, tool_input, cwd, report_write=False):
    """Why a file write breaks the edit-scope lock, or ''; imported here so other tool calls do not pay for it."""
    try:
        import guard_scope
    except Exception:  # a missing helper costs only this check
        return ""
    return guard_scope.refusal(tool_name, tool_input, cwd, report_write)


def outbound_refusal(tool_name, tool_input, cwd, transcript=None, agent_id=None):
    """Why a non-Bash tool call is refused under an outbound rule (calendar, unseen-hash), timer-safety (a unit file
    write) or live-script (a write to a running script); the hit is logged. '' when it is not."""
    try:
        hit = guard_lessons.judge_outbound(tool_name, tool_input, cwd, transcript, agent_id)
    except Exception:  # this check must never stop a tool it cannot judge
        return ""
    return refusal_text(hit, cwd) if hit else ""


def lesson_refusal(command, cwd, data=None):
    """Why the command is refused under a lesson guard (the hit is logged), or ''."""
    def session():
        path = state_path(data) if data else None
        events = load(path) if path else []
        return {"red": red_checks(events), "keys": set(check_keys(command)), "events": events,
                "check_keys": check_keys}
    try:
        hook_data = data or {}
        hit = guard_lessons.judge(command, cwd, session, is_check_command, hook_data.get("transcript_path"),
                                  hook_data.get("agent_id"))
    except ImportError as error:  # the secret rule's helper is missing: a broken install must not pass the command
        return f"arsenal lesson guards cannot judge this command ({error}); reinstall the plugin."
    return refusal_text(hit, cwd) if hit else ""


def refusal_text(hit, cwd):
    """The refusal line for a lesson-guard hit; the hit is logged (never the command or the text)."""
    note = ""
    try:
        import guard_hits  # imported here: only a refused call needs it
        guard_hits.append(hit.lesson, hit.rule, cwd)
    except Exception as error:  # the log is a report (no home directory, unwritable file); the refusal stands
        note = f" (hit not logged: {error})"
    why = hit.reason.replace("{lessons}", str(LESSONS))
    return f"arsenal lesson guard {hit.lesson or hit.rule} ({hit.rule}): {why}{note}"


def session_base(root, events):
    """The baseline event when the working tree's diff since it is this session's own work, else None."""
    base = next((event for event in events if event.get("event") == "baseline"), None)
    sha = base.get("sha") if base else None
    if not isinstance(sha, str) or base.get("root") != root or foreign_history(root, sha, base.get("time")):
        return None  # another working tree, or commits this session did not make: the diff would name their files
    return base


def untested_sources(root, events, base):
    """Source files changed since the baseline, not yet asked about, when no test file changed with them."""
    if base is None:
        return []
    changed = changed_paths(root, base["sha"])
    if changed is None:
        return []
    changed -= set(text_list(base.get("dirty")))
    kinds = {path: kind(path) for path in changed}
    if "test" in kinds.values():
        return []
    asked = {path for event in events if event.get("event") == "asked" for path in text_list(event.get("files"))}
    return sorted(path for path, value in kinds.items() if value == "source" and path not in asked)


def foreign_history(root, sha, started):
    """True when HEAD does not descend from the baseline, or a commit since then predates the session."""
    if not sha:
        return False
    if hook.git(root, "merge-base", "--is-ancestor", sha, "HEAD") is None:
        return True
    stamps = hook.git(root, "log", "--format=%ct", f"{sha}..HEAD")
    return stamps is None or not isinstance(started, int) or any(not s.isdigit() or int(s) < started for s in stamps)


def dead_findings(root, events, base):
    """Dead code in this session's changes (files dirty at the baseline excluded), not yet asked about, described."""
    if base is None or switched_off("ARSENAL_GUARD_DEADCODE"):
        return []
    try:  # imported here, not at the top: pre runs before every tool call, and a missing skill costs only this check
        import dead_code
        found = dead_code.findings(root, base["sha"], ignore=set(text_list(base.get("dirty"))),
                                   is_source=lambda path: kind(path) == "source", git_timeout=hook.GIT_TIMEOUT)
        asked = {item for event in events if event.get("event") == "asked" for item in text_list(event.get("dead"))}
        return [(dead_code.key(finding), dead_code.describe(finding)) for finding in found
                if dead_code.key(finding) not in asked]
    except Exception:  # the detector failing must not take the test and lesson gates down with it
        return []


def open_failures(events):
    """Failed check commands whose check did not pass again, with no lesson recorded and no question asked since."""
    failed = []  # (command, the checks it ran that have not passed since)
    for event in events:
        if event.get("event") == "fail":
            failed.append((str(event.get("command", "")), set(text_list(event.get("checks")))))
        elif event.get("event") == "pass":
            green = set(text_list(event.get("checks")))
            failed = [(command, red - green) for command, red in failed if not red or red - green]
        elif event.get("event") == "lesson" or (event.get("event") == "asked" and event.get("failures")):
            failed = []
    return [command for command, _ in failed]


def reason(files, failed, dead=()):
    parts = []
    if files:
        more = f" (+{len(files) - MAX_NAMED} more)" if len(files) > MAX_NAMED else ""
        parts.append(f"source changed this session with no test change: {', '.join(files[:MAX_NAMED])}{more}. "
                     "Add or update a test and run it, or tell the user in one sentence why no test applies.")
    if failed:
        parts.append(f"{len(failed)} test/build/lint command(s) failed this session (last: {failed[-1]}), did not pass "
                     "again, and no lesson was recorded. If a verified mistake of your own caused it, record it with the "
                     f"lessons-learned skill: python3 \"{LESSONS}\" add --tags a,b --mistake \"...\" --cause \"...\" "
                     "--rule \"...\" --check \"...\"; otherwise say nothing was learned.")
    if dead:
        more = f" (+{len(dead) - MAX_NAMED} more)" if len(dead) > MAX_NAMED else ""
        parts.append(f"dead code in this session's changes: {', '.join(text for _, text in dead[:MAX_NAMED])}"
                     f"{more}. Remove it, or tell the user in one sentence why it stays.")
    return "arsenal guard (asked once): " + " Also: ".join(parts) + " Then stop again."


def stop():
    data = hook.hook_input()
    path = state_path(data)
    if not path or data.get("stop_hook_active") is True or switched_off() or switched_off("ARSENAL_GUARD_STOP"):
        return
    if run_limit(data, hook.working_dir(data), count=False)[1]:
        return  # the run was told to stop: asking for more work now would contradict the limit
    root = repo_root(data)
    if not root:
        return
    events = load(path)
    base = session_base(root, events)
    files, failed, dead = untested_sources(root, events, base), open_failures(events), dead_findings(root, events, base)
    if not files and not failed and not dead:
        return
    record(path, {"event": "asked", "files": files, "failures": bool(failed),  # before printing: never ask twice
                  "dead": [key for key, _ in dead]})
    print(json.dumps({"decision": "block", "reason": reason(files, failed, dead)}))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        {"baseline": baseline, "track": track, "pre": pre, "stop": stop}.get(cmd, lambda: None)()
    except Exception:  # a hook must never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
