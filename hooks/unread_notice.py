#!/usr/bin/env python3
"""UserPromptSubmit hook: one line when the session's lane has unread lines in its inbox file; silent otherwise.

Off unless the project holds .agents/unread-notice.json (looked up from $CLAUDE_PROJECT_DIR, else from the payload's
folder upward). It is data, never code, and every path in it stays inside the project:
  {"lanes": ".agents/lanes.json",                 # {"<lane>": "<session id>"}: the lane is the one with this session's id
   "inbox": ".agents/bus/inbox-{lane}.md",        # message lines start with an ISO time ("2026-11-30T05:00:00+02:00 | ...")
   "mark": ".agents/bus/mark-{lane}.txt",         # the number of the file's lines already read; missing = 0
   "names": {"lead": "commander"},                # optional: a lane that reads an inbox of another name
   "label": "bus", "read": "read.sh {lane}"}      # the words of the line: "bus: 3 unread, oldest 90 min: run read.sh alpha"
Text of the file and of the lanes cannot add a line or markup: label, read and lane names are short plain words. Message
texts are never printed. Switches: ARSENAL_UNREAD=off, ARSENAL_GUARD=off, ARSENAL_PROFILE=minimal (unless ARSENAL_UNREAD is
set). Never blocks and never fails the session: any error prints nothing and exits 0. Standard library only.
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
INBOX_CAP = 32 * 1024 * 1024
LANE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
WORDS = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ./_-]{0,79}")
STAMP = re.compile(rb"(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d(?:\.\d+)?)?(?:[+-]\d\d:?\d\d|Z)) ")
MESSAGE = re.compile(rb"\d{4}-")


class Quiet(Exception):
    """Nothing to say."""


def read_bytes(root, relative, cap):
    """The bytes of a regular file inside root, at most cap, or Quiet."""
    if not isinstance(relative, str) or not relative or os.path.isabs(relative):
        raise Quiet
    path = os.path.realpath(root / relative)
    if not path.startswith(os.path.realpath(root) + os.sep):
        raise Quiet
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))  # never blocks on a fifo
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > cap:
            raise Quiet
        return handle.read(cap)


def project_root(payload, env):
    start = env.get("CLAUDE_PROJECT_DIR") or payload.get("cwd")
    if not isinstance(start, str) or not os.path.isabs(start):
        raise Quiet
    for folder in (Path(start), *Path(start).parents):
        if (folder / CONFIG).is_file():
            return folder
    raise Quiet


def plain(config, key, default):
    """A short plain word of the file with {lane} in it or not."""
    value = config.get(key, default)
    if not isinstance(value, str) or not WORDS.fullmatch(value.replace("{lane}", "lane")):
        raise Quiet
    return value


def minutes_old(line, now):
    match = STAMP.match(line)
    try:
        then = dt.datetime.fromisoformat(match.group(1).decode().replace("Z", "+00:00"))
        return max(int((now - then).total_seconds() // 60), 0)
    except (AttributeError, ValueError, TypeError):
        return 0


def notice(payload, env):
    """The line for this session, or None."""
    session = payload.get("session_id")
    if not isinstance(session, str) or not session:
        raise Quiet
    root = project_root(payload, env)
    config = json.loads(read_bytes(root, str(CONFIG), SMALL))
    label, read = plain(config, "label", "inbox"), plain(config, "read", "read.sh {lane}")
    lanes = json.loads(read_bytes(root, config["lanes"], SMALL))
    lane = next((name for name, owner in lanes.items() if owner == session), None)
    if lane is None:
        raise Quiet
    lane = config.get("names", {}).get(lane, lane)
    if not LANE.fullmatch(lane):
        raise Quiet
    lines = read_bytes(root, config["inbox"].replace("{lane}", lane), INBOX_CAP).split(b"\n")
    try:
        mark = int(read_bytes(root, config["mark"].replace("{lane}", lane), SMALL))
    except FileNotFoundError:
        mark = 0
    if mark < 0:
        raise Quiet
    unread = [line for line in lines[mark:] if MESSAGE.match(line)]
    if not unread:
        raise Quiet
    now = dt.datetime.now(dt.timezone.utc)
    oldest = max(minutes_old(line, now) for line in unread)
    return f"{label}: {len(unread)} unread, oldest {oldest} min: run {read.replace('{lane}', lane)}"


def switched_off(env):
    own = env.get("ARSENAL_UNREAD", "").lower()
    return (own == "off" or env.get("ARSENAL_GUARD", "").lower() == "off"
            or env.get("ARSENAL_PROFILE", "").lower() == "minimal" and not own)


def main():
    try:
        if not switched_off(os.environ):
            payload = json.loads(sys.stdin.buffer.read())
            line = notice(payload, os.environ)
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": line}}))
    except Exception:  # a hook must never break the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
