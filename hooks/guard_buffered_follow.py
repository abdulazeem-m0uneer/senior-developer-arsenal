#!/usr/bin/env python3
"""A pipe stage that holds its output back behind a source that never ends, for guard_lessons' opt-in
`buffered-follow` rule.

Usage: text = guard_buffered_follow.problem(command, monitor=False)  # None, or the refusal text
Never raises: any error passes the command.
A program that writes to a pipe usually waits for a full block (4 KB or more) before it writes. Behind `tail -f` that
hides each new line until later lines fill the block, so a watcher misses the event it waits for. Judged: every stage
after a source that never ends (tail -f/-F, journalctl -f, inotifywait -m, dmesg -w, docker or kubectl logs -f) and,
in a Monitor only (monitor=True), after the `done` of an endless loop (`while true`, or a while or until loop with a
sleep and no count or read in its test). A Bash source under `timeout` or `tail --pid` passes: the pipe is flushed when the source ends. awk, cut, tr and the like are judged by what they resolve to: mawk buffers its
input (fflush and stdbuf do not help, `-W interactive` does), and stdbuf has no effect on Rust coreutils.
Not seen: a script file or an unknown program as a stage, a source inside $(...), a pipe built in a variable and a
source or stage inside a group (`{ tail -f x; } | cut`, `tail -f x | (cut)`).
Standard library only; at most one PATH lookup per stage.
"""
import os
import re
import shutil

import guard_destructive as shell

MAX_CHARS = 20000
EXPANSION = re.compile(r"\$\(\([^()'\"]*\)\)|\$\([^()'\"]*\)")  # $((n+1)) and $(cmd): one word of the command around it
BLOCK_TOOLS = frozenset("cut nl fold rev uniq expand unexpand pr colrm od".split())
NEEDS_ALL_INPUT = frozenset("sort tac wc column shuf fmt".split())
LOOPS = frozenset("while until".split())
BLOCKS = LOOPS | {"for", "select"}
SED_QUIT = re.compile(r"(?:^|[;{}/\s\dI])[qQ]\d*(?=[;}\s]|$)")  # sed 5q, /x/q, {p;q}: it ends there
BOUNDED_TESTS = frozenset("read -lt -le -gt -ge".split())
ENDLESS_TESTS = frozenset(("true", ":", "1"))
LEADING = frozenset("do then else elif if ! { ( time".split())
COMMENT = re.compile(r"(?:^|\s)#")
VALUE_OPTIONS = frozenset("-n --namespace --context --kubeconfig -f --file -p --project-name -H --host".split())
STDBUF_LINE = re.compile(r"(?:^| )stdbuf (?:.*? )?(?:-o ?[L0]|--output=[L0])(?: |$)")
REASON = ("`{stage}` holds its output back on a pipe, so the lines of a source that never ends arrive late or not at "
          "all. Every stage must write each line at once, so use in every stage: grep --line-buffered, sed -u, mawk -W "
          "interactive (gawk with fflush()), jq --unbuffered, python3 -u; cut a line with sed -u "
          "'s/^\\(.\\{260\\}\\).*/\\1/'. stdbuf does not help mawk or Rust coreutils (cut, head).")


def installed(name):
    """The real path of the program a bare name runs ('' when it is not on PATH)."""
    found = shutil.which(name)
    return os.path.realpath(found) if found else ""


def is_rust(name):
    """A Rust coreutils tool: it ignores stdbuf."""
    path = installed(name)
    return "/cargo/" in path or "uutils" in path


def has_flag(args, letter, *long_names):
    """A single-letter option (alone or in a cluster such as -nu) or one of the long names."""
    return any(arg in long_names or arg.split("=")[0] in long_names
               or (re.match(r"^-[A-Za-z0-9]+$", arg) and letter and letter in arg[1:]) for arg in args)


