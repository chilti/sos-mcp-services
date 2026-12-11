---
name: domain-expert-codesign
description: >-
  Transversal Domain-in-the-Loop and Expert Co-Design protocol for scientometric and Science of Science investigations. Remains 100% discipline-agnostic while dynamically adapting field delineation, venue/proceedings rules, evidence hierarchies, historical periodization, external real-world benchmarks, and manuscript framing to any studied field via ./domain_context.yaml, 5 macro-disciplinary archetypes, and 3 structured Expert-in-the-Loop Checkpoints. Respond and generate specialist guides in the user's language.
metadata:
  python: ">=3.10"
  workspace_output: "./domain_context.yaml"
  script: "scripts/domain_context_cli.py"
---

# Domain-Expert Co-Design & Dynamic Field Adaptation (`domain-expert-codesign`)

> **Language Rule:** Always interview the user, respond, and export specialist checkpoint guides in the user's language (`--lang es` or `--lang en`), while keeping computational plots in English by default unless `--lang es` is requested.

This transversal skill bridges **discipline-agnostic scientometric engines** and **substantive domain expertise**. Instead of hardcoding subject-specific rules into analytical skills or defaulting every manuscript to a generic bibliometric report, it instantiates a lightweight, project-specific **`./domain_context.yaml`** in the active workspace (`./`) and orchestrates **three Expert-in-the-Loop Checkpoints** across the research lifecycle.

---

## 1. Stage 0 Intake Protocol (Ask Before Launching or Drafting)

Whenever a user starts a new scientometric study, field radar, institutional/sectoral audit, or manuscript refactoring—and `./domain_context.yaml` does not yet exist—ask **3 to 4 concise framing questions** (adapting examples to the topic named by the user):

1. **Research Team Composition (`has_domain_experts`):**
   - *Are specialists from the studied domain participating in the team (e.g., clinicians, semiconductor engineers, physicists, economists), and what role will they play (search validation, historical/technical interpretation, lead co-authorship)?*
2. **Target Audience & Reporting Strategy (`reporting_mode`):**
   - *Is the target output aimed at: (a) a journal/audience of the studied specialty itself, (b) sectoral/public policy decision-makers, (c) a Science of Science / Scientometrics journal, (d) a dual two-paper strategy (one domain paper + one SoS paper without overlap), or (e) undecided until inspecting empirical results at Checkpoint 3?*
3. **External Real-World Benchmark (`external_benchmark`):**
   - *Against what real-world problem or external indicator of the sector should scientific output be contrasted?* (See [`references/domain_archetypes_matrix.md`](references/domain_archetypes_matrix.md): e.g., disease burden/mortality in health; value-chain stages, patents, and industrial relocation in strategic tech; territorial/environmental indicators in sustainability; experimental infrastructure in physics).
4. **Distinctive Local Identity, Venues & Milestones (`domain_grounding`):**
   - *Are there emblematic national/institutional subfields, historical turning points, or domain-specific publication channels (e.g., IEEE/SPIE proceedings in engineering vs. national Diamond journals in medicine vs. books in humanities) that must be tracked explicitly?*

> **Autonomous Fallback (`has_domain_experts: false` or one-shot `/goal` runs):** Never stall the pipeline if no domain specialists are on the team or if the user asks for autonomous execution. Initialize `./domain_context.yaml` with the closest macro-archetype defaults (`scripts/domain_context_cli.py init`) and supply substantive domain grounding by reading seminal high-centrality corpus works via `deep-literature-researcher`.

---

## 2. Workspace Artifact (`./domain_context.yaml`) & 5 Macro-Archetypes

Initialize `./domain_context.yaml` (automatically inheriting `seed_topic_en/es`, years, and geography from `./delineation_config.yaml` when present):

```bash
python scripts/domain_context_cli.py init \
  --workdir . \
  --topic-en "Respiratory Diseases" \
  --topic-es "Enfermedades Respiratorias" \
  --archetype clinical_biomedical \
  --has-experts true \
  --expert-profile "Pulmonologists and clinical researchers" \
  --reporting-mode undecided \
  --lang es
```

### The 5 Parametric Macro-Archetypes
Full operational rules live in [`references/domain_archetypes_matrix.md`](references/domain_archetypes_matrix.md):

| Macro-Archetype ID | Example Fields | Proceedings & Non-Article Policy | Internal Evidence / Method Axis | External Reality Benchmark |
| :--- | :--- | :--- | :--- | :--- |
| `clinical_biomedical` | Pulmonology, Oncology, Public Health | **Separate** meeting abstracts/proceedings from peer-reviewed citable core | Clinical Evidence Pyramid (Guidelines, RCTs, Meta-analyses, Observational, Case Reports via MeSH/PubMed) | Disease burden (mortality, DALYs, national epidemiology) & clinical guideline sovereignty |
| `engineering_strategic_tech` | Semiconductors, AI, Photonics, Energy | **Retain** flagship peer-reviewed conference proceedings (IEEE, SPIE, ACM) & track patent citations | Technical Maturity / Approach (Theory/Simulation, Materials/Characterization, Device Prototyping, Industrial Transfer) | Value-chain stages (design, fabrication, packaging/ATP), patent linkage & industrial demand |
| `natural_physical_sciences` | Polaritons, Quantum Optics, Astro/HEP | Separate abstracts; retain preprints (arXiv) with deduplication against published versions | Epistemic Mode (Theoretical/Analytical, Computational Modeling, Experimental/Facility-Driven) | Major experimental facilities, mega-consortia (*Big Science*) vs. endogenous theory/lab groups |
| `environmental_territory_agro` | Climate Change, Water, Agroecology | Retain peer-reviewed articles + technical/policy syntheses | Spatial & Intervention Scale (Plot/Lab, Basin/Ecosystem, National Policy, Global Modeling) | Territorial indicators, biodiversity/climate vulnerability, SDG co-benefits & local communities |
| `social_humanities_governance` | Economics, Education, Law, Sociology | **Retain** books, book chapters & national/regional Diamond journals (SciELO/Redalyc/Latindex) | Methodological Paradigm (Quantitative/Econometric, Qualitative/Ethnographic, Comparative/Doctrinal) | Socioeconomic indicators, legislative/institutional reforms & multilingual national circulation |

