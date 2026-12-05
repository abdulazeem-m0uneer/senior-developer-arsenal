#!/usr/bin/env python3
"""A test or end-to-end run outside a machine-wide slot wrapper, for guard_lessons' opt-in `slot-required` rule.

Usage: text = guard_slot_required.problem(command, entry, cwd)  # None, or the refusal text
       text = guard_slot_required.entry_problem(entry)         # None, or what is wrong with a registry entry
Machines that run many agents queue heavy runs through one wrapper (a slot) so they do not starve each other. The entry
names it: "wrappers" (program names), and what counts as a run: "scripts" (package script names; "name:*" also takes
name:anything), "runners" (script paths such as tools/e2e/run.mjs). "wrappers" is required (an entry without it is
reported and skipped); "wrappers", "scripts", "runners", "cap" and "env" belong to this rule only.
A run is vitest (alone it watches; `list` and --help, -h, --version, -v are not runs), jest, `playwright test`,
turbo run/turbo with a task named in "scripts", `pnpm|npm|yarn|bun [options] [run] <script>` with such a script, or a
"runners" script run by node, bun, tsx, sh or directly; also through npx, pnpm exec/dlx, yarn, bunx, corepack,
`fnm exec`, `mise exec` and node PATH/vitest.mjs; `npm t` and `npm tst` are npm test. A package script with --help or -h
last only prints and passes.
Only the program of a simple command is judged, so quotes, here-documents, commit messages, grep and echo pass; sh -c,
eval, env, timeout, nice, nohup, $( ) and <( ) are looked into.
It passes when: the same simple command runs it behind a wrapper (anything behind the wrapper, a `bash -c` script
too; an earlier command of the line does not count); the hook's own environment has one of "env" set non-empty (an
assignment inside the command never counts); exactly one test file runs behind a "cap" program
(`cap-run 3G -- [pnpm [-C dir] exec | npx | path/]vitest run FILE.test.ts`, options -t TEXT, --testNamePattern,
--reporter, --config, --root, --coverage=false, --no-coverage, --passWithNoTests only); the run's working directory
(the hook's, or the last cd of the line, or -C/--dir/--root) is under a "scratch" folder; or, when "paths" is given,
no place of the run (the hook's cwd, any cd of the line, -C/--dir/--root, the runner path) is under one of them.
A script or runner given by a variable is unknown and passes. A line over MAX_CHARS (without here-documents) passes.
Standard library only, string work only; never raises.
"""
import os
import posixpath
import re
from collections import namedtuple

import guard_destructive as shell
import guard_outer_timeout as outer

MAX_CHARS = 8192
MAX_DEPTH = 4  # sh -c inside sh -c, npx inside npx
MAX_WORDS_CHARS = 120
MAX_ITEMS = 50
BASE = r"[A-Za-z0-9_.+-]{1,64}"
ITEM = {"wrappers": BASE, "cap": BASE, "env": r"[A-Za-z_][A-Za-z0-9_]{0,63}",
        "scripts": r"[\w.@/+-]{1,64}(?::[\w.@/+-]{1,64})*(?::\*)?", "runners": r"[\w.@/+-]{1,200}",
        "paths": r"/[^\s\x00-\x1f\x7f]{0,200}", "scratch": r"/[^\s\x00-\x1f\x7f]{0,200}"}
SLOT_ENTRY_KEYS = frozenset(ITEM) | {"rule", "lesson", "reason", "enabled", "min_version", "hint"}
SLOT_ONLY = frozenset(("wrappers", "scripts", "runners", "cap", "env"))  # keys no other rule takes
EXTRA_WRAPPERS = frozenset(outer.WRAPPERS) - frozenset(shell.WRAPPERS)  # setsid, taskset, chrt, watch: skip their options
NO_RUN = frozenset(("--help", "-h", "--version", "-v"))
TOOLS = {"vitest": "vitest", "vitest.mjs": "vitest", "jest": "jest", "jest.js": "jest", "playwright": "playwright",
         "turbo": "turbo"}
VITEST_VALUES = frozenset("-c --config -r --root --dir --reporter --outputFile --project --mode -t --testNamePattern "
                          "--environment --pool --shard --workspace --exclude".split())