def ends_after_one(args):
    """head -1, -n1, -n 1, --lines=1: it prints its only line and ends."""
    return bool(re.search(r"(?:^| )(?:-1|-n ?1|--lines[= ]1)(?= |$)", " ".join(args)))


def awk_is_mawk(name):
    return (os.path.basename(installed("awk")) if name == "awk" else name) == "mawk"


def awk_holds(name, args, line_buffered):
    real = os.path.basename(installed("awk")) if name == "awk" else name
    text = " ".join(args)
    if real == "busybox":
        return False
    if real == "mawk":
        return not re.search(r"(?:^| )-W ?i", text)
    return not (line_buffered or "fflush" in text)


def holds(name, args, prefix):
    """Whether this stage keeps its output back until a block is full or the input ends."""
    line_buffered = bool(STDBUF_LINE.search(" ".join(prefix)))
    text = " ".join(args)
    if name in NEEDS_ALL_INPUT:
        return True
    if name == "tail":  # not a source here: it reads the pipe to its end
        return True
    if name in BLOCK_TOOLS:
        return is_rust(name) or not line_buffered
    if name == "tr":
        return not is_rust(name) and not line_buffered
    if name == "head":
        return is_rust(name) or not line_buffered
    if name in ("awk", "gawk", "mawk", "nawk"):
        return awk_holds(name, args, line_buffered)
    if name == "sed":
        options = [arg for arg in args if arg.startswith("-")]
        return not (line_buffered or has_flag(options, "u", "--unbuffered"))
    if name in ("grep", "egrep", "fgrep"):
        return not line_buffered and "--line-buffered" not in options_of(args)
    if name == "rg":
        return "--line-buffered" not in options_of(args)
    if name == "jq":
        return not line_buffered and "--unbuffered" not in args
    if name in ("python", "python3"):
        flags = [arg for arg in args if re.match(r"^-[A-Za-z]+$", arg)]
        return (any(flag.endswith("c") for flag in flags) and not any("u" in flag for flag in flags)
                and not re.search(r"flush|line_buffering|stderr", text)
                and not any(word.startswith("PYTHONUNBUFFERED=") for word in prefix))
    if name == "perl":
        return bool(re.search(r"(?:^| )-[a-zA-Z]*e", text)) and not re.search(r"\$\||autoflush", text)
    return False


def options_of(args):
    """The option words, without the value of a -e."""
    return [arg for before, arg in zip([""] + args, args) if arg.startswith("-") and before != "-e"]


def ends_pipe(name, args):
    """The stage stops reading after its first match or line, which also flushes the stages behind it."""
    text = " ".join(args)
    if name in ("grep", "egrep", "fgrep", "rg"):
        return (any(arg in ("--quiet", "--silent") or re.match(r"^-[A-Za-z]*[ql]", arg) for arg in options_of(args))
                or bool(re.search(r"(?:^| )(?:-[A-Za-z]*m ?1|--max-count[= ]1)(?= |$)", text)))
    if name == "head":
        return ends_after_one(args) or has_flag(args, "c", "--bytes")
    if name == "sed":
        return bool(SED_QUIT.search(text))
    if name == "perl":
        return bool(re.search(r"\b(?:exit|last)\b", text))
    if name in ("python", "python3"):
        return bool(re.search(r"\bexit\b|\bbreak\b|readline\(", text))
    return name in ("awk", "gawk") and not awk_is_mawk(name) and bool(re.search(r"\bexit\b", text))


def subcommand(args):
    """The non-option words of a docker or kubectl command, without the values of its global options."""
    return [arg for before, arg in zip([""] + args, args) if not arg.startswith("-") and before not in VALUE_OPTIONS]


