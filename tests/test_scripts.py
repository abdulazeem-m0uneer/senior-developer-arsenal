"""Unit tests for the helper scripts. Run: python3 -m unittest discover -s tests -p "test_*.py" """
import contextlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import mcp_merge  # noqa: E402
import trending_rank  # noqa: E402


def run_quietly(function, *arguments):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return function(*arguments)


class FrontmatterTests(unittest.TestCase):
    def test_parses_quoted_and_plain_values(self):
        meta = build.parse_frontmatter("name: code-review\ndescription: 'Triggers on: \"x\". It''s fine.'", "f")
        self.assertEqual(meta, {"name": "code-review", "description": 'Triggers on: "x". It\'s fine.'})

    def test_rejects_unquoted_value_with_colon_space(self):
        with self.assertRaises(build.SourceError):
            build.parse_frontmatter("description: Triggers on: x", "f")

    def test_rejects_unbalanced_quote_duplicate_key_and_nested_yaml(self):
        for block in ("description: 'it's broken'", "name: a\nname: b", "triggers:\n  - one"):
            with self.subTest(block=block), self.assertRaises(build.SourceError):
                build.parse_frontmatter(block, "f")

    def test_split_requires_frontmatter(self):
        self.assertEqual(build.split_frontmatter("---\na: b\n---\n\nbody\n", "f"), ("a: b", "body\n"))
        for text in ("no frontmatter", "---\na: b\nnever closed"):
            with self.subTest(text=text), self.assertRaises(build.SourceError):
                build.split_frontmatter(text, "f")


class RenderTests(unittest.TestCase):
    AGENT = {"name": "auditor", "description": 'Finds "bugs": fast', "body": "You audit.", "writes": False, "pro": True}

    def test_read_only_agent_is_restricted_on_every_target(self):
        self.assertIn("disallowedTools: Write, Edit, NotebookEdit", build.render_agent("claude", self.AGENT))
        self.assertIn("readonly: true", build.render_agent("cursor", self.AGENT))
        self.assertIn("permission:\n  edit: deny", build.render_agent("opencode", self.AGENT))
        self.assertIn('sandbox_mode = "read-only"', build.render_agent("codex", self.AGENT))
        self.assertNotIn('"edit"', build.render_agent("copilot", self.AGENT))

    def test_writing_agent_is_not_restricted(self):
        agent = dict(self.AGENT, writes=True, pro=False)
        self.assertNotIn("disallowedTools", build.render_agent("claude", agent))
        self.assertIn("readonly: false", build.render_agent("cursor", agent))
        self.assertNotIn("sandbox_mode", build.render_agent("codex", agent))
        self.assertIn("model: inherit", build.render_agent("antigravity", agent))

    def test_fast_agent_uses_cheap_model_where_supported(self):
        agent = dict(self.AGENT, pro=False, fast=True)
        self.assertIn("model: haiku", build.render_agent("claude", agent))
        self.assertIn('model_reasoning_effort = "low"', build.render_agent("codex", agent))
        self.assertIn("model: inherit", build.render_agent("antigravity", agent))
        self.assertIn("model: inherit", build.render_agent("cursor", agent))

    def test_balanced_agent_uses_mid_model_on_claude_only(self):
        agent = dict(self.AGENT, pro=False, balanced=True)
        self.assertIn("model: sonnet", build.render_agent("claude", agent))
        self.assertNotIn("model_reasoning_effort", build.render_agent("codex", agent))
        self.assertIn("model: inherit", build.render_agent("antigravity", agent))
        self.assertIn("model: inherit", build.render_agent("cursor", agent))

    def test_description_with_quotes_stays_valid(self):
        self.assertIn('description: "Finds \\"bugs\\": fast"', build.render_agent("claude", self.AGENT))
        self.assertIn('description = "Finds \\"bugs\\": fast"', build.render_agent("codex", self.AGENT))

    def test_unknown_target_is_an_error(self):
        with self.assertRaises(ValueError):
            build.render_agent("nope", self.AGENT)

    def test_rules_map_triggers_per_target(self):
        glob_rule = {"name": "py", "trigger": "glob", "description": "Python", "globs": ["**/*.py", "**/x.toml"], "body": "B\n"}
        always = dict(glob_rule, trigger="always_on", globs=[])
        self.assertIn('paths:\n  - "**/*.py"\n  - "**/x.toml"', build.render_rule("claude", glob_rule))
        self.assertFalse(build.render_rule("claude", always).startswith("---"))
        self.assertIn("globs: **/*.py,**/x.toml\nalwaysApply: false", build.render_rule("cursor", glob_rule))
        self.assertIn("alwaysApply: true", build.render_rule("cursor", always))
        self.assertIn('applyTo: "**"', build.render_rule("copilot", always))

    def test_model_decision_rule_with_globs_is_scoped_only_where_the_model_cannot_decide(self):
        rule = {"name": "git", "trigger": "model_decision", "description": "Git", "globs": ["**/.gitignore"], "body": "B\n"}
        self.assertTrue(build.render_rule("claude", rule).startswith('---\npaths:\n  - "**/.gitignore"\n---'))
        self.assertIn('applyTo: "**/.gitignore"', build.render_rule("copilot", rule))
        cursor = build.render_rule("cursor", rule)
        self.assertNotIn("globs:", cursor, "Cursor keeps choosing the rule from its description")
        self.assertIn('description: "Git"\nalwaysApply: false', cursor)

    def test_rule_without_globs_is_unconditional_on_claude_and_copilot_only(self):
        for trigger in ("model_decision", "manual"):
            rule = {"name": "r", "trigger": trigger, "description": "R", "globs": [], "body": "B\n"}
            with self.subTest(trigger=trigger):
                self.assertFalse(build.render_rule("claude", rule).startswith("---"))
                self.assertIn('applyTo: "**"', build.render_rule("copilot", rule))
                self.assertIn("alwaysApply: false", build.render_rule("cursor", rule))
                self.assertEqual({target: build.rule_activation(target, rule) for target in build.TARGETS},
                                 {target: "always" if target in ("claude", "copilot") else "model"
                                  for target in build.TARGETS})

    def test_activation_follows_the_trigger_for_always_on_and_glob_rules(self):
        always = {"name": "a", "trigger": "always_on", "description": "A", "globs": [], "body": "B\n"}
        scoped = dict(always, trigger="glob", globs=["**/*.py"])
        for target in build.TARGETS:
            with self.subTest(target=target):
                self.assertEqual(build.rule_activation(target, always), "always")
                self.assertEqual(build.rule_activation(target, scoped), "glob")

    def test_mcp_entries_match_each_client_shape(self):
        stdio = {"type": "stdio", "command": "codegraph", "args": ["serve", "--mcp"]}
        http = {"type": "http", "url": "http://localhost:8888/mcp/x/"}
        self.assertEqual(json.loads(build.render_mcp("opencode", stdio)),
                         {"type": "local", "command": ["codegraph", "serve", "--mcp"], "enabled": True})
        self.assertEqual(json.loads(build.render_mcp("serverurl", http)), {"serverUrl": http["url"]})
        self.assertEqual(json.loads(build.render_mcp("gemini", http)), {"httpUrl": http["url"]})
        self.assertEqual(build.render_mcp("codex", stdio), 'command = "codegraph"\nargs = ["serve", "--mcp"]\n')


