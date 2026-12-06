---
name: grok-build-skill-author
description: Write a SKILL.md and package it as a Grok Build plugin this marketplace can publish. Use when the user wants to add a skill, lay out plugin.json or marketplace.json, or run grok plugin validate.
license: MIT
metadata:
  author: 2508756189
  short-description: Author a Grok Build skill and plugin
---

# Author a Grok Build skill

Original skill for this repository (MIT). Layout below matches Grok Build's plugin guide (https://docs.x.ai/build/features/skills-plugins-marketplaces) and the loader in xai-org/grok-build (`plugin.json`, then `.grok-plugin/plugin.json`, then `.claude-plugin/plugin.json`). Checked on 2026-12-06. If the guide and this file disagree, follow the guide.

## When to use

Use this skill when the user wants a new skill in this repo, a plugin directory, or the commands to install from `2508756189/state-of-art-skills`. For calling the HTTP API, use `grok-api-quickstart`.

## SKILL.md in this repository

Grok reads YAML frontmatter. `name` and `description` are the fields that matter; Grok falls back to the directory name and the first body paragraph if they are omitted. This marketplace's `scripts/build_market.py` is stricter: the frontmatter must include `name` and `description`, and the only other top-level keys it accepts are `license`, `allowed-tools`, and `metadata`.

Put extra Grok fields Grok would accept (`when-to-use`, `user-invocable`, `argument-hint`) under `metadata` if you need them, or leave them out. A new top-level key fails the build.

`allowed-tools` does not grant or restrict tools. Grok accepts `model`, `effort`, `license`, and `compatibility` and does not apply them.

State `license: MIT` on skills written for this repo, and add a `LICENSE` file next to `SKILL.md`. Third-party skills keep their own license. Do not publish a skill whose license is missing or only says `review-required`; the build leaves those out of `plugins/`.

Register the skill in `market/categories.json` (`category`, `tags`, `runtime`, `license`, `source`, `riskLevel`, `detail`), then run:

```bash
python scripts/build_market.py
python scripts/build_market.py --check
python scripts/test_build_market.py
```

The build copies publishable skills into `plugins/state-of-art-<category>/skills/<id>/`. Do not hand-edit `plugins/`, `.grok-plugin/marketplace.json`, `.grok-plugin/plugin-index.json`, or `ATTRIBUTIONS.md`.

## Plugin directory

Grok discovers components by convention. A plugin root contains any of `skills/`, `commands/`, `agents/`, `hooks/hooks.json`, `.mcp.json`, and `.lsp.json`. `plugin.json` is optional metadata. Paths in the manifest that escape the plugin root are skipped, including symlinks whose target is outside the plugin, so this repo copies files instead of linking back to `skills/`.

```text
plugins/state-of-art-grok/
  plugin.json
  .grok-plugin/plugin.json    # same manifest; the catalog generator reads this path
  skills/<skill-id>/SKILL.md
```

`plugin.json` `name` is kebab-case, 1–64 characters, lowercase letters, digits, and hyphens, with no leading or trailing hyphen. Unknown manifest fields are ignored.

The marketplace index lives at `.grok-plugin/marketplace.json`:

```json
{
  "name": "state-of-art-skills",
  "owner": { "name": "2508756189" },
  "plugins": [
    {
      "name": "state-of-art-grok",
      "source": { "type": "local", "path": "./plugins/state-of-art-grok" }
    }
  ]
}
```

A local source can also be the string `"./plugins/state-of-art-grok"`. A plugin that lives in another git repo uses `{"source": "url", "url": "https://github.com/owner/repo.git", "sha": "<40 lowercase hex chars>"}`. `.grok-plugin/plugin-index.json` is a display catalog (version, then `components.skills` with `name` and `description`). Installs work without it. This repo generates it.

## Check and install

Validate one plugin directory:

```bash
grok plugin validate ./plugins/state-of-art-grok
```

From a published checkout:

```bash
grok plugin marketplace add 2508756189/state-of-art-skills
grok plugin install state-of-art-grok --trust
```

`grok plugin install` without `--trust` stops after a warning. Skills, hooks, and MCP servers stay inactive until the plugin is trusted. Grok also discovers user skills from `~/.grok/skills/`, project skills from `.grok/skills/`, and `~/.agents/skills/` plus `~/.claude/skills/`.

## Safety

- Do not put API keys, cookies, or `.env` files in a skill. The build rejects secret-like assignments.
- Do not add hooks or MCP servers unless the user asked. They run with the user's privileges after trust.
- Keep CC-BY-SA skills' LICENSE and attribution files with the copy. ShareAlike applies to adaptations of that skill.
