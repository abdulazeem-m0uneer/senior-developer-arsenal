"""Tests for the opt-in buffered-follow lesson guard (hooks/guard_buffered_follow.py, wired in guard_lessons)."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
sys.path.insert(0, str(HOOKS))

import guard_buffered_follow  # noqa: E402
import guard_lessons  # noqa: E402

ENTRY = {"rule": "buffered-follow", "lesson": "L406", "min_version": "1.41.0"}
FOLLOW = "tail -n 0 -F bus/inbox.md 2>/dev/null | grep --line-buffered '^20' | "
GNU = {"awk": "/usr/bin/gawk", "cut": "/usr/bin/cut", "tr": "/usr/bin/tr", "head": "/usr/bin/head", "uniq": "/usr/bin/uniq"}
RUST = {"awk": "/usr/bin/mawk", **{n: f"/usr/lib/cargo/bin/coreutils/{n}" for n in ("cut", "tr", "head", "uniq")}}


class FollowCase(unittest.TestCase):
    """A project whose registry names buffered-follow, a 1.41.0 hook, and a fixed set of installed tools."""

    tools = RUST

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.project = self.dir / "project"
        (self.project / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 41, 0)),
                      mock.patch.object(guard_buffered_follow, "installed", lambda name: self.tools.get(name, ""))):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
        self.registry(ENTRY)

    def registry(self, *guards):
        (self.project / ".agents" / "lesson-guards.json").write_text(json.dumps({"guards": list(guards)}),
                                                                     encoding="utf-8")

    def bash(self, command):
        return guard_lessons.judge(command, str(self.project))

    def monitor(self, command):
        return guard_lessons.judge_outbound("Monitor", {"command": command}, str(self.project))

    def refused(self, command, stage, judge=None):
        for judged in ([judge] if judge else [self.bash, self.monitor]):
            hit = judged(command)
            self.assertIsNotNone(hit, command)
            self.assertEqual((hit.rule, hit.lesson), ("buffered-follow", "L406"), command)
            self.assertIn(f"`{stage}`", hit.reason, command)

    def passes(self, command, judge=None):
        for judged in ([judge] if judge else [self.bash, self.monitor]):
            self.assertIsNone(judged(command), command)


class RealMistakes(FollowCase):
    def test_the_monitor_that_hid_the_parked_replies(self):
        self.refused("cd /p; n=$(cat mark.txt); tail -n +$((n+1)) -F inbox-commander.md 2>/dev/null | "
                     "grep -iE --line-buffered 'PARKED|NOT-SAFE' | cut -c1-260", "cut")

    def test_mawk_with_fflush_still_buffers_its_input(self):
        self.refused("tail -n +4607 -F inbox.md 2>/dev/null | awk 'toupper($0) ~ /BLOCKER|SPEED/ "
                     "{print substr($0,12,260); fflush()}'", "awk")

    def test_waiting_for_the_file_then_following_it(self):
        self.refused("f=/r/live.jsonl; while [ ! -f $f ]; do sleep 20; done; tail -n +1 -f $f | "
                     "grep --line-buffered -E '\"step\":\"(STOP|PASS)' | cut -c1-400", "cut")


class Stages(FollowCase):
    def test_stages_that_hold_their_output(self):
        for stage, name in (("cut -c1-9", "cut"), ("stdbuf -oL cut -c1-9", "cut"), ("head -n 5", "head"), ("head", "head"),
                            ("head -5", "head"), ("stdbuf -oL head -n 5", "head"), ("sed 's/a/b/'", "sed"),
                            ("sed -n '/u/p'", "sed"), ("awk '{print; fflush()}'", "awk"), ("stdbuf -oL awk '{print}'", "awk"),
                            ("mawk '{print; fflush()}'", "mawk"), ("gawk '{print}'", "gawk"), ("grep x", "grep"),
                            ("rg x", "rg"), ("jq -r .a", "jq"), ("uniq", "uniq"), ("sort -u", "sort"), ("stdbuf -oL sort", "sort"),
                            ("perl -ne 'print'", "perl"), ("python3 -c 'import sys'", "python3"), ("nl", "nl"), ("stdbuf -i0 cut -c1", "cut")):
            self.refused(FOLLOW + stage, name)

    def test_stages_measured_safe(self):
        for stage in ("sed -u 's/a/b/'", "sed -nu p", "sed --unbuffered p", "stdbuf -oL sed p", "mawk -W interactive '{print}'",
                      "awk -Winteractive '{print}'", "awk -W interactive '{print}'", "grep --line-buffered x",
                      "grep -iE --line-buffered 'a|b'", "rg --line-buffered x", "jq --unbuffered -r .a", "python3 -u -c 'x'",
                      "python3 -c 'print(1, flush=True)'", "PYTHONUNBUFFERED=1 python3 -c 'x'", "python3 filter.py",
                      "perl -ne '$|=1; print'", "stdbuf -o0 grep x", "cat", "tee log", "tr a b", "gawk '{print; fflush()}'",
                      "while read -r l; do echo \"$l\"; done", "head -1", "head -n1", "head -n 1", "head --lines=1",
                      "grep -q x", "grep -m1 x", "grep -m 1 x", "grep --max-count=1 x", "node f.js"):
            self.passes(FOLLOW + stage)

    def test_a_middle_stage_counts(self):
        self.refused("tail -f x | cut -c1-9 | grep --line-buffered y", "cut")

    def test_the_reason_names_the_safe_stages(self):
        reason = self.bash(FOLLOW + "cut -c1-9").reason
        for safe in ("grep --line-buffered", "sed -u", "mawk -W interactive", "jq --unbuffered", "python3 -u"):
            self.assertIn(safe, reason)


class ReviewRoundOne(FollowCase):
    def test_grep_that_stops_at_the_first_match_in_a_cluster(self):
        for stage in ("grep -Em1 x", "grep -im1 x", "egrep -m1 x", "fgrep -iq x", "grep --quiet x", "grep --silent x", "grep -Eq x"):
            self.passes(FOLLOW + stage)
        for stage, name in (("egrep x", "egrep"), ("fgrep x", "fgrep"), ("grep -e --line-buffered", "grep"), ("grep -m10 x", "grep")):
            self.refused(FOLLOW + stage, name)

    def test_text_inside_heredocs_quotes_and_comments_is_not_run(self):
        for command in ("msg=$(cat <<'EOF'\n1) the watcher\ntail -f x | cut -c1-9\nEOF\n)",
                        'n=$(grep -c "a)" f); echo "run; tail -f x | cut -c1-9"',
                        "grep -c ')' f; git commit -m 'run; tail -f x | cut'",
                        "ls # first; tail -f x | cut -c1-9", "# tail -f x | cut -c1-9\nls"):
            self.passes(command)
        self.refused("ls # first\ntail -f x | cut -c1-9", "cut")

    def test_nested_expansions_are_one_word(self):
        self.refused("tail -n +$((n+$(cat $(ls m)))) -F x | cut -c1-9", "cut")

    def test_follow_flags_in_clusters(self):
        for source in ("journalctl -fu nginx", "journalctl -fn0", "journalctl -qfu a", "docker logs -ft c", "docker logs -fn 10 c",
                       "kubectl logs --follow=true p", "dmesg -wT", "dmesg -Tw", "dmesg -W", "dmesg --follow", "dmesg --follow-new",
                       "inotifywait --monitor d", "inotifywait -qm d", "podman logs -f c", "docker-compose logs -f a",
                       "docker compose -f a.yml logs -f b", "docker container logs -f c", "docker -H h logs -f c"):
            self.refused(source + " | cut -c1-9", "cut")
        for source in ("journalctl -uf", "journalctl -n 5 -u f", "kubectl -n logs apply -f k.yml", "docker build -t logs -f Dockerfile .",
                       "kubectl logs --follow=false p", "docker compose -f logs up", "docker logs -n 5 c", "docker logs"):
            self.passes(source + " | cut -c1-9")

    def test_a_bash_source_bound_to_a_pid_ends(self):
        command = "tail --pid=$! -f log | sort"
        self.passes(command, self.bash)
        self.refused(command, "sort", self.monitor)

    def test_stages_that_stop_or_flush_by_themselves(self):
        for stage in ("sed -n '/ready/{p;q}'", "sed '/x/q'", "sed 5q", "perl -ne 'print; exit if /x/'", "perl -ne 'STDOUT->autoflush(1); print'",
                      "head -c 3", "head --bytes=3", "python3 -c 'import sys; sys.stdout.reconfigure(line_buffering=True)'",
                      "python3 -c 'import sys; print(1, file=sys.stderr)'", "python3 -uc x", "python -u -c x"):
            self.passes(FOLLOW + stage)
        for stage, name in (("sed s/q/b/", "sed"), ("sed -e 's/u/x/'", "sed"), ("sed -n /u/p", "sed"), ("python3 -Ic x", "python3"), ("python -c x", "python")):
            self.refused(FOLLOW + stage, name)

    def test_stdbuf_is_trusted_only_where_it_works(self):
        for stage, name in (("stdbuf -oL python3 -c x", "python3"), ("stdbuf -oL perl -ne print", "perl"), ("stdbuf -oL rg x", "rg"),
                            ("stdbuf -oL tail -n +1", "tail"), ("stdbuf -oL mawk '{print}'", "mawk")):
            self.refused(FOLLOW + stage, name)
        for stage in ("stdbuf -oL jq .a", "stdbuf -oL gawk '{print}'", "stdbuf --output=0 sed p"):
            self.passes(FOLLOW + stage)

    def test_every_listed_tool_holds(self):
        for name in sorted(guard_buffered_follow.BLOCK_TOOLS | guard_buffered_follow.NEEDS_ALL_INPUT):
            self.refused(FOLLOW + name + " x", name)
        self.assertEqual(guard_buffered_follow.BLOCK_TOOLS, set("cut nl fold rev uniq expand unexpand pr colrm od".split()))
        self.assertEqual(guard_buffered_follow.NEEDS_ALL_INPUT, set("sort tac wc column shuf fmt".split()))
        self.refused(FOLLOW + "tail -n +1", "tail")

    def test_shell_scripts_two_levels_deep(self):
        self.refused("bash -lc 'tail -f x | cut -c1-9'", "cut")
        self.refused("sh -c \"bash -c 'tail -f x | cut -c1-9'\"", "cut")

    def test_a_command_too_long_to_judge_passes(self):
        self.passes("tail -f x | cut -c1-9 " + "a" * guard_buffered_follow.MAX_CHARS)


class ReviewRoundTwo(FollowCase):
    def test_a_stage_that_ends_the_pipe_flushes_the_rest(self):
        for command in ("tail -f x | grep -m1 ready | cut -c1-80", "tail -f x | head -1 | cut -c1", "tail -f x | sed '/ready/q' | cut -c1-80",
                        "tail -f x | grep -m1 ready | awk '{print $2}'", "tail -f x | head -c 100 | od -c",
                        "docker logs -f c | sed '/ready/q' | tail -1", "journalctl -f | head -n1 | jq .",
                        "tail -f x | perl -ne 'print; exit' | sort", "tail -f x | grep -q y | sort"):
            self.passes(command)
        self.passes('tail -f log | while read -r l; do echo "$l"; [[ $l == *DONE* ]] && break; done | tail -5')
        self.refused('tail -f log | while read -r l; do for i in 1 2; do break; done; echo "$l"; done | tail -5', "tail")
        self.refused("tail -f x | cut -c1-80 | grep -m1 ready", "cut")
        self.refused("tail -f x | grep --line-buffered y | cut -c1-80", "cut")

    def test_more_stages_that_end_by_themselves(self):
        for stage in ("sed '/D/q1'", "sed '/D/Q'", "sed '/a/Iq'", "perl -ne 'print; last'", "python3 -c 'import sys; print(sys.stdin.readline())'",
                      "python3 -c 'for l in x: break'", "gawk '{print; exit}'", "grep -l x"):
            self.passes(FOLLOW + stage)
        self.refused(FOLLOW + "mawk '{print; exit}'", "mawk")

    def test_option_values_are_not_flags(self):
        self.passes("inotifywait -q -emodify f | cut -c1")
        self.passes("inotifywait -m -t 60 d | sort")
        self.passes("export PYTHONUNBUFFERED=1; tail -f x | python3 -c 'x'")

    def test_bounded_monitor_loops_with_a_sleep_end(self):
        for command in ("while read -r l; do echo $l; sleep 1; done < f | sort", "i=0; while [ $i -lt 5 ]; do sleep 1; i=$((i+1)); done | tail -1",
                        "until [ $i -ge 5 ]; do sleep 1; done | sort"):
            self.passes(command)

    def test_the_reason_speaks_of_every_stage(self):
        self.assertIn("every stage", self.bash(FOLLOW + "cut").reason)

    def test_comments_are_cut_in_linear_time(self):
        start = time.process_time()
        guard_buffered_follow.problem("|" + " #" * 9900 + "'", True)
        self.assertLess(time.process_time() - start, 0.3)


class AwkByMachine(FollowCase):
    def test_awk_is_judged_by_what_it_runs(self):
        for real, plain, flushed in (("/usr/bin/mawk", False, False), ("/usr/bin/gawk", False, True), ("/usr/bin/awk", False, True),
                                     ("/bin/busybox", True, True), ("", False, True)):
            self.tools = {"awk": real}
            for program, safe in (("'{print}'", plain), ("'{print; fflush()}'", flushed)):
                self.assertEqual(self.bash(f"{FOLLOW}awk {program}") is None, safe, (real, program))


class InstalledTools(unittest.TestCase):
    def test_a_link_is_followed_to_the_program(self):
        with tempfile.TemporaryDirectory() as folder:
            real = Path(folder, "uutils-coreutils")
            real.write_text("#!/bin/sh\n", encoding="utf-8")
            real.chmod(0o755)
            Path(folder, "cut").symlink_to(real)
            with mock.patch.dict(os.environ, {"PATH": folder}):
                self.assertEqual(guard_buffered_follow.installed("cut"), str(real.resolve()))
                self.assertTrue(guard_buffered_follow.is_rust("cut"))
                self.assertEqual(guard_buffered_follow.installed("no-such-tool"), "")
                self.assertFalse(guard_buffered_follow.is_rust("no-such-tool"))


class GnuTools(FollowCase):
    tools = GNU

    def test_stdbuf_works_on_gnu_tools_and_awk_is_gawk(self):
        for stage in ("stdbuf -oL cut -c1-9", "stdbuf --output=L uniq", "stdbuf -o L tr a b", "stdbuf -oL head -n 5", "awk '{print; fflush()}'"):
            self.passes(FOLLOW + stage)

    def test_plain_gnu_tools_buffer(self):
        for stage, name in (("cut -c1-9", "cut"), ("tr a b", "tr"), ("awk '{print}'", "awk"), ("mawk '{print; fflush()}'", "mawk")):
            self.refused(FOLLOW + stage, name)


class Sources(FollowCase):
    def test_sources_that_never_end(self):
        for source in ("tail -f x", "tail -F x", "tail -n 0 -f x", "tail -n5 -F x", "tail -fn 5 x", "tail -qF x", "tail --follow=name x", "sudo tail -f x",
                       "journalctl -u a -f", "journalctl --follow", "inotifywait -m d", "docker logs -f c", "docker compose logs --follow a",
                       "kubectl logs -f p", "kubectl -n a logs p --follow", "dmesg -w", "tail -f x 2>/dev/null"):
            self.refused(source + " | cut -c1-9", "cut")

    def test_sources_that_end(self):
        for source in ("tail -n 5 x", "tail -1 feed", "cat x", "grep -f patterns x", "journalctl -u f -n 5", "docker logs c", "git log --follow f",
                       "docker run -f x", "echo tail -f x", "ls -f", "printf 'tail -f x'", "kubectl apply -f x", "inotifywait d"):
            self.passes(source + " | cut -c1-9")

    def test_a_pipeline_after_the_followed_one_is_not_judged(self):
        self.passes("tail -f x > log & cat y | cut -c1-9")

    def test_a_shell_script_is_read(self):
        self.refused("bash -c 'tail -f x | cut -c1-9'", "cut")

    def test_text_in_a_heredoc_or_quotes_is_not_run(self):
        self.passes("cat > n.md <<'EOF'\ntail -f x | cut -c1-9\nEOF")
        self.passes("lessons add --mistake 'tail -f x | cut -c1-9'")

    def test_bash_with_a_timeout_flushes_at_its_end_and_a_monitor_does_not(self):
        command = "timeout 60 tail -f x | cut -c1-9"
        self.passes(command, self.bash)
        self.refused(command, "cut", self.monitor)


class Loops(FollowCase):
    def test_a_monitor_loop_that_prints_into_a_buffering_stage(self):
        for loop in ("while true; do date; sleep 5; done | cut -c1-9", "while :; do a; done | cut -c1-9",
                     "until [ -f x ]; do date; sleep 5; done | cut -c1-9", "while [ 1 ]; do a; sleep 1; done | cut",
                     "while true; do for f in a; do echo $f; done; done | cut", "while 1; do a; done | cut"):
            self.refused(loop, "cut", self.monitor)
            self.passes(loop, self.bash)

    def test_a_followed_file_read_by_a_loop(self):
        self.refused("tail -F x | while read -r l; do echo \"$l\"; done | cut -c1-9", "cut")

    def test_pipelines_inside_the_loop_end_each_time(self):
        self.passes("while true; do tail -1 x | cut -c1-9; sleep 5; done")
        self.passes("while true; do n=$(wc -l < x | tr -d ' '); echo $n; sleep 5; done")
        self.passes("while true; do for f in a b; do echo $f; done | sort; sleep 5; done")
        self.passes("while read -r l; do echo $l; done < f | cut -c1-9")
        self.passes("for f in a b; do echo $f; done | cut -c1-9")
        self.passes("while [ $i -lt 5 ]; do echo $i; i=$((i+1)); done | sort")
        self.passes("while true; do while [ $i -lt 5 ]; do echo $i; i=$((i+1)); done | sort; sleep 9; done")
        self.passes('while [ -n "$p" ] && read -r l; do echo $l; done < f | sort')
        self.passes("while IFS= read -r l; do echo $l; done < f | sort")
        self.passes("for f in a b; do echo $f; sleep 1; done | sort")
        self.passes("select f in a b; do break; done | sort")


class Wiring(FollowCase):
    def test_off_until_a_registry_names_it(self):
        self.registry()
        self.passes(FOLLOW + "cut -c1-9")

    def test_an_older_hook_skips_the_entry(self):
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 40, 0)):
            self.passes(FOLLOW + "cut -c1-9")

    def test_the_entry_is_valid(self):
        self.assertEqual(guard_lessons.registry_problems(str(self.project)), [])

    def test_an_entry_reason_wins(self):
        self.registry({**ENTRY, "reason": "own words"})
        self.assertEqual(self.bash(FOLLOW + "cut -c1-9").reason, "own words")
        self.assertEqual(self.monitor(FOLLOW + "cut -c1-9").reason, "own words")

    def test_only_bash_and_monitor_are_judged(self):
        for tool in ("SendMessage", "Write", "Agent"):
            self.assertIsNone(guard_lessons.judge_outbound(tool, {"command": FOLLOW + "cut", "message": FOLLOW + "cut"},
                                                           str(self.project)))

    def test_odd_monitor_input_passes(self):
        for value in (None, {}, {"command": None}, {"command": 5}, {"command": ""}, []):
            self.assertIsNone(guard_lessons.judge_outbound("Monitor", value, str(self.project)))

    def test_it_never_raises(self):
        with mock.patch.object(guard_buffered_follow, "held_stage", side_effect=RuntimeError("boom")):
            self.assertIsNone(guard_buffered_follow.problem(FOLLOW + "cut", True))

    def test_a_long_hostile_command_is_fast(self):
        for command in ("tail -f x" + " | cat" * 20000, "while true; do " * 5000 + "tail -f x | cut", "tail -f " * 20000):
            start = time.process_time()
            guard_buffered_follow.problem(command, True)
            self.assertLess(time.process_time() - start, 3)


if __name__ == "__main__":
    unittest.main()
