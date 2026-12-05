"""Tests for the opt-in desktop-kill lesson guard (hooks/guard_desktop_kill.py, wired in guard_lessons)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
sys.path.insert(0, str(HOOKS))

import guard_desktop_kill  # noqa: E402
import guard_lessons  # noqa: E402

ENTRY = {"rule": "desktop-kill", "lesson": "G129", "min_version": "1.44.3"}

REFUSED = r"""pkill gnome-shell
pkill -9 mutter
pkill -x X
pkill Hyprland; echo ok
pkill windsurf
pkill -u me -f codium
pkill -f code
pkill code
pkill -f 'code --type=renderer'
pkill -f /usr/share/code/code
pkill -9 -f 'cursor'
killall -9 Xorg
killall code
killall -s KILL cursor
killall -u me gnome-session-binary
kill $(pgrep -f code)
kill -9 `pidof gnome-shell`
kill -9 $(pidof Xorg) 1
pgrep -f code | xargs kill -9
pgrep gdm | xargs -r kill
pidof gnome-shell | xargs kill
sudo pkill -9 sddm
sudo env A=1 setsid killall Xwayland
timeout 5 pkill kwin_wayland
nice -n 5 pkill labwc
bash -c 'pkill -f gnome-shell'
sh -c "killall plasmashell"
systemctl restart gdm
systemctl --user restart gnome-shell.service
sudo systemctl stop display-manager
systemctl kill lightdm.service
systemctl restart plasma-plasmashell
systemctl --user restart plasma-kwin_wayland.service
systemctl restart gnome-shell-x11
systemctl restart code
loginctl terminate-session 2
loginctl kill-session c1
loginctl terminate-user 1000
loginctl kill-user me
cd /x && sudo loginctl kill-user me && ls
busybox pkill sway
setsid -f pkill sway
/bin/kill $(pgrep code)
killall -r 'gnome-sh.*'
pidof -o 1 gnome-shell | xargs kill
kill -9 $(pidof -s gnome-shell)
kill $(pgrep node) $(pgrep code)
kill $(cat x.pid) $(pgrep gdm)
pgrep -f code | head -1 | xargs kill
pgrep -f code | xargs -r -n 1 kill -9
pkill --full code
pkill code-insiders
pkill -f code-oss
pkill -f vscode
pkill -f .config/Code
killall vscodium
pkill mutter
pkill weston
pkill wayfire
pkill budgie-panel
pkill i3
killall gdm-wayland-session
killall xfce4-session
systemctl try-restart gdm
systemctl reload-or-restart sddm.service
systemctl restart gdm.socket
systemctl stop gnome-session.scope
systemctl stop graphical.target
systemctl --user restart org.gnome.Shell@wayland.service
systemctl --user restart plasmashell.service
systemctl restart gdm@seat0.service
systemctl restart sddm.greeter
systemctl restart user@1000.service
systemctl restart getty@tty1
systemctl -H host restart gdm
systemctl -t service restart gdm
systemctl --machine=box restart gdm
systemctl restart code.service
systemctl stop code.scope
systemctl stop cursor.socket
systemctl stop windsurf.target
pkill --full /usr/share/code/code""".split("\n")

PASSES = r"""kill 1234
kill -9 1234
kill $(cat x.pid)
kill -9 $(cat /tmp/a.pid)
kill $P
kill -0 $(cat x.pid)
kill $(pgrep node)
pkill node
pkill -x node
pkill -f vitest
pkill -f 'node run.mjs'
killall sleep
killall vitest
pgrep code
pgrep -f code
pidof gnome-shell
pgrep gdm | wc -l
pgrep node | xargs kill
systemctl status gdm
systemctl is-active gnome-shell
systemctl restart nginx
systemctl --user restart pipewire
systemctl restart code-server
loginctl list-sessions
loginctl show-session 2
echo 'pkill gnome-shell'
echo "kill $(pgrep code)"
grep -rn 'killall Xorg' .
git commit -m 'never pkill code'
code --version
docker restart gdm-test
kill 4242; pgrep code
kill 1 && pgrep -f gnome-shell
pgrep -f code | xargs -I{} echo kill {}
pkill -0 code
kill -0 $(pgrep code)
pkill -x gnome
pkill --exact gnome
pkill '('
pkill -f '(unclosed'
pidof -o gdm node | xargs kill
systemctl restart x-tools.service""".split("\n") + ["cat > x.sh <<'EOF'\npkill gnome-shell\nEOF", ""]


class DesktopKillTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "project" / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 3))):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
        self.registry(ENTRY)

    def registry(self, *guards):
        (self.dir / "project" / ".agents" / "lesson-guards.json").write_text(json.dumps({"guards": list(guards)}),
                                                                             encoding="utf-8")

    def judge(self, command):
        return guard_lessons.judge(command, str(self.dir / "project"))

    def test_refused(self):
        for command in REFUSED:
            with self.subTest(command=command):
                hit = self.judge(command)
                self.assertIsNotNone(hit)
                self.assertEqual((hit.rule, hit.lesson), ("desktop-kill", "G129"))

    def test_passes(self):
        for command in PASSES:
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_reason_names_the_power_save_state_and_what_to_read_and_an_entry_may_replace_it(self):
        reason = self.judge("pkill gnome-shell").reason
        for word in ("power-save", "loginctl", "ps --ppid", "wlopm", "wlr-randr", "ask the user"):
            self.assertIn(word, reason)
        self.registry(dict(ENTRY, reason="Ask first."))
        self.assertEqual(self.judge("pkill gnome-shell").reason, "Ask first.")

    def test_off_without_an_entry_when_disabled_and_on_an_older_hook(self):
        self.registry()
        self.assertIsNone(self.judge("pkill gnome-shell"))
        self.registry(dict(ENTRY, enabled=False))
        self.assertIsNone(self.judge("pkill gnome-shell"))
        self.registry(ENTRY)
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 2)):
            self.assertIsNone(self.judge("pkill gnome-shell"))

    def test_the_entry_is_usable(self):
        self.assertEqual([p for p in guard_lessons.registry_problems(str(self.dir / "project"))
                          if "desktop-kill" in p], [])

    def test_problem_returns_the_refusal_text_or_none(self):
        self.assertEqual(guard_desktop_kill.problem("killall Xorg", {}, guard_lessons.commands),
                         guard_desktop_kill.REASON)
        self.assertIsNone(guard_desktop_kill.problem("killall node", {}, guard_lessons.commands))
        self.assertIsNone(guard_desktop_kill.problem("", {}, guard_lessons.commands))

    def test_the_length_limit_is_inclusive(self):
        command = "pkill gnome-shell; true "
        at_limit = command + "x" * (guard_desktop_kill.MAX_CHARS - len(command))
        self.assertEqual(len(at_limit), guard_desktop_kill.MAX_CHARS)
        self.assertIsNotNone(self.judge(at_limit))
        self.assertIsNone(self.judge(at_limit + "x"))

    def test_a_hostile_line_is_not_parsed_but_a_long_here_document_is_dropped_first(self):
        with mock.patch.object(guard_desktop_kill, "kills_desktop", side_effect=AssertionError("parsed")):
            self.assertIsNone(guard_desktop_kill.problem("pkill gnome-shell " + "$(" * 10000, {},
                                                         guard_lessons.commands))
        body = "x" * 30000
        self.assertIsNotNone(self.judge(f"cat > f <<'EOF'\n{body}\nEOF\npkill gnome-shell"))


if __name__ == "__main__":
    unittest.main()
