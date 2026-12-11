# Design Rules for the 5-Level Progressive Onboarding Kit

These rules keep every kit approachable for both domain specialists and data scientists regardless of topic:

## 1. Visual & Cognitive Load Limits
- **Level 1 (10-min entry):**
  - Conversational script: **650–950 words** (~4–5 minutes spoken audio), plain language, no raw equations.
  - Intro PPTX: **6 to 8 slides max** (`16:9`), **at most 3 short bullets per slide**, body font **`>= 13 pt`**, `0` shape collisions/overlaps, detailed conversational speaker notes on every slide.
- **Level 2 (15-min Role Briefs):**
  - **Strictly 2 universal roles:**
    1. **Domain Specialist** (`Especialista en el Dominio`)
    2. **Data Scientist** (`Científico de Datos`)
  - Never multiply per-person briefs unless explicitly instructed; multidisciplinary teams split cleanly across substantive domain judgment vs. computational/scientometric methodology.
  - **Strictly `<= 2` PDF pages per brief:**
    - *Page 1:* Executive summary + 2 thematic sections of verified findings.
    - *Page 2:* Name/affiliation header + 3–4 focused questions with shaded response boxes (`.docx`/`.pdf`) and matching autosaved `<textarea>` boxes + 1-click `.doc`/`.md`/clipboard/`mailto:` export in the HTML Portal.
- **Level 3 (Active Exploration + NotebookLM):**
  - Every key figure gets a **3-step guided anatomy**: (1) What axes/colors show, (2) Where to look first, (3) What it means.
  - Curate **3 to 6 standalone narrative `.md` files** + **10–12 seed questions** divided across the 2 roles + reviewer critique.
- **Level 4 (Traceability or Pre-Manuscript Checkpoint 3):**
  - *If `state == "post_manuscript"`:* link main PDF/DOCX and Supplement, map each major claim/figure to exact source CSV/Parquet files, and list open co-author decisions.
  - *If `state == "pre_manuscript"`:* present the 4 framing options and domain enrichments from `domain-expert-codesign` Checkpoint 3 so co-authors can vote/comment before drafting.
- **Level 5 (Iceberg Transparency Map):**
  - Explain clearly what entered the main output, what went to Supplement/technical backup, and what exploratory runs remain archived in the vault with explicit curatorial rationale.

## 2. LabSOM Figure Integrity Check
Whenever a SOM clustering figure (`*_clusters_*.png`) is listed in `kit_spec.json` (`slides` or `charts`):
- Verify it adheres to the **LabSOM composite visual standard** (cluster map + mean profile table alongside the **divergent Component Planes** in compact lower panels, as produced by `som_pipeline_cli.py` or composite `m4_render_som_figures.py`).
- If `inspect` detects a sibling `*_component_planes_*.png` alongside `*_clusters_*.png` without composite aspect height, emit a warning in `kit_spec.json` so the agent either regenerates the composite cluster+component figure or links both explicitly.

## 3. Portability & Editorial Hygiene
- **100% Relative Paths:** Every link in HTML (`href`, `src`, `ICEBERG` JSON), Markdown, and PPTX/DOCX captions MUST be relative (`./` or `../`); zero drive letters or `file:///` URIs inside generated files.
- **Offline Portal:** Embed figure PNGs as Web-optimized JPEG Base64 data URIs inside the HTML while keeping relative `href` download links to the full-resolution 300 DPI originals.
- **Tone:** Zero forbidden superlatives (`revolutionary`, `unprecedented`, `irrefutable`, `revolucionario`, `sin precedentes`, `espectacular`, `abrumador`, etc.).
