"""Tests for the opt-in read-spin lesson guard (hooks/guard_read_spin.py, wired in guard_lessons)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
sys.path.insert(0, str(HOOKS))

import guard_lessons  # noqa: E402
import guard_read_spin  # noqa: E402

ENTRY = {"rule": "read-spin", "lesson": "G123", "min_version": "1.45.0"}

REFUSED = r"""read -t 5 </dev/zero
read -t 5 </dev//zero
read -t 5 </dev/./zero
read -t 5 <//dev/zero
read -t 5 < /dev/zero
read -t5 </dev/zero
read -rt 5 </dev/zero
read -r -t 5 x </dev/zero
read -t "$N" </dev/zero
read -t 0.5 </dev/zero
read -t 5 <"/dev/zero"
read -t 5 0</dev/zero
read -t 5 0< /dev/zero
read -t 5 <>/dev/zero
read -t 5 </dev/zero || true
read -t 5 </dev/zero 2>/dev/null
read -t 5 2>/dev/null </dev/zero
read -n 1 -t 5 </dev/zero
read -t 5 </dev/null
read -t 5 </dev/full
read -t 5 </dev/urandom
read -t 5 </dev/random
builtin read -t 5 </dev/zero
while kill -0 $P; do read -t 5 </dev/zero; done
until [ -f x ]; do read -t 10 _ </dev/zero || true; done
while read -t 5 </dev/zero; do ls; done
for i in 1 2 3; do read -t 5 </dev/zero; ls; done
while :; do check && break; read -t 20 -r _ < /dev/zero; done; echo done
bash -c 'read -t 5 </dev/zero'
timeout 590 bash -c 'while kill -0 $P; do read -t 5 </dev/zero; done'
(read -t 5 </dev/zero)
x=$(read -t 5 </dev/zero)
cd /x && read -t 5 </dev/zero && ls""".split("\n")

PASSES = r"""read -t 5 line
read -t 5 < fifo
read -t 5 -u 3
read -t 5 <&3
read -t 5 2>/dev/null
read -t 5 x 2> /dev/null < fifo
read -t 0 </dev/null
read -r line </dev/null
read -rp 'go? ' a </dev/zero
read -p -t </dev/null
read -t 5 < <(cmd </dev/zero)
read -t 5 3</dev/zero
read -t 5 -u 3 </dev/zero
read -t 5 <(cat </dev/zero)
read -p -t 5 </dev/zero
read -t 5 </dev/zero <&3
read x -t 5 </dev/zero
head -c 100 </dev/zero
dd if=/dev/zero of=x bs=1M count=1
timeout 5 cat </dev/zero
echo 'read -t 5 </dev/zero'
grep -rn 'read -t 5 </dev/zero' .
git commit -m 'never read -t 5 </dev/zero'
python3 read -t 5 </dev/null
./read -t 5 </dev/zero
sleep 5 </dev/null
while read -r line; do echo "$line"; done < file
read""".split("\n") + ["cat > x.sh <<'EOF'\nread -t 5 </dev/zero\nEOF"]


class ReadSpinTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "project" / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 45, 0))):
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
                self.assertEqual((hit.rule, hit.lesson), ("read-spin", "G123"))

    def test_passes(self):
        for command in PASSES:
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_reason_names_what_to_use_and_an_entry_may_replace_it(self):
        reason = self.judge("read -t 5 </dev/zero").reason
        for word in ("core", "run_in_background", "Monitor", "kill -0"):
            self.assertIn(word, reason)
        self.registry(dict(ENTRY, reason="Queue instead."))
        self.assertEqual(self.judge("read -t 5 </dev/zero").reason, "Queue instead.")

    def test_off_without_an_entry_when_disabled_and_on_an_older_hook(self):
        self.registry()
        self.assertIsNone(self.judge("read -t 5 </dev/zero"))
        self.registry(dict(ENTRY, enabled=False))
        self.assertIsNone(self.judge("read -t 5 </dev/zero"))
        self.registry(ENTRY)
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 0)):
            self.assertIsNone(self.judge("read -t 5 </dev/zero"))

    def test_the_entry_is_usable(self):
        self.assertEqual([p for p in guard_lessons.registry_problems(str(self.dir / "project")) if "read-spin" in p], [])

    def test_a_long_here_document_before_the_wait_is_dropped_first(self):
        self.assertIsNotNone(self.judge("cat > f <<'EOF'\n" + "x" * 9000 + "\nEOF\nread -t 5 </dev/zero"))

    def test_a_line_without_read_or_a_device_is_not_parsed(self):
        def parsed(text):
            raise AssertionError("parsed")
        for command in ("ls -t </dev/zero", "read x </dev/zero", "read -t 5 line", "x" * 9000 + " read -t 5 </dev/zero"):
            self.assertIsNone(guard_read_spin.problem(command, {}, parsed))


if __name__ == "__main__":
    unittest.main()