class RepositoryTests(unittest.TestCase):
    def test_sources_are_valid_and_generated_output_is_current(self):
        sources = build.load_sources()
        self.assertEqual(build.stale_paths(build.generate(sources)), [])

    def test_agents_described_as_read_only_cannot_write(self):
        read_only = [agent for agent in build.load_sources()["subagents"] if agent["description"].endswith("Read-only.")]
        self.assertIn("risk-manager", {agent["name"] for agent in read_only})
        for agent in read_only:
            with self.subTest(agent=agent["name"]):
                self.assertFalse(agent["writes"])
                self.assertIn("disallowedTools: Write, Edit, NotebookEdit", build.render_agent("claude", agent))

    def test_manifest_has_no_empty_fields_and_only_known_kinds(self):
        rows = build.manifest_rows(build.load_sources())
        kinds = {row[2] for row in rows}
        self.assertLessEqual(kinds, {"dir", "file", "block", "mcp", "mcp-if-exists", "mcp-note", "note", "hooks"})
        self.assertTrue(all(field for row in rows for field in row))
        self.assertTrue(all((ROOT / row[4]).exists() for row in rows if row[4] != "-"))

    def test_mcp_plugins_follow_the_plugin_reference(self):
        outputs = build.generate(build.load_sources())
        hindsight = json.loads(outputs["plugins/hindsight/.mcp.json"])["mcpServers"]["hindsight"]
        self.assertEqual(hindsight["url"], "http://localhost:8888/mcp/${user_config.bank_id}/")
        self.assertNotIn("HINDSIGHT_BANK_ID", outputs["plugins/hindsight/.mcp.json"])
        option = json.loads(outputs["plugins/hindsight/.claude-plugin/plugin.json"])["userConfig"]["bank_id"]
        self.assertEqual((option["type"], option["default"]), ("string", "default"))
        self.assertNotIn("sensitive", option)  # a bank name is not a secret
        codegraph = json.loads(outputs["plugins/codegraph/.mcp.json"])["mcpServers"]["codegraph"]
        self.assertEqual(codegraph["type"], "stdio")
        self.assertNotIn("userConfig", json.loads(outputs["plugins/codegraph/.claude-plugin/plugin.json"]))

    def test_plugin_json_declares_the_hosts_privacy_md_names(self):
        plugin = json.loads(build.generate(build.load_sources())[".claude-plugin/plugin.json"])
        hosts = plugin["network"]["hosts"]
        self.assertEqual(hosts, ["api.github.com", "github.com", "localhost:8888"])
        policy = (ROOT / "PRIVACY.md").read_text(encoding="utf-8")
        for host in hosts:
            self.assertIn(host, policy, host)

    def test_plugin_json_carries_directory_listing_fields_that_resolve(self):
        plugin = json.loads(build.generate(build.load_sources())[".claude-plugin/plugin.json"])
        for field in ("homepage", "icon", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertIn(field, plugin)
        self.assertTrue((ROOT / plugin["icon"]).is_file())
        for field, path in (("privacyPolicyUrl", "PRIVACY.md"), ("termsOfServiceUrl", "LICENSE")):
            self.assertTrue(plugin[field].endswith(f"/blob/master/{path}"))
            self.assertTrue((ROOT / path).is_file(), path)

    def test_plugin_ships_agents_in_the_default_directory_and_marketplace_sources_resolve(self):
        sources = build.load_sources()
        outputs = build.generate(sources)
        plugin = json.loads(outputs[".claude-plugin/plugin.json"])
        self.assertNotIn("agents", plugin, "a custom agents path is rejected or ignored by the plugin loader")
        self.assertEqual(plugin["skills"], ["./.agents/skills/"])
        self.assertTrue((ROOT / plugin["skills"][0]).is_dir())
        shipped = sorted(name for name in outputs if name.startswith(f"{build.PLUGIN_AGENTS}/"))
        self.assertEqual(shipped, sorted(f"{build.PLUGIN_AGENTS}/{agent['name']}.md" for agent in sources["subagents"]))
        marketplace = json.loads(outputs[".claude-plugin/marketplace.json"])
        for entry in marketplace["plugins"]:
            with self.subTest(plugin=entry["name"]):
                manifest = f"{entry['source'][2:]}/.claude-plugin/plugin.json".lstrip("/")
                self.assertEqual(json.loads(outputs[manifest])["name"], entry["name"])


class BudgetTests(unittest.TestCase):
    """Text that loads in every session is capped; the caps are checked on throwaway sources."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for name, value in (("ROOT", self.root), ("AGENTS", self.root / ".agents"), ("MAX_ALWAYS_ON_RULE_TOTAL", 1000)):
            patcher = mock.patch.object(build, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_rule(self, name, trigger, size, globs=None):
        folder = self.root / ".agents" / "rules"
        folder.mkdir(parents=True, exist_ok=True)
        scope = f"globs: '{globs}'\n" if globs else ""
        (folder / f"{name}.md").write_text(f"---\ntrigger: {trigger}\ndescription: 'D'\n{scope}---\n" + "x" * size,
                                           encoding="utf-8")

    def write_skill(self, name, description):
        folder = self.root / ".agents" / "skills" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: '{description}'\n---\nBody\n",
                                         encoding="utf-8")

    def test_rule_without_a_path_scope_counts_toward_the_always_on_budget(self):
        self.write_rule("core", "always_on", 900)
        self.write_rule("git", "model_decision", 200)
        with self.assertRaisesRegex(build.SourceError, r"load every session on claude total \d+ chars.*core, git"):
            build.load_rules()

    def test_path_scoped_model_decision_rule_is_outside_the_always_on_budget(self):
        self.write_rule("core", "always_on", 900)
        self.write_rule("git", "model_decision", 200, globs="**/.gitignore")
        rules = build.load_rules()
        self.assertEqual(build.unconditional_rules("claude", rules), ["core"])
        self.assertEqual(build.unconditional_rules("copilot", rules), ["core"])

    def test_always_on_rules_alone_can_exceed_the_budget(self):
        self.write_rule("core", "always_on", 1001)
        with self.assertRaisesRegex(build.SourceError, "load every session"):
            build.load_rules()

    def test_globs_are_required_for_glob_and_refused_for_always_on_and_manual(self):
        for trigger, globs, message in (("glob", None, "needs globs"), ("always_on", "**/*.py", "only allowed"),
                                        ("manual", "**/*.py", "only allowed")):
            with self.subTest(trigger=trigger):
                self.write_rule("rule", trigger, 10, globs)
                with self.assertRaisesRegex(build.SourceError, message):
                    build.load_rules()

    def test_skill_description_at_the_cap_passes_and_one_over_fails(self):
        self.write_skill("fits", "d" * build.MAX_SKILL_DESC_CHARS)
        self.assertEqual(build.load_skills(), ["fits"])
        self.write_skill("long", "d" * (build.MAX_SKILL_DESC_CHARS + 1))
        with self.assertRaisesRegex(build.SourceError, f"long/SKILL.md: description is {build.MAX_SKILL_DESC_CHARS + 1} chars"):
            build.load_skills()

    def test_skill_descriptions_together_are_capped(self):
        count = build.MAX_SKILL_DESC_TOTAL // build.MAX_SKILL_DESC_CHARS + 1
        for index in range(count):
            self.write_skill(f"skill-{index}", "d" * build.MAX_SKILL_DESC_CHARS)
        with self.assertRaisesRegex(build.SourceError, "skill descriptions total"):
            build.load_skills()


class RuleRepositoryTests(unittest.TestCase):
    def test_only_always_on_rules_load_in_every_session_on_any_target(self):
        rules = build.load_rules()
        always_on = [rule["name"] for rule in rules if rule["trigger"] == "always_on"]
        for target in build.TARGETS:
            with self.subTest(target=target):
                self.assertEqual(build.unconditional_rules(target, rules), always_on)

    def test_skill_description_budgets_hold_the_measured_saving(self):
        self.assertLessEqual(build.MAX_SKILL_DESC_CHARS, 420)
        self.assertLessEqual(build.MAX_SKILL_DESC_TOTAL, 22500)

    def test_agents_md_has_a_ratchet_below_the_codex_cap_and_the_build_enforces_it(self):
        size = len((build.ROOT / "AGENTS.md").read_bytes())
        self.assertLessEqual(build.MAX_AGENTS_MD_RATCHET, 12500)  # 11,525 bytes on 2026-12-05
        self.assertLess(build.MAX_AGENTS_MD_RATCHET, build.MAX_AGENTS_MD_BYTES)
        self.assertLessEqual(size, build.MAX_AGENTS_MD_RATCHET)
        with mock.patch.object(build, "MAX_AGENTS_MD_RATCHET", size - 1):
            with self.assertRaisesRegex(build.SourceError, "AGENTS.md: .* ratchet"):
                build.load_sources()


class McpMergeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.entry = self.root / "entry.json"
        self.entry.write_text('{"url": "http://localhost/{{BANK_ID}}/"}')
        self.config = self.root / "nested" / "mcp.json"

    def merge(self, *extra):
        return run_quietly(mcp_merge.main, ["--file", str(self.config), "--key", "mcpServers", "--name", "hindsight",
                                           "--entry", str(self.entry), "--set", "BANK_ID=demo", *extra])

    def test_creates_missing_file_and_substitutes_placeholder(self):
        self.assertEqual(self.merge(), 0)
        self.assertEqual(json.loads(self.config.read_text()),
                         {"mcpServers": {"hindsight": {"url": "http://localhost/demo/"}}})

    def test_preserves_existing_content_and_writes_backup(self):
        self.config.parent.mkdir()
        self.config.write_text('{"other": [1], "mcpServers": {"mine": {"command": "x"}}}')
        self.assertEqual(self.merge(), 0)
        data = json.loads(self.config.read_text())
        self.assertEqual((data["other"], data["mcpServers"]["mine"]), ([1], {"command": "x"}))
        self.assertEqual(len(list(self.config.parent.glob("mcp.json.bak-*"))), 1)

    def test_second_run_is_unchanged_and_writes_no_backup(self):
        self.merge()
        self.assertEqual(self.merge(), 0)
        self.assertEqual(list(self.config.parent.glob("mcp.json.bak-*")), [])

    def test_empty_file_is_treated_as_new(self):
        self.config.parent.mkdir()
        self.config.write_text("")
        self.assertEqual(self.merge(), 0)
        self.assertIn("hindsight", json.loads(self.config.read_text())["mcpServers"])

    def test_refuses_invalid_json_and_wrong_shapes_without_touching_the_file(self):
        self.config.parent.mkdir()
        for content in ("{ not json", "[1, 2]", '{"mcpServers": []}'):
            with self.subTest(content=content):
                self.config.write_text(content)
                self.assertEqual(self.merge(), 2)
                self.assertEqual(self.config.read_text(), content)

    def test_existing_permissions_and_a_utf8_bom_are_handled(self):
        self.config.parent.mkdir()
        self.config.write_bytes(b"\xef\xbb\xbf" + b'{"mcpServers": {}}')
        self.config.chmod(0o600)
        self.assertEqual(self.merge(), 0)
        self.assertIn("hindsight", json.loads(self.config.read_text())["mcpServers"])
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.merge("--dry-run"), 0)
        self.assertFalse(self.config.exists())


class TrendingTests(unittest.TestCase):
    README = "intro\n" + trending_rank.render_block(["| Today | Not trending |"], "2026-01-01") + "\noutro\n"

    @staticmethod
    def page(*repositories):
        return "".join(f'<h2 class="h3 lh-condensed">\n <a data-x="1" href="/{name}" class="Link">' for name in repositories)

    def test_rank_is_one_based_and_case_insensitive(self):
        self.assertEqual(trending_rank.describe_rank("Me/Repo", ["a/b", "me/repo"]), "**#2**")
        self.assertEqual(trending_rank.describe_rank("me/repo", ["a/b"]), "Not trending")

    def test_page_markup_is_parsed_in_order(self):
        self.assertEqual(trending_rank.REPO_LINK_RE.findall(self.page("a/b", "c/d")), ["a/b", "c/d"])

    def test_rows_cover_all_periods(self):
        fake = lambda period: ["me/repo"] if period == "weekly" else ["a/b"]  # noqa: E731
        with mock.patch.object(trending_rank, "fetch_trending", fake):
            rows = trending_rank.render_rows("me/repo")
        self.assertEqual(rows, ["| Today | Not trending |", "| This week | **#1** |", "| This month | Not trending |"])

    def test_fetch_parses_the_page_and_rejects_an_empty_one(self):
        response = mock.MagicMock()
        response.__enter__.return_value.read.return_value = self.page("A/B", "c/d").encode()
        with mock.patch("urllib.request.urlopen", return_value=response):
            self.assertEqual(trending_rank.fetch_trending("daily"), ["a/b", "c/d"])
        response.__enter__.return_value.read.return_value = b"<html>markup changed</html>"
        with mock.patch("urllib.request.urlopen", return_value=response), self.assertRaises(trending_rank.TrendingError):
            trending_rank.fetch_trending("daily")

    def test_network_failure_becomes_a_trending_error(self):
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")), \
                self.assertRaises(trending_rank.TrendingError):
            trending_rank.fetch_trending("daily")

    def test_unchanged_ranks_leave_the_readme_alone(self):
        self.assertIsNone(trending_rank.update_readme(self.README, ["| Today | Not trending |"], "2026-02-02"))

    def test_changed_rank_rewrites_only_the_block(self):
        updated = trending_rank.update_readme(self.README, ["| Today | **#3** |"], "2026-02-02")
        self.assertTrue(updated.startswith("intro\n") and updated.endswith("\noutro\n"))
        self.assertIn("| Today | **#3** |", updated)
        self.assertIn("2026-02-02", updated)
        self.assertEqual(updated.count(trending_rank.BEGIN), 1)

    def test_missing_or_malformed_block_is_an_error(self):
        for text in ("no block", trending_rank.END + trending_rank.BEGIN, self.README + self.README):
            with self.subTest(text=text[:20]), self.assertRaises(trending_rank.TrendingError):
                trending_rank.update_readme(text, [], "2026-02-02")

    def test_main_exits_non_zero_without_writing_when_the_fetch_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text(self.README)
            with mock.patch.object(trending_rank, "fetch_trending", side_effect=trending_rank.TrendingError("offline")):
                code = run_quietly(trending_rank.main, ["--readme", str(readme), "--repo", "me/repo"])
            self.assertEqual(code, 1)
            self.assertEqual(readme.read_text(), self.README)

    def test_main_updates_the_readme_when_the_rank_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text(self.README)
            with mock.patch.object(trending_rank, "fetch_trending", return_value=["me/repo"]):
                code = run_quietly(trending_rank.main, ["--readme", str(readme), "--repo", "me/repo"])
            self.assertEqual(code, 0)
            self.assertIn("| This month | **#1** |", readme.read_text())


if __name__ == "__main__":
    unittest.main()
