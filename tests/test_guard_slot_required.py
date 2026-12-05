"""Tests for the opt-in slot-required lesson guard (hooks/guard_slot_required.py, wired in guard_lessons)."""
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

import guard_lessons  # noqa: E402

CWD = "/work/project"
ENTRY = {"rule": "slot-required", "lesson": "G123", "min_version": "1.45.0", "paths": ["/work/project"],
         "wrappers": ["run-in-slot"], "scripts": ["test", "gate", "e2e"], "runners": ["tools/e2e/run.mjs"],
         "cap": ["cap-run"], "env": ["SLOT_HELD"], "scratch": ["/tmp/"], "hint": "use run-in-slot ..."}

REFUSED = r"""vitest
vitest run
vitest run src/a.test.ts
vitest watch
vitest bench
vitest src/a.test.ts
vitest --coverage
vitest run a.test.ts b.test.ts
vitest related src/a.ts
npx vitest run
npx -y vitest run
npx vitest@1.6.0 run
pnpm exec vitest run
pnpm -C packages/a exec vitest run
pnpm dlx vitest run
pnpm vitest run
yarn vitest run
yarn dlx vitest run
bunx vitest run
bun x vitest run
npm exec vitest run
npm exec -- vitest run
node node_modules/vitest/vitest.mjs run
node --max-old-space-size=4096 node_modules/vitest/vitest.mjs run
node ./node_modules/.bin/vitest run
./node_modules/.bin/vitest run
/work/project/node_modules/.bin/vitest run
jest
jest src --ci
npx jest --ci
pnpm exec jest
playwright test
npx playwright test
pnpm exec playwright test --project=chromium
turbo run test
turbo run build test
turbo test
turbo run test --filter=web
turbo run --filter web test
turbo run web#gate
pnpm turbo run gate
npx turbo run e2e
pnpm test
pnpm run test
npm test
npm run test
yarn test
yarn run test
bun test
bun run test
pnpm gate
pnpm run gate
pnpm e2e
pnpm -C apps/web test
pnpm --filter web test
pnpm --filter=web run test
pnpm -r test
pnpm -r run test
pnpm -w test
pnpm --dir=apps/web test
pnpm --silent test
pnpm test -- --reporter=dot
npm run test --silent
npm --prefix apps/web test
yarn workspace web test
node tools/e2e/run.mjs
node ./tools/e2e/run.mjs
node --no-warnings tools/e2e/run.mjs
node -r ts-node/register tools/e2e/run.mjs --smoke
bun tools/e2e/run.mjs
bun run tools/e2e/run.mjs
tsx tools/e2e/run.mjs
sh tools/e2e/run.mjs
bash ./tools/e2e/run.mjs
./tools/e2e/run.mjs
/work/project/tools/e2e/run.mjs
pnpm exec tsx tools/e2e/run.mjs
npx tsx tools/e2e/run.mjs
nice -n 19 vitest run
taskset -c 0,1 vitest run
nice -n 19 taskset -c 0,1 pnpm test
timeout 600 pnpm test
env A=1 vitest run
CI=1 pnpm test
nohup pnpm test &
time pnpm test
sudo -u ci pnpm test
setsid pnpm test
sh -c 'pnpm test'
bash -c "cd apps && vitest run"
eval "pnpm test"
timeout 60 bash -c 'vitest run'
x=$(pnpm test)
echo $(vitest run)
cat <(vitest run)
diff <(echo a) <(vitest run)
(vitest run)
{ vitest run; }
cd apps/web && vitest run
vitest run; echo done
echo a && pnpm test
true || vitest run
pnpm test | tee out.log
pnpm test > out.log 2>&1
pnpm test 2>&1 | tail -5
for p in a b; do pnpm test; done
if true; then vitest run; fi
while true; do vitest run; done
run-in-slot true; vitest run
run-in-slot true && pnpm test
echo run-in-slot | cat; pnpm test
cap-run 3G -- vitest run a.test.ts b.test.ts
cap-run 3G -- vitest run src
cap-run 3G -- vitest run src/*.test.ts
cap-run 3G -- vitest run
cap-run 3G -- vitest run a.test.ts --watch
cap-run 3G -- vitest run a.test.ts -u
cap-run 3G -- vitest a.test.ts
cap-run 3G vitest run a.test.ts
cap-run 3G -- pnpm test
cap-run 3G -- nice vitest run a.test.ts
cap-run 3G -- vitest run a.test.ts --reporter
cap-run 3G -- jest a.test.ts
cap-run 3G -- vitest run a.test.ts -- b.test.ts
cap-run 3G -- vitest run $FILE
cap-run 3G -- vitest run a.test.ts.bak
cap-run 3G -- vitest run a.test
cap-run 3G -- vitest run a.test.ts --coverage
cap-run 3G -- vitest run a.test.ts -t=foo
cap-run 3G -- vitest run $DIR/a.test.ts
out="$(vitest run 2>&1)"
x="a $(pnpm test) b"
echo "$(echo "$(vitest run)")"
echo "$(grep -oE 'a[^"]+' f)"; vitest run
tsx node_modules/vitest/vitest.mjs run""".split("\n")

