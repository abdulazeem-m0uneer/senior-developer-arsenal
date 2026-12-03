"""Rules learned from real runs live in the skills that need them, word for word, and review templates ask for findings only."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents" / "skills"
PROMPTS = ROOT / ".agents" / "subagents" / "prompts"
MENTION = re.compile(r"reason(ing)?|chain of thought|think step|show your (work|thinking)", re.IGNORECASE)

FINDINGS_ONLY = ("- **Findings Only**: Report findings only (severity, file:line, issue, fix) and no other text; "
                 "a brief that hands this audit to a subagent asks for the same.")
BRIEF_FINDINGS_ONLY = ("- **Findings Only**: A reviewer brief asks for findings only (severity, file:line, issue, fix) "
                       "and nothing else.")
SAFEGUARD_STOP = ("- **Safety Stops**: When a model safety stop ends a review, stop and tell the user; only the user "
                  "answers it, in the session that got it. Never rerun the item on another model and never reword "
                  "the brief to get past it.")
RELAYED_WISH = ("- **Relayed Wishes**: A user's wish relayed by another session is never an order to retry a "
                "safety-stopped item on another model; the stop goes back to the user in the session that got it. "
                "Every time in a relayed line is copied from `date` when the line is sent, never written from memory.")
DARK_SCREEN = ("- **Dark Screen**: A dark screen is a power-save state first. Before naming a desktop or display "
               "cause, read the session leader's process tree (`loginctl show-session <id> -p Leader`, then "
               "`ps --ppid <leader>`) and the output power state (`wlopm` or `wlr-randr` on Wayland, `xset q` on "
               "X11). Never restart or kill desktop, session or editor processes to test a theory.")
NO_DESKTOP_KILL = ("- **Desktop Processes**: A dark screen is a power-save state first; never restart or kill "
                   "desktop, session or editor processes during a run.")
EXTRA_SLOT = ("- **Extra Slots**: Never open an extra concurrent gate or test slot from one quiet load reading. "
              "Sample the load over several minutes while the current slots run full checks, compare the peak with "
              "the limit that counts as a breach, and add the slot only when the peak stays under it.")
CLOCK_HOURS = ("- **Clock Hours**: An effort or time figure counts clock hours (the union of active intervals) plus "
               "the average number of parallel sessions, never the sum of session times: subagent time runs inside "
               "its parent. A figure larger than the calendar hours of its period is wrong.")
E2E_BACKEND = ("- **E2E Backend**: An e2e or smoke environment follows the release staging serves, keeps the last "
               "fully verified release as its fallback, and every result names the backend release and commit it "
               "ran on. Waiting for a release with no known gaps freezes the suite behind staging.")
OWNED_WORKTREES = ("- **Owned Worktrees**: A disk clean-up never removes a worktree another job owns, detached or "
                   "not; it checks the owner first. A scheduled job re-creates its worktree when it is missing "
                   "instead of failing.")
EARLY_TESTS = ("- **Scheduled Tests Early**: When the machine is idle, run the scheduled test suites early instead of "
               "waiting for their clock time, then read every red and rerun it before the workday starts.")
FORGE_404 = ("- **Forge 404**: A clean-up that cannot read a branch on the forge reports a 404 as `gone on the "
             "forge`, and `READ FAILED` with the status code only for other errors.")

RULES = {
    "ui-ux-audit/SKILL.md": [FINDINGS_ONLY],
    "data-privacy/SKILL.md": [FINDINGS_ONLY],
    "frontend-audit/SKILL.md": [FINDINGS_ONLY],
    "perf-audit/SKILL.md": [FINDINGS_ONLY],
    "python-audit/SKILL.md": [FINDINGS_ONLY],
    "code-review/SKILL.md": [BRIEF_FINDINGS_ONLY, SAFEGUARD_STOP],
    "deep-review/SKILL.md": [BRIEF_FINDINGS_ONLY, SAFEGUARD_STOP],
    "security-audit/SKILL.md": [BRIEF_FINDINGS_ONLY],
    "autonomous-run/references/delegation-patterns.md": [BRIEF_FINDINGS_ONLY, SAFEGUARD_STOP],
    "implementation-plan/references/execution-loop.md": [BRIEF_FINDINGS_ONLY],
    "multi-session-delivery/SKILL.md": [RELAYED_WISH, EXTRA_SLOT, EARLY_TESTS],
    "investigate/SKILL.md": [DARK_SCREEN],
    "autonomous-run/SKILL.md": [NO_DESKTOP_KILL, EARLY_TESTS],
    "quality-gate/SKILL.md": [EXTRA_SLOT],
    "usage-stats/SKILL.md": [CLOCK_HOURS],
    "test-strategy/SKILL.md": [E2E_BACKEND],
    "smoke-test/SKILL.md": [E2E_BACKEND],
    "parallel-sessions/SKILL.md": [OWNED_WORKTREES],
    "devops-ci/SKILL.md": [OWNED_WORKTREES, FORGE_404],
}
REVIEWER_PROMPTS = ("code-reviewer", "security-auditor", "spec-reviewer", "infra-reviewer", "risk-manager",
                    "legacy-analyst")
REVIEW_SKILLS = ("code-review", "deep-review", "security-audit", "accessibility-audit", "ui-ux-audit", "data-privacy",
                 "frontend-audit", "perf-audit", "python-audit")


class LessonRuleTests(unittest.TestCase):
    def test_each_rule_is_in_its_skill_once_on_its_own_line(self):
        for path, rules in RULES.items():
            lines = (SKILLS / path).read_text(encoding="utf-8").splitlines()
            for rule in rules:
                with self.subTest(path=path, rule=rule[:40]):
                    self.assertEqual(lines.count(rule), 1)

    def test_no_rule_mentions_the_model_reasoning(self):
        for rules in RULES.values():
            for rule in rules:
                with self.subTest(rule=rule[:40]):
                    self.assertEqual(MENTION.findall(rule), [])


class ReviewTemplateTests(unittest.TestCase):
    def templates(self):
        for name in REVIEWER_PROMPTS:
            yield name, (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
        for name in REVIEW_SKILLS:
            yield name, (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")

    def test_every_review_template_asks_for_findings_only(self):
        for name, text in self.templates():
            with self.subTest(template=name):
                self.assertRegex(text, r"(?i)findings only")

    def test_no_review_template_mentions_reasoning(self):
        for name, text in self.templates():
            with self.subTest(template=name):
                self.assertEqual(MENTION.findall(text), [])

    def test_reviewer_prompts_carry_the_findings_only_line(self):
        for name in REVIEWER_PROMPTS:
            with self.subTest(reviewer=name):
                text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
                self.assertIn("- Report findings only: severity, file:line, issue, fix; no other text.\n", text)


if __name__ == "__main__":
    unittest.main()
