# State of Art Skills

A skill marketplace for [Grok Build](https://docs.x.ai/build/overview), plus the same packages for Codex, Claude Code, and other clients that read `SKILL.md`.

`market/index.json` is the generated registry. `plugins/` and `.grok-plugin/marketplace.json` are the Grok Build marketplace, also generated. Per-skill licenses are in [ATTRIBUTIONS.md](ATTRIBUTIONS.md). Original code and the two Grok skills in this repo are MIT (`LICENSE`). Third-party skills keep their own licenses.

TokenPort can still read `market/index.json`. It is one client of the registry, not the name of this project.

## Use with Grok Build

Install Grok Build, then add this repository and install a plugin:

```bash
grok plugin marketplace add 2508756189/state-of-art-skills
grok plugin install state-of-art-grok --trust
grok plugin install state-of-art-engineering --trust
```

`--trust` is required before a plugin's skills load. Validate a plugin directory before publishing:

```bash
grok plugin validate ./plugins/state-of-art-grok
```

Plugin ids:

| Plugin | What it contains |
| --- | --- |
| `state-of-art-grok` | Original Grok API and skill-authoring skills |
| `state-of-art-engineering` | Engineering skills with an explicit SPDX license |
| `state-of-art-product` | Product skills with an explicit SPDX license |
| `state-of-art-design` | Design skills with an explicit SPDX license |
| `state-of-art-knowledge` | Knowledge skills with an explicit SPDX license |
| `state-of-art-workflow` | Workflow skills with an explicit SPDX license |

Skills whose license is missing or not an accepted SPDX id are not copied into `plugins/`. They remain under `skills/` for the existing registry. The list and the reasons are in [ATTRIBUTIONS.md](ATTRIBUTIONS.md). `differential-review` is CC-BY-SA-4.0; keep its LICENSE and SOURCE.md with any copy.

Grok also discovers skills that are already installed in `~/.grok/skills/`, `.grok/skills/`, `~/.claude/skills/`, and `~/.agents/skills/`. The registry's `installTargets.grok` path is `~/.grok/skills/<skill-id>`.

### 用 Grok Build 安装

```bash
grok plugin marketplace add 2508756189/state-of-art-skills
grok plugin install state-of-art-grok --trust
```

许可证没有写清楚的技能不会进入 `plugins/`。原因见 `ATTRIBUTIONS.md`。

## Review skills with the xAI API

`scripts/grok_review.py` sends each `skills/<id>/SKILL.md` to the xAI Responses API (`POST https://api.x.ai/v1/responses`, model `grok-4.7`, `text.format` JSON schema) and writes a bilingual risk and license report. The key is read only from `XAI_API_KEY`. It is never stored in the repo.

```bash
export XAI_API_KEY=...
python scripts/grok_review.py              # every skill
python scripts/grok_review.py --skill grok-api-quickstart
```

Reports land in `market/grok-review/<skill-id>.json` and `market/grok-review/SUMMARY.md`. Without `XAI_API_KEY` the script exits and writes nothing.

`market/grok-review/EXAMPLE.json` is a hand-written sample of that JSON shape. It was not produced by the API. A real review has `"example": false` and `"source": "xai-responses-api"`.

## Registry

Consumers can fetch the registry from jsDelivr:

```text
https://cdn.jsdelivr.net/gh/2508756189/state-of-art-skills@main/market/index.json
```

`raw.githubusercontent.com` is a fallback when jsDelivr is blocked. The schema is `market/schema.v1.json`.

Each item has `id`, `name`, `description`, `category`, `tags`, `runtime`, `installTargets`, `version`, `license`, `source`, `riskLevel`, and `archive` (`path`, `sha256`, `size`).

| Runtime | Default target |
| --- | --- |
| Codex | `~/.codex/skills/<skill-id>` |
| Claude Code | `~/.claude/skills/<skill-id>` |
| Portable / shared | `~/.agents/skills/<skill-id>` |
| Grok Build | `~/.grok/skills/<skill-id>` |

Portable skills receive all four paths. Install one selected skill, not the whole tree.

### `dist/skills` and `dist/teleagent`

`dist/skills/<id>.zip` stores paths as `<id>/...`. Installers that unzip into the parent of `~/.../skills/<id>` land on the right directory. The registry field is `archive`.

`dist/teleagent/<id>.zip` stores the same files with `SKILL.md` at the archive root. That layout is for TeleAgent, which expects the skill folder contents at the zip root rather than nested under the skill id. The registry field is `teleagentArchive`. Both archives are produced by `scripts/build_market.py` and checked in CI.

## Build and validate

```bash
python scripts/test_build_market.py
python scripts/test_grok_review.py
python scripts/build_market.py
python scripts/build_market.py --check
```

The build script parses every `skills/*/SKILL.md`, rejects duplicate names and secret-like values, writes `market/index.json`, writes both zip layouts, and regenerates the Grok marketplace files. `plugins/`, `.grok-plugin/`, and `ATTRIBUTIONS.md` are generated. Edit `skills/` and `market/categories.json`, then rerun the script.

CI runs the same checks in `.github/workflows/validate-market.yml`.

## Categories

- `engineering`: development, review, and engineering workflows
- `product`: research, PRDs, and prioritization
- `design`: interface design, diagrams, and product taste
- `knowledge`: documents, presentations, and captured knowledge
- `workflow`: multi-agent and meeting workflows
- `grok`: original Grok API and Grok Build authoring skills

## Safety

Before publishing, run the build, confirm archive checksums, and read `ATTRIBUTIONS.md`. Keep account exports, cookies, `.env` files, and private keys out of skills. Mark skills that call external services, run code, or write files as `medium` or `high` risk.
