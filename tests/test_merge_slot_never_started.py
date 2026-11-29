"""merge_slot.py may-update --never-started (checks proven never started on one head) and --holder-pid (a lease that ends
with its process). No real gh is ever called."""
import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

import test_merge_slot
from test_merge_slot import SlotTestCase, merge_slot

HEAD, NEW_HEAD = "a" * 40, "b" * 40
URL = "https://github.com/o/r/actions/runs/9/job/"


def check(name, conclusion, job, status="COMPLETED"):
    return {"name": name, "status": status, "conclusion": conclusion, "detailsUrl": f"{URL}{job}"}


def view(*checks, head=HEAD, state="OPEN", merge_state="BLOCKED"):
    return {"state": state, "mergeStateStatus": merge_state, "baseRefName": "development", "headRefOid": head,
            "statusCheckRollup": list(checks)}


BILLED = view(check("gate", "FAILURE", 11), check("tests", "FAILURE", 12), check("scan", "SKIPPED", 13))
OTHER = view(check("gate", "FAILURE", 21), head="c" * 40)
GREEN = view(check("gate", "SUCCESS", 31), head="d" * 40)


class ViewGh:
    def __init__(self, views):
        self.views = views

    def __call__(self, args):
        return (0, json.dumps(self.views.get(int(args[2]), GREEN))) if args[:2] == ["pr", "view"] else (1, "no api")


class LocalGateCase(SlotTestCase):
    def ask(self, pr, views, *extra, now=None):
        return self.run_cmd("may-update", str(pr), "--lane", f"l{pr}", *extra, gh=ViewGh(views), now=now)

    def proven(self, jobs="11,12", head=HEAD):
        return "--never-started", f"{head}:{jobs}"

    def holder(self):
        holder = self.data()["holder"]
        return holder and holder["pr"]


