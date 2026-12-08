"""Who is in the office and what they are doing, built from the event log. Standard library only.

One PM stands for every session of the project. Each subagent type in the definitions file has a desk;
another type, or a second copy of a busy one, is a visitor for as long as it runs.
"""
import json
from collections import deque
from pathlib import Path

EVENTS = ("SessionStart", "SessionEnd", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure",
          "PermissionRequest", "Notification", "Stop", "SubagentStart", "SubagentStop")
SILENT_SECONDS = 15 * 60  # a subagent or session with no event this long is no longer shown working
HISTORY = 40
TOOL_HISTORY = 8
# Hooks run side by side, so two events fired together can be written in either order.
LATE_SECONDS = 2  # a tool start this soon after its approval request is the same call, written late
MATCH_SECONDS = 5  # a dispatch this soon after an untitled start is that subagent's
GONE_HISTORY = 200  # finished ids remembered, so that a late event does not bring one back
DEFINITIONS = Path(__file__).resolve().parents[3] / "subagents" / "subagent-definitions.json"


def staff_names():
    try:
        return [item["name"] for item in json.loads(DEFINITIONS.read_text(encoding="utf-8"))["subagents"]]
    except (OSError, ValueError, KeyError, TypeError):
        return []  # a skills-only install has no definitions: everyone is a visitor


def _short(agent_type):
    return str(agent_type).rsplit(":", 1)[-1]


def _set_status(member, status, event):
    """Move a session or subagent to a status, unless the event is the late half of an approval request."""
    late = (member["status"] == "awaiting" and event["ev"] == "PreToolUse"
            and event.get("tool") == member.get("asked_tool") and event["t"] - member.get("asked_at", 0) < LATE_SECONDS)
    if late:
        return
    if event["ev"] == "PermissionRequest":
        member.update(asked_tool=event.get("tool"), asked_at=event["t"])
    if status != member["status"]:
        member.update(status=status, since=event["t"])


def _silent(member, now):
    # waiting for the user can take any time; anything else that says nothing has gone
    return member["status"] != "awaiting" and now - member["seen"] > SILENT_SECONDS


