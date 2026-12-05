#!/usr/bin/env python3
"""The exit status of a pipeline that hides a check's failure, for guard_lessons' built-in `pipe-exit` rule (Claude Code plugin).

Usage: pipe_exit(command, is_check)  # True when a check or a local script feeds a later command and the pipeline's
status is acted on with no pipefail and no ${PIPESTATUS[...]} read after it. Moved out of guard_lessons.py unchanged
(1.44.3), which keeps it under the 1000-line file cap; the shell helpers it shares come from guard_lessons at call time.
"""
import re

import guard_destructive as shell
import guard_dry_run_chain

CONDITION_WORDS = frozenset(("if", "elif", "while", "until", "!"))
GROUP_WORDS = frozenset(("then", "do", "else", "{", "}"))
CHAIN_OPERATORS = frozenset(("&&", "||"))
LIST_ENDS = frozenset((";", "\n", "&", ";;"))
OPERATOR = re.compile(r"\|\||&&|\|&|;;|\||;|&|\(|\)|\n")
STATUS_READ = re.compile(r"\$(?:\?|\{\?\})")
PIPESTATUS_READ = re.compile(r"\$\{?PIPESTATUS\b")


def operators(word):
    """The shell operators a token holds ('&&\n' is && then a newline), or None for an ordinary word."""
    if word.strip(" \t") and set(word) <= set("|&;()\n \t"):
        return OPERATOR.findall(word)
    return None


def list_items(command):
    """The command as an ordered list of items, each {"stages": [word lists], "op": the operator after it,
    "condition": the item is the condition of if/elif/while/until/!}. An item with no stages is an empty list entry,
    such as the `&&` after a `{ ...; }` group or a `( ... )` subshell."""
    items, stages, current, condition, depth = [], [], [], False, 0

    def close(op):
        nonlocal stages, current, condition
        if current:
            stages.append(current)
        items.append({"stages": stages, "op": op, "condition": condition})
        stages, current, condition = [], [], False

    for word in shell.tokens(shell.split_heredocs(command)[0]) + [";"]:
        ops = operators(word)
        if ops is None:
            if word in ("{", "}") and not stages:
                current = []  # a group or function body opens or closes: what came before is not this command
                continue
            if not stages and not current and word in CONDITION_WORDS:
                condition = True
            elif not stages and not current and word in GROUP_WORDS:
                condition = False
            else:
                current.append(word)
            continue
        for op in ops:
            if op in ("|", "|&"):
                if current:
                    stages.append(current)
                current = []
            elif op == "\n" and (stages and not current):
                continue  # a newline after a pipe continues the pipeline
            elif op == "(":
                depth += 1
            elif op == ")":
                if depth:
                    depth -= 1  # the end of a subshell or of $(...): its words stay in this item
                else:
                    current = []  # the end of a case pattern: the pattern is not a command
            else:
                close(op)
    return items


def pipe_exit(command, is_check, depth=0):
    """True when a check or a local script feeds a later command and the pipeline's exit status is acted on (&&, ||,
    if/elif/while/until/!, a group or subshell ending in it that is acted on, or $? read by the next command), with
    no pipefail turned on earlier in the same shell and no ${PIPESTATUS[...]} read after it. The script of sh -c and
    eval is judged as its own shell."""
    import guard_lessons as gl  # imported here: guard_lessons imports this module; read at call time, so a patch on it counts

    def runs_check(stage):
        text = " ".join(stage)
        parsed = gl.commands(text)
        script = gl.script_and_args(parsed[0])[0] if parsed else ""
        return (bool(is_check and is_check(text)) or (bool(script) and gl.is_local_script(script, []))
                or bool(parsed) and gl.is_git_commit(parsed[0]))

    items = list_items(command)
    status_read_after = [False] * len(items)  # a ${PIPESTATUS[...]} read in any later item, found in one pass
    for index in range(len(items) - 2, -1, -1):
        status_read_after[index] = status_read_after[index + 1] or any(
            PIPESTATUS_READ.search(word) for stage in items[index + 1]["stages"] for word in stage)
    pipefail, pending = False, None
    for index, item in enumerate(items):
        stages = item["stages"]
        if pending is not None:  # the pipeline before this item, ended by ; or a newline or &
            if (stages and any(STATUS_READ.search(word) for word in stages[0])) or \
                    (not stages and item["op"] in CHAIN_OPERATORS):
                return True
            if stages:
                pending = None
        if len(stages) == 1:
            pipefail = guard_dry_run_chain.set_pipefail(stages[0], pipefail)
        if len(stages) < 2 or pipefail or status_read_after[index]:
            continue
        if not (any(runs_check(stage) for stage in stages[:-1]) and not runs_check(stages[-1])):
            continue
        if item["op"] in CHAIN_OPERATORS or item["condition"]:
            return True
        if item["op"] in LIST_ENDS:
            pending = item
    if depth < gl.MAX_DEPTH:
        for argv, _piped, _heredoc in shell.simple_commands(shell.split_heredocs(command)[0]):
            name, args = shell.program(argv)
            script = ""
            if name in shell.SHELLS:
                flag = next((i for i, arg in enumerate(args) if re.match(r"^-[a-z]*c$", arg)), None)
                script = args[flag + 1] if flag is not None and flag + 1 < len(args) else ""
            elif name == "eval":
                script = " ".join(args)
            if script and pipe_exit(script, is_check, depth + 1):
                return True
    return False