TURBO_VALUES = frozenset("--filter -F --concurrency --cache-dir --cwd --output-logs --log-order --env-mode "
                         "--token --team --api".split())
TURBO_OTHER = frozenset("prune gen generate login logout link unlink daemon telemetry info bin ls query boundaries "
                        "devtools scan docs".split())
MANAGERS = {"pnpm": frozenset(("-C", "--dir", "--filter", "-F", "--prefix")),
            "npm": frozenset(("--prefix", "-w", "--workspace", "-C")),
            "yarn": frozenset(("--cwd",)), "bun": frozenset(("--cwd", "--filter"))}
NPX_VALUES = frozenset(("-p", "--package", "--prefix", "-c", "--call"))
NODE_VALUES = frozenset(("-r", "--require", "--import", "--loader", "--experimental-loader", "-C", "--conditions",
                         "--env-file"))
NODE_NO_SCRIPT = frozenset(("-e", "-p", "-c", "--eval", "--print", "--check"))
INTERPRETERS = frozenset(("node", "tsx")) | shell.SHELLS
EXEC_WORDS = frozenset(("exec", "dlx", "x"))
NPM_TEST = frozenset(("t", "tst", "test"))  # npm test and its aliases
VERSION_MANAGERS = frozenset(("fnm", "mise"))  # `fnm exec [options] CMD`, `mise exec [tools] -- CMD`
CAP_SIZE = re.compile(r"[\d.]+[A-Za-z%]*")
CAP_VALUES = frozenset(("-t", "--testNamePattern", "--reporter", "--config", "--root"))
CAP_FLAGS = frozenset(("--no-coverage", "--coverage=false", "--passWithNoTests"))
TEST_FILE = re.compile(r"[^*?\[\]{}$`]*\.(?:test|spec)\.[A-Za-z0-9]+")
CONTROL = re.compile(r"[\x00-\x1f\x7f]")
GLUED = re.compile(r"\)[^\s;&|()<>'\"]+")  # $(...)/vitest.mjs: the text glued to a ) belongs to a word, not a command
Found = namedtuple("Found", "dirs files", defaults=((), ()))


def entry_problem(entry):
    """What is wrong with a slot-required registry entry (the text names the key), else None."""
    unknown = sorted(set(entry) - SLOT_ENTRY_KEYS)
    if unknown:
        return f"unknown keys {unknown} for slot-required"
    if not entry.get("wrappers"):
        return "wrappers is required for slot-required: without a slot wrapper the rule never fires"
    for key, pattern in ITEM.items():
        value = entry.get(key, [])
        if not (isinstance(value, list) and len(value) <= MAX_ITEMS
                and all(isinstance(item, str) and re.fullmatch(pattern, item, re.ASCII) for item in value)):
            return f"{key} must be a list of at most {MAX_ITEMS} valid {key} values for slot-required"
    if "hint" in entry and not outer.valid_hint(entry["hint"]):
        return "hint is one line of text (200 characters at most), for slot-required"
    return None


def base(word):
    return word.rpartition("/")[2]


def tool_of(word):
    """vitest, jest, playwright or turbo for a program word (a path, a .mjs entry, a name@version), else None."""
    name = base(word)
    return TOOLS.get(name[:name.find("@", 1)] if "@" in name[1:] else name)


def strip_redirects(args):
    """The words without redirections and their targets."""
    kept, index = [], 0
    while index < len(args):
        word = args[index]
        if word and set(word) <= shell.REDIRECTION:
            index += 2
        elif word.isdigit() and index + 1 < len(args) and args[index + 1] and set(args[index + 1]) <= shell.REDIRECTION:
            index += 3
        else:
            kept.append(word)
            index += 1
    return kept


def peel(argv):
    """argv from its program (assignments, redirections and wrappers such as env, timeout, nice, taskset skipped)."""
    head = [word for word in argv[:6] if not shell.ASSIGNMENT.match(word)]
    if head[:1] == ["command"] and head[1:2] in (["-v"], ["-V"]):
        return []  # a lookup, nothing runs
    for _ in range(MAX_DEPTH * 4):
        name, rest = shell.program(argv)
        if not name:
            return []
        argv = argv[len(argv) - len(rest) - 1:]
        if name not in EXTRA_WRAPPERS:
            return argv
        argv = outer.wrapper_rest(name, rest)
    return []


