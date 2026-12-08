---
name: humanize-ppt
description: >-
  Plan audience-state-transfer (AST) presentation outlines, per-page visual/media decisions,
  and post-render presentation checkups (演讲体检 / --qa-from) for HTML slides or native .pptx decks.
  Use before generating a presentation from raw notes, docs, or transcripts, or after rendering
  when auditing slide deliverability. Do not trigger for simple single-slide styling, direct
  JSON-to-.pptx conversion (use anbeime-pptx-generator), or general document/PRD writing.
license: MIT
metadata:
  author: LearnPrompt
  version: "1.1.2"
  tags: [presentation, ppt, pptx, html-slides, ast, outline-director, presentation-checkup]
---

# Humanize PPT

## Source And Market Curation

Source: https://github.com/LearnPrompt/humanize-ppt/tree/ff96752c04ce4902d9a714da9fb72db6c1fb4f4b (v1.1.2, MIT).

Market packaging omits upstream `examples/` and `docs/showcase/` (~50 MB of demo media); `scripts/smoke_check.py` automatically falls back to its built-in inline fixture.

### Portable And Antigravity Runtime Boundaries

- **Brief & checkup director only:** `humanize-ppt` produces portable markdown + JSON contracts (`deck_brief.md`, `ast_outline.md`, `slide_plan.json`, `speaker_intent.md`, `asset_manifest.md`, `video_slots.json`, `outputs/presenter/presenter-shell.html`) and runs post-render checkups (`--qa-from <rendered.html|native.pptx>`). It never renders slides itself and does not require `guizang-ppt-skill`, `ppt-master`, `frontend-slides`, `beautiful-html-templates`, `remotion-*`, or `baoyu-image-gen` to be pre-installed.
- **Local downstream pairing:** When pairing with locally installed skills or host-native capabilities (for example `anbeime-pptx-generator` for editable `.pptx`, HTML/CSS slides or `dashmotion` / `generative_ui` for interactive web decks, or native image/video tools instead of `baoyu-image-gen` / Codex CLI / Remotion), pass `--skip-install-check` and consume the generated semantic artifacts (`slide_plan.json`, `speaker_intent.md`, `asset_manifest.md`, `ppt-master-source.md`).
- **No implicit network cloning:** Always pass `--no-beautiful-auto-clone` unless the user explicitly approves cloning `beautiful-html-templates` from GitHub. Never install external skills or packages without explicit user confirmation.
- **Safe output directory handling:** Point `--out` at a dedicated run directory. Never pass `--force` against a non-empty directory that is not already a Humanize PPT run unless the user confirms.

---

