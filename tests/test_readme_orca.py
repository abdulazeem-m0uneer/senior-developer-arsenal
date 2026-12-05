"""The README's Orca section: how the arsenal runs inside Orca and why it has no Orca store listing yet."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class OrcaReadmeTest(unittest.TestCase):
    def setUp(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        start = text.find("### Orca")
        self.assertNotEqual(start, -1, "README.md has no '### Orca' section")
        end = text.find("\n### ", start + 1)
        self.section = text[start:end if end != -1 else None]

    def test_it_says_orca_runs_the_agents_that_load_the_arsenal(self):
        for word in ("Claude Code", "Codex", "installer"):
            self.assertIn(word, self.section)

    def test_it_says_why_there_is_no_store_listing_and_when_that_changes(self):
        self.assertIn("`skills`", self.section)
        self.assertIn("reserved", self.section)

    def test_no_orca_manifest_is_shipped_while_skills_are_reserved(self):
        self.assertEqual(sorted(p.relative_to(ROOT).as_posix() for p in ROOT.rglob("orca-plugin.json")
                                if ".git" not in p.parts), [])


if __name__ == "__main__":
    unittest.main()