def closing(text, index):
    """The index of the ) that ends a $( whose body starts at index (quotes and parentheses inside read), else None."""
    depth, quote = 1, ""
    while index < len(text):
        char = text[index]
        if char == "\\" and quote != "'":
            index += 1
        elif quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char in "()":
            depth += 1 if char == "(" else -1
            if depth == 0:
                return index
        index += 1
    return None


def quoted_substitutions(text):
    """(text with each $( ) inside double quotes replaced by 0, the bodies of those): the shell reads the quotes inside
    a substitution on their own, shlex does not, so each body is read as a script of its own."""
    kept, bodies, index, quote, open_one = [], [], 0, "", False
    while index < len(text):
        char = text[index]
        end = closing(text, index + 2) if quote == '"' and not open_one and text.startswith("$(", index) else None
        open_one = open_one or (quote == '"' and end is None and text.startswith("$(", index))  # one scan, not one per $(
        if end is not None:
            bodies.append(text[index + 2:end])
            kept.append("0")
            index = end + 1
            continue
        if char == "\\" and quote != "'":
            kept.append(text[index:index + 2])
            index += 2
            continue
        quote = "" if char == quote else (char if not quote and char in "'\"" else quote)
        kept.append(char)
        index += 1
    return "".join(kept), bodies


def split_substitutions(argv):
    """The words of one command split at its process substitutions (<( and >( ): each part is a command."""
    parts, part = [], []
    for word in argv:
        if re.fullmatch(r"[<>]+\(", word):
            parts.append(part)
            part = []
        else:
            part.append(word)
    return parts + [part]


def operand(args, index, takes, dirs):
    """(first operand at or after index, the index after it); options are skipped and the values of the directory
    options (-C, --dir, --prefix, --cwd, --root) added to dirs."""
    while index < len(args):
        word = args[index]
        if word.startswith("-") and word != "-":
            option, equals, value = word.partition("=")
            if option in ("-C", "--dir", "--prefix", "--cwd", "--root"):
                dirs.append(value if equals else (args[index + 1] if index + 1 < len(args) else None))
            index += 1 if equals or option not in takes else 2
        else:
            return word, index + 1
    return None, index


def option_values(args, names):
    """The values of options such as `--root x` and `--root=x`."""
    found = []
    for index, word in enumerate(args):
        option, equals, value = word.partition("=")
        if option in names:
            found.append(value if equals else (args[index + 1] if index + 1 < len(args) else None))
    return found


def single_file_vitest(argv, cur):
    """Whether argv is `[pnpm [-C dir] exec | npx | path/]vitest run FILE` with the allowed options and one test file."""
    index = 0
    if argv[:1] and base(argv[0]) == "npx":
        index = 1
    elif argv[:1] and base(argv[0]) == "pnpm":
        index = 3 if argv[1:2] == ["-C"] else 1
        if argv[index:index + 1] != ["exec"]:
            return False
        index += 1
    if not (index + 1 < len(argv) and base(argv[index]) == "vitest" and argv[index + 1] == "run"):
        return False
    rest, files, index = argv[index + 2:], [], 0
    while index < len(rest):
        word = rest[index]
        option, equals, _ = word.partition("=")
        if word in CAP_VALUES and index + 1 < len(rest):
            index += 2
        elif equals and option in CAP_VALUES - {"-t"}:
            index += 1
        elif word in CAP_FLAGS:
            index += 1
        elif word.startswith("-"):
            return False
        else:
            files.append(word)
            index += 1
    return (len(files) == 1 and TEST_FILE.fullmatch(files[0]) is not None
            and not os.path.isdir(posixpath.join(cur or "", files[0])))


