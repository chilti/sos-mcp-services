---
name: research-onboarding-kit
description: >-
  Builds a 5-level Progressive Research Onboarding Kit (./00_Kit_Equipo/ or localized equivalent) so multidisciplinary teams can digest complex scientometric and Science of Science workspaces gradually without file overload. Supports both pre-manuscript (Checkpoint 3 framing) and post-manuscript states, --mode full or --mode portal-only, a 100% offline relative-path HTML Welcome Portal with Base64 figures and autosaved editable role questionnaires (.doc/.md/clipboard/email export), multilingual neural audio (edge-tts with local/Web Speech fallbacks), 8-slide intro PPTX, strictly 2 universal 2-page interactive Role Briefs (Domain Specialist & Data Scientist), curated NotebookLM sources, and searchable Iceberg Map. Respond and generate all kit outputs in the user's language.
metadata:
  python: ">=3.10"
  workspace_output: "./00_Kit_Equipo/"
  script: "scripts/onboarding_kit_cli.py"
---

# Progressive Research Onboarding Kit (`research-onboarding-kit`)

> **Language Rule:** Detect the user's language from the conversation and pass `--lang <code>` (e.g., `es`, `es-MX`, `en`, `pt-BR`, `fr`). Every Portal label, slide, Role Brief, spoken audio turn, and NotebookLM prompt MUST be produced in that language, keeping all workspace links strictly relative (`./` and `../`).

## Overview

Complex scientometric pipelines produce dozens of tables, SOM maps, network viewers, and multi-page manuscripts that overwhelm domain collaborators joining a review. `research-onboarding-kit` packages any curated workspace into **5 progressive layers** inside `./00_Kit_Equipo/` (or `./00_Team_Onboarding_Kit/`):

1. **Level 1 (5–10 min):** Conversational dual-voice audio overview + 8-slide light intro deck (`.pptx`, max 3 bullets/slide, `>= 13 pt`) inside the offline HTML Welcome Portal.
2. **Level 2 (15 min):** Strictly **2 universal 2-page interactive Role Briefs** (`.md`, `.docx`, `.pdf`) plus autosaved `<textarea>` boxes and 1-click `.doc`/`.md`/clipboard/`mailto:` export inside the Portal HTML:
   - **Domain Specialist** (*Especialista en el Dominio*)
   - **Data Scientist** (*Científico de Datos*)
3. **Level 3 (20–30 min):** Interactive **3-click chart anatomy** explorer in the HTML Portal + curated 5-file Google NotebookLM pack with 10–12 role-grouped seed prompts.
4. **Level 4 (45 min):** Active co-authorship traceability (`Section ↔ Source CSV/Parquet`) and open decisions in `post_manuscript` state — OR interactive editorial framing options linked to `domain-expert-codesign` Checkpoint 3 in `pre_manuscript` state.
5. **Level 5 (Full Transparency):** Searchable **Iceberg Map** distinguishing what entered the main output vs. supplement vs. vault-archived explorations with explicit curatorial rationale.

---

## Dependencies

This skill integrates with existing `sos-mcp-services` skills rather than reimplementing upstream analyses:
- [`domain-expert-codesign`](../domain-expert-codesign/SKILL.md): Supplies `./domain_context.yaml` (`archetype`, `external_benchmark`, eras, local niches) and Checkpoint 3 framing options when `state == "pre_manuscript"`.
- [`som-methodological-expert`](../som-methodological-expert/SKILL.md): Supplies hexagonal Big SOM cluster maps and component planes. Never embed a SOM cluster figure lacking its bottom divergent **Component Planes** strip (green/yellow/red) when characterizing clusters.
- [`knomap-unified-orchestrator`](../knomap-unified-orchestrator/SKILL.md) & [`radar-cientifico-integrado`](../radar-cientifico-integrado/SKILL.md): Produce the workspace artifacts, `./matrices/`, and `./reports/` inventoried by `inspect`.
- **Master Templates (`template-*`):** Produce the final compiled manuscript, technical report, policy brief, or research-front radar linked in Level 4 (`post_manuscript`).

---

## Quick Start

Run the deterministic 3-step CLI pipeline (`inspect -> populate kit_spec.json -> build -> audit`):

```bash
# 1. Inventory real workspace files without inventing paths (--max-figures is required)
python scripts/onboarding_kit_cli.py inspect \
  --workdir . \
  --lang es \
  --max-figures 8 \
  --exclude-glob "*_V1*,*_Archive*,evidence_vault" \
  --output ./00_Kit_Equipo/kit_spec.json

# 2. (Agent populates narratives, verified numbers, bullets, and explainers in kit_spec.json)

# 3. Build the full 5-level kit (or pass --mode portal-only for a lightweight web-only pass)
python scripts/onboarding_kit_cli.py build \
  --spec ./00_Kit_Equipo/kit_spec.json \
  --workdir . \
  --outdir ./00_Kit_Equipo \
  --lang es \
  --mode full \
  --output ./00_Kit_Equipo/build_manifest.json

# 4. Run programmatic audit (links, JS syntax, PPTX geometry, PDF <=2 pages, superlatives)
python scripts/onboarding_kit_cli.py audit \
  --kit-dir ./00_Kit_Equipo \
  --spec ./00_Kit_Equipo/kit_spec.json \
  --output ./00_Kit_Equipo/audit_report.json
```

