#!/usr/bin/env python3
"""UserPromptSubmit hook: one line when the session's lane has unread lines in its inbox file; silent otherwise.

Off unless the project holds .agents/unread-notice.json (looked up from $CLAUDE_PROJECT_DIR, else from the payload's
folder upward). It is data, never code, and every path in it stays inside the project:
  {"lanes": ".agents/lanes.json",                 # {"<lane>": "<session id>"}: the lane is the one with this session's id
   "inbox": ".agents/bus/inbox-{lane}.md",        # message lines start with an ISO time ("2026-11-30T05:00:00+02:00 | ...")
   "mark": ".agents/bus/mark-{lane}.txt",         # the number of the file's lines already read; missing = 0
   "names": {"lead": "commander"},                # optional: a lane that reads an inbox of another name
   "skip": ["lead"],                              # optional: lanes that read their inbox another way
   "label": "bus", "read": "read.sh {lane}"}      # the words of the line: "bus: 3 unread, oldest 90 min: run read.sh alpha"
Text of the file and of the lanes cannot add a line or markup: label, read and lane names are short plain words. Message
texts are never printed. Switches: ARSENAL_UNREAD=off, ARSENAL_GUARD=off, ARSENAL_PROFILE=minimal (unless ARSENAL_UNREAD is
set). A setup that cannot work prints "unread notice is not working: <fixed text>". Never blocks and never fails the
session: any other error prints nothing and it always exits 0. Standard library only.
"""
import datetime as dt
import json
import os
import re
import stat
import sys
from pathlib import Path

CONFIG = Path(".agents") / "unread-notice.json"
SMALL = 64 * 1024
INBOX_CAP = 16 * 1024 * 1024
LANE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
WORDS = re.compile(r"[A-Za-z0-9.][A-Za-z0-9 ./_-]{0,79}")
MESSAGE = re.compile(rb"^(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?)((?:[+-]\d\d:?\d\d|Z)?)", re.M)
MARK = re.compile(rb"\s*(\d{1,9})\s*")
KEYS = {"lanes", "inbox", "mark", "names", "skip", "label", "read"}
BAD_FILE = ".agents/unread-notice.json is not valid"
BAD_LANES = "the lanes file is not valid"
BAD_PATH = "a path leaves the project or is not a plain file"


class Quiet(Exception):
    """Nothing to say."""


class Broken(Exception):
    """A setup that cannot work, as one fixed text: silence would read as "nothing unread"."""


def read_bytes(root, relative, cap, too_large=BAD_PATH):
    """The bytes of a regular file inside root, at most cap; FileNotFoundError when there is none."""
    path = os.path.realpath(root / relative)
    if os.path.isabs(relative) or not path.startswith(os.path.realpath(root) + os.sep):
        raise Broken(BAD_PATH)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))  # never blocks on a fifo
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise Broken(BAD_PATH)
        if info.st_size > cap:
            raise Broken(too_large)
        return handle.read(cap)


def project_root(payload, env):
    start = env.get("CLAUDE_PROJECT_DIR") or payload.get("cwd")
    if not isinstance(start, str) or not os.path.isabs(start):
        raise Quiet
    for folder in (Path(start), *Path(start).parents):
        if (folder / CONFIG).is_file():
            return folder
    raise Quiet


def load(root, relative, problem):
    """A JSON object of the project, or Broken(problem)."""
    try:
        data = json.loads(read_bytes(root, relative, SMALL))
    except (OSError, ValueError, RecursionError) as error:
        raise Broken(problem) from error
    if not isinstance(data, dict):
        raise Broken(problem)
    return data


def read_config(root):
    config = {"label": "inbox", "read": "read.sh {lane}", "names": {}, "skip": [], **load(root, str(CONFIG), BAD_FILE)}
    names = config["names"]
    if not (set(config) == KEYS and all(isinstance(config[key], str) and config[key] for key in KEYS - {"names", "skip"})
            and all(WORDS.fullmatch(config[key].replace("{lane}", "lane")) for key in ("label", "read"))
            and isinstance(names, dict) and all(isinstance(name, str) and LANE.fullmatch(name) for name in names.values())
            and isinstance(config["skip"], list)):
        raise Broken(BAD_FILE)
    return config


def minutes_old(match, now):
    try:
        then = dt.datetime.fromisoformat(b"".join(match.groups()).decode().replace("Z", "+00:00"))
        return max(int((now - then).total_seconds() // 60), 0)
    except (ValueError, TypeError):
        return 0


def after_line(data, mark):
    """The data after its first `mark` lines, without a list of all lines."""
    if mark > data.count(b"\n"):
        if mark == data.count(b"\n") + 1 and data and not data.endswith(b"\n"):
            return b""
        raise Broken("the read mark is past the end of the inbox")
    return data.split(b"\n", mark)[-1]


def notice(payload, env):
    """The line for this session, or None."""
    session = payload.get("session_id")
    if not isinstance(session, str) or not session:
        raise Quiet
    root = project_root(payload, env)
    config = read_config(root)
    if not os.path.lexists(root / config["lanes"]):  # a worktree that holds only the committed file
        raise Quiet
    lanes = load(root, config["lanes"], BAD_LANES)
    mine = [name for name, owner in lanes.items() if owner == session]
    if len(mine) > 1:
        raise Broken("two lanes have this session's id")
    if not mine or mine[0] in config["skip"]:
        raise Quiet
    lane = mine[0]
    lane = config["names"].get(lane, lane)
    if not LANE.fullmatch(lane):
        raise Broken(BAD_LANES)
    try:
        inbox = read_bytes(root, config["inbox"].replace("{lane}", lane), INBOX_CAP, "the inbox is too large")
    except FileNotFoundError as error:
        raise Quiet from error
    try:
        mark = MARK.fullmatch(read_bytes(root, config["mark"].replace("{lane}", lane), SMALL))
    except FileNotFoundError:
        mark = MARK.fullmatch(b"0")
    if not mark:
        raise Broken("the read mark is not a number")
    unread = after_line(inbox.removeprefix(b"\xef\xbb\xbf"), int(mark.group(1)))
    now, count, oldest = dt.datetime.now(dt.timezone.utc), 0, 0
    for match in MESSAGE.finditer(unread):
        count, oldest = count + 1, max(oldest, minutes_old(match, now))
    if not count:
        raise Quiet
    run = config["read"].replace("{lane}", lane)
    return f"{config['label']}: {count} unread, oldest {oldest} min: run {run}"


def switched_off(env):
    own = env.get("ARSENAL_UNREAD", "").lower()
    return (own == "off" or env.get("ARSENAL_GUARD", "").lower() == "off"
            or env.get("ARSENAL_PROFILE", "").lower() == "minimal" and not own)


def main():
    try:
        if not switched_off(os.environ):
            payload = json.loads(sys.stdin.buffer.read())
            try:
                line = notice(payload, os.environ)
            except Broken as problem:
                line = f"unread notice is not working: {problem}"
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": line}}))
    except Exception:  # a hook must never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