class Office:
    def __init__(self, staff):
        self.staff = list(staff)
        self.sessions = {}  # session id -> {status, since, seen, pose, task}
        self.workers = {}  # agent id -> running subagent
        self.pending = deque(maxlen=HISTORY)  # dispatches not yet matched to a started subagent
        self.tasks = deque(maxlen=HISTORY)
        self.activity = deque(maxlen=HISTORY)
        self.rested = {}  # desk -> time its occupant stopped
        self.finished = deque(maxlen=GONE_HISTORY)  # stopped subagent ids
        self.closed = deque(maxlen=GONE_HISTORY)  # ended session ids

    def apply(self, event):
        if not isinstance(event, dict) or event.get("ev") not in EVENTS:
            return
        if not isinstance(event.get("t"), (int, float)) or not event.get("session"):
            return
        if event.get("agent"):
            self._apply_worker(event)
        else:
            self._apply_session(event)
        if event.get("want"):
            self._apply_dispatch(event)

    def all_sessions_ended(self):
        return bool(self.closed) and not self.sessions

    def _apply_dispatch(self, event):
        wanted = (event["session"], _short(event["want"]), event.get("label", ""), event.get("model", ""))
        if event["ev"] == "PostToolUseFailure" and wanted in self.pending:
            self.pending.remove(wanted)
        if event["ev"] != "PreToolUse":
            return
        orphan = next((worker for worker in self.workers.values()
                       if (worker["session"], worker["type"]) == wanted[:2] and not worker["task"]["title"]
                       and event["t"] - worker["since"] < MATCH_SECONDS), None)
        if orphan:
            orphan["task"]["title"], orphan["model"] = wanted[2:]
        else:
            self.pending.append(wanted)

    def _apply_session(self, event):
        name, now = event["ev"], event["t"]
        if name == "SessionEnd":
            self.sessions.pop(event["session"], None)
            self.closed.append(event["session"])
            return
        if event["session"] in self.closed:
            if name not in ("SessionStart", "UserPromptSubmit"):
                return
            self.closed.remove(event["session"])  # resumed
        session = self.sessions.setdefault(
            event["session"], {"status": "idle", "since": now, "seen": now, "pose": "read", "task": ""})
        if name == "Notification" and event.get("note") != "idle_prompt":
            return
        status = {"UserPromptSubmit": "working", "PreToolUse": "working", "PostToolUse": "working",
                  "PostToolUseFailure": "working", "PermissionRequest": "awaiting", "Stop": "idle",
                  "Notification": "idle", "SessionStart": "idle"}.get(name, session["status"])
        _set_status(session, status, event)
        session["seen"] = now
        if name == "PreToolUse":
            session.update(pose=event.get("pose", "read"), task=event.get("label") or event.get("tool", ""))
            self._log(event, "pm")

    def _apply_worker(self, event):
        name, now = event["ev"], event["t"]
        if name == "SubagentStop":
            self.finished.append(event["agent"])
            self._finish(event["agent"], now)
            return
        if event["agent"] in self.finished:
            return
        if event["session"] in self.sessions:
            self.sessions[event["session"]]["seen"] = now  # its engineer working keeps the session alive
        worker = self.workers.get(event["agent"]) or self._hire(event)
        worker["seen"] = now
        if name != "SubagentStart":
            _set_status(worker, "awaiting" if name == "PermissionRequest" else "working", event)
        if name == "PreToolUse":
            worker["pose"] = event.get("pose", "read")
            worker["tools"].appendleft({"tool": event.get("tool", ""), "label": event.get("label", ""), "t": now})
            self._log(event, worker["key"])

    def _hire(self, event):
        agent_type = _short(event.get("type", "agent"))
        busy = {worker["key"] for worker in self.workers.values()}
        visitor = agent_type not in self.staff or agent_type in busy
        key = f"{agent_type}#{event['agent']}" if visitor else agent_type
        match = next((item for item in self.pending if item[:2] == (event["session"], agent_type)), None)
        if match:
            self.pending.remove(match)
        title, model = match[2:] if match else ("", "")
        task = {"who": key, "title": title, "status": "running", "start": event["t"], "end": None}
        self.tasks.appendleft(task)
        worker = {"key": key, "type": agent_type, "visitor": visitor, "status": "working", "pose": "read",
                  "since": event["t"], "seen": event["t"], "task": task, "tools": deque(maxlen=TOOL_HISTORY),
                  "session": event["session"], "model": model}
        self.workers[event["agent"]] = worker
        return worker

    def _finish(self, agent, now):
        worker = self.workers.pop(agent, None)
        if worker:
            worker["task"].update(status="done", end=now)
            self.rested[worker["key"]] = now

    def _log(self, event, who):
        self.activity.appendleft(
            {"who": who, "tool": event.get("tool", ""), "label": event.get("label", ""), "t": event["t"]})

    def snapshot(self, now):
        for agent, worker in list(self.workers.items()):
            if _silent(worker, now):
                self._finish(agent, now)
        working = {worker["key"]: worker for worker in self.workers.values()}
        desks = [self._engineer(name, working.get(name)) for name in self.staff]
        visitors = [self._engineer(key, worker) for key, worker in working.items() if worker["visitor"]]
        return {
            "now": now,
            "pm": self._pm(now),
            "engineers": desks + visitors,
            "tasks": [dict(task) for task in self.tasks],
            "activity": list(self.activity),
        }

    def _engineer(self, key, worker):
        if not worker:
            return {"key": key, "type": key, "visitor": False, "status": "idle", "pose": "read",
                    "since": self.rested.get(key), "task": "", "model": "", "tools": []}
        return {"key": key, "type": worker["type"], "visitor": worker["visitor"], "status": worker["status"],
                "pose": worker["pose"], "since": worker["since"], "task": worker["task"]["title"],
                "model": worker["model"],
                "tools": list(worker["tools"])}

    def _pm(self, now):
        live = {key: {**value, "status": "idle"} if _silent(value, now) else value
                for key, value in self.sessions.items()}
        rank = {"awaiting": 2, "working": 1, "idle": 0}
        lead = max(live.values(), key=lambda item: (rank[item["status"]], item["seen"]), default=None)
        return {
            "status": lead["status"] if lead else "idle",
            "pose": lead["pose"] if lead else "read",
            "since": lead["since"] if lead else None,
            "task": lead["task"] if lead and lead["status"] != "idle" else "",
            "sessions": [{"id": key[:8], "status": value["status"]} for key, value in live.items()],
        }
