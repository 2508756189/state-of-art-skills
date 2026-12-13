import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import build_market


class BuildMarketTests(unittest.TestCase):
    def test_humanize_ppt_keeps_portable_frontmatter_and_safety_guards(self):
        package = Path(__file__).parents[1] / "skills" / "humanize-ppt"
        skill_path = package / "SKILL.md"
        meta = build_market.parse_frontmatter(skill_path)
        body = skill_path.read_text(encoding="utf-8")

        self.assertEqual(meta["name"], "humanize-ppt")
        self.assertEqual(meta["license"], "MIT")
        self.assertIn("anbeime-pptx-generator", meta["description"])
        self.assertIn("--no-beautiful-auto-clone", body)
        self.assertIn("--skip-install-check", body)
        self.assertTrue((package / "scripts" / "humanize_ppt.py").exists())
        self.assertTrue((package / "registry" / "renderer_registry.json").exists())
        self.assertFalse((package / "docs" / "showcase").exists())

    def test_web_design_guidelines_bundles_pinned_offline_rules(self):
        package = Path(__file__).parents[1] / "skills" / "web-design-guidelines"
        command_md = package / "references" / "command.md"
        skill = (package / "SKILL.md").read_text(encoding="utf-8")

        self.assertTrue(command_md.exists())
        self.assertIn("Do not fetch rules from the network", skill)
        self.assertEqual(
            build_market.sha256_file(command_md),
            "d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234",
        )

    def test_deliver_edge_cases_keeps_feature_scope_and_policy_guards(self):
        package = Path(__file__).parents[1] / "skills" / "deliver-edge-cases"
        skill = (package / "SKILL.md").read_text(encoding="utf-8")
        fixtures = json.loads((package / "evals" / "trigger-fixtures.json").read_text(encoding="utf-8"))

        self.assertIn("Do not assume fail-open behavior", skill)
        self.assertIn("deliver-acceptance-criteria", skill)
        self.assertEqual(fixtures["skill"], "deliver-edge-cases")
        self.assertTrue(any(item.get("expect") == "no-trigger" and item.get("near_miss_of") == "deliver-acceptance-criteria" for item in fixtures["queries"]))
        self.assertEqual(list((package / "scripts").glob("*")) if (package / "scripts").exists() else [], [])

    def test_supermemory_v5_and_design_spacing_rhythm_guards(self):
        sm_dir = Path(__file__).parents[1] / "skills" / "supermemory"
        sm_skill = (sm_dir / "SKILL.md").read_text(encoding="utf-8")
        sm_meta = build_market.parse_frontmatter(sm_dir / "SKILL.md")
        self.assertEqual(sm_meta["name"], "supermemory")
        self.assertIn("Supermemory v5", sm_skill)
        self.assertIn("explicit user confirmation", sm_skill)
        self.assertTrue((sm_dir / "references" / "sdk-integrations.md").exists())

        sp_dir = Path(__file__).parents[1] / "skills" / "design-spacing-rhythm"
        sp_skill = (sp_dir / "SKILL.md").read_text(encoding="utf-8")
        sp_meta = build_market.parse_frontmatter(sp_dir / "SKILL.md")
        self.assertEqual(sp_meta["name"], "design-spacing-rhythm")
        self.assertNotIn("Maintainer standing instruction", sp_skill)
        self.assertTrue((sp_dir / "references" / "responsive-accessibility.md").exists())

    def test_20261213_upstream_sync_and_competitive_analysis(self):
        root = Path(__file__).parents[1] / "skills"
        prd = root / "deliver-prd"
        self.assertTrue((prd / "references" / "output.schema.json").is_file())
        self.assertIn('version: "3.2.0"', (prd / "SKILL.md").read_text(encoding="utf-8"))

        rbp = root / "react-best-practices"
        self.assertFalse((rbp / "AGENTS.md").exists())
        self.assertTrue((rbp / "REFERENCE.md").is_file())
        self.assertIn("REFERENCE.md", (rbp / "SKILL.md").read_text(encoding="utf-8"))

        dca = root / "discover-competitive-analysis"
        dca_meta = build_market.parse_frontmatter(dca / "SKILL.md")
        self.assertEqual(dca_meta["name"], "discover-competitive-analysis")
        self.assertEqual(dca_meta["license"], "Apache-2.0")
        self.assertTrue((dca / "LICENSE").is_file())
        self.assertTrue((dca / "references" / "TEMPLATE.md").is_file())

        dsa = root / "docs-sync-audit"
        self.assertTrue((dsa / "tests" / "test_docs_drift.py").is_file())

    def test_registry_preserves_multiline_skill_descriptions(self):
        for style, expected in [
            ("|", "First line.\nSecond line.\n"),
            ("|-", "First line.\nSecond line."),
            ("|+", "First line.\nSecond line.\n\n"),
            (">", "First line. Second line.\n"),
            (">-", "First line. Second line."),
            (">+", "First line. Second line.\n\n"),
        ]:
            with self.subTest(style=style), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                skill_dir = root / "skills" / "scoped-skill"
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    "---\nname: scoped-skill\ndescription: " + style + "\n"
                    "  First line.\n  Second line.\n\nlicense: MIT\n---\n\n# Scoped Skill\n",
                    encoding="utf-8",
                )
                registry = build_market.build_market(root, write=True)
                self.assertEqual(registry["skills"][0]["description"], expected)
                stored = json.loads((root / "market" / "index.json").read_text(encoding="utf-8"))
                self.assertEqual(stored["skills"][0]["description"], expected)
                self.assertEqual(stored["skills"][0]["license"], "MIT")

    def test_mcp_security_audit_detects_risks_without_leaking_values(self):
        script_path = Path(__file__).parents[1] / "skills" / "mcp-security-audit" / "scripts" / "audit_mcp_config.py"
        spec = importlib.util.spec_from_file_location("mcp_security_audit", script_path)
        self.assertIsNotNone(spec)
        self.assertIsNotNone(spec.loader)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        config = {
            "mcpServers": {
                "safe": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem@1.2.3", "."],
                    "env": {"API_KEY": "${MCP_API_KEY}"},
                },
                "unsafe": {
                    "command": "powershell.exe",
                    "args": ["-Command", "run-server"],
                    "env": {"PASSWORD": "production-password-value"},
                    "url": "http://example.invalid/mcp",
                },
            }
        }

        result = module.audit_config(config, approved={"safe"})
        codes = {item["code"] for item in result["findings"]}
        rendered = json.dumps(result)

        self.assertIn("shell-launcher", codes)
        self.assertIn("hardcoded-secret", codes)
        self.assertIn("insecure-remote-url", codes)
        self.assertIn("unapproved-server", codes)
        self.assertNotIn("production-password-value", rendered)

        python_runner_cases = [
            ({"command": "uv", "args": ["tool", "run", "--from", "mcp-server==1.2.3", "mcp-server"]}, set()),
            ({"command": "uvx", "args": ["mcp-server==1.2.3"]}, set()),
            ({"command": "pipx", "args": ["run", "--spec", "mcp-server>=1.2", "mcp-server"]}, {"non-exact-package"}),
            ({"command": "pipx", "args": ["run", "mcp-server"]}, {"mutable-package"}),
            ({"command": "uvx", "args": ["git+https://example.invalid/mcp-server.git@v1"]}, {"package-selector-unclear"}),
        ]
        for server_config, expected in python_runner_cases:
            with self.subTest(server_config=server_config):
                findings = module.package_findings("python", server_config)
                self.assertEqual({item["code"] for item in findings}, expected)

        with tempfile.TemporaryDirectory() as tmp:
            bom_json = Path(tmp) / "mcp_config.json"
            bom_json.write_bytes(b"\xef\xbb\xbf" + json.dumps({"mcpServers": {"safe": {"command": "server.exe"}}}).encode())
            loaded = module.load_config(bom_json)
            self.assertEqual(module.extract_servers(loaded), {"safe": {"command": "server.exe"}})

    def test_builds_registry_and_zip_with_checksum(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "codex-review"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: codex-review\n"
                "description: Review code changes with Codex.\n"
                "license: MIT\n"
                "---\n\n"
                "# Codex Review\n",
                encoding="utf-8",
            )
            market_dir = root / "market"
            market_dir.mkdir()
            (market_dir / "categories.json").write_text(
                json.dumps(
                    {
                        "categories": [
                            {"id": "engineering", "name": "Engineering", "description": "Build and review code"}
                        ],
                        "skills": {
                            "codex-review": {
                                "category": "engineering",
                                "tags": ["codex", "review"],
                                "runtime": ["codex", "claude", "portable"],
                                "riskLevel": "low",
                                "source": "local-test",
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            item = registry["skills"][0]

            self.assertEqual(registry["schemaVersion"], "1.3")
            self.assertEqual(item["id"], "codex-review")
            self.assertEqual(item["category"], "engineering")
            self.assertEqual(item["installTargets"]["codex"], "~/.codex/skills/codex-review")
            self.assertEqual(item["installTargets"]["claude"], "~/.claude/skills/codex-review")
            self.assertEqual(item["installTargets"]["grok"], "~/.grok/skills/codex-review")
            self.assertTrue(item["archive"]["sha256"])
            self.assertTrue((root / item["archive"]["path"]).exists())
            self.assertEqual(item["detail"]["markdownPath"], "details/codex-review.md")
            self.assertEqual(
                (root / "market" / item["detail"]["markdownPath"]).read_text(encoding="utf-8"),
                "# Codex Review\n",
            )
            self.assertTrue((root / "market" / "index.json").exists())

            # Standard archives must unpack as <id>/... so install scripts that
            # extract into the parent of ~/.../skills/<id> land correctly (B4).
            import zipfile

            with zipfile.ZipFile(root / item["archive"]["path"]) as zf:
                self.assertEqual(zf.namelist(), ["codex-review/SKILL.md"])
            self.assertEqual(
                item["archive"]["sha256"],
                build_market.sha256_file(root / item["archive"]["path"]),
            )

            # Every skill must also ship a TeleAgent archive with SKILL.md at
            # the archive root, hashed against the file on disk (B6).
            teleagent = item["teleagentArchive"]
            self.assertEqual(teleagent["path"], "dist/teleagent/codex-review.zip")
            self.assertTrue((root / teleagent["path"]).exists())
            self.assertEqual(
                teleagent["sha256"],
                build_market.sha256_file(root / teleagent["path"]),
            )
            self.assertEqual(teleagent["size"], (root / teleagent["path"]).stat().st_size)
            with zipfile.ZipFile(root / teleagent["path"]) as zf:
                self.assertEqual(zf.namelist(), ["SKILL.md"])

    def test_rejects_duplicate_skill_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ("a", "b"):
                skill_dir = root / "skills" / folder
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    "---\nname: same-name\ndescription: duplicate\n---\n\n# Duplicate\n",
                    encoding="utf-8",
                )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(build_market.MarketError, "Duplicate skill name"):
                build_market.build_market(root, write=False)

    def test_rejects_unsupported_frontmatter_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "invalid-frontmatter"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: invalid-frontmatter\n"
                "description: Contains a runtime-unsupported top-level key.\n"
                "dependency:\n"
                "  python:\n"
                "    - example-package\n"
                "---\n\n"
                "# Invalid Frontmatter\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(build_market.MarketError, "unsupported keys: dependency"):
                build_market.build_market(root, write=False)

    def test_rejects_secret_like_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "leaky"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: leaky\ndescription: bad\n---\n\nsk-1234567890abcdef\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(build_market.MarketError, "secret-like"):
                build_market.build_market(root, write=False)

    def test_allows_env_var_and_placeholder_key_examples(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "docs"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: docs\n"
                "description: Shows safe credential examples.\n"
                "---\n\n"
                "apiKey: process.env.SUPERMEMORY_API_KEY\n"
                "SUPERMEMORY_API_KEY=your_api_key_here\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            build_market.build_market(root, write=False)

    def test_allows_plain_word_containing_sk_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "docs"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: docs\n"
                "description: Describes a normal completion path.\n"
                "---\n\n"
                "The activity-feed writer must log through the task-completion path.\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            build_market.build_market(root, write=False)

    def test_rejects_stale_archive_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "codex-review"
            skill_dir.mkdir(parents=True)
            skill_md = skill_dir / "SKILL.md"
            skill_md.write_text(
                "---\n"
                "name: codex-review\n"
                "description: Review code changes with Codex.\n"
                "---\n\n"
                "# Codex Review\n",
                encoding="utf-8",
            )
            market_dir = root / "market"
            market_dir.mkdir()
            (market_dir / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            build_market.build_market(root, write=True)
            build_market.validate_existing_artifacts(root)

            skill_md.write_text(
                "---\n"
                "name: codex-review\n"
                "description: Review code changes with Codex.\n"
                "---\n\n"
                "# Changed\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(build_market.MarketError, "archive file is stale"):
                build_market.validate_existing_artifacts(root)

    def test_rejects_stale_detail_markdown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "codex-review"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: codex-review\ndescription: Review code.\n---\n\n# Review\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            detail_path = root / "market" / registry["skills"][0]["detail"]["markdownPath"]
            detail_path.write_text("# Stale\n", encoding="utf-8")

            with self.assertRaisesRegex(build_market.MarketError, "detail markdown is stale"):
                build_market.validate_existing_artifacts(root)

    def test_normalizes_text_line_endings_in_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "crlf-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_bytes(
                b"---\r\n"
                b"name: crlf-skill\r\n"
                b"description: CRLF source should archive as LF.\r\n"
                b"license: MIT\r\n"
                b"---\r\n\r\n"
                b"# CRLF\r\n"
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            archive_path = root / registry["skills"][0]["archive"]["path"]

            import zipfile

            with zipfile.ZipFile(archive_path) as zf:
                data = zf.read("crlf-skill/SKILL.md")

            self.assertNotIn(b"\r\n", data)
            self.assertIn(b"---\nname: crlf-skill\n", data)

            plugin_skill = root / "plugins" / "state-of-art-workflow" / "skills" / "crlf-skill" / "SKILL.md"
            self.assertTrue(plugin_skill.is_file())
            self.assertNotIn(b"\r\n", plugin_skill.read_bytes())
            build_market.validate_grok_marketplace(root, registry)

    def test_ignores_local_cache_and_backup_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "clean-skill"
            script_dir = skill_dir / "scripts"
            cache_dir = script_dir / "__pycache__"
            cache_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: clean-skill\ndescription: Excludes local build noise.\n---\n\n# Clean\n",
                encoding="utf-8",
            )
            (script_dir / "run.py").write_text("print('ok')\n", encoding="utf-8")
            (cache_dir / "run.cpython-313.pyc").write_bytes(b"local-cache")
            (skill_dir / "notes.local.md").write_text("private\n", encoding="utf-8")
            (skill_dir / "artifact.bak").write_text("backup\n", encoding="utf-8")
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            archive_path = root / registry["skills"][0]["archive"]["path"]

            import zipfile

            with zipfile.ZipFile(archive_path) as zf:
                names = set(zf.namelist())

            self.assertIn("clean-skill/SKILL.md", names)
            self.assertIn("clean-skill/scripts/run.py", names)
            self.assertNotIn("clean-skill/scripts/__pycache__/run.cpython-313.pyc", names)
            self.assertNotIn("clean-skill/notes.local.md", names)
            self.assertNotIn("clean-skill/artifact.bak", names)

            teleagent_path = root / registry["skills"][0]["teleagentArchive"]["path"]
            with zipfile.ZipFile(teleagent_path) as zf:
                teleagent_names = set(zf.namelist())
            self.assertIn("SKILL.md", teleagent_names)
            self.assertIn("scripts/run.py", teleagent_names)
            self.assertNotIn("notes.local.md", teleagent_names)

            (cache_dir / "later.cpython-313.pyc").write_bytes(b"later-cache")
            build_market.validate_existing_artifacts(root)

    def test_rejects_stale_teleagent_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "codex-review"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: codex-review\ndescription: Review code.\n---\n\n# Review\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps({"categories": [], "skills": {}}),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            build_market.validate_existing_artifacts(root)

            teleagent_path = root / registry["skills"][0]["teleagentArchive"]["path"]
            teleagent_path.write_bytes(b"tampered")
            with self.assertRaisesRegex(build_market.MarketError, "teleagent archive"):
                build_market.validate_existing_artifacts(root)

    def test_grok_marketplace_publishes_only_explicit_licenses(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for skill_id, license_line in (
                ("reviewed-skill", "license: MIT\n"),
                ("shared-skill", "license: CC-BY-SA-4.0\n"),
                ("unlicensed-skill", ""),
            ):
                skill_dir = root / "skills" / skill_id
                skill_dir.mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    "---\n"
                    f"name: {skill_id}\n"
                    "description: A fixture skill.\n"
                    f"{license_line}"
                    "---\n\n"
                    "# Fixture\n",
                    encoding="utf-8",
                )
            (root / "market").mkdir()
            (root / "market" / "categories.json").write_text(
                json.dumps(
                    {
                        "categories": [
                            {"id": "engineering", "name": "Engineering", "description": "Build"}
                        ],
                        "skills": {
                            "reviewed-skill": {"category": "engineering", "license": "MIT"},
                            "shared-skill": {"category": "engineering", "license": "CC-BY-SA-4.0"},
                            "unlicensed-skill": {"category": "engineering"},
                        },
                    }
                ),
                encoding="utf-8",
            )

            registry = build_market.build_market(root, write=True)
            build_market.validate_grok_marketplace(root, registry)
            build_market.validate_registry_metadata(root, registry)

            marketplace = json.loads((root / ".grok-plugin" / "marketplace.json").read_text(encoding="utf-8"))
            self.assertEqual([item["name"] for item in marketplace["plugins"]], ["state-of-art-engineering"])
            self.assertEqual(
                marketplace["plugins"][0]["source"],
                {"type": "local", "path": "./plugins/state-of-art-engineering"},
            )
            plugin_skills = root / "plugins" / "state-of-art-engineering" / "skills"
            self.assertTrue((plugin_skills / "reviewed-skill" / "SKILL.md").is_file())
            self.assertTrue((plugin_skills / "shared-skill" / "SKILL.md").is_file())
            self.assertFalse((plugin_skills / "unlicensed-skill").exists())
            by_id = {item["id"]: item for item in registry["skills"]}
            self.assertNotIn("grok", by_id["unlicensed-skill"]["installTargets"])
            self.assertEqual(by_id["reviewed-skill"]["installTargets"]["grok"], "~/.grok/skills/reviewed-skill")
            index = json.loads((root / ".grok-plugin" / "plugin-index.json").read_text(encoding="utf-8"))
            names = [item["name"] for item in index["plugins"]["state-of-art-engineering"]["components"]["skills"]]
            self.assertEqual(names, ["reviewed-skill", "shared-skill"])
            attributions = (root / "ATTRIBUTIONS.md").read_text(encoding="utf-8")
            self.assertIn("unlicensed-skill", attributions)
            self.assertIn("CC-BY-SA-4.0", attributions)

            (root / ".grok-plugin" / "marketplace.json").write_text("{}\n", encoding="utf-8")
            with self.assertRaisesRegex(build_market.MarketError, "Grok marketplace output is stale"):
                build_market.validate_grok_marketplace(root, registry)


if __name__ == "__main__":
    unittest.main()
