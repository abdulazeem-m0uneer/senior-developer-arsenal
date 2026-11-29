"""Tests for the opt-in idle-tail lesson guard (hooks/guard_idle_tail.py, wired in guard_lessons)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
sys.path.insert(0, str(HOOKS))

import guard_idle_tail  # noqa: E402
import guard_lessons  # noqa: E402

ENTRY = {"rule": "idle-tail", "lesson": "G123", "min_version": "1.42.0"}

REFUSED = r"""tail -f /dev/null
tail -F /dev/null
tail /dev/null -f
tail -n0 -f /dev/null
tail -fn0 /dev/null
tail -f -n 0 /dev/null
tail -n 0 --follow /dev/null
tail --follow=name /dev/null
tail -f -s 5 /dev/null
tail -f -- /dev/null
tail -f --max-unchanged-stats 3 /dev/null
tail --pid=$(echo ')') -f /dev/null
tail -f "/dev/null"
tail --pid=123 -f /dev/null
tail -f --pid=123 /dev/null
tail -f /dev/null --pid=123
tail --pid 123 -f /dev/null
tail --pid="$P" -f /dev/null
tail --pid=$(cat x.pid) -f /dev/null; cat x.rc
tail --pid=$(cat $L/e2e-$(git rev-parse --short HEAD).pid) -f /dev/null
tail --pid=$(pgrep -n -f 'node run.mjs' -u $(id -u) 2>/dev/null || echo 1) -f /dev/null 2>/dev/null
tail -n $((N+1)) -f /dev/null
tail -f /dev/null --pid=$(cat x.pid)
timeout $(cat limit) tail -f /dev/null
x="$(cat y)"; timeout 3 tail -f /dev/null
P=5; tail --pid=$P -f /dev/null
tail -f /dev/null 2>/dev/null
tail -f /dev/null 2>&1
tail -f /dev/null >/dev/null &
timeout 30 tail -f /dev/null
timeout 600 tail --pid=$PID -f /dev/null; echo rc=$?
timeout -k 5 30 tail -f /dev/null
nice -n 19 tail -f /dev/null
setsid tail -f /dev/null
busybox tail -f /dev/null
/usr/bin/tail -f /dev/null
command tail -f /dev/null
env A=1 tail -f /dev/null
stdbuf -oL tail -f /dev/null
while true; do timeout 10 tail -f /dev/null; check; done
for i in 1 2 3; do timeout 20 tail -f /dev/null; ls; done
until [ -f x ]; do timeout 5 tail -f /dev/null; done
tail -f /dev/null &
tail -f /dev/null | head -1
bash -c 'tail -f /dev/null'
timeout 9 sh -c "tail -f /dev/null"
read -t 10 < <(tail -f /dev/null)
read -t 10 <> <(tail -f /dev/null)
read -t 10 < <(timeout 9 tail -f /dev/null)
exec 3< <(tail -f /dev/null); read -t 5 -u 3
cat <(sleep 1) <(tail -f /dev/null)
x=$(timeout 3 tail -f /dev/null)
(timeout 3 tail -f /dev/null)
( sleep 1; tail -f /dev/null ) &
f() { timeout 5 tail -f /dev/null; }; f
cd /x && timeout 5 tail -f /dev/null && ls""".split("\n")

PASSES = r"""tail -f app.log
tail -f app.log 2>/dev/null
tail -f app.log 2> /dev/null
tail -f app.log >/dev/null
tail -f app.log &>/dev/null
tail -f app.log < /dev/null
tail -f < /dev/null
tail -f app.log /dev/null
tail -n 5 app.log < /dev/null
tail -n 20 /dev/null
tail -5 log 2> /dev/null
tail --pid=123 -f app.log
timeout 60 tail --pid=123 -f build.log
tail --pid=123 /dev/null
tail -c 100 -f /var/log/x
tail -f $LOG
tail --pid=$(cat x.pid) -f app.log
tail -f $(ls -t *.log | head -1) 2>/dev/null
echo "$(ls) tail -f /dev/null"
git commit -m 'wait with $(cat p) tail -f /dev/null'
tail -n -f /dev/null
tail -s -f /dev/null
tail -f -- /dev/null -x
sleep 5
docker run -d alpine tail -f /dev/null
docker exec c tail -f /dev/null
kubectl run x --image=alpine -- tail -f /dev/null
git commit -m 'never use tail -f /dev/null'
echo "tail -f /dev/null"
grep -rn 'tail -f /dev/null' .
rg "tail --pid=1 -f /dev/null" src
ps aux | grep '[t]ail -f /dev/null'
diff <(tail -n 5 a) <(tail -n 5 /dev/null)
grep x <(tail -f app.log) 2>/dev/null
python3 wait.py tail -f /dev/null
tail
tail -f""".split("\n") + ["cat > x.sh <<'EOF'\ntail -f /dev/null\nEOF"]


class IdleTailTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "project" / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 42, 0))):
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
                self.assertEqual((hit.rule, hit.lesson), ("idle-tail", "G123"))

    def test_passes(self):
        for command in PASSES:
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_reason_names_what_to_use_and_an_entry_may_replace_it(self):
        reason = self.judge("tail -f /dev/null").reason
        for word in ("Monitor", "run_in_background", "plain sleep", "kill -0", "recorded pid"):
            self.assertIn(word, reason)
        self.registry(dict(ENTRY, reason="Wait another way."))
        self.assertEqual(self.judge("tail -f /dev/null").reason, "Wait another way.")

    def test_off_without_an_entry_when_disabled_and_on_an_older_hook(self):
        self.registry()
        self.assertIsNone(self.judge("tail -f /dev/null"))
        self.registry(dict(ENTRY, enabled=False))
        self.assertIsNone(self.judge("tail -f /dev/null"))
        self.registry(ENTRY)
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 41, 2)):
            self.assertIsNone(self.judge("tail -f /dev/null"))

    def test_the_entry_is_usable(self):
        self.assertEqual([p for p in guard_lessons.registry_problems(str(self.dir / "project")) if "idle-tail" in p], [])

    def test_a_long_line_of_nested_substitutions_is_judged_at_once(self):
        self.assertIsNotNone(self.judge("cat " + "<(sleep 1) " * 500 + "<(tail -f /dev/null)"))
        self.assertIsNone(self.judge("cat " + "<(" * 3000 + " tail -f app.log"))

    def test_a_hostile_line_is_not_parsed_again_but_a_long_here_document_is_dropped_first(self):
        with mock.patch.object(guard_idle_tail, "idles", side_effect=AssertionError("parsed")):
            self.assertIsNone(guard_idle_tail.problem("tail /dev/null " + "$(" * 10000, {}, guard_lessons.commands))
        body = "x" * 30000
        self.assertIsNotNone(self.judge(f"cat > f <<'EOF'\n{body}\nEOF\ntail -f /dev/null"))


if __name__ == "__main__":
    unittest.main()