class NeverStartedTests(LocalGateCase):
    def test_without_the_proof_the_checks_count_as_failed(self):
        code, out, _ = self.ask(1, {1: BILLED})
        self.assertEqual((code, self.holder()), (1, None))
        self.assertIn("its checks failed", out)

    def test_the_proof_gives_the_slot_for_that_head(self):
        code, _, _ = self.ask(1, {1: BILLED}, *self.proven())
        self.assertEqual((code, self.holder()), (0, 1))

    def test_the_proof_clears_an_earlier_refusal_of_that_head(self):
        self.ask(1, {1: BILLED})
        code, _, _ = self.ask(1, {1: BILLED}, *self.proven())
        self.assertEqual((code, self.holder()), (0, 1))

    def test_another_lanes_refresh_keeps_the_holder(self):
        self.ask(1, {1: BILLED}, *self.proven())
        for command in (("status",), ("request", "2", "--lane", "b"), ("may-update", "2", "--lane", "b")):
            self.run_cmd(*command, gh=ViewGh({1: BILLED, 2: GREEN}))
            self.assertEqual(self.holder(), 1, command)

    def test_the_holders_own_later_call_needs_no_second_proof(self):
        self.ask(1, {1: BILLED}, *self.proven())
        self.assertEqual(self.ask(1, {1: BILLED})[0], 0)

    def test_another_pr_does_not_inherit_the_proof(self):
        self.ask(1, {1: BILLED}, *self.proven())
        self.run_cmd("release", "1", gh=ViewGh({1: BILLED}))
        code, _, _ = self.ask(2, {1: BILLED, 2: {**OTHER, "headRefOid": HEAD, "statusCheckRollup": BILLED["statusCheckRollup"]}})
        self.assertEqual((code, self.holder()), (1, None))

    def test_a_new_head_does_not_inherit_the_proof(self):
        self.ask(1, {1: BILLED}, *self.proven())
        moved = {**BILLED, "headRefOid": NEW_HEAD}
        _, out, _ = self.run_cmd("status", gh=ViewGh({1: moved}))
        self.assertIn("released: #1 its checks failed", out)
        self.assertIsNone(self.holder())
        self.assertNotIn("1", self.data().get("never_started", {}))

    def test_a_new_proof_for_a_new_head_replaces_the_old_one(self):
        self.ask(1, {1: BILLED}, *self.proven())
        moved = view(check("gate", "FAILURE", 51), head=NEW_HEAD)
        self.assertEqual(self.ask(1, {1: moved}, *self.proven("51", NEW_HEAD))[0], 0)
        self.run_cmd("status", gh=ViewGh({1: moved}))
        self.assertEqual((self.holder(), self.data()["never_started"]["1"]["head"]), (1, NEW_HEAD))

    def test_a_refresh_that_read_the_checks_before_the_proof_does_not_drop_the_pr(self):
        self.ask(2, {2: GREEN})
        self.run_cmd("request", "1", "--lane", "a", gh=ViewGh({1: view(check("gate", "", 11, status="QUEUED")), 2: GREEN}))
        outer = self

        class Racing(ViewGh):
            raced = False

            def __call__(self, args):
                if not Racing.raced:
                    Racing.raced = True
                    outer.ask(1, {1: BILLED, 2: GREEN}, *outer.proven())
                return super().__call__(args)

        self.run_cmd("status", gh=Racing({1: BILLED, 2: {**GREEN, "state": "MERGED"}}))
        self.assertEqual(self.holder(), 1)

    def test_a_changed_proof_never_hides_a_real_failed_check(self):
        lint = check("lint", "FAILURE", 14)
        for proof, checks in ((self.proven("12,11"), view(*BILLED["statusCheckRollup"], lint)),
                              (self.proven("11,12,13"), view(*BILLED["statusCheckRollup"], lint)),
                              (self.proven("51", NEW_HEAD), view(check("gate", "FAILURE", 51), lint, head=NEW_HEAD)),
                              (self.proven("11", NEW_HEAD), BILLED)):
            self.run_cmd("reset", "--yes")
            self.ask(1, {1: BILLED}, *self.proven())
            code, _, _ = self.ask(1, {1: checks}, *proof)
            self.assertEqual((code, self.holder()), (1, None), proof)

    def test_a_stale_read_of_another_lane_keeps_a_newer_proof(self):
        self.ask(1, {1: BILLED}, *self.proven())
        moved = view(check("gate", "FAILURE", 51), head=NEW_HEAD)
        outer = self

        class Racing(ViewGh):
            raced = False

            def __call__(self, args):
                answer = super().__call__(args)
                if not Racing.raced:
                    Racing.raced = True
                    outer.assertEqual(outer.ask(1, {1: moved}, *outer.proven("51", NEW_HEAD))[0], 0)
                return answer

        self.run_cmd("status", gh=Racing({1: BILLED}))
        self.run_cmd("status", gh=ViewGh({1: moved}))
        self.assertEqual((self.holder(), self.data()["never_started"]["1"]["head"]), (1, NEW_HEAD))

    def test_a_waiting_pr_with_a_new_head_loses_its_old_proof(self):
        self.ask(2, {2: GREEN})
        self.run_cmd("request", "1", "--lane", "a", gh=ViewGh({1: BILLED, 2: GREEN}))
        self.ask(1, {1: BILLED, 2: GREEN}, *self.proven())
        self.assertIn("1", self.data()["never_started"])
        self.run_cmd("status", gh=ViewGh({1: {**GREEN, "headRefOid": NEW_HEAD}, 2: GREEN}))
        self.assertEqual(self.data()["never_started"], {})

    def test_a_proof_for_another_head_is_refused(self):
        code, _, _ = self.ask(1, {1: BILLED}, *self.proven(head=NEW_HEAD))
        self.assertEqual((code, self.holder()), (1, None))

    def test_any_other_failed_check_still_counts(self):
        for extra in (check("lint", "FAILURE", 14), check("lint", "TIMED_OUT", 14), {"context": "ci/other", "state": "FAILURE"},
                      {**check("gate", "FAILURE", 11), "detailsUrl": "https://evil.example/job/11"}, check("gate", "TIMED_OUT", 11),
                      {**check("gate", "FAILURE", 11), "detailsUrl": f"https://evil.example/?u={URL}11"},
                      {**check("gate", "FAILURE", 11), "detailsUrl": f"{URL}11/x"},
                      {"name": "gate", "status": "COMPLETED", "conclusion": "FAILURE"}):
            mixed = view(*BILLED["statusCheckRollup"], extra)
            code, _, _ = self.ask(1, {1: mixed}, *self.proven())
            self.assertEqual((code, self.holder()), (1, None), extra)

    def test_a_rerun_of_the_same_check_that_fails_counts(self):
        self.ask(1, {1: BILLED}, *self.proven())
        rerun = view(check("gate", "FAILURE", 99), check("tests", "FAILURE", 12))
        self.run_cmd("status", gh=ViewGh({1: rerun}))
        self.assertIsNone(self.holder())

    def test_a_check_failing_after_the_grant_costs_the_slot(self):
        self.ask(1, {1: BILLED}, *self.proven())
        self.run_cmd("status", gh=ViewGh({1: view(*BILLED["statusCheckRollup"], check("lint", "FAILURE", 14))}))
        self.assertIsNone(self.holder())

    def test_a_holder_with_the_proof_is_not_overtaken(self):
        running = view(*BILLED["statusCheckRollup"], check("late", "", 15, status="IN_PROGRESS"))
        self.ask(1, {1: running}, *self.proven())
        clean = {**GREEN, "mergeStateStatus": "CLEAN"}
        with mock.patch.object(merge_slot, "is_fresh", return_value=True):
            self.run_cmd("request", "2", "--lane", "b", gh=ViewGh({1: running, 2: clean}))
            self.ask(2, {1: running, 2: clean})
        self.assertEqual(self.holder(), 1)

    def test_the_proof_is_forgotten_with_the_slot(self):
        self.ask(1, {1: BILLED}, *self.proven())
        self.run_cmd("release", "1", gh=ViewGh({1: BILLED}))
        self.assertEqual(self.data().get("never_started", {}), {})
        self.ask(1, {1: BILLED}, *self.proven())
        self.run_cmd("status", gh=ViewGh({1: {**BILLED, "state": "MERGED"}}))
        self.assertEqual(self.data().get("never_started", {}), {})

    def test_a_queued_pr_keeps_its_proof_and_is_granted_when_the_holder_ends(self):
        self.ask(2, {2: GREEN})
        self.run_cmd("request", "1", "--lane", "a", gh=ViewGh({1: BILLED, 2: GREEN}))
        code, _, _ = self.ask(1, {1: BILLED, 2: GREEN}, *self.proven())
        self.assertEqual((code, self.holder()), (1, 2))
        self.run_cmd("release", "2", gh=ViewGh({1: BILLED, 2: GREEN}))
        self.assertEqual(self.holder(), 1)

    def test_a_malformed_proof_is_a_usage_error(self):
        for value in ("", "abc:1", f"{HEAD}", f"{HEAD}:", f"{HEAD}:1,x", f"{HEAD[:8]}:1", f"{HEAD}:1;2"):
            with self.assertRaises(SystemExit) as caught, mock.patch("sys.stderr"):
                self.run_cmd("may-update", "1", "--never-started", value)
            self.assertEqual(caught.exception.code, 2, value)

    def test_only_may_update_takes_a_proof(self):
        for command in (("request", "1", "--lane", "a"), ("refused", "1", "--lane", "a"), ("release", "1"), ("status",)):
            with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
                self.run_cmd(*command, *self.proven())

    def test_a_damaged_proof_record_is_a_damaged_state(self):
        self.ask(1, {1: BILLED}, *self.proven())
        for bad in ([], {"1": 5}, {"1": {"head": 5, "jobs": []}}, {"1": {"head": HEAD, "jobs": "11"}}):
            data = {**self.data(), "never_started": bad}
            with open(self.state, "w", encoding="utf-8") as handle:
                json.dump(data, handle)
            self.assertEqual(self.run_cmd("status")[0], 2, bad)


