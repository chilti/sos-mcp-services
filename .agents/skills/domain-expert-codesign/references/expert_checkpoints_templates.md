# Expert-in-the-Loop Checkpoints & Editorial Framing Templates

Use these templates (generated programmatically via `scripts/domain_context_cli.py export-checkpoint` and enriched by the agent) to structure collaboration with domain specialists at three decisive moments.

---

## Checkpoint 1: Field Boundaries, Venues & Local Niches (`1_delineation`)
**Timing:** Right after Phase 0 search strategy synthesis (or preliminary corpus counts) and before full metadata enrichment.

### Discussion Guide Structure
1. **Current Delineation Snapshot:** Topic (`EN`/`ES`), time window, geographic scope, analytical intent ($\mathcal{I}$), and active archetype (`domain_archetype.id`).
2. **Document-Type & Venue Rule Check:** Confirm how conference proceedings, preprints, books, and unindexed national/regional journals are treated under the chosen archetype.
3. **Four Concrete Questions for Domain Specialists:**
   - **Q1 (Core vs. Noise Boundary):** Which borderline topics or polysemous terms frequently contaminate searches in this specialty, and which interdisciplinary intersections *must* be retained?
   - **Q2 (Flagship & Local Venues):** Which national societies, regional Diamond OA journals, or flagship conferences (e.g., IEEE/SPIE in engineering; national specialty journals in medicine) are essential so we verify 100% recall?
   - **Q3 (Emblematic Local Niches):** What distinctive subfields or schools of thought exist in our country/institution that global taxonomies might lump into generic categories?
   - **Q4 (Canonical Seeds):** Name 3–5 undisputed landmark papers produced by the community under study to verify 100% seed recall.

---

## Checkpoint 2: Front Labeling, Historical Eras & Consortium Roles (`2_fronts_history`)
**Timing:** After computing indicator matrices (`tlachia-metrics-engine`), research fronts (`topics-research-fronts-intelligence`), networks, and preliminary SOM models.

### Discussion Guide Structure
1. **Top Detected Research Fronts Table:** Auto-populated from workspace `fronts_*.csv` (volume, citations/FWCI, % international, % local corresponding leadership, growth/recency).
2. **Temporal Inflection & Authorship Regime Summary:** Key statistical break years, endogenous high-impact fronts vs. consortium-amplified fronts.
3. **Four Concrete Questions for Domain Specialists:**
   - **Q1 (Authentic Domain Naming):** How would specialists rename the top 10–15 algorithmic fronts using precise disciplinary terminology?
   - **Q2 (Historical Periodization — 3 to 4 Eras):** Looking at the 20–45 year curve and statistical inflection points, what 3–4 historical stages and real-world milestones (institutes founded, technologies/therapies introduced, policy shocks) explain these transitions?
   - **Q3 (Blind Spots & Displaced Topics):** Which urgent problems in the field appear underrepresented or lost share recently?
   - **Q4 (Role in Multi-Institutional / Industrial Consortia):** In the largest multi-author or industry-linked papers, what is the substantive role of domestic groups (protocol leadership, specialized characterization/design, or sample/patient recruitment)?

---

## Checkpoint 3: Manuscript Framing & Domain Enrichment Menu (`3_editorial_options`)
**Timing:** Stage II Curation (after full empirical exploration, before writing or refactoring the final manuscript).

### The Four Editorial Framing Routes (Present to the Team)

| Route | Core Research Question | Target Outlet Profile | Role of Quantitative / SoS Evidence |
| :--- | :--- | :--- | :--- |
| **1. Historical & Substantive Evolution of the Field** | *How did this specialty/technology develop over time, where did endogenous excellence emerge, and where is it heading?* | Flagship disciplinary or regional specialty journals (e.g., *Archivos de Bronconeumología*, *IEEE/ACM* surveys, *Physics Reports*). | Longitudinal curves, research fronts, and SOM trajectories serve as quantitative backbone narrated through domain milestones. |
| **2. Sectoral Policy & Science–Reality Mismatch** | *Does research align with real national/sectoral needs (disease burden, value chain, sustainability), and who leads or funds it?* | High-impact policy & regional flagship journals (e.g., *The Lancet Regional Health*, *Research Policy*, *Energy Policy*, *Salud Pública*). | Contrasts thematic output against external benchmarks, APC/funding flows, industry capture, and SDG/strategic gaps. |
| **3. Methodological / Evidence Quality & Institutional Brokerage** | *What quality/level of evidence or technological maturity is being produced, and which institutions connect local practice to global networks?* | Domain methodology, clinical epidemiology, R&D management, or national academy journals (e.g., *Gaceta Médica de México*). | Foregrounds internal evidence/method hierarchy, domestic vs. bridging institutions, and actionable network alliances. |
| **4. Pure Science of Science — or Dual Two-Paper Strategy** | *What causal, network, and political-economy mechanisms govern impact, epistemological sovereignty, and database bias?* | Q1 Scientometrics / SoS journals (*Quantitative Science Studies*, *Scientometrics*, *Journal of Informetrics*) — or **Paper 1 (Routes 1–3) + Paper 2 (Route 4)**. | Foregrounds econometric decomposition (KOB), social–cognitive modularity decoupling, multi-DB/ROR vs. InCites bias, and Big SOM/PathSOM topology. |

### Action Checklist for the Team Meeting
1. Choose **Single Focalized Paper** (moving heavy econometrics/extra SOMs to Supplementary Material) **vs. Dual Parallel Papers** (Domain-led Paper 1 + SoS-led Paper 2 without overlap).
2. Select **1 or 2 fast Domain Enrichments** (from Modules A–F in `domain_archetypes_matrix.md`) to run over `./corpus.parquet` before final drafting.
3. Assign **2–3 short Domain Vignettes (*Case Boxes*)** to the domain specialists on the team.