class Walker:
    """Reads one command line in order, noting the runs outside a slot with the places they run in."""

    def __init__(self, entry, cwd):
        scripts = entry.get("scripts") or ()
        self.wrappers, self.cap = frozenset(entry["wrappers"]), frozenset(entry.get("cap") or ())
        self.exact = frozenset(name for name in scripts if not name.endswith(":*"))
        self.prefixes = tuple(name[:-1] for name in scripts if name.endswith(":*"))  # "e2e:"
        self.runners, self.paths = tuple(entry.get("runners") or ()), tuple(entry.get("paths") or ())
        self.scratch = tuple(entry.get("scratch") or ())
        self.cwd = posixpath.normpath(cwd) if isinstance(cwd, str) and cwd.startswith("/") else None
        self.cur, self.cds, self.pending = self.cwd, set(), []

    def resolve(self, path):
        """The absolute folder or file path a word names from the current directory; None when unknown."""
        if not path or re.search(r"[$`~*?\[]", path):
            return None
        if path.startswith("/"):
            return posixpath.normpath(path)
        return posixpath.normpath(posixpath.join(self.cur, path)) if self.cur else None

    def script(self, text, depth):
        saved = self.cur
        text, bodies = quoted_substitutions(shell.split_heredocs(text)[0])
        for argv, *_ in shell.command_runs(GLUED.sub(")", text)):
            for part in split_substitutions(argv):
                self.walk(part, depth)
        for body in bodies if depth < MAX_DEPTH else ():
            self.script(body, depth + 1)
        if depth:
            self.cur = saved  # a cd inside sh -c stays in it

    def chdir(self, args):
        words = [word for word in args if word not in ("-L", "-P", "--")]
        self.cur = self.resolve(words[0]) if words else None
        if self.cur:
            self.cds.add(self.cur)

    def walk(self, argv, depth):
        argv = peel(argv)
        if not argv or depth > MAX_DEPTH:
            return
        word, args = argv[0], strip_redirects(argv[1:])
        name = base(word)
        script = outer.shell_script(name, args)
        if name == "cd":
            self.chdir(args)
        elif name in self.wrappers:
            return
        elif script:
            self.script(script, depth + 1)
        elif name in self.cap:
            if "--" in args:
                inner = args[args.index("--") + 1:]
                if single_file_vitest(inner, self.cur):
                    return
            else:
                inner = list(args)
                while inner and (inner[0].startswith("-") or CAP_SIZE.fullmatch(inner[0])):
                    inner = inner[1:]  # the cap's own options and size
            self.walk(inner, depth + 1)
        else:
            found = self.classify(word, args, depth)
            if found is not None:
                dirs = [self.resolve(path) for path in found.dirs]
                run_dir = next((path for path in reversed(dirs) if path), self.cur)
                places = [path for path in dirs + [self.resolve(path) for path in found.files] if path]
                self.pending.append((CONTROL.sub("", " ".join(argv))[:MAX_WORDS_CHARS], run_dir, places))

    def script_named(self, name):
        return name in self.exact or name.startswith(self.prefixes)

    def runner(self, word):
        """Found for a word that is a runner script path (a suffix on a word boundary), else None."""
        full = self.resolve(word) or word
        hit = any(full == path or full.endswith("/" + path) for path in self.runners)
        return Found(files=(word,)) if hit else None

    def classify(self, word, args, depth):
        """Found (the places a run is in) when the program word and its arguments start a run, else None."""
        name, tool = base(word), tool_of(word)
        if tool:
            return self.judge_tool(tool, args)
        if name == "corepack" and args and depth <= MAX_DEPTH:  # corepack pnpm test
            return self.classify(args[0], args[1:], depth + 1)
        if name in VERSION_MANAGERS and args[:1] == ["exec"] and depth <= MAX_DEPTH:
            rest = args[1:]
            rest = rest[rest.index("--") + 1:] if "--" in rest else [word for word in rest if not word.startswith("-")]
            return self.classify(rest[0], rest[1:], depth + 1) if rest else None
        if name in ("npx", "bunx", "pnpx") and depth <= MAX_DEPTH:
            dirs = []
            first, index = operand(args, 0, NPX_VALUES, dirs)
            found = self.classify(first, args[index:], depth + 1) if first else None
            return found._replace(dirs=found.dirs + tuple(dirs)) if found else None
        if name in MANAGERS:
            return self.package(name, args, depth)
        if name in INTERPRETERS:
            return self.interpreter(args)
        return self.runner(word)

    def package(self, name, args, depth):
        takes, dirs = MANAGERS[name], []
        first, index = operand(args, 0, takes, dirs)
        found = None
        if first in EXEC_WORDS:
            first, index = operand(args, index, takes, dirs)
            found = self.classify(first, args[index:], depth + 1) if first and depth <= MAX_DEPTH else None
        else:
            if first in ("run", "run-script"):
                first, index = operand(args, index, takes, dirs)
            elif name == "npm" and first in NPM_TEST:
                first = "test"
            if first and args[-1:] and args[-1] in ("--help", "-h") and not tool_of(first):
                return None  # a package script's help only prints
            elif name == "yarn" and first == "workspace":
                _, index = operand(args, index, takes, dirs)
                first, index = operand(args, index, takes, dirs)
            if first and tool_of(first):
                found = self.judge_tool(tool_of(first), args[index:])
            elif first and self.script_named(first):
                found = Found()
            elif first and name == "bun":
                found = self.runner(first)
        return found._replace(dirs=found.dirs + tuple(dirs)) if found else None

    def interpreter(self, args):
        index = 0
        while index < len(args) and args[index].startswith("-"):
            if args[index] in NODE_NO_SCRIPT:
                return None
            index += 2 if args[index] in NODE_VALUES else 1
        if index >= len(args):
            return None
        if tool_of(args[index]):
            return self.judge_tool(tool_of(args[index]), args[index + 1:])
        return self.runner(args[index])

    def judge_tool(self, tool, args):
        if tool == "vitest":
            index, dirs = 0, tuple(option_values(args, ("--root", "-r", "--dir")))
            while index < len(args) and args[index].startswith("-"):
                index += 2 if args[index] in VITEST_VALUES else 1
            if NO_RUN & set(args) or args[index:index + 1] in (["list"], ["init"]):
                return None
            return Found(dirs=dirs)
        if tool == "jest":
            return None if NO_RUN & set(args) or "--listTests" in args else Found()
        if tool == "playwright":
            first = next((arg for arg in args if not arg.startswith("-")), None)
            return Found() if first == "test" and not {"--list", "--help", "-h"} & set(args) else None
        tasks, index = [], 0
        while index < len(args) and args[index] != "--":
            if args[index].startswith("-"):
                index += 2 if args[index] in TURBO_VALUES else 1
            else:
                tasks.append(args[index])
                index += 1
        tasks = tasks[1:] if tasks[:1] == ["run"] else ([] if tasks[:1] and tasks[0] in TURBO_OTHER else tasks)
        return Found() if any(self.script_named(task.rpartition("#")[2]) for task in tasks) else None

    @staticmethod
    def under(place, folders):
        return any((place + "/").startswith(folder.rstrip("/") + "/") for folder in folders)

    def refused(self):
        """The words of the first run in no allowed place, else None."""
        in_line = any(self.under(place, self.paths) for place in [self.cwd, *self.cds] if place)  # the cwd, any cd
        for words, run_dir, places in self.pending:
            if run_dir and self.under(run_dir, self.scratch):
                continue
            if self.paths and not in_line and not any(self.under(place, self.paths) for place in places):
                continue
            return words
        return None


def problem(command, entry, cwd):
    """The refusal text for a run outside a slot wrapper, else None; None also on any error."""
    try:
        if not entry.get("wrappers") or not isinstance(command, str) or any(os.environ.get(n) for n in entry.get("env") or ()):
            return None
        command = shell.split_heredocs(command)[0]
        keys = {"vitest", "jest", "playwright", "turbo"} | {s.partition(":")[0] for s in entry.get("scripts") or ()}
        keys |= {base(path) for path in entry.get("runners") or ()}
        npm_alias = "test" in keys and re.search(r"\bnpm\b.*\bts?t?\b", command, re.S)  # npm t, npm tst
        if len(command) > MAX_CHARS or not (npm_alias or any(key in command for key in keys)):
            return None
        walker = Walker(entry, cwd)
        walker.script(command, 0)
        words = walker.refused()
        if words is None:
            return None
        hint = entry.get("hint")
        return (f"`{words}` starts a test or end-to-end run outside the machine-wide slot: run it through the slot "
                f"wrapper `{entry['wrappers'][0]}`." + (f" {hint}" if hint else ""))
    except Exception:  # this rule must never stop a command it cannot judge
        return None
