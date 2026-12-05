#!/usr/bin/env python3
"""`read -t N </dev/zero` as a sleep or a wait, for guard_lessons' opt-in `read-spin` rule.

Usage: text = guard_read_spin.problem(command, entry, commands)  # None, or the refusal text
bash drops the NUL bytes of /dev/zero and /dev/full, so read never sees a line and burns a core until its timeout;
/dev/null and the random devices end the read at once, so a loop around it spins. Refused: the read builtin with a
timeout (-t, alone or in a cluster) whose standard input is one of those devices, in a loop or not, in sh -c and in
$( ) or ( ). Passes: -t 0 (a poll), a FIFO or a file, -u N, another descriptor's redirection, text in quotes or a
here-document.
Not covered: a redirection before the word read, on a loop's `done` or by exec, $( ) inside double quotes, a device
name in a variable, a script file, a line over MAX_CHARS. Standard library only, string work only.
"""
import posixpath
import re

import guard_destructive as shell

DEVICES = frozenset("/dev/" + name for name in ("zero", "full", "null", "random", "urandom"))
REDIRECTION = frozenset("<>&|")
SUBSTITUTION = re.compile(r"[<>]+\(")
WITH_VALUE = "adinNptu"  # read's options that take a value, in the same word or the next
ZERO = re.compile(r"0*\.?0*")
MAX_CHARS = 8192  # without here-documents; a longer line passes: reading its words is quadratic
REASON = ("read -t from /dev/zero is not a sleep: it burns a core until the timeout (/dev/null and the random devices "
          "return at once, so the loop spins). Wait with run_in_background and its completion notice, with Monitor, "
          "or with a background sleep loop on kill -0 of a recorded pid.")


def spins(args):
    """Whether read with these arguments has a timeout and a device as its standard input."""
    options, index, opts_open, source = {}, 0, True, None
    while index < len(args):
        word = args[index]
        index += 1
        if SUBSTITUTION.fullmatch(word):
            break  # the words of another command follow
        if set(word) <= REDIRECTION and word:
            target, index = args[index:index + 1], index + 1
            if target and SUBSTITUTION.fullmatch(target[0]):
                return False  # < <(cmd)
            if word in ("<", "<>"):
                source = target[0] if target else None
            elif word.startswith("<"):
                source = None  # <&3, <<<
        elif word.isdigit() and index < len(args) and set(args[index]) <= REDIRECTION:
            if word != "0":
                index += 2  # another descriptor's redirection
        elif opts_open and word.startswith("-") and len(word) > 1 and word != "--":
            for at, letter in enumerate(word[1:], 1):
                if letter in WITH_VALUE:
                    options[letter] = word[at + 1:]
                    if not options[letter] and index < len(args):
                        options[letter], index = args[index], index + 1
                    break
        else:
            opts_open = False
    timed = "t" in options and not ZERO.fullmatch(options["t"])
    device = posixpath.normpath(source).replace("//", "/", 1) if source else None  # //dev/zero, /dev/./zero
    return timed and "u" not in options and device in DEVICES


def problem(command, entry, commands):
    """The refusal text when a command of the line waits with read on a device, else None. commands: guard_lessons.commands."""
    command = shell.split_heredocs(command)[0]
    if len(command) > MAX_CHARS or "/dev/" not in command.replace("//", "/") or not re.search(r"\bread\b.*-\w*t", command, re.S):
        return None
    return REASON if any(cmd.word == "read" and spins(cmd.args) for cmd in commands(command)) else None
