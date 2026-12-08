# Repository instructions

This is a skill marketplace. Grok Build loads `.grok-plugin/marketplace.json` and the plugin directories under `plugins/`.

- Add a skill as `skills/<id>/SKILL.md` with `name`, `description`, and `license` frontmatter. The build accepts only `name`, `description`, `license`, `allowed-tools`, and `metadata` as top-level keys.
- Register it in `market/categories.json`.
- Skills without an explicit SPDX license in the accepted set are kept in the registry and omitted from `plugins/`. See `ATTRIBUTIONS.md`.
- Regenerate artifacts with `python scripts/build_market.py` and check with `python scripts/build_market.py --check`.
- Do not hand-edit `market/index.json`, `plugins/`, `.grok-plugin/`, `dist/`, or `ATTRIBUTIONS.md`.
- Do not commit API keys. `scripts/grok_review.py` reads `XAI_API_KEY` from the environment only.
- Tests: `python scripts/test_build_market.py` and `python scripts/test_grok_review.py`.
