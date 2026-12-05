"""Every reviewer subagent is read-only: it reports findings and never edits what it reviews."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEWERS = ("code-reviewer", "security-auditor", "spec-reviewer", "infra-reviewer", "risk-manager")


class ReviewersReadOnlyTest(unittest.TestCase):
    def test_the_definitions_give_no_reviewer_write_tools(self):
        raw = json.loads((ROOT / ".agents" / "subagents" / "subagent-definitions.json").read_text("utf-8"))
        definitions = {entry["name"]: entry for entry in raw["subagents"]}
        for name in REVIEWERS:
            with self.subTest(reviewer=name):
                self.assertIs(definitions[name]["enable_write_tools"], False)

    def test_the_claude_code_agents_refuse_edits(self):
        for name in REVIEWERS:
            with self.subTest(reviewer=name):
                text = (ROOT / "agents" / f"{name}.md").read_text("utf-8")
                front = text.split("---")[1]
                self.assertIn("disallowedTools: Write, Edit, NotebookEdit", front)


if __name__ == "__main__":
    unittest.main()