@unittest.skipIf(os.name == "nt", "no process probe on Windows: judged by the lease")
class HolderProcessTests(LocalGateCase):
    def gone_pid(self):
        child = subprocess.Popen([sys.executable, "-c", ""])
        child.wait()
        return child.pid

    def test_a_dead_holder_frees_the_slot_at_once(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        self.ask(1, {1: GREEN}, "--holder-pid", str(child.pid), "--slot-minutes", "240")
        self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertEqual(self.holder(), 1)
        child.kill()
        child.wait()
        _, out, _ = self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertIsNone(self.holder())
        self.assertIn("freed: #1", out)
        code, out, _ = self.run_cmd("release", "1", gh=ViewGh({1: GREEN}))
        self.assertEqual((code, "(its process ended)" in out), (0, True))

    def test_the_next_in_line_gets_the_slot_of_a_dead_holder(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.ask(1, {1: GREEN}, "--holder-pid", str(child.pid))
        self.run_cmd("request", "2", "--lane", "b", gh=ViewGh({1: GREEN, 2: GREEN}))
        self.addCleanup(child.wait)
        child.kill()  # not waited for: it may still be a zombie
        if sys.platform != "linux":
            child.wait()
        while sys.platform == "linux" and ") Z " not in Path(f"/proc/{child.pid}/stat").read_text(encoding="utf-8"):
            pass
        code, _, _ = self.ask(2, {1: GREEN, 2: GREEN})
        self.assertEqual((code, self.holder()), (0, 2))

    def test_a_pid_reused_by_another_process_is_dead(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))
        data = self.data()
        data["holder"]["process"]["started"] = "1"
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertIsNone(self.holder())

    @unittest.skipUnless(sys.platform == "linux", "start times come from /proc")
    def test_the_start_time_tells_two_processes_apart(self):
        time.sleep(0.05)
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        own, other = merge_slot.process_record(os.getpid()), merge_slot.process_record(child.pid)
        self.assertGreater(int(other["started"]), int(own["started"]))

    def test_a_holder_of_another_machine_is_judged_by_its_lease_only(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))
        data = self.data()
        data["holder"]["process"].update(host="elsewhere", pid=self.gone_pid())
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertEqual(self.holder(), 1)

    @unittest.skipUnless(sys.platform == "linux", "namespaces and /proc")
    def test_a_holder_of_another_pid_namespace_is_judged_by_its_lease_only(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))
        data = self.data()
        data["holder"]["process"].update(space="pid:[1]", pid=self.gone_pid())
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertEqual(self.holder(), 1)

    @unittest.skipUnless(sys.platform == "linux", "/proc")
    def test_an_unreadable_process_entry_is_not_an_end(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))
        with mock.patch.object(merge_slot.Path, "read_text", autospec=True, side_effect=self.no_proc(merge_slot.Path.read_text)):
            self.run_cmd("status", gh=ViewGh({1: GREEN}))
        self.assertEqual(self.holder(), 1)

    @staticmethod
    def no_proc(real):
        def read(path, *args, **kwargs):
            if str(path).startswith("/proc/"):
                raise PermissionError(13, "hidden")
            return real(path, *args, **kwargs)
        return read

    def test_a_process_of_another_user_is_alive(self):
        with mock.patch.object(merge_slot.Path, "read_text", side_effect=PermissionError), \
                mock.patch.object(merge_slot.os, "kill", side_effect=PermissionError):
            self.assertIsNotNone(merge_slot.process_record(1))

    def test_windows_never_probes_a_process(self):
        with mock.patch.object(merge_slot, "WINDOWS", True), mock.patch.object(merge_slot.os, "kill") as kill, \
                mock.patch.object(merge_slot.Path, "read_text", side_effect=FileNotFoundError):  # no /proc there
            self.assertIsNotNone(merge_slot.process_record(1))
            kill.assert_not_called()

    def test_a_pid_beyond_the_system_is_not_running(self):
        code, _, err = self.ask(1, {1: GREEN}, "--holder-pid", "99999999999999")
        self.assertEqual(code, 2)
        self.assertIn("not running", err)

    def test_another_prs_grant_does_not_take_this_calls_long_lease(self):
        self.ask(3, {3: GREEN})
        data = self.data()
        data["holder"]["claimed"] = False
        data["ready_first"]["overtaken"] = [3]
        with open(self.state, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        self.ask(7, {3: GREEN, 7: GREEN}, "--holder-pid", str(os.getpid()), "--slot-minutes", "360")
        self.assertEqual(self.data()["holder"]["expires_at"], "2030-01-01T10:40:00+00:00")

    def ready_asks(self, pid):
        """#1 holds for its gate, gets a new head with running checks, and READY #2 asks; returns #2's answer."""
        running = view(check("gate", "", 61, status="IN_PROGRESS"), head=NEW_HEAD)
        views = {1: running, 2: {**GREEN, "mergeStateStatus": "CLEAN"}}
        self.ask(1, {1: BILLED}, *self.proven(), "--holder-pid", str(pid), "--slot-minutes", "360")
        with mock.patch.object(merge_slot, "is_fresh", return_value=True):
            return self.ask(2, views, now="2030-01-01T10:05:00+00:00")

    def child(self):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        return child

    def test_a_holder_whose_process_runs_is_never_overtaken(self):
        code, _, _ = self.ready_asks(os.getpid())
        self.assertEqual((code, self.holder(), self.data()["holder"]["expires_at"]), (1, 1, "2030-01-01T16:00:00+00:00"))
        self.assertEqual(self.data()["holder"]["process"]["pid"], os.getpid())

    def test_a_ready_pr_gets_the_slot_once_that_process_ended(self):
        child = self.child()
        self.ready_asks(child.pid)
        child.kill()
        child.wait()
        code, out, _ = self.ask(2, {1: GREEN, 2: GREEN}, now="2030-01-01T10:06:00+00:00")
        self.assertEqual((code, self.holder(), "freed: #1" in out), (0, 2, True))

    def test_a_holder_without_a_process_is_overtaken_as_before(self):
        running = view(check("gate", "", 61, status="IN_PROGRESS"))
        self.ask(1, {1: running})
        with mock.patch.object(merge_slot, "is_fresh", return_value=True):
            self.ask(2, {1: running, 2: {**GREEN, "mergeStateStatus": "CLEAN"}})
        self.assertEqual(self.holder(), 2)

    def test_the_lease_covers_the_gate_and_still_ends(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()), "--slot-minutes", "240")
        self.run_cmd("status", gh=ViewGh({1: GREEN}), now="2030-01-01T13:59:00+00:00")
        self.assertEqual(self.holder(), 1)
        self.run_cmd("status", gh=ViewGh({1: GREEN}), now="2030-01-01T14:00:00+00:00")
        self.assertIsNone(self.holder())

    def test_the_holder_renews_its_lease_for_the_gate(self):
        self.ask(1, {1: GREEN})
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()), "--slot-minutes", "240")
        self.run_cmd("status", gh=ViewGh({1: GREEN}), now="2030-01-01T13:00:00+00:00")
        self.assertEqual(self.holder(), 1)
        self.ask(1, {1: GREEN}, "--slot-minutes", "1")  # a later call never shortens it
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()), "--slot-minutes", "1")
        self.run_cmd("status", gh=ViewGh({1: GREEN}), now="2030-01-01T13:30:00+00:00")
        self.assertEqual(self.holder(), 1)

    def test_a_pid_that_is_not_running_is_refused(self):
        code, _, err = self.ask(1, {1: GREEN}, "--holder-pid", str(self.gone_pid()))
        self.assertEqual(code, 2)
        self.assertIn("not running", err)

    def test_a_bad_pid_is_a_usage_error(self):
        for value in ("0", "-5", "x"):
            with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
                self.run_cmd("may-update", "1", "--holder-pid", value)

    def test_an_unclaimed_grant_records_the_process_when_it_claims(self):
        self.run_cmd("request", "1", "--lane", "a", gh=ViewGh({1: GREEN}))
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()), "--slot-minutes", "240")
        self.assertEqual(self.data()["holder"]["process"]["pid"], os.getpid())
        self.run_cmd("status", gh=ViewGh({1: GREEN}), now="2030-01-01T13:59:00+00:00")
        self.assertEqual(self.holder(), 1)

    def test_a_damaged_process_record_is_a_damaged_state(self):
        self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))
        for bad in (5, {}, {"pid": "x", "host": "h", "started": "1"}):
            data = self.data()
            data["holder"]["process"] = bad
            with open(self.state, "w", encoding="utf-8") as handle:
                json.dump(data, handle)
            self.assertEqual(self.run_cmd("status")[0], 2, bad)
            self.run_cmd("reset", "--yes")
            self.ask(1, {1: GREEN}, "--holder-pid", str(os.getpid()))


del test_merge_slot
if __name__ == "__main__":
    unittest.main()