PASSES = r"""echo "vitest run"
echo vitest run
echo pnpm test
grep -rn "pnpm test" .
rg vitest
git commit -m 'pnpm test passes'
git commit -m "run vitest run"
cat package.json
cat tools/e2e/run.mjs
ls tools/e2e/run.mjs
vim tools/e2e/run.mjs
tail -5 vitest.log
git log --grep='vitest run'
python3 -c 'print(1)'
printf '%s\n' 'pnpm test'
ls
git status
pnpm install
pnpm build
pnpm lint
pnpm exec tsc
pnpm run build
pnpm test:unit
pnpm testx
pnpm e2e:smoke
pnpm run
pnpm
yarn
npm
npm install
yarn install
bun install
pnpm -C apps/web build
pnpm --filter web build
turbo run build
turbo run lint --filter=web
turbo build
turbo prune web
turbo --version
turbo run build -- test
turbo prune test
V=$(readlink -f x)/vitest.mjs; ls $V
cd /x/.pnpm; V=$(ls -d vitest@5*)/node_modules/vitest; ls $V/dist
echo "ftpp $(grep -oE 'status:[^"]+' f | head -1)"; ps -eo args | awk '$0 ~ /vitest|tsc/'
echo "$(echo vitest)" "$(date)"
node -p tools/e2e/run.mjs
pnpm exec vitest list
bun run build
vitest list
vitest --help
vitest -h
vitest --version
vitest -v
vitest run --help
npx vitest --version
pnpm exec vitest --help
jest --help
jest --version
jest -h
jest --listTests
playwright install
playwright --version
playwright test --list
npx playwright install chromium
playwright show-report
which vitest
command -v vitest
type vitest
ls node_modules/.bin/vitest
node --version
node -e "require('vitest')"
node -p 1
node other.mjs
node tools/e2e/other.mjs
node xtools/e2e/run.mjs
node $RUNNER
$RUNNER
pnpm $SCRIPT
pnpm run $S
pnpm -C $DIR $S
run-in-slot vitest run
run-in-slot pnpm test
run-in-slot pnpm -C a test
run-in-slot -j 3 pnpm test
run-in-slot node tools/e2e/run.mjs
run-in-slot true
MODE=light run-in-slot nice -n 10 cap-run 3G -- vitest run x
nice -n 10 run-in-slot vitest run
env A=1 run-in-slot pnpm test
timeout 600 run-in-slot pnpm test
taskset -c 0,1 run-in-slot pnpm test
/usr/local/bin/run-in-slot pnpm test
run-in-slot bash -c 'a; vitest run'
run-in-slot sh -c "cd x && pnpm test"
run-in-slot turbo run test
bash -c 'run-in-slot pnpm test'
sh -c "run-in-slot vitest run; run-in-slot jest"
eval "run-in-slot pnpm test"
run-in-slot pnpm test > out.log 2>&1
run-in-slot pnpm test | tee out.log
cap-run 3G -- vitest run src/a.test.ts
cap-run 3G -- vitest run src/a.spec.tsx
cap-run 3G -- vitest run missing.test.ts
cap-run 3G -- ./node_modules/.bin/vitest run a.test.ts
cap-run 3G -- /abs/node_modules/.bin/vitest run a.test.ts
cap-run 3G -- npx vitest run a.test.ts
cap-run 3G -- pnpm exec vitest run src/a.test.ts
cap-run 3G -- pnpm -C apps/web exec vitest run src/a.test.ts
cap-run 3G -- vitest run a.test.ts -t "x y"
cap-run 3G -- vitest run a.test.ts --testNamePattern foo
cap-run 3G -- vitest run a.test.ts --testNamePattern=foo
cap-run 3G -- vitest run a.test.ts --reporter=dot
cap-run 3G -- vitest run a.test.ts --reporter dot
cap-run 3G -- vitest run a.test.ts --coverage=false
cap-run 3G -- vitest run a.test.ts --no-coverage
cap-run 3G -- vitest run a.test.ts --config vitest.config.ts
cap-run 3G -- vitest run a.test.ts --root apps/web
cap-run 3G -- vitest run a.test.ts --passWithNoTests
cap-run 3G -- vitest run --reporter dot -t foo a.test.ts
cap-run --mem 3G --timeout 60 -- vitest run a.test.ts
cap-run 3G -- vitest run a.test.ts > out.log 2>&1
cap-run 3G -- vitest run a.test.ts 2>&1 | tail -5
nice -n 19 taskset -c 0,1 cap-run 2G -- vitest run a.test.ts
MODE=1 cap-run 3G -- vitest run a.test.ts""".split("\n") + [
    "cat <<'EOF'\npnpm test\nvitest run\nEOF", "cat > x.sh <<EOF\nnode tools/e2e/run.mjs\nEOF"]