*(Note: Replace `python` with `uv run` in environments managed via `uv`.)*

---

## Utility Scripts

All programmatic work lives in `scripts/onboarding_kit_cli.py` (delegating to `scripts/portal_renderer.py` and `scripts/media_compilers.py`):

1. **`inspect`**
   - Parses `./domain_context.yaml` when present, auto-detects `post_manuscript` vs. `pre_manuscript`, discovers valid figures/tables while honoring `--exclude-glob`, checks SOM `*_clusters_*.png` vs. sibling `*_component_planes_*.png` aspect ratios (`som_warnings`), and emits a starter JSON schema ([`configs/template_kit_spec.json`](configs/template_kit_spec.json)).
2. **`build`**
   - Supports `--mode full` (HTML Portal + audio + 8-slide `.pptx` + two 2-page `.md/.docx/.pdf` Role Briefs + NotebookLM pack + Level 4/5 guides + primer) and `--mode portal-only` (fast Portal HTML + dialogue `.md` + primer).
   - Supports `--lang`, optional `--voice-a` / `--voice-b`, and `--reuse-audio`.
   - Enforces design rules in [`references/progressive_kit_design_rules.md`](references/progressive_kit_design_rules.md).
3. **`audit`**
   - Enforces `0` broken relative links (`href`, `src`, JS `ICEBERG`), `0` absolute local paths, valid HTML `<script>` (`node --check`), PPTX `0` overlaps/overflows and non-empty notes, Role PDF `<= 2` pages, `0` forbidden superlatives, and `0` excluded-path leaks. Exits with code `1` on any failure.

---

## Workflow & Curation Rules

1. **Inspect Before Writing:** Always execute `inspect` first and populate `kit_spec.json` strictly from files observed in `_inspection_inventory` and verified metric tables (`0` guessed numbers, `0` legacy folders matching `--exclude-glob`).
2. **Audit SOM Component Planes:** If `_inspection_inventory.som_warnings` reports a SOM cluster image separated from its `*_component_planes_*.png`, compose the bottom compact LabSOM divergent strip under the cluster map before referencing it in `slides` or `charts`.
3. **Preserve 2 Universal Roles:** Keep Level 2 strictly anchored to **Domain Specialist** and **Data Scientist** so any team size can navigate results immediately and submit responses directly via the HTML Portal's autosaved boxes or Page 2 of the `.docx` briefs.
4. **Handle Pre-Manuscript vs. Post-Manuscript Cleanly:** When `state == "pre_manuscript"`, route Level 4 to `domain-expert-codesign` Checkpoint 3 editorial options so specialists help choose the publication strategy before drafting.
5. **Update Workspace README:** When `./README.md` exists, add `./00_Kit_Equipo/<Portal>.html` as the #1 team entry point.

---

## Rate Limiting & Graceful Fallbacks

Network synthesis in `edge-tts` uses an inter-process lock file (`sos_onboarding_edge_tts.lock`) with `time.monotonic()` pacing (`<= 1 request/second`) and exponential backoff retries (`1.5s`, `3.0s`, `6.0s`) documented in [`references/i18n_voices_and_ui.md`](references/i18n_voices_and_ui.md).

Platform fallbacks never stall kit compilation:
- **Audio:** `edge-tts` (`--lang` voices) + `ffmpeg` -> `edge-tts` concatenated MP3 -> local offline TTS (`SAPI` / `espeak-ng`) -> interactive **Web Speech API** in the HTML Portal.
- **PDF export:** LibreOffice headless (`soffice`) -> Microsoft Word COM -> retains editable `.docx` + `.md` cleanly while updating Portal download links automatically.

---

## Common Mistakes

- **Omitting `--max-figures` or inventing paths:** Always pass `--max-figures` explicitly to `inspect` and verify `audit_report.json` shows `broken_links: []` and `excluded_path_hits: []`.
- **Splitting SOM clusters from component planes:** Never include a SOM clustering panel alone if reviewers must interpret which metrics define each cluster; keep the bottom LabSOM component strip attached.
- **Overcrowding slides or briefs:** Keep Intro PPTX bullets to max 3 per slide (`>= 13 pt`) and keep each Role Brief strictly `<= 2` PDF pages (`Page 1 = findings`, `Page 2 = editable questions`).