Use this skill when a user wants to turn raw material, notes, voice transcripts, documents, or links into a presentation-ready outline and per-page media decisions before delegating rendering to a downstream skill. Old PPT/PPTX files are not read directly: extract their text first (see `scripts/pptx_qa.py`'s dump/inspect output), then feed that text in as `--source`. A deck already rendered goes through `--qa-from <rendered.pptx|rendered.html>` instead — the presentation checkup, not brief mode.

## Positioning

Humanize PPT is a **presentation system, born for the talk**: an **Outline Director** (AST audience-state-transfer — every page turn moves the audience forward), a **Per-Page Visual-Enhancement Director** (real image / SVG diagram / short video clip), a **Production Brief Orchestrator**, a **Presentation Checkup Runner** (演讲体检; CLI flag `--qa-from`), and a **Presenter-Mode hand-off**.

The presentation checkup in one sentence: it does not grade beauty, it grades the outline. It compares every rendered page against its outline page, pulls out the pages that can only be looked at but not spoken from, and keeps going until every page is one the speaker can stand up and present. A failed page holds only a few words without finishing its point, or fails the audience state transfer it promised.

Humanize is broadly compatible with downstream renderers that consume plain markdown + JSON. Upstream-verified routes are: Chinese HTML -> `guizang-ppt-skill`; English HTML -> `frontend-slides` / `beautiful-html-templates`; native editable PowerPoint -> `ppt-master`. Other downstreams (including `anbeime-pptx-generator` or custom HTML decks) remain hot-pluggable via the same semantic artifacts (`slide_plan.json`, `speaker_intent.md`, `asset_manifest.md`). Support levels live in `registry/renderer_registry.json`.

There are two human review gates before rendering: the **outline preview** (`--preview-outline` / `--confirm-outline`) and the renderer's style gate. HTML routes use Humanize's >=4 real-cover `--style-gallery`. PPT Master delegates to its native Confirm UI via `style_gallery_plan.json` + `commands/style-gallery/ppt-master-confirm-ui.md`.

After rendering, run `--qa-from <rendered.html|native.pptx>` for a capped 3-round presentation checkup. Each round writes `qa_report.md`, `fix_prompt.md`, and `qa_iteration.json`. After 3 rounds with remaining failures, status flips to `needs-human`.

Humanize PPT never copies a downstream skill's template, never injects custom sections into it, and never post-processes rendered HTML or PPTX. Fixes return to the downstream author source. See `references/guizang-production-brief-orchestrator.md` and `adapters/ppt-master-bridge-notes.md`.

## AST Theory

AST means **Audience-State-Transfer**:

- **Audience**: who is listening, what they know, what they resist, and why they would keep listening.
- **State**: the audience state before and after the deck, plus the core tension that blocks the transition.
- **Transfer**: the slide-by-slide path that moves the audience from initial state to desired state.

> PPT is not an information container. PPT is an audience state-transfer artifact.

## Required Output Contract

For every Humanize PPT brief run, produce:

1. `deck_brief.md` — audience, goal, tension, success criteria.
2. `ast_outline.md` — AST map and narrative arc.
3. `slide_plan.json` — slide-by-slide plan with per-page `media: {image, diagram, video}` decision and `layout_hint`.
4. `speaker_intent.md` — what the speaker should do on each slide; downstream skills consume this for speaker notes and presenter consoles.
5. `asset_manifest.md` — per-page material decisions (image / diagram / video and purpose).
6. `video_slots.json` — optional video insertion plan.
7. `style_brief.md` — visual principle for downstream production.
8. `renderer_registry.json` — renderer capability snapshot for this run.
9. `router_plan.json` — selected primary renderer and staged route plan.
10. `commands/*.md` — bounded instructions for downstream specialist steps.
11. `run_manifest.json` — final file inventory, route status, and QA status.
12. `<renderer>-production-prompt.md` — downstream entrypoint (`ppt-master` additionally emits `ppt-master-source.md` and `outputs/ppt-master-handoff/`).
13. `outputs/qa/qa_report.md` — first-pass QA gate (brief mode) or per-iteration findings (QA mode).

QA mode (`--qa-from`) additionally produces per iteration:

14. `outputs/qa/fix_prompt.md` — downstream-actionable fix instructions.
15. `outputs/qa/qa_iteration.json` — round number, status (`iterate` / `pass` / `needs-human`), unresolved findings, history.

Style-gallery mode (`--style-gallery`) produces and stops:

16. `style_gallery.html` (HTML routes, >=4 covers) or native gate delegation (`ppt-master`).
17. `style_gallery_plan.json`.
18. `commands/style-gallery/<id>.md`.

## Workflow (O -> P -> Q -> C)

```text
O — Outline + Per-Page Media Direction
  Humanize PPT: raw material -> AST outline + per-page media decisions
  (deck_brief.md, ast_outline.md, slide_plan.json, speaker_intent.md,
   asset_manifest.md, video_slots.json, style_brief.md)

P — Native Renderer Invocation (downstream)
  Hand the production brief / slide_plan.json to the chosen downstream renderer:
  - Installed upstream renderers: guizang-ppt-skill (zh HTML), frontend-slides /
    beautiful-html-templates (en HTML), ppt-master (native editable PPTX)
  - Local portable alternatives: anbeime-pptx-generator (JSON -> .pptx) or clean HTML slides

Q — Presentation Checkup (演讲体检) on the rendered artifact
  python scripts/humanize_ppt.py --qa-from <rendered.html|native.pptx> \
    --out <previous_run_dir> --renderer <renderer> --max-qa-iterations 3
  Cap: 3 rounds. Remaining failures after round 3 flip status to needs-human.

C — Complete / Presenter Handoff
  Humanize writes baseline outputs/presenter/presenter-shell.html from
  slide_plan.json + speaker_intent.md; downstream renderers own full native consoles.
```

## Rules

### Hard Invariants

1. **Humanize is brief-only.** Write the production contract and stop; never open, copy, or post-process downstream templates or final HTML/PPTX.
2. **Downstream renderers stay native.** Follow the downstream skill's own contract; do not duplicate template internals inside the brief.
3. **Presentation checkup caps at 3 iterations.** Round 4 with remaining failures becomes `needs-human`.
4. **Baseline presenter shell only.** `outputs/presenter/presenter-shell.html` is a standalone functional baseline; do not inject `postMessage` bridges or `?slide=` hacks into downstream rendered HTML.
5. **Production prompt is the downstream handoff entrypoint.** Name every support artifact the downstream renderer must read.

### Working Rules

6. Produce the AST contract before handing raw material to a slide renderer whenever narrative structure or deliverability matters.
7. Absorb AI-writing cleanup principles from humanizer practices, without reducing the workflow to mere text polishing.
8. Prefer a small verified workflow over broad unverified claims.
9. Treat video slots (`media.video`) as targeted supporting clips (transitions, explainer clips, before/after comparisons) with fallback stills — never as a single video replacing slide content.

## Operational References

- `references/guizang-production-brief-orchestrator.md` — canonical brief specification.
- `references/qa-failure-modes.md` (+ `references/qa-failure-modes.en.md`) — presentation checkup failure-mode catalog (`FAILURE_MODES` in `scripts/humanize_ppt_v2.py`).
- `references/style-gallery-spec.md` — `--style-gallery` cover-style gate.
- `references/renderer-guidance.md` — per-renderer recommended paths and known-good checkpoint rules.
- `references/renderer-verification.md` — per-renderer verification evidence.
- `adapters/ppt-master-bridge-notes.md` — native PPTX route boundary and OOXML checkup contract.
- `contracts/` — JSON schemas and templates (`slide-plan.schema.json`, `router-plan.schema.json`, `run-manifest.schema.json`, `video-slots.schema.json`).
- `SPEC.md` — full technical specification.
- `docs/index.md` & `docs/local-demo.md` — complete reference index and CLI usage examples.

## Local CLI Entrypoint

Recommended stable entrypoint: `scripts/humanize_ppt.py` (with `--skip-install-check` and `--no-beautiful-auto-clone` when pairing with local renderers without external clones):

```bash
python scripts/humanize_ppt.py \
  --source <notes.md> \
  --out .humanize-ppt-runs/<slug> \
  --title "<Deck Title>" \
  --renderer ppt-master \
  --skip-install-check --no-beautiful-auto-clone
```

**`--out` warning:** Brief mode rebuilds `--out` from scratch, and only wipes it automatically when missing, empty, or already a previous Humanize PPT run (`run_manifest.json` / `style_gallery_plan.json` / `outline-preview.md` / `preview-confirmed.json` at its root) — otherwise it refuses and requires `--force`.