---

## 3. Three Expert-in-the-Loop Checkpoints

When `has_domain_experts: true` (or when transitioning from exploratory data to manuscript design), export concise, human-readable discussion guides into `./reports/` using templates from [`references/expert_checkpoints_templates.md`](references/expert_checkpoints_templates.md):

### Checkpoint 1 — Field Boundaries, Venues & Local Niches (Post-Phase 0 / Delineation)
```bash
python scripts/domain_context_cli.py export-checkpoint --workdir . --stage 1_delineation --lang es
```
- **What it produces:** `./reports/guia_especialistas_etapa1_delimitacion.md` (or `expert_checkpoint_1_delineation.md`).
- **What specialists validate:** Ambiguous/polysemous terms, inclusion vs. separation of conference proceedings/books, key unindexed national journals, and distinctive local subfields to tag explicitly.

### Checkpoint 2 — Front Labeling, Historical Periodization & Consortium Roles (Post-Fronts & Metrics)
```bash
python scripts/domain_context_cli.py export-checkpoint --workdir . --stage 2_fronts_history --lang es
```
- **What it produces:** `./reports/guia_especialistas_etapa2_frentes_historia.md`, automatically summarizing detected fronts (`fronts_*.csv`), structural breaks, and hyperauthorship/industry strata found in `./`.
- **What specialists contribute:**
  1. Translate algorithmic cluster labels into authentic domain terminology.
  2. Define **3–4 meaningful historical eras** anchored to real disciplinary/institutional milestones to interpret time-series breaks and SOM trajectories.
  3. Flag **blind spots** (high real-world importance in the country/sector, low scholarly volume).
  4. Classify the real role of local teams inside large consortia (`>=25` / industry co-authorship: passive recruitment/testing vs. co-designed regional networks).

### Checkpoint 3 — Editorial Strategy & Six Domain-Enrichment Options (Stage II Curation / Pre-Drafting)
```bash
python scripts/domain_context_cli.py export-checkpoint --workdir . --stage 3_editorial_options --lang es
```
- **What it produces:** `./reports/guia_especialistas_etapa3_estrategia_editorial.md`.
- **What it offers the team:**
  1. **Four Distinct Manuscript Framing Routes** (adapted to the active archetype):
     - *Route 1 — Historical & Substantive Evolution of the Specialty/Field* (for flagship disciplinary journals).
     - *Route 2 — Sectoral / Public Policy & Science–Reality Mismatch* (for policy/regional flagship journals).
     - *Route 3 — Methodological/Evidence Architecture & Institutional Brokerage* (for domain evaluation/epidemiology/engineering management outlets).
     - *Route 4 — Science of Science / Scientometrics — or Dual Two-Paper Strategy* (separating the domain-led paper from the econometric/topological SoS paper without overlap).
  2. **Six High-Value Domain Enrichments** buildable directly on `./corpus.parquet`: (A) Science vs. External Reality Mismatch; (B) Expert-Anchored Historical Periodization; (C) Distinctive Local Subfields/Niches; (D) Qualitative Anatomy of Consortia & Industry Ties; (E) Subnational/Territorial Decentralization & Brokerage; (F) 2–3 Embedded Expert Vignettes (*Case Boxes*).

Record specialist feedback back into `./domain_context.yaml`:
```bash
python scripts/domain_context_cli.py update \
  --workdir . \
  --reporting-mode dual_parallel_papers \
  --external-benchmark "National mortality/DALYs (INEGI/GBD)" \
  --add-niche "Biomass-smoke COPD" \
  --add-era "2020-2025: Pandemic shock and post-COVID thematic displacement"
```

---

## 4. Downstream Injection Rules for Orchestrators and Templates

All orchestrators (`radar-cientifico-integrado`, `knomap-unified-orchestrator`) and editorial templates (`template-*`) MUST check if `./domain_context.yaml` exists in the workspace:
1. **Respect `publication_norms`:** Apply the archetype's rule on conference proceedings, books, national Diamond journals, and hyperauthorship thresholds rather than applying biomedical exclusions to engineering or vice versa.
2. **Inject `domain_grounding` into Results & Discussion:** Use expert-validated front names, historical eras, local niches, external benchmarks, and specialist case boxes so the manuscript reads as an authoritative transdisciplinary contribution rather than a generic metadata dump.
3. **Team Progressive Onboarding (`research-onboarding-kit`):** At Checkpoint 3 (pre-manuscript framing) or immediately after compiling the final deliverable (post-manuscript review), offer `research-onboarding-kit` (`./00_Kit_Equipo/`) to give Domain Specialists and Data Scientists a 5-level interactive Portal HTML, conversational audio, 2-page editable Role Briefs, NotebookLM pack, and searchable Iceberg Map in the user's language.
