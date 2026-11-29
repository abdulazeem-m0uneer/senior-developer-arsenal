#!/usr/bin/env python3
"""`tail -f /dev/null` as a sleep or a wait, for guard_lessons' opt-in `idle-tail` rule.

Usage: text = guard_idle_tail.problem(command, entry, commands)  # None, or the refusal text
tail -f polls /dev/null for ever and ends with nobody: when its shell is gone (a stopped task, a process substitution)
it stays, and many of them load the machine. Refused: tail with a follow flag (-f, -F, --follow, alone or in a cluster,
any order, also with --pid) whose only file is /dev/null, also behind setsid or busybox and inside <( ) and >( ).
Passes: a real file, /dev/null as a redirection only, /dev/null beside a real file, a container's own command
(docker run IMAGE tail -f /dev/null: the program is docker), and text in quotes or a here-document.
Not covered: a script file or a here-document that writes one, $( ) inside double quotes, a file name in a variable or
written another way, xargs and ssh, a line over MAX_CHARS. Refused though not run: an array a=(tail -f /dev/null).
Standard library only, string work only.
"""
import re

import guard_destructive as shell

RUNNERS = frozenset(("setsid", "busybox"))  # run the words after their options
WITH_VALUE = frozenset(("-n", "-c", "-s", "--lines", "--bytes", "--sleep-interval", "--pid", "--max-unchanged-stats"))
FOLLOW = re.compile(r"-[A-Za-z0-9]*[fF][A-Za-z0-9]*|--follow(?:=.*)?")
REDIRECTION = frozenset("<>&|")
SUBSTITUTION = re.compile(r"[<>]+\(")
# the innermost $(( )) or $( ): one word
EXPANSION = re.compile(r"""\$\(\([^()]*\)\)|\$\((?:[^()'"]|'[^']*'|"[^"]*")*\)""")
NESTED = 4
MAX_CHARS = 8192  # without here-documents; a longer line passes: reading its words is quadratic
REASON = ("tail -f /dev/null is not a sleep or a wait: it keeps polling after its shell is gone, and many of them load "
          "the machine. Use Monitor, run_in_background with its completion notice, a plain sleep in a background "
          "command, or, for a process, a sleep loop on kill -0 of a recorded pid.")


def tail_idles(args):
    """Whether tail with these arguments follows /dev/null and nothing else."""
    follows, files, index, options = False, [], 0, True
    while index < len(args):
        word = args[index]
        index += 1
        if word and set(word) <= REDIRECTION:
            index += 1  # its target
        elif word.isdigit() and index < len(args) and set(args[index]) <= REDIRECTION:
            continue  # the descriptor of 2>
        elif word == "--" and options:
            options = False
        elif options and word in WITH_VALUE:
            index += 1
        elif options and word.startswith("-"):
            follows = follows or bool(FOLLOW.fullmatch(word))
        else:
            files.append(word)
    return follows and set(files) == {"/dev/null"}


def idles(name, args):
    """Whether the command, or one in its process substitutions, is a tail that follows only /dev/null."""
    words = [name] + args
    starts = [0] + [index + 1 for index, word in enumerate(words) if SUBSTITUTION.fullmatch(word)]
    for start, end in zip(starts, starts[1:] + [len(words) + 1]):
        part = words[start:end - 1]
        while part and part[0] in RUNNERS:
            part = part[1:]
            while part and part[0].startswith("-"):
                part = part[1:]
        program, rest = shell.program(part)  # past timeout, nice and other wrappers
        if program == "tail" and tail_idles(rest):
            return True
    return False


def problem(command, entry, commands):
    """The refusal text when a command of the line idles on tail, else None. commands: guard_lessons.commands."""
    command = shell.split_heredocs(command)[0]
    if "tail" not in command or "/dev/null" not in command or len(command) > MAX_CHARS:
        return None
    folded = command  # $(cat x.pid) in a word of tail's: the shell lexer would end the command at its bracket
    for _ in range(NESTED):
        folded = EXPANSION.sub("0", folded)
    texts = [command] if folded == command else [command, folded]
    return REASON if any(idles(cmd.name, cmd.args) for text in texts for cmd in commands(text)) else None
