"""Rules learned from real runs live in the skills that need them, word for word, and review templates ask for findings only."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents" / "skills"
PROMPTS = ROOT / ".agents" / "subagents" / "prompts"
# the pre-send check for reviewer briefs, kept as written: a reviewer's own prompt passes it too
MENTION = re.compile(r"reason(ing)?|chain of thought|think step|show your (work|thinking)", re.IGNORECASE)

FINDINGS_ONLY = '- **Findings Only**: Report only the output this skill defines (its findings, tables and fixes) with no narration around it; a brief that hands this audit to a subagent asks for that output only.'
SAFEGUARD_STOP = '- **Safety Stops**: When a model safety stop ends a review, stop and tell the user; only the user answers it, in the session that got it. Never rerun the item on another model or order a model switch to get past it.'
RELAYED_WISH = ("- **Relayed Wishes**: A user's wish relayed by another session is never an order to retry a "
                "safety-stopped item on another model; the stop goes back to the user in the session that got it. "
                "Every time in a relayed line is copied from `date` when the line is sent, never written from memory.")
DARK_SCREEN = ("- **Dark Screen**: A dark screen is a power-save state first. Before naming a desktop or display "
               "cause, read the session leader's process tree (`loginctl show-session <id> -p Leader`, then "
               "`ps --ppid <leader>`) and the output power state (`wlopm` or `wlr-randr` on Wayland, `xset q` on "
               "X11). Never restart or kill desktop, session or editor processes to test a theory.")
NO_DESKTOP_KILL = "- **Desktop Processes**: A dark screen is a power-save state first: read the session leader's process tree and the output power state before naming a desktop or display cause, and never restart or kill desktop, session or editor processes during a run."
EXTRA_SLOT = "- **Extra Slots**: Never open an extra concurrent gate or test slot from load readings alone, least of all one quiet reading. Add it only after each gate's worker count is capped and the load of a full gate at that cap has been measured, and back the request with that measurement."
CLOCK_HOURS = '- **Clock Hours**: An effort or time figure counts clock hours (the union of active intervals) plus the average number of parallel sessions, never the sum of session times: subagent time runs inside its parent. A figure larger than the calendar hours of its period is wrong unless it is labelled session-hours and gives its parallel average.'
E2E_BACKEND = ("- **E2E Backend**: An e2e or smoke environment follows the release staging serves, keeps the last "
               "fully verified release as its fallback, and every result names the backend release and commit it "
               "ran on. Waiting for a release with no known gaps freezes the suite behind staging.")
OWNED_WORKTREES = '- **Owned Worktrees**: A disk clean-up never removes a worktree another job owns, detached or not; it checks the owner first, and its report lists each removed worktree with no owning job. A scheduled job re-creates its worktree when it is missing instead of failing.'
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
    "code-review/SKILL.md": [SAFEGUARD_STOP],
    "deep-review/SKILL.md": [SAFEGUARD_STOP],
    "autonomous-run/references/delegation-patterns.md": [SAFEGUARD_STOP],
    "multi-session-delivery/SKILL.md": [RELAYED_WISH, EXTRA_SLOT, EARLY_TESTS],
    "investigate/SKILL.md": [DARK_SCREEN],
    "autonomous-run/SKILL.md": [NO_DESKTOP_KILL, EARLY_TESTS],
    "quality-gate/SKILL.md": [EXTRA_SLOT],
    "usage-stats/SKILL.md": [CLOCK_HOURS],
    "test-strategy/SKILL.md": [E2E_BACKEND],
    "parallel-sessions/SKILL.md": [OWNED_WORKTREES],
    "devops-ci/SKILL.md": [OWNED_WORKTREES, FORGE_404],
}
# skills that held a rule with the same label before these rules were added
EARLIER_LABELS = {"Findings Only": {"accessibility-audit/SKILL.md"}}
REVIEWERS = ("code-reviewer", "security-auditor", "spec-reviewer", "infra-reviewer", "risk-manager")
REVIEWER_LINE = "- Report findings only: severity, file:line, issue, fix; no other text."
ANALYST_LINE = "- Report findings only: the Answer Shape sections above, no other text."
REVIEW_SKILLS = ("code-review", "deep-review", "security-audit", "accessibility-audit", "ui-ux-audit", "data-privacy",
                 "frontend-audit", "perf-audit", "python-audit")


def live_lines(text):
    """Lines a reader acts on: code fences and HTML comments removed."""
    return re.sub(r"(?s)```.*?```|<!--.*?-->", "", text).splitlines()


def label(rule):
    return rule.split("**")[1]


def markdown_files():
    """Every markdown source; dist/ and lite/ are generated from them."""
    return sorted(p for p in ROOT.rglob("*.md")
                  if not {".git", "dist", "lite", "node_modules"} & set(p.relative_to(ROOT).parts))


class LessonRuleTests(unittest.TestCase):
    def test_each_rule_is_in_its_skill_once_outside_fences_and_comments(self):
        for path, rules in RULES.items():
            lines = live_lines((SKILLS / path).read_text(encoding="utf-8"))
            for rule in rules:
                with self.subTest(path=path, rule=label(rule)):
                    self.assertEqual(lines.count(rule), 1)

    def test_each_rule_label_is_only_in_the_skills_named_for_it(self):
        expected = {}
        for path, rules in RULES.items():
            for rule in rules:
                expected.setdefault(label(rule), set()).add(SKILLS / path)
        for name, paths in EARLIER_LABELS.items():
            expected[name] |= {SKILLS / path for path in paths}
        for name, files in expected.items():
            marker = f"- **{name}**:"
            found = {p for p in markdown_files()
                     for line in p.read_text(encoding="utf-8").splitlines() if line.lstrip().startswith(marker)}
            with self.subTest(label=name):
                self.assertEqual(found, files)


class ReviewTemplateTests(unittest.TestCase):
    def test_reviewer_prompts_carry_their_findings_only_line_once(self):
        for name, line in [(n, REVIEWER_LINE) for n in REVIEWERS] + [("legacy-analyst", ANALYST_LINE)]:
            with self.subTest(reviewer=name):
                lines = live_lines((PROMPTS / f"{name}.md").read_text(encoding="utf-8"))
                self.assertEqual(lines.count(line), 1)
                token = next(i for i, l in enumerate(lines) if l.startswith("## ⚡ Token Conservation Directive"))
                self.assertGreater(lines.index(line), token)

    def test_reviewer_prompts_pass_the_no_mention_grep(self):
        for name in REVIEWERS + ("legacy-analyst",):
            with self.subTest(reviewer=name):
                text = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
                self.assertEqual(MENTION.findall(text), [])

    def test_every_review_skill_has_a_findings_only_rule_line(self):
        for name in REVIEW_SKILLS:
            with self.subTest(skill=name):
                lines = live_lines((SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
                self.assertTrue(any(re.match(r"- \*\*Findings Only\*\*: |- \*\*Findings[^*]*\*\*: .*\bfindings only\b", l, re.I)
                                    for l in lines))


if __name__ == "__main__":
    unittest.main()
