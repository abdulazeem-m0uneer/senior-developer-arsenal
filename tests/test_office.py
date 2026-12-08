"""Unit tests for the office skill: hook events, office state, the loopback server and the page logic."""
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / ".agents" / "skills" / "office" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "scripts"))

import build_hooks  # noqa: E402
import build_lite  # noqa: E402
import office  # noqa: E402
import office_event  # noqa: E402
import office_server  # noqa: E402
import office_state  # noqa: E402
import office_store  # noqa: E402

EVENT_SCRIPT = ".agents/skills/office/scripts/office_event.py"
SECRET = "hunter2-secret"


class OfficeCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        patcher = mock.patch.dict(os.environ, {"ARSENAL_OFFICE_DIR": str(self.tmp / "state")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.project = self.tmp / "project"
        (self.project / ".git").mkdir(parents=True)
        self.folder = office_store.office_dir(self.project)

    def open_office(self):
        office_store.write_server(self.folder, {"port": 1, "token": "t", "project": str(self.project)})


def payload(event, session="s1", **extra):
    return {"hook_event_name": event, "session_id": session, **extra}


class EventTests(OfficeCase):
    def record(self, event, **extra):
        office_event.record(payload(event, cwd=str(self.project), **extra))
        return office_store.EventTail(self.folder).read()

    def test_nothing_is_written_without_an_open_office(self):
        self.assertEqual(self.record("Stop"), [])
        self.assertFalse(self.folder.exists())

    def test_sensitive_input_never_reaches_the_file(self):
        self.open_office()
        self.record("UserPromptSubmit", prompt=SECRET)
        self.record("PreToolUse", tool_name="Bash", tool_input={"command": f"echo {SECRET}", "description": "Print"})
        self.record("PreToolUse", tool_name="Write", tool_input={"file_path": "/a/b/app.py", "content": SECRET})
        events = self.record("PreToolUse", tool_name="mcp__x__create", tool_input={"description": SECRET})
        self.assertNotIn(SECRET, (self.folder / "events.jsonl").read_text())
        self.assertEqual([event.get("label", "") for event in events], ["", "Print", "app.py", ""])

    def test_pose_follows_the_tool(self):
        self.open_office()
        for tool, tool_input in (("Read", {}), ("Edit", {}), ("Bash", {"command": "ls"}),
                                 ("Bash", {"command": "python3 -m pytest -q"}), ("Agent", {"subagent_type": "x"})):
            events = self.record("PreToolUse", tool_name=tool, tool_input=tool_input)
        self.assertEqual([event["pose"] for event in events], ["read", "type", "run", "test", "delegate"])

    def test_event_file_is_private(self):
        self.open_office()
        self.record("Stop")
        if os.name == "posix":
            self.assertEqual((self.folder / "events.jsonl").stat().st_mode & 0o777, 0o600)

    def test_worktree_maps_to_its_repository(self):
        metadata = self.project / ".git" / "worktrees" / "wt"
        metadata.mkdir(parents=True)
        (metadata / "commondir").write_text("../..\n")
        worktree = self.tmp / "wt"
        (worktree / "src").mkdir(parents=True)
        (worktree / ".git").write_text(f"gitdir: {metadata}\n")
        self.assertEqual(office_store.project_root(worktree / "src"), self.project.resolve())

    def test_folder_without_git_is_its_own_project(self):
        plain = self.tmp / "plain"
        plain.mkdir()
        self.assertEqual(office_store.project_root(plain), plain.resolve())

    def test_hook_exits_zero_on_bad_input(self):
        self.open_office()
        for text in ("", "not json", "[1]", json.dumps({"cwd": 5})):
            run = subprocess.run([sys.executable, str(SCRIPTS / "office_event.py")], input=text,
                                 capture_output=True, text=True, timeout=20)
            self.assertEqual((run.returncode, run.stdout), (0, ""), text)


class StateTests(unittest.TestCase):
    def setUp(self):
        self.office = office_state.Office(["code-reviewer", "test-engineer"])
        self.now = 1000.0

    def apply(self, event, session="s1", **extra):
        self.now += 1
        self.office.apply({"t": self.now, "ev": event, "session": session, **extra})
        return self.office.snapshot(self.now)

    def engineer(self, snapshot, key):
        return next(item for item in snapshot["engineers"] if item["key"] == key)

    def test_staff_start_idle(self):
        snapshot = self.office.snapshot(self.now)
        self.assertEqual([item["status"] for item in snapshot["engineers"]], ["idle", "idle"])
        self.assertEqual(snapshot["pm"]["status"], "idle")

    def test_dispatch_description_reaches_the_engineer(self):
        self.apply("PreToolUse", tool="Agent", pose="delegate", label="Review diff", want="code-reviewer")
        snapshot = self.apply("SubagentStart", agent="a1", type="arsenal:code-reviewer")
        worker = self.engineer(snapshot, "code-reviewer")
        self.assertEqual((worker["status"], worker["task"]), ("working", "Review diff"))
        self.assertEqual(snapshot["tasks"][0]["status"], "running")
        snapshot = self.apply("SubagentStop", agent="a1", type="arsenal:code-reviewer")
        self.assertEqual(self.engineer(snapshot, "code-reviewer")["status"], "idle")
        self.assertEqual(snapshot["tasks"][0]["status"], "done")

    def test_second_copy_and_unknown_type_are_visitors(self):
        self.apply("SubagentStart", agent="a1", type="code-reviewer")
        self.apply("SubagentStart", agent="a2", type="code-reviewer")
        snapshot = self.apply("SubagentStart", agent="a3", type="Explore")
        visitors = [item for item in snapshot["engineers"] if item["visitor"]]
        self.assertEqual([item["type"] for item in visitors], ["code-reviewer", "Explore"])
        snapshot = self.apply("SubagentStop", agent="a3", type="Explore")
        self.assertEqual(len([item for item in snapshot["engineers"] if item["visitor"]]), 1)

    def test_subagent_seen_first_at_a_tool_call_appears(self):
        snapshot = self.apply("PreToolUse", agent="a9", type="test-engineer", tool="Edit", pose="type", label="a.py")
        worker = self.engineer(snapshot, "test-engineer")
        self.assertEqual((worker["status"], worker["pose"], worker["tools"][0]["label"]), ("working", "type", "a.py"))

    def test_one_pm_for_every_session(self):
        self.apply("UserPromptSubmit", "s1")
        self.apply("UserPromptSubmit", "s2")
        self.assertEqual(self.apply("Stop", "s1")["pm"]["status"], "working")
        self.assertEqual(self.apply("Stop", "s2")["pm"]["status"], "idle")

    def test_approval_wait_wins_until_the_tool_runs(self):
        self.apply("UserPromptSubmit", "s2")
        self.assertEqual(self.apply("PermissionRequest", "s1")["pm"]["status"], "awaiting")
        self.assertEqual(self.apply("PostToolUse", "s1", tool="Bash")["pm"]["status"], "working")

    def test_ended_session_leaves(self):
        self.apply("UserPromptSubmit")
        snapshot = self.apply("SessionEnd")
        self.assertEqual((snapshot["pm"]["status"], snapshot["pm"]["sessions"]), ("idle", []))
        self.assertTrue(self.office.all_sessions_ended())

    def test_silent_engineer_goes_idle(self):
        self.apply("SubagentStart", agent="a1", type="code-reviewer")
        snapshot = self.office.snapshot(self.now + office_state.SILENT_SECONDS + 1)
        self.assertEqual(self.engineer(snapshot, "code-reviewer")["status"], "idle")
        self.assertEqual(snapshot["tasks"][0]["status"], "done")

    def test_malformed_events_are_ignored(self):
        for event in ({}, {"ev": "Stop"}, {"ev": "Nope", "t": 1, "session": "s"}, None, 3):
            self.office.apply(event)
        self.assertEqual(self.office.snapshot(self.now)["pm"]["status"], "idle")

    def test_staff_come_from_the_subagent_definitions(self):
        self.assertIn("code-reviewer", office_state.staff_names())


class ServerTests(OfficeCase):
    def setUp(self):
        super().setUp()
        self.server = office_server.create(self.project)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.port = self.server.server_address[1]
        self.token = office_store.read_server(self.folder)["token"]

    def request(self, path, method="GET", host=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(connection.close)
        connection.request(method, path, headers={"Host": host or f"127.0.0.1:{self.port}"})
        response = connection.getresponse()
        return response.status, response.read()

    def test_state_reflects_new_events(self):
        office_event.record(payload("UserPromptSubmit", cwd=str(self.project)))
        status, body = self.request(f"/state?token={self.token}")
        self.assertEqual((status, json.loads(body)["pm"]["status"]), (200, "working"))

    def test_page_and_modules_are_served(self):
        self.assertEqual(self.request(f"/?token={self.token}")[0], 200)
        self.assertEqual(self.request("/static/main.mjs")[0], 200)

    def test_refusals(self):
        self.assertEqual(self.request("/state")[0], 403)
        self.assertEqual(self.request("/state?token=wrong")[0], 403)
        self.assertEqual(self.request(f"/state?token={self.token}", host="evil.example")[0], 403)
        self.assertEqual(self.request("/static/../scripts/office.py")[0], 404)
        self.assertEqual(self.request("/nope")[0], 404)
        self.assertEqual(self.request(f"/state?token={self.token}", method="POST")[0], 501)

    def test_expiry(self):
        now = time.time()
        self.assertFalse(self.server.expired(now))
        self.assertTrue(self.server.expired(now + office_server.IDLE_SECONDS + 1))
        for event in ("UserPromptSubmit", "SessionEnd"):
            office_event.record(payload(event, cwd=str(self.project)))
        self.server.refresh()
        self.assertTrue(self.server.expired(time.time() + office_server.ENDED_GRACE_SECONDS + 1))

    def test_close_removes_only_its_own_folder(self):
        office_store.write_server(self.folder, {"port": 2, "token": "newer"})
        self.server.cleanup()
        self.assertTrue(self.folder.exists())
        office_store.write_server(self.folder, {"port": self.port, "token": self.token})
        self.server.cleanup()
        self.assertFalse(self.folder.exists())


class LaunchTests(OfficeCase):
    def test_second_open_reuses_the_server_and_close_cleans_up(self):
        with mock.patch.object(office.webbrowser, "open", return_value=False):
            first = office.open_office(self.project)
            record = office_store.read_server(self.folder)
            self.addCleanup(office.stop, self.project)
            self.assertEqual(office.open_office(self.project), first)
        self.assertEqual(office_store.read_server(self.folder), record)
        office.stop(self.project)
        self.assertFalse(self.folder.exists())
        deadline = time.time() + office_server.WATCH_SECONDS + 10
        while office.answering(record) and time.time() < deadline:
            time.sleep(0.2)
        self.assertIsNone(office.answering(record), "the server did not exit after close")

    def test_dead_record_starts_a_new_server(self):
        self.open_office()
        with mock.patch.object(office.webbrowser, "open", return_value=True):
            url = office.open_office(self.project)
        self.addCleanup(office.stop, self.project)
        self.assertNotIn("token=t&", url + "&")


class ReviewRegressionTests(OfficeCase):
    def setUp(self):
        super().setUp()
        self.office = office_state.Office(["code-reviewer"])
        self.now = 1000.0

    def apply(self, event, step=1, session="s1", **extra):
        self.now += step
        self.office.apply({"t": self.now, "ev": event, "session": session, **extra})
        return self.office.snapshot(self.now)

    def dispatch(self, label, **extra):
        return self.apply("PreToolUse", tool="Agent", want="code-reviewer", label=label, **extra)

    def start(self, agent, **extra):
        return self.apply("SubagentStart", agent=agent, type="code-reviewer", **extra)

    def test_record_of_a_dead_server_stops_recording_and_is_removed(self):
        self.open_office()
        stale = time.time() - office_store.STALE_SECONDS - 1
        os.utime(self.folder / office_store.SERVER_FILE, (stale, stale))
        office_event.record(payload("Stop", cwd=str(self.project)))
        self.assertFalse(self.folder.exists())

    def test_watch_cycle_keeps_the_record_fresh(self):
        server = office_server.create(self.project)
        self.addCleanup(server.server_close)
        os.utime(self.folder / office_store.SERVER_FILE, (1, 1))
        self.assertTrue(server.tick(time.time()))
        self.assertTrue(office_store.is_open(self.folder))

    def test_late_tool_start_keeps_the_approval_wait(self):
        self.apply("PermissionRequest", tool="Bash")
        self.assertEqual(self.apply("PreToolUse", step=0.2, tool="Bash")["pm"]["status"], "awaiting")
        self.apply("SubagentStart", agent="a1", type="code-reviewer")
        self.apply("PermissionRequest", agent="a1", type="code-reviewer", tool="Edit")
        snapshot = self.apply("PreToolUse", step=0.2, agent="a1", type="code-reviewer", tool="Edit")
        self.assertEqual(snapshot["engineers"][0]["status"], "awaiting")

    def test_start_written_before_its_dispatch_still_gets_the_title(self):
        self.start("a1")
        self.assertEqual(self.dispatch("Review")["engineers"][0]["task"], "Review")
        self.apply("SubagentStop", agent="a1", type="code-reviewer")
        self.assertEqual(self.start("a2", step=60)["engineers"][0]["task"], "")

    def test_failed_dispatch_does_not_label_the_next_agent(self):
        self.dispatch("Denied")
        self.apply("PostToolUseFailure", tool="Agent", want="code-reviewer", label="Denied")
        self.assertEqual(self.start("a1")["engineers"][0]["task"], "")

    def test_late_events_do_not_resurrect(self):
        self.start("a1")
        self.apply("SubagentStop", agent="a1", type="code-reviewer")
        snapshot = self.apply("PostToolUse", agent="a1", type="code-reviewer", tool="Read")
        self.assertEqual((snapshot["engineers"][0]["status"], len(snapshot["tasks"])), ("idle", 1))
        self.apply("SessionEnd")
        self.assertEqual(self.apply("Stop")["pm"]["sessions"], [])
        self.assertTrue(self.office.all_sessions_ended())
        self.assertEqual(len(self.apply("SessionStart")["pm"]["sessions"]), 1)

    def test_approval_wait_does_not_expire(self):
        self.apply("PermissionRequest", tool="Bash")
        self.start("a1")
        self.apply("PermissionRequest", agent="a1", type="code-reviewer", tool="Edit")
        snapshot = self.office.snapshot(self.now + office_state.SILENT_SECONDS * 2)
        self.assertEqual((snapshot["pm"]["status"], snapshot["engineers"][0]["status"]), ("awaiting", "awaiting"))

    def test_pm_stays_busy_while_its_engineer_works(self):
        self.apply("UserPromptSubmit")
        self.start("a1")
        snapshot = self.apply("PreToolUse", step=office_state.SILENT_SECONDS - 5, agent="a1", type="code-reviewer", tool="Read")
        self.assertEqual(self.office.snapshot(snapshot["now"] + 60)["pm"]["status"], "working")

    def test_idle_notification_clears_a_stuck_state(self):
        self.apply("UserPromptSubmit")
        self.assertEqual(self.apply("Notification", note="idle_prompt")["pm"]["status"], "idle")
        self.apply("UserPromptSubmit")
        self.assertEqual(self.apply("Notification", note="auth_success")["pm"]["status"], "working")

    def test_model_reaches_the_engineer(self):
        self.dispatch("Review", model="haiku")
        self.assertEqual(self.start("a1")["engineers"][0]["model"], "haiku")
        event = office_event.event_of(payload("PreToolUse", tool_name="Agent", tool_input={"model": "opus"}))
        self.assertEqual(event["model"], "opus")

    def test_test_pose_needs_a_test_runner(self):
        for command in ("ls tests/", "git add tests/x.py"):
            self.assertEqual(office_event.pose_of("Bash", {"command": command}), "run", command)
        for command in ("npm test", "python3 -m unittest", "dotnet test", "npx vitest"):
            self.assertEqual(office_event.pose_of("Bash", {"command": command}), "test", command)

    def test_path_of_an_unknown_tool_is_not_a_label(self):
        self.assertEqual(office_event.label_of("mcp__web__get", {"path": "/reset/" + SECRET}), "")
        self.assertEqual(office_event.label_of("Grep", {"path": "/a/src"}), "src")

    def test_a_foreign_service_on_the_old_port_is_not_an_office(self):
        listener = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(listener.close)

        def answer():
            connection, _ = listener.accept()
            connection.recv(1024)
            connection.sendall(b"not http\r\n\r\n")
            connection.close()

        threading.Thread(target=answer, daemon=True).start()
        self.assertIsNone(office.answering({"port": listener.getsockname()[1], "token": "t"}))

    def test_worktrees_of_two_bare_repositories_stay_apart(self):
        roots = []
        for name in ("a.git", "b.git"):
            metadata = self.tmp / "repos" / name / "worktrees" / "wt"
            metadata.mkdir(parents=True)
            (metadata / "commondir").write_text("../..\n")
            worktree = self.tmp / f"wt-{name}"
            worktree.mkdir()
            (worktree / ".git").write_text(f"gitdir: {metadata}\n")
            roots.append(office_store.project_root(worktree))
        self.assertNotEqual(*roots)


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    def test_every_event_is_registered(self):
        for event in office_state.EVENTS:
            handlers = [hook for group in self.hooks.get(event, []) if group.get("matcher") != "Bash"
                        for hook in group["hooks"] if EVENT_SCRIPT in hook["command"]]
            self.assertEqual(len(handlers), 1, event)
            self.assertEqual(handlers[0].get("async", False), event != "SessionEnd", event)

    def test_not_ported_to_other_agents(self):
        self.assertIn(EVENT_SCRIPT, build_hooks.UNPORTED_SCRIPTS)

    def test_left_out_of_the_lite_edition(self):
        self.assertIn("office", build_lite.EXCLUDED_SKILLS)
        self.assertFalse((ROOT / "lite" / "skills" / "office").exists())


class PageTests(unittest.TestCase):
    def test_page_logic(self):
        node = shutil.which("node")
        self.assertIsNotNone(node, "node is required for the office page tests")
        run = subprocess.run([node, "--test", str(ROOT / "tests" / "office_web.test.mjs")],
                             capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stdout[-4000:] + run.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
