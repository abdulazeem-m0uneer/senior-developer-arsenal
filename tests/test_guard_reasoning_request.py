"""Tests for the opt-in reasoning-request lesson guard (hooks/guard_reasoning_request.py, wired in guard_lessons)."""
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

ENTRY = {"rule": "reasoning-request", "lesson": "G900", "min_version": "1.44.1"}
REVIEW_BRIEF = ("Review the diff in /tmp/pkg/diff.patch against the plan in docs/plan.md. Read-only. Report findings "
                "only, one per line: severity, file:line, issue, fix. End with totals, or `No issues.`")


class ReasoningCase(unittest.TestCase):
    """A project whose registry names reasoning-request and a 1.44.1 hook."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.project = self.dir / "project"
        (self.project / ".agents").mkdir(parents=True)
        env = {"LESSONS_GUARDS_GLOBAL_FILE": str(self.dir / "home" / "lesson-guards.json"),
               "LESSONS_GUARD_HITS_FILE": str(self.dir / "home" / "hits.jsonl")}
        for patch in (mock.patch.dict(os.environ, env), mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 1))):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("CLAUDE_PROJECT_DIR", None)
        self.registry(ENTRY)

    def registry(self, *guards):
        (self.project / ".agents" / "lesson-guards.json").write_text(json.dumps({"guards": list(guards)}),
                                                                     encoding="utf-8")

    def judge(self, tool, tool_input):
        return guard_lessons.judge_outbound(tool, tool_input, str(self.project))

    def assertRefused(self, prompt, tool="Agent", key="prompt"):
        hit = self.judge(tool, {key: prompt, "description": "review"})
        self.assertIsNotNone(hit, prompt)
        self.assertEqual((hit.rule, hit.lesson), ("reasoning-request", "G900"), prompt)
        return hit

    def assertPasses(self, prompt, tool="Agent", key="prompt"):
        self.assertIsNone(self.judge(tool, {key: prompt, "description": "review"}), prompt)


class RefuseTests(ReasoningCase):
    def test_show_your_reasoning(self):
        self.assertRefused(REVIEW_BRIEF + " Show your reasoning for each finding.")

    def test_show_your_thinking(self):
        self.assertRefused("Check the migration. Show your thinking.")

    def test_think_step_by_step(self):
        self.assertRefused("Think step by step before you answer.")

    def test_lets_think_step_by_step_with_hyphens(self):
        self.assertRefused("Let's think step-by-step about the lock order.")

    def test_explain_your_reasoning(self):
        self.assertRefused("For each finding, explain your reasoning.")

    def test_chain_of_thought(self):
        self.assertRefused("Use chain of thought to verify the claim.")

    def test_chain_of_thought_hyphenated(self):
        self.assertRefused("Give a chain-of-thought trace, then the verdict.")

    def test_walk_me_through_your_reasoning(self):
        self.assertRefused("Walk me through your reasoning on the race.")

    def test_share_your_thought_process(self):
        self.assertRefused("Share your thought process and the findings.")

    def test_include_your_thinking(self):
        self.assertRefused("Include your thinking in the report.")

    def test_upper_case(self):
        self.assertRefused("SHOW YOUR REASONING.")

    def test_task_tool(self):
        self.assertRefused("Show your reasoning.", tool="Task")

    def test_workflow_script(self):
        script = "export const meta = {name: 'r', description: 'r'}\nawait agent('Review x. Think step by step.')"
        self.assertRefused(script, tool="Workflow", key="script")

    def test_negation_in_an_earlier_sentence_does_not_cover(self):
        self.assertRefused("Do not stop early. Show your reasoning.")

    def test_negation_in_an_earlier_clause_does_not_cover(self):
        self.assertRefused("Never skip a file; explain your reasoning for each.")

    def test_reason_names_findings_only(self):
        hit = self.assertRefused("Show your reasoning.")
        self.assertIn("findings only", hit.reason)
        self.assertIn("show your reasoning", hit.reason.lower())

    def test_global_registry_entry(self):
        self.registry()
        Path(os.environ["LESSONS_GUARDS_GLOBAL_FILE"]).parent.mkdir(parents=True)
        Path(os.environ["LESSONS_GUARDS_GLOBAL_FILE"]).write_text(json.dumps({"guards": [ENTRY]}), encoding="utf-8")
        self.assertRefused("Think step by step.")


class PassTests(ReasoningCase):
    def test_normal_review_brief(self):
        self.assertPasses(REVIEW_BRIEF)

    def test_findings_only_brief_that_forbids_reasoning(self):
        self.assertPasses(REVIEW_BRIEF + " Do not show your reasoning or thinking.")

    def test_never_chain_of_thought(self):
        self.assertPasses("Findings only; never ask for chain of thought.")

    def test_without_explaining_your_reasoning(self):
        self.assertPasses("List the defects without explaining your reasoning.")

    def test_quoted_phrase_is_a_mention(self):
        self.assertPasses("The guard refuses prompts like 'show your reasoning' and \"think step by step\".")

    def test_backticked_phrase_is_a_mention(self):
        self.assertPasses("Refuse a brief that holds `chain of thought`.")

    def test_runbook_heading(self):
        self.assertPasses("## 2. Step-by-Step Execution Runbook\n1. Read the diff.")

    def test_step_by_step_trace_through_code(self):
        self.assertPasses("Prove it: a failing test, or a step-by-step trace through the real code path.")

    def test_reasoning_with_file_line(self):
        self.assertPasses("Measurement against the stated target, or reasoning with `file:line`.")

    def test_reviewer_asks_for_reasoning_answer_with_evidence(self):
        self.assertPasses("The PR reviewer asks for reasoning: answer with evidence.")

    def test_other_tools_are_not_judged(self):
        self.assertIsNone(self.judge("SendMessage", {"to": "pm", "message": "Show your reasoning."}))
        self.assertIsNone(self.judge("Write", {"file_path": "/tmp/a.md", "content": "Think step by step."}))

    def test_workflow_by_script_path_is_not_read(self):
        self.assertIsNone(self.judge("Workflow", {"scriptPath": "/tmp/wf.js"}))

    def test_off_without_registry_entry(self):
        self.registry()
        self.assertPasses("Show your reasoning.")

    def test_off_on_an_older_hook(self):
        with mock.patch.object(guard_lessons, "HOOK_VERSION", (1, 44, 0)):
            self.assertPasses("Show your reasoning.")

    def test_input_of_the_wrong_shape(self):
        self.assertIsNone(self.judge("Agent", "Show your reasoning."))
        self.assertIsNone(self.judge("Agent", {"prompt": ["Show your reasoning."]}))
        self.assertIsNone(self.judge("Agent", {"prompt": None}))
        self.assertIsNone(self.judge("Workflow", {"script": 7}))

    def test_empty_prompt(self):
        self.assertPasses("")


if __name__ == "__main__":
    unittest.main()
