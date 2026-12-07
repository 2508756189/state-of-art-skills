# Skill Classification

Use this file before syncing skills into a runtime.

## Portable Or Mostly Portable

- `anbeime-agent-team`
- `anbeime-content-research-writer`
- `anbeime-frontend-design`
- `anbeime-multi-agent-meeting`
- `anbeime-product-manager-toolkit`
- `anbeime-pptx-generator`
- `anbeime-web-design-analyzer`
- `compound`
- `design-spacing-rhythm`
- `differential-review`
- `ecc`
- `headroom`
- `humanize-ppt`
- `markitdown`
- `mcp-builder`
- `mcp-security-audit`
- `react-best-practices`
- `security-best-practices`
- `skill-creator`
- `supermemory`
- `taste-skill`
- `test-driven-development`
- `test-gap-audit`
- `unit-test-vue-pinia`
- `web-design-guidelines`
- `webapp-testing`

## Notes

- `supermemory` should stay private unless external-memory configuration is removed or generalized.
- `compound` is a workflow adaptation; use the upstream plugin separately if plugin behavior is required.
- `ecc` is for portability reviews and should not hide runtime-specific assumptions.
- `mcp-security-audit` is read-only and portable, but a clean scan does not approve the referenced server or package provenance. Package-runner pinning covers `npx`, `bunx`, `npm exec`, `pnpm`/`yarn`/`bun` `dlx`/`x`, `uvx`, `uv tool run`, and `pipx run`; bare names, `@latest`, dist-tags, and version ranges are flagged, Python URL/VCS/path sources require manual review, and unclassified launcher flags return an info-level manual-review finding instead of a clean result.
- `deliver-edge-cases` catalogs feature-wide failure scenarios; keep it distinct from story-level `deliver-acceptance-criteria`. Treat example limits and security behaviors as fictional until verified against project policy; never assume fail-open behavior.
- `unit-test-vue-pinia` is portable guidance; check installed package versions and do not add `@pinia/testing` unless the target test needs it.
- `taste-skill` stays pinned at `e988add2` (v1.0.1) in both the market and Antigravity: scope is landing pages, portfolios, and redesigns only — not dashboards or dense product UI. Upstream v2.5.1 (`b900a807`) is intentionally deferred because it expands to 1,767 bundled starter/asset files, adds a Claude-only `hooks.Stop` frontmatter block rejected by portable registries, mandates foreground Node 22+ headless Chrome gates that conflict with Antigravity's built-in browser subagent, and drops the explicit non-dashboard negative trigger gate.
- `test-driven-development` is vendored from obra/superpowers v7.0.0 (`bb92a77`) and is self-contained; the rest of the superpowers suite is intentionally not vendored here. v7 adds the "run the project's whole suite, not just your file" rule to the green phase.
- `differential-review` is CC-BY-SA-4.0 (content copyleft, not MIT/Apache) — keep the bundled LICENSE and attribution when redistributing; its description frontmatter was flattened to a single line for registry compatibility.
- `docs-sync-audit` is a direct MIT import from `github/awesome-copilot` at `1f5644080a525d26a2e24f61a7609fb9b261c21a`; its standard-library `docs_drift.py` is read-only and only reports machine-verifiable documentation claims.
- `test-gap-audit` is a direct MIT import from `github/awesome-copilot` at `f32d7c320d`; its `coverage_map.py` is naming-convention and git-path based, so an unmatched file is a lead rather than a finding, and it never runs the repository's test suite.
- `web-design-guidelines` updated to upstream `53b6e3ddf9` (v1.1.0, risk lowered to `low`): rules are now bundled offline in `references/command.md` (pinned to `vercel-labs/web-interface-guidelines@434b7f91364665f2f733b310ec54809bf8f37937`, SHA-256 `d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234`), eliminating external `WebFetch` runtime dependencies.
- `webapp-testing`, `mcp-builder`, `skill-creator`, and `humanize-ppt` bundle runnable local scripts; review before granting execution and keep them medium risk. `mcp-builder` remains pinned at `b29e7cf65e` while upstream `ca45fc496a` (v2 TypeScript SDK) stays deferred until unpinned `npx @modelcontextprotocol/codemod@latest` execution is scrubbed.
- `humanize-ppt` is imported from `LearnPrompt/humanize-ppt` at `ff96752c04ce4902d9a714da9fb72db6c1fb4f4b` (v1.1.2, MIT) without upstream's ~50 MB `examples/` and `docs/showcase/` media; its `SKILL.md` narrows the trigger gate so it complements rather than collides with `anbeime-pptx-generator`, maps media/render handoffs cleanly for portable and Antigravity runtimes (`--skip-install-check`), and guards against implicit GitHub cloning via `--no-beautiful-auto-clone`.
- `domain-modeling` updated to `mattpocock/skills@2b7ab8c947` (v0.2.0): adopts `GLOSSARY.md` / `GLOSSARY-MAP.md` (with bolded cross-term relationships inside definitions) while keeping the local user-confirmation gate and legacy `CONTEXT.md` compatibility note.
- `codebase-design` updated to `mattpocock/skills@7739eaed7f` (v0.1.2): adopts `GLOSSARY.md` references and fresh-context-window guidance while preserving the local opt-in gate for parallel sub-agents.
- `resolving-merge-conflicts` was removed upstream in `mattpocock/skills@daa01d8aa6`; retained locally as a self-contained vendored MIT skill.
- `skill-creator` overlaps with the Claude Code official plugin of the same name; prefer the plugin inside Claude Code and use this copy for portable runtimes.
- `diagnosing-bugs` keeps a local HITL/redaction overlay; the source citation in `SKILL.md` must match the `categories.json` pin. The pin moved to `f3fc5632` for the upstream Phase 5 mutation-proof step (diff a forced mutation against a pristine copy before trusting the red). The em-dash sweep (`32165827`) stays unmerged because the overlay's phase ordering and `CONTEXT.md` wording are intentional.
- `supermemory` updated to upstream v5 SDK/API semantics at `df8f44b736` (Apache-2.0, namespace-scoped endpoints, typed `filter`, `searchMode: "chunks"`, `@supermemory/tools` 3.x; v3/v4 scheduled shutdown December 31, 2026). Its trigger description stays tightened so it only activates when Supermemory is explicitly requested, matching the local optional-service and secret-handling overlay; `documents.delete`, `memories.forget`, `memories.forgetMatching`, `namespaces.delete`, and `npx supermemory@latest migrate` stay user-authorized.
- `design-spacing-rhythm` is imported from `buidangminh23/spacing-skill@813e8c96df04` (`v2.20.3`, MIT, `skills/spacing-skill`). Local curation removes the maintainer-only `docs/LEARNINGS.md` write-back standing instruction, keeps `references/field-learnings.md` strictly opt-in, and scopes triggers to UI/layout spacing, alignment, and document layout work without overriding `.docx`/`.pptx` generators.
- `differential-review` is pinned to `14e5a107` for the upstream namespacing fix: the adversarial-modeler subagent must be dispatched as `differential-review:adversarial-modeler` and passed as `subagent_type`.