def follows(name, args):
    """Whether the program's output never ends."""
    flags = [arg for arg in args if arg.startswith("-")]
    long_flag = any(arg in ("--follow", "--follow=true", "--follow-new", "--monitor") for arg in flags)
    if name == "tail":
        return any(re.match(r"^-[A-Za-z0-9]*[fF]", arg) or arg.startswith("--follow") for arg in flags)
    if name == "journalctl":  # the letters before f take no value
        return long_flag or any(re.match(r"^-[^-unoptgcSUDMT]*f", arg) for arg in flags)
    if name == "inotifywait":
        return ((long_flag or any(re.match(r"^-[^-et]*m", arg) for arg in flags))
                and not has_flag(flags, "", "-t", "--timeout"))
    if name == "dmesg":
        return long_flag or any(re.match(r"^-[^-fFlns]*[wW]", arg) for arg in flags)
    if name in ("docker", "podman", "docker-compose", "kubectl"):
        words = subcommand(args)
        if words[:1] in (["compose"], ["container"]):
            words = words[1:]
        if words[:1] != ["logs"]:
            return False
        after = args[args.index("logs") + 1:]
        return any(arg in ("--follow", "--follow=true") or re.match(r"^-[^-ncl]*f", arg) for arg in after)
    return False


def opened_by(argv):
    """[(word, whether its test is always true)] for the loop words a command's leading words open or close."""
    found = []
    for index, word in enumerate(argv):
        if word in BLOCKS or word == "done":
            found.append((word, argv[index + 1:index + 2] and argv[index + 1] in ENDLESS_TESTS and word == "while"))
        elif word not in LEADING:
            break
    return found


def held_stage(command, monitor, depth=0):
    """The name of the first stage that holds back a never-ending source's lines, or None."""
    endless, loops = False, []  # endless: this pipeline's source never ends; loops: [word, endless, fed by such a source, bounded]
    for argv, piped, _heredoc in shell.simple_commands(command):
        fed = endless and piped
        words = opened_by(argv)
        if words and words[0][0] == "done" and loops:
            _, never_ends, loop_fed, _ = loops.pop()
            endless = loop_fed or (monitor and never_ends)
            continue
        for word, never_ends in words:
            loops.append([word, bool(never_ends), fed, bool(BOUNDED_TESTS.intersection(argv))])
        name, args = shell.program(argv)
        if name == "break" and loops:  # the innermost loop stops reading its pipe
            loops[-1][2] = False
        if name == "sleep":  # every while or until loop around it polls
            for loop in loops:
                loop[1] = loop[1] or (loop[0] in LOOPS and not loop[3])
        prefix = argv[:len(argv) - len(args) - 1] if name else argv
        if fed and ends_pipe(name, args):
            fed = False
        elif fed and holds(name, args, prefix) and not (name.startswith("python") and "PYTHONUNBUFFERED=" in command):
            return name
        ends = not monitor and ("timeout" in prefix or any(arg.startswith("--pid") for arg in args))
        endless = fed or (follows(name, args) and not ends)
        if name in shell.SHELLS and depth < shell.MAX_DEPTH:
            flag = next((i for i, arg in enumerate(args) if re.match(r"^-[a-z]*c$", arg)), None)
            if flag is not None and flag + 1 < len(args):
                inner = held_stage(args[flag + 1], monitor, depth + 1)
                if inner:
                    return inner
    return None


def without_comment(line):
    """The line without a comment after its last quote (a # before a quote may be inside a string)."""
    quote = max(line.rfind("'"), line.rfind('"')) + 1
    comment = COMMENT.search(line, quote) if quote else COMMENT.search(line)
    return line[:comment.start()] if comment else line


def problem(command, monitor=False):
    """The refusal text for a held-back follow pipe, or None."""
    try:
        if not isinstance(command, str) or "|" not in command or len(command) > MAX_CHARS:
            return None
        command = "\n".join(map(without_comment, shell.split_heredocs(command)[0].split("\n")))
        for _ in range(3):  # nested ones
            command = EXPANSION.sub("0", command)
        stage = held_stage(command, monitor)
        return REASON.replace("{stage}", stage) if stage else None
    except Exception:  # a guard never refuses for its own fault
        return None