PREFIX = dict(ENTRY, scripts=["test", "e2e:*", "prepush:stamp"])
PREFIX_REFUSED = ["pnpm e2e:smoke", "pnpm run e2e:smoke", "npm run e2e:a:b", "pnpm prepush:stamp", "turbo run e2e:smoke"]
PREFIX_PASSES = ["pnpm e2e", "pnpm e2ex", "pnpm e2e-smoke", "pnpm prepush", "pnpm prepush:full", "pnpm test:unit"]

# (command, cwd, entry): the working directory and the paths decide
PLACES_REFUSED = [
    ("vitest run", "/work/project/apps/web", ENTRY),
    ("cd /work/project && vitest run", "/home/u", ENTRY),
    ("cd project/a && vitest run", "/work", ENTRY),
    ("cd /tmp/a; cd /work/project; vitest run", "/work/project", ENTRY),
    ("cd ../other && vitest run", "/work/project", ENTRY),
    ("pnpm -C /work/project test", "/home/u", ENTRY),
    ("pnpm -C /work/project/a test", "/tmp/a", ENTRY),
    ("pnpm --dir=/work/project/a test", "/home/u", ENTRY),
    ("pnpm --prefix /work/project test", "/home/u", ENTRY),
    ("vitest run --root /work/project", "/home/u", ENTRY),
    ("vitest run -r /work/project", "/home/u", ENTRY),
    ("cd /tmp/$X && vitest run", "/work/project", ENTRY),
    ("cd ~/x && vitest run", "/work/project", ENTRY),
    ("vitest run --root=/work/project/a", "/home/u", ENTRY),
    ("node /work/project/tools/e2e/run.mjs", "/home/u", ENTRY),
    ("cd /work/project; pnpm test", "/home/u", ENTRY),
    ("vitest run", "/home/u", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("vitest run", "/tmpx/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("cd /tmpx && vitest run", "/tmp/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("cd /tmp/a; cd /srv; vitest run", "/tmp/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("pnpm -C /srv/x test", "/tmp/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("bash -c 'cd /srv && vitest run'", "/tmp/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("vitest run", "/tmp/a", {k: v for k, v in ENTRY.items() if k not in ("paths", "scratch")}),
    ("vitest run", "/tmp/a", dict(ENTRY, scratch=["/var/scratch/"], paths=["/tmp"])),
]
PLACES_PASSES = [
    ("vitest run", "/tmp/a", ENTRY),
    ("vitest run", "/tmp", ENTRY),
    ("cd /tmp/a && vitest run", "/work/project", ENTRY),
    ("cd /tmp/a; vitest run", "/work/project", ENTRY),
    ("cd a && vitest run", "/tmp", ENTRY),
    ("pnpm -C /tmp/a test", "/work/project", ENTRY),
    ("bash -c 'cd /tmp/a && pnpm test'", "/work/project", ENTRY),
    ("vitest run", "/tmp/a", {k: v for k, v in ENTRY.items() if k != "paths"}),
    ("vitest run", "/home/u", ENTRY),
    ("pnpm test", "/home/u", ENTRY),
    ("cd /var/x && pnpm test", "/home/u", ENTRY),
    ("cd /work/projectx && vitest run", "/home/u", ENTRY),
    ("pnpm -C /srv/y test", "/home/u", ENTRY),
    ("pnpm -C /srv/y test", "/work/projectx", ENTRY),
    ("node /srv/tools/e2e/run.mjs", "/home/u", ENTRY),
    ("vitest run --root /srv/y", "/home/u", ENTRY),
    ("cd $DIR && vitest run", "/home/u", ENTRY),
]
HERE_DOCUMENT_LONG = "cat > f <<'EOF'\n" + "x" * 30000 + "\nEOF\nvitest run"


class SlotRequiredTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir / "project" / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl"),
               "CLAUDE_PROJECT_DIR": str(self.dir / "project")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 45, 0))):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("SLOT_HELD", None)
        self.registry(ENTRY)

    def registry(self, *guards):
        (self.dir / "project" / ".agents" / "lesson-guards.json").write_text(json.dumps({"guards": list(guards)}),
                                                                             encoding="utf-8")

    def judge(self, command, cwd=CWD):
        return guard_lessons.judge(command, cwd)

    def test_refused(self):
        for command in REFUSED:
            with self.subTest(command=command):
                hit = self.judge(command)
                self.assertIsNotNone(hit)
                self.assertEqual((hit.rule, hit.lesson), ("slot-required", "G123"))

    def test_passes(self):
        for command in PASSES:
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_tables_are_large_enough(self):
        self.assertGreaterEqual(len(REFUSED), 60)
        self.assertGreaterEqual(len(PASSES), 60)

    def test_a_script_family_with_a_star_takes_name_colon_anything_only(self):
        self.registry(PREFIX)
        for command in PREFIX_REFUSED:
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))
        for command in PREFIX_PASSES:
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_the_working_directory_and_the_paths_decide(self):
        for command, cwd, entry in PLACES_REFUSED:
            with self.subTest(command=command, cwd=cwd):
                self.registry(entry)
                self.assertIsNotNone(self.judge(command, cwd))
        for command, cwd, entry in PLACES_PASSES:
            with self.subTest(command=command, cwd=cwd):
                self.registry(entry)
                self.assertIsNone(self.judge(command, cwd))

    def test_a_cd_in_sh_c_does_not_leave_it(self):
        self.assertIsNotNone(self.judge("bash -c 'cd /tmp/a'; vitest run", "/work/project"))

    def test_a_variable_set_in_the_hook_environment_turns_the_rule_off_but_one_in_the_command_does_not(self):
        for command in ("vitest run", "pnpm test"):
            with self.subTest(command=command):
                with mock.patch.dict(os.environ, {"SLOT_HELD": "1"}):
                    self.assertIsNone(self.judge(command))
                with mock.patch.dict(os.environ, {"SLOT_HELD": ""}):
                    self.assertIsNotNone(self.judge(command))
                self.assertIsNotNone(self.judge("SLOT_HELD=1 " + command))
                self.assertIsNotNone(self.judge("export SLOT_HELD=1; " + command))
                self.assertIsNotNone(self.judge("env SLOT_HELD=1 " + command))

    def test_a_directory_named_like_a_test_file_is_a_folder(self):
        (self.dir / "a.test.ts").mkdir()
        self.assertIsNotNone(self.judge(f"cap-run 3G -- vitest run {self.dir}/a.test.ts"))
        self.assertIsNone(self.judge(f"cap-run 3G -- vitest run {self.dir}/b.test.ts"))

    def test_no_wrappers_no_rule_and_the_entry_is_reported(self):
        for entry in ({k: v for k, v in ENTRY.items() if k != "wrappers"}, dict(ENTRY, wrappers=[])):
            self.registry(entry)
            self.assertIsNone(self.judge("vitest run"))
            self.assertTrue([p for p in guard_lessons.registry_problems(CWD) if "wrappers" in p])

    def test_the_slot_keys_belong_to_slot_required_only(self):
        for entry in ({"rule": "idle-tail", "lesson": "G123", "wrappers": ["w"]},
                      {"rule": "read-spin", "lesson": "G123", "env": ["X"]},
                      {"rule": "read-spin", "lesson": "G123", "cap": ["x"]},
                      {"rule": "idle-tail", "lesson": "G123", "scripts": ["test"]},
                      {"rule": "idle-tail", "lesson": "G123", "runners": ["a.mjs"]}):
            with self.subTest(entry=entry):
                self.registry(entry)
                self.assertTrue([p for p in guard_lessons.registry_problems(CWD) if "slot-required" in p])

    def test_npm_test_aliases_launchers_and_help(self):
        for command in ("npm t", "npm tst", "corepack pnpm test", "fnm exec pnpm test", "fnm exec --using=24 pnpm test",
                        "mise exec -- pnpm test", "mise exec node@24 -- pnpm test"):
            with self.subTest(command=command):
                self.assertIsNotNone(self.judge(command))
        for command in ("pnpm test --help", "npm test -h", "fnm list", "mise ls", "corepack enable"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))

    def test_without_scripts_runners_or_paths_only_the_test_tools_count(self):
        self.registry({"rule": "slot-required", "wrappers": ["run-in-slot"]})
        self.assertIsNotNone(self.judge("vitest run", "/anywhere"))
        self.assertIsNotNone(self.judge("npx playwright test", "/anywhere"))
        self.assertIsNone(self.judge("pnpm test", "/anywhere"))
        self.assertIsNone(self.judge("node tools/e2e/run.mjs", "/anywhere"))

    def test_several_wrappers_and_programs_are_matched_by_basename(self):
        self.registry(dict(ENTRY, wrappers=["slot-a", "slot-b"], cap=["cap-a", "cap-b"]))
        for command in ("slot-a pnpm test", "/opt/slot-b vitest run", "cap-b 1G -- vitest run a.test.ts"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))
        self.assertIsNotNone(self.judge("pnpm test"))

    def test_a_disabled_entry_and_an_older_hook_do_nothing(self):
        self.registry(dict(ENTRY, enabled=False))
        self.assertIsNone(self.judge("vitest run"))
        self.registry(ENTRY)
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 0)):
            self.assertIsNone(self.judge("vitest run"))
            self.assertEqual(guard_lessons.registry_problems(CWD), [])

    def test_the_entry_is_usable_and_a_bad_one_is_reported_and_skipped(self):
        self.assertEqual([p for p in guard_lessons.registry_problems(CWD) if "slot-required" in p], [])
        bad = [dict(ENTRY, wrappers="run-in-slot"), dict(ENTRY, wrappers=["a/b"]), dict(ENTRY, wrappers=[""]),
               dict(ENTRY, wrappers=[1]), dict(ENTRY, scripts=[""]), dict(ENTRY, scripts="test"),
               dict(ENTRY, scripts=["a b"]), dict(ENTRY, runners=[1]), dict(ENTRY, env=["1X"]), dict(ENTRY, env="X"),
               dict(ENTRY, paths=["rel"]), dict(ENTRY, paths="/work"), dict(ENTRY, scratch=["tmp/"]),
               dict(ENTRY, cap=["a/b"]), dict(ENTRY, cap="cap-run"), dict(ENTRY, hint="a\nb"), dict(ENTRY, hint=""),
               dict(ENTRY, hint="x" * 201), dict(ENTRY, hint=5), dict(ENTRY, programs=["x"]),
               dict(ENTRY, window_mb=1), dict(ENTRY, wrappers=["w"] * 51), dict(ENTRY, enabled="yes"),
               dict(ENTRY, reason=" "), dict(ENTRY, lesson="nope")]
        for entry in bad:
            with self.subTest(entry=entry):
                self.registry(entry)
                self.assertTrue([p for p in guard_lessons.registry_problems(CWD) if "entry skipped" in p])
                self.assertIsNone(self.judge("vitest run"))

    def test_the_reason_names_the_run_the_wrapper_and_the_hint(self):
        reason = self.judge("CI=1 nice -n 5 pnpm -C apps/web test --reporter=dot").reason
        for text in ("pnpm -C apps/web test --reporter=dot", "run-in-slot", "wrapper", "use run-in-slot ..."):
            self.assertIn(text, reason)
        self.assertNotIn("CI=1", reason)
        self.registry({k: v for k, v in ENTRY.items() if k != "hint"})
        self.assertNotIn("None", self.judge("vitest run").reason)
        self.registry(dict(ENTRY, reason="Use the slot."))
        self.assertEqual(self.judge("vitest run").reason, "Use the slot.")

    def test_the_reason_cuts_long_words_and_drops_control_characters(self):
        reason = self.judge("vitest run \x07\x1b[31m" + "a" * 500).reason
        self.assertNotIn("\x07", reason)
        self.assertNotIn("\x1b", reason)
        self.assertIn("vitest run [31m" + "a" * 100, reason)
        self.assertNotIn("a" * 200, reason)

    def test_the_first_refused_run_is_named(self):
        self.assertIn("jest x", self.judge("run-in-slot pnpm test; jest x; vitest run").reason)

    def test_a_hostile_line_passes_or_is_judged_fast(self):
        import guard_slot_required
        calls = {"hostile": ["(" * 8000 + "vitest run", "$(" * 4000, "<(" * 4000 + "vitest run", "vitest run;" * 700,
                             "cd a;" * 1600 + "vitest run", "a=b " * 2000 + "vitest", "sh -c '" * 1000 + "vitest run",
                             "pnpm " + "-C a " * 1600 + "test", "npx " * 2000 + "vitest run", "eval " * 1600 + "vitest",
                             "cap-run -- " * 700 + "vitest run", "nice " * 1600 + "vitest run",
                             "bash -c \"bash -c 'bash -c \\\"bash -c vitest\\\"'\"" * 150,
                             "".join(f"cd /srv/a{n};" for n in range(380)) + "vitest run;" * 300,
                             "".join(f"cd a{n};" for n in range(500)) + "vitest run;" * 300,
                             'echo "' + "$(" * 4000, 'echo "' + "$(echo " * 1000 + "vitest run", 'echo "$(' * 1000 + "vitest run",
                             'echo "$(echo "$(echo "$(echo "$(echo "$(vitest run)")")")")" ' * 70]}
        worst = 0.0
        for command in calls["hostile"]:
            self.assertLessEqual(len(command), 8192)
            started = time.process_time()
            guard_slot_required.problem(command, ENTRY, CWD)
            worst = max(worst, time.process_time() - started)
        self.assertLess(worst, 0.25)  # about 50 ms measured; the margin is for a slow, busy machine

    def test_a_line_over_8192_characters_passes_and_one_at_the_limit_is_judged(self):
        self.assertIsNone(self.judge("vitest run " + "x" * 9000))
        self.assertIsNotNone(self.judge("vitest run " + "x" * (8192 - 11)))
        self.assertIsNotNone(self.judge(HERE_DOCUMENT_LONG))

    def test_a_fault_passes_the_command(self):
        import guard_slot_required
        with mock.patch.object(guard_slot_required.Walker, "walk", side_effect=RuntimeError("x")):
            self.assertIsNone(self.judge("vitest run"))
        self.assertIsNone(guard_slot_required.problem(None, ENTRY, CWD))
        self.assertIsNone(guard_slot_required.problem("vitest run", {"wrappers": "x", "env": 5}, CWD))
        self.assertIsNone(self.judge(""))

    def test_a_wrapper_that_is_also_a_known_program_still_wraps_and_a_script_named_run_is_not_the_run_word(self):
        self.registry(dict(ENTRY, wrappers=["bun", "tsx"], scripts=["run", "test"]))
        for command in ("bun test", "tsx tools/e2e/run.mjs", "bun x vitest run"):
            with self.subTest(command=command):
                self.assertIsNone(self.judge(command))
        self.assertIsNone(self.judge("turbo run build"))
        self.assertIsNotNone(self.judge("turbo run test"))

    def test_a_substitution_in_double_quotes_is_read_after_an_escaped_quote_and_to_a_depth_limit(self):
        self.assertIsNotNone(self.judge('echo "a\\"$(vitest run)"'))
        self.assertIsNotNone(self.judge('echo "$(echo "$(echo "$(echo "$(vitest run)")")")"'))
        self.assertIsNone(self.judge('echo "$(echo "$(echo "$(echo "$(echo "$(vitest run)")")")")"'))

    def test_the_hook_without_a_working_directory_still_judges_the_command(self):
        import guard_slot_required
        self.assertIsNotNone(guard_slot_required.problem("node tools/e2e/run.mjs", {k: v for k, v in ENTRY.items() if k != "paths"}, None))
        self.assertIsNotNone(guard_slot_required.problem("vitest run", {k: v for k, v in ENTRY.items() if k != "paths"}, None))


if __name__ == "__main__":
    unittest.main()
