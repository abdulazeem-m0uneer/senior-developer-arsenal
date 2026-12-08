#!/usr/bin/env python3
"""Hook entry: add one sanitized event to the office of the session's project, when one is open.

Reads the hook payload on stdin. Prompts, command text, file contents and tool output are never stored:
only ids, the tool name, a pose, and a short label (a shell or subagent description, a skill name or a
file name). Always exits 0 and prints nothing, so it cannot affect the session. Standard library only.
"""
import json
import re
import sys
import time
from pathlib import Path

import office_store

LABEL_LIMIT = 80
DELEGATE_TOOLS = ("Agent", "Task")
DESCRIBED_TOOLS = ("Bash", "PowerShell", *DELEGATE_TOOLS)
FILE_TOOLS = ("Read", "Edit", "Write", "NotebookEdit", "Grep", "Glob")
PATH_KEYS = ("file_path", "notebook_path", "path")
POSES = {"Edit": "type", "Write": "type", "NotebookEdit": "type", "Bash": "run", "PowerShell": "run",
         "Agent": "delegate", "Task": "delegate"}
TEST_RUNNER = re.compile(r"\b(pytest|unittest|vitest|jest|playwright)\b|\b(npm|pnpm|yarn|dotnet|go|cargo|make)( run)? test\b")
TEST_WORD = re.compile(r"\btests?\b", re.IGNORECASE)


def label_of(tool, tool_input):
    if tool in DESCRIBED_TOOLS:
        text = tool_input.get("description")
    elif tool == "Skill":
        text = tool_input.get("skill")
    elif tool in FILE_TOOLS:
        path = next((tool_input[key] for key in PATH_KEYS if isinstance(tool_input.get(key), str)), "")
        text = Path(path).name
    else:
        return ""
    return " ".join(text.split())[:LABEL_LIMIT] if isinstance(text, str) else ""


def pose_of(tool, tool_input):
    pose = POSES.get(tool, "read")
    if pose == "run" and (TEST_RUNNER.search(str(tool_input.get("command", "")))
                          or TEST_WORD.search(str(tool_input.get("description", "")))):
        return "test"
    return pose


def event_of(payload):
    event = {"t": time.time(), "ev": payload.get("hook_event_name"), "session": payload.get("session_id")}
    if payload.get("agent_id"):
        event.update(agent=payload["agent_id"], type=payload.get("agent_type") or "agent")
    tool = payload.get("tool_name")
    if isinstance(tool, str):
        tool_input = payload.get("tool_input")
        tool_input = tool_input if isinstance(tool_input, dict) else {}
        event.update(tool=tool, pose=pose_of(tool, tool_input), label=label_of(tool, tool_input))
        if tool in DELEGATE_TOOLS:
            event["want"] = tool_input.get("subagent_type") or "general-purpose"
            if isinstance(tool_input.get("model"), str):
                event["model"] = tool_input["model"]
    if event["ev"] == "Notification":
        event["note"] = payload.get("notification_type")
    return event


def record(payload):
    cwd = payload.get("cwd")
    if not isinstance(cwd, str) or not office_store.state_root().is_dir():
        return
    folder = office_store.office_dir(office_store.project_root(cwd))
    if office_store.is_open(folder):
        office_store.append_event(folder, event_of(payload))


def main():
    try:
        payload = json.load(sys.stdin)
        if isinstance(payload, dict):
            record(payload)
    except (OSError, ValueError):
        pass  # a watcher must never fail the session it watches
    return 0


if __name__ == "__main__":
    sys.exit(main())
