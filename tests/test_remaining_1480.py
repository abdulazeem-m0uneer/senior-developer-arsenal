"""1.48.0: runtime proof in ship, reliability checks in deep-review pass 8, risk classes in code-review, ADR
defaults, the doctor's profile check and the pinned Claude Code version in the evals workflow."""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents" / "skills"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "hooks"))
import doctor  # noqa: E402
import guard  # noqa: E402


def text(path):
    return path.read_text(encoding="utf-8")


class SkillContractTests(unittest.TestCase):
    def test_ship_runs_the_change_once_and_records_what_it_showed(self):
        ship = text(SKILLS / "ship" / "SKILL.md")
        self.assertIn("Runtime proof", ship)
        self.assertIn("not run", ship)

    def test_deep_review_pass_8_checks_reliability(self):
        passes = text(SKILLS / "deep-review" / "references" / "review-passes.md")
        pass8 = passes[passes.index("## Pass 8"):passes.index("## Pass 9")]
        for needle in ("first call after", "before a slow", "cache", "restart"):
            self.assertIn(needle, pass8)

    def test_code_review_has_risk_classes_that_set_the_depth(self):
        review = text(SKILLS / "code-review" / "SKILL.md")
        for needle in ("Risk class", "High", "Standard", "Low", "deep-review"):
            self.assertIn(needle, review)

    def test_the_adr_template_defaults(self):
        template = text(SKILLS / "architecture-design-adr" / "references" / "adr-template.md")
        self.assertIn("**Status**: Proposed", template)
        self.assertIn("**Reversibility**", template)
        self.assertNotIn("[Senior Software Engineer]", template)


class DoctorProfileTests(unittest.TestCase):
    def check(self, value):
        report = doctor.Report()
        env = {k: v for k, v in os.environ.items() if k != "ARSENAL_PROFILE"}
        if value is not None:
            env["ARSENAL_PROFILE"] = value
        with mock.patch.dict(os.environ, env, clear=True):
            doctor.check_profile(report)
        return report.rows

    def test_the_known_profiles_are_the_hooks_profiles(self):
        self.assertEqual(set(doctor.PROFILES), set(guard.PROFILES))

    def test_unset_and_known_profiles_are_ok(self):
        for value in (None, "", "minimal", "standard", "STRICT", " strict "):
            with self.subTest(value=value):
                rows = self.check(value)
                self.assertEqual([level for level, _, _ in rows], ["ok"])

    def test_an_unknown_profile_warns_with_a_repair(self):
        rows = self.check("strickt")
        self.assertEqual(rows[0][0], "warn")
        self.assertIn("strickt", rows[0][1])
        self.assertIn("standard", rows[0][1])
        self.assertIn("minimal, standard or strict", rows[0][2])

    def test_diagnose_runs_the_profile_check(self):
        with mock.patch.object(doctor, "check_profile") as check:
            doctor.diagnose(Path("/nonexistent-home"), None)
        check.assert_called_once()


class EvalsPinTests(unittest.TestCase):
    def test_the_evals_workflow_installs_an_exact_claude_code_version(self):
        workflow = text(ROOT / ".github" / "workflows" / "evals.yml")
        installs = re.findall(r"npm install[^\n]*@anthropic-ai/claude-code(@\S+)?", workflow)
        self.assertTrue(installs)
        for version in installs:
            self.assertRegex(version, r"^@\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
