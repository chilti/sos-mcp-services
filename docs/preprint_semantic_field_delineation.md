# Decoupled High-Recall Harvest and Semantic-Cluster Canary Adjudication: A Bilingual, Circularity-Free Methodology for Scientific Field Delineation

**Authors:**  
José Luis Jiménez Andrade (ORCID: [0000-0003-3453-7159](https://orcid.org/0000-0003-3453-7159))¹  
Humberto Andrés Carrillo Calvet (ORCID: [0000-0003-3659-6769](https://orcid.org/0000-0003-3659-6769))¹  
Ricardo Arencibia Jorge (ORCID: [0000-0001-8907-2454](https://orcid.org/0000-0001-8907-2454))¹  

¹ *Faculty of Sciences and Center for Complexity Sciences (C3), Universidad Nacional Autónoma de México (UNAM), Mexico City, Mexico.*

---

## Abstract

Scientific field delineation requires isolating a domain-specific corpus $\mathcal{C}(\mathcal{D}, \mathcal{I})$ from a heterogeneous bibliographic universe $\mathcal{U}$ while balancing two asymmetric errors: **bibliographic silence** (low recall across emerging, interdisciplinary, non-English, or abstract-less records) and **topical contamination** (low precision caused by lexical polysemy, homonyms, and coarse journal classifications). We introduce a six-phase, circularity-free methodology (**Phases 0–5**) and trace its empirical refinement from an initial lexical–semantic hybrid pipeline (**V1–V2**) to a decoupled architecture (**V3-Semantic + Cluster Canaries**). In **V3**, classical Boolean queries, Bradford journal discovery, Dirichlet Log-Odds pearl growing, and multi-source ingestion are retained strictly as a *broad capture layer* (capturing **69.0%–98.8%** of Horvitz–Thompson relevant works in the pooled candidate universe across eight diverse fields, mean **85.3%**, reaching **93.4%–98.8%** in Life and Materials Sciences), while **classical lexical thresholds, Bradford venue flags, and Reciprocal Rank Fusion (RRF) ranking are removed from downstream filtering and decision gating**. Instead, document inclusion is governed by weakly supervised contrastive embeddings (`Qwen3-Embedding-0.6B`), intrinsic-dimension topological compression (`TwoNN` $\to$ hierarchical `UMAP`), zero-orphan multi-resolution Leiden community partitioning, and **stochastic Cluster Canary triage** ($k_c = \min(6, |C_c|)$ random probes per community evaluated via LLM-as-a-Judge) coupled with bounded 1-hop citation snowballing from the `RED_ZONE`. We benchmark the methodology across a national snapshot of **1,204,033 Mexican scholarly works (1980–2025)** spanning eight fields against 26 classical and neural baseline configurations using post-stratified **Horvitz–Thompson** estimation ($\hat{\tau}_{\text{HT}}$) over a blind pooled audit (`GT-3`, $N = 2,800$). Auditing conventional journal- and institution-proxy ground truths (`GT_ALL`) reveals that proxies omit **43.3%–86.9%** of relevant literature inside the pooled universe. Across all eight fields, **`D_V3_Semantic_Full`** achieves a mean HT precision of **0.8084**, recall of **0.6924**, and **$F_1 = 0.7291$** (median **0.7290**), significantly outperforming both `V1` (`0.3883`, $+34.1$ pts, two-sided Wilcoxon $p = 0.0078$) and frozen linear `SPECTER2` (`0.5297`, $+19.9$ pts, $p = 0.0156$) while reducing per-document LLM calls by `64.9%`. Crucially, even with **zero LLM judging in Phases 3–4**, pure semantic manifold triage (`V3_Semantic_NoLLM`) attains mean HT $F_1 = 0.5745$ across all eight fields, outperforming every classical and frozen neural baseline.

**Keywords:** field delineation; scientometrics; semantic manifolds; Leiden clustering; cluster canary triage; LLM-as-a-Judge; Horvitz–Thompson estimation; multilingual bibliometrics.

---

## 1. Introduction

Delineating a scientific field consists of isolating, from a heterogeneous bibliographic universe $\mathcal{U}$, the subset $\mathcal{C}(\mathcal{D}, \mathcal{I}) \subset \mathcal{U}$ of documents belonging legitimately to a thematic domain $\mathcal{D}$ under an explicit **analytical intent** $\mathcal{I}$ (comprehensive mapping, disciplinary evaluation, public policy, or technological foresight) and defined temporal and geographic bounds (Zitt & Bassecoulard, 2006, 2008; Zitt, Lelu, Cadot, & Cabanac, 2019). Delineation confronts two asymmetric failure modes:

1. **Bibliographic silence (false negatives, low recall):** omission of relevant works using emerging nomenclature, cross-disciplinary metaphors, non-English phrasing, or venues outside established journal cores.
2. **Topical contamination (false positives, low precision):** inclusion of unrelated literature triggered by lexical polysemy, homonyms, short acronyms, or permissive wildcard stems.

Empirical research demonstrates that single-modality heuristics fail to resolve this balance:
- **Journal-level classifications** (Web of Science Subject Categories, Scopus ASJC) misassign multidisciplinary and emerging research via coarse journal-wide labeling (Wang & Waltman, 2016).
- **Static Boolean queries** rely on manual curation and degrade under terminological drift across subfields (Huang, Notten, & Rasters, 2010; Guo, Huang, & Porter, 2010; Huang, Schuehle, Porter, & Youtie, 2015).
- **Pure citation expansion or clustering** (unbounded snowballing or global direct-citation partitioning; Waltman & van Eck, 2012) suffers either thematic drift without density controls (Zitt & Bassecoulard, 2006; Glänzel & Thijs, 2011, 2017) or silence on recent, uncited, and regional publications.
- **Frozen neural document encoders** (`SPECTER`, `SciNCL`, `SPECTER2`, `BGE-M3`; Cohan et al., 2020; Ostendorff et al., 2022; Singh et al., 2023; Chen et al., 2024) perform strongly in English with clean seeds, yet lose calibration on non-English records, works lacking abstracts, and multi-axis topics.

Worse still, bibliometric validation often falls into **epistemic circularity** (reusing core journals or lexical keywords inside both candidate retrieval and evaluation benchmarks) and **evaluation distortion** (scoring high-recall systems against incomplete specialist-journal proxies). In bilingual national corpora such as our 1.2M-work Mexican snapshot ($23.3\%$ lacking abstracts), these effects compound. Benchmarking iteratively across eight disciplines (`V1` $\to$ `V2` $\to$ `V3`), we identified an overarching architectural rule: **classical Boolean, Bradford journal, and OpenAlex topic signals remain valuable for high-recall Phase 1 harvesting (`69.0%–98.8%` pooled capture across eight fields) and weak anchor initialization in Phase 2, but keeping hard lexical/venue cutoffs and Reciprocal Rank Fusion (RRF; Cormack, Clarke, & Büttcher, 2009) inside downstream triage degrades performance**—polluting "green" clusters (e.g., Biotechnology `2B`, Pulmonology `1A`), discarding valid literature into `RED_ZONE` without review (`2A`, `3A`, `4B`), and breaking recall in humanities corpora (History `4B`).

To resolve this, we propose **`V3-Semantic + Cluster Canaries`**, a decoupled six-phase workflow separating broad capture from purely semantic manifold geometry, binomial cluster canary routing, and circularity-free Horvitz–Thompson evaluation.

---

## 2. Related Work, Baseline Taxonomy, and Evaluation Alignment

To benchmark the methodology transparently against established paradigms, we group 26 evaluated comparator and ablation configurations into three external methodological families plus our internal pipeline variants (`Family D`):

| Family | Code(s) | Methodological Summary & Thresholding Protocol | Primary Reference(s) |
|---|---|---|---|
| **A (Lexical & Taxonomic)** | `A1_CoreJournals_Bradford`, `A1_OpenAlex_Subfield` | Exact venue filter over Phase 0 `PURE_DOMAIN_JOURNAL` venues ($\rho_{\text{core}} \ge 0.50$); dominant OpenAlex `subfield_id` among $S^+$. | Bradford (1976); Brookes (1985); Priem et al. (2022) |
| **A (Lexical)** | `A2_Boolean_EN_only`, `A2_Boolean_EN_ES`, `A2_Boolean_EN_ES_no_kw` | Audited Phase 0 bilingual Boolean regexes (`FREE_OR` and proximity-coupled terms, $W=5$), English-only vs. EN+ES, with/without OpenAlex keywords. | Huang et al. (2015) |
| **A (Continuous Lexical)** | `A3_TFIDF_Spos_N{100,500,1000,2000}`, `A3_BM25_Spos_N{100,500,1000,2000}` | Sublinear TF-IDF (1–2 grams) cosine and Okapi BM25 similarity to $S^+$ centroid at seed size $n \in \{100, 500, 1000, 2000\}$; binary cutoff via 5-fold OOF prevalence-adjusted threshold calibration (`calibrate_low_prevalence_threshold`). | Salton & Buckley (1988); Robertson & Zaragoza (2009) |
| **B (Citation Graph)** | `B1_Zitt_Bassecoulard` | `A2_Boolean_EN_ES` seed core expanded 1-hop along internal MX citations when links $\ge 2$ and core link share $\ge 25\%$. | Zitt & Bassecoulard (2006) |
| **B (Citation Graph)** | `B2_CWTSLeiden_DirectCitation` | Global direct-citation Leiden CPM (`cwts_networkanalysis` v1.3.0, $\gamma \in \{10^{-5}, \dots, 10^{-3}\}$) selecting resolution by minimal $S^+/S^-$ entropy; clusters $\ge 3$ pos.\ seeds & purity $\ge 0.65$. | Waltman & van Eck (2012); Traag et al. (2019); Glänzel & Thijs (2011) |
| **B (Topic Taxonomy)** | `B3_OpenAlex_Topics_Core`, `B3_OpenAlex_Topics_CoreAdj` | OpenAlex primary `topic_id` matching Phase 0 LLM-curated `INCLUDE_CORE` (+ `INCLUDE_ADJACENT`). | Priem et al. (2022) |
| **C (Neural Sequence)** | `C1_DANN_N{100,500,1000,2000}` | `SeerLabs/sbdsubjectclassifier` TF-IDF-ordered token sequences fed into 2-layer bidirectional GRU with self-attention trained with BCE loss (12 epochs) + OOF prevalence-adjusted cutoff. | Kandimalla et al. (2021) |
| **C (Citation Transformers)** | `C2_SPECTER`, `C3_SciNCL`, `C4_SPECTER2_prox`, `C4_SPECTER2_cls` ($n \in \{100,500,1000,2000\}$) | `allenai/specter`, `malteos/scincl`, `allenai/specter2_base` with proximity or classification adapters: damped $k$-NN margin (`C2/C3/C4_prox`) or balanced `LogisticRegression` (`C4_cls`) + OOF prevalence-adjusted cutoff. | Cohan et al. (2020); Ostendorff et al. (2022); Singh et al. (2023) |
| **C (Multilingual Dense)** | `C5_BGEM3_Dense`, `C5_BGEM3_Hybrid`, `C6_Nomic_Embed` ($n \in \{100,\dots,2000\}$) | `BAAI/bge-m3` dense vs. dense+lexical hybrid and `nomic-embed-text-v2-moe` ($D=768$) scored via $k$-NN margin + OOF prevalence-adjusted cutoff. | Chen et al. (2024); Nussbaum et al. (2025) |
| **D (Pipeline Evolution)** | `D_Step1`–`D_Step6` (`V1`), `D_V2_Step6`, `D_V3_Semantic_Full`, `D_V3_Semantic_StrictCore`, `D_V3_Semantic_NoLLM` | Sequential ablations: `Step1` (`A2`), `Step2` (`Qwen3` unilateral $k$-NN), `Step3` (`margin`), `Step4` (`RRF`), `Step5` (`V1` Phase 3 Leiden without LLM), `Step6` (`V1` Phase 5 full), culminating in `V3-Semantic + Canaries` (and LLM-free `ClusterOrP65`). | Present work |

*Threshold Calibration Rule for Continuous Baselines (`Families A3, C`):* Because field prevalence $\pi$ inside the national 1.2M snapshot is small ($\sim 1\%\text{--}5\%$), continuous rankers convert scores into binary predictions via 5-fold stratified OOF thresholding on $S^+$ vs. hard $S^-$ augmented with $10{,}000$ randomly sampled hygienic background records from $\mathcal{U} \setminus S^+$, maximizing prevalence-weighted $F_1$ at prior $\pi_{\text{prior}} = \operatorname{clip}(\bar{y}_{A_2}, 0.005, 0.05)$ with zero ground-truth leakage.

For reporting and downstream compatibility, the workflow aligns with **PRISMA 2020** (Page et al., 2021), **PRISMA-S** (Rethlefsen et al., 2021), **GLOBAL** (Ng et al., 2023, 2026), and the **Leiden Manifesto** (Hicks et al., 2015). Because `./corpus.parquet` preserves ordered `author_names`, `affiliations`, and `references` lists for every delineated document, it directly supports downstream full and fractional scientometric counting schemes without re-harvesting (Perianes-Rodríguez, Waltman, & van Eck, 2016).

---

## 3. Methodology: Decoupled Semantic-Cluster Delineation (`V3`)

The pipeline isolates **broad multi-modal capture** (Phases 0–1) and **weak seed initialization** (Phase 2) from **purely semantic manifold triage and LLM verification** (Phases 3–5). Figure 1 summarizes the workflow.

```mermaid
flowchart TD
    subgraph CAP["I. Broad Multi-Modal Harvest (No Macro-Domain Pruning)"]
        F0["Phase 0: Multilingual Strategy, Union Scope Rules, Bradford & Log-Odds"] --> F1["Phase 1: Multi-Source Harmonization, Abstract Cascade & 4-Level Dedup"]
    end
    subgraph SEM["II. Contrastive Geometry in R^D (Classical Hard Filters Removed)"]
        F1 --> F2["Phase 2: Variante B Weak Anchors S+/S-, OOF Margin & LogReg p_log"]
        F2 --> F3["Phase 3: TwoNN Dim Selection, Hierarchical UMAP & Leiden (0% Orphans)"]
    end
    subgraph CAN["III. Cluster Canary Triage, Frontier LLM Judging & Unbiased Audit"]
        F3 -->|"Canary Probe k_c per Cluster"| CANARY["LLM Canary Gate (fast_gate)"]
        CANARY -->|"r_c >= 0.80 (+ prod guard p_log >= 0.20)"| CORE["GREEN_ZONE -> STRICT_CORE"]
        CANARY -->|"Mixed/Boundary"| F4["Phase 4 (GRAY_ZONE): LLM Judge -> Core/Periph/Excl"]
        CANARY -->|"Low rate & low p_log"| ROJA["RED_ZONE (Bypassed) + 1-Hop Snowball"]
        CORE --> F5["Phase 5: Canonical Corpus & Stratified HT Audit"]
        F4 --> F5
        ROJA -.->|"Stratified audit sampling (excluded)"| F5
    end
```

### 3.1. Epistemic Scope, Analytical Intent ($\mathcal{I}$), and Compound-Field Union Rule

Whether borderline research (e.g., environmental $\text{PM}_{2.5}$ monitoring in pulmonology) belongs in a delineated core depends on **analytical intent** $\mathcal{I}$. Users declare `analytical_intent` (`comprehensive_mapping`, `disciplinary_evaluation`, `public_policy`, or `tech_foresight`), propagating deterministically to Phase 0 rubric synthesis, Phase 4 judging, and Phase 5 instructions. Crucially, multi-axis definitions (e.g., *"Materials Science, Membranes and Catalysis"* or *"Microbial Biotechnology and Enzymes"*) caused unguided Phase 0 prompts to default to **intersective** ($A \land B$) rubrics, slashing recall in early `3A` (`0.2753`) and `2B` (`0.4915`) tests. `V3` therefore enforces an **inclusive union constraint** ($A \lor B \lor C$) across both topic search and judging prompts.

### 3.2. Phase 0: Multilingual High-Recall Strategy Design

Research domains are decomposed into conceptual blocks $F_1 \land F_2 \land \dots \land F_k$ (Huang et al., 2015) combining bilingual synonyms, OpenAlex topics, MeSH descriptors (when biomedical), and optional additional scripts (`--extra-langs`). OpenAlex macro-domain cutoffs are forbidden.

1. **Atomic sub-axis topic discovery:** Compound queries split into 1–2 word sub-axes with token-level fallback until $\ge 35$ OpenAlex `/topics` candidates are retrieved.
2. **Bradford core source discovery:** Using core topic count $c_{\text{core}}(s)$ vs. total output $N_{\text{total}}(s)$, venues with $\rho_{\text{core}}(s) = c_{\text{core}}(s) / \max(1, N_{\text{total}}(s)) \ge \tau_{\text{rev}}$ ($\tau_{\text{rev}} = 0.50$; Bradford, 1976; Brookes, 1985) are flagged as `PURE_DOMAIN_JOURNAL` strictly for broad harvesting and Phase 2 seed selection.
3. **Differential pearl growing via stabilized Dirichlet Log-Odds:** Balanced positive corpora ($D^+$: up to $400$ English abstract-bearing and $266$ Spanish works in core topics) and background contrast corpora ($D^-$: matching sizes excluding top core topics) are harvested once. For 1–2 gram term frequencies $c^+(w), c^-(w)$ over vocabulary $V$ with additive per-term prior $\alpha = 10.0$ (Monroe, Colaresi, & Quinn, 2008):
   $$p_1(w) = \frac{c^+(w) + \alpha}{\sum_{v \in V} c^+(v) + \alpha |V|}, \qquad p_2(w) = \frac{c^-(w) + \alpha}{\sum_{v \in V} c^-(v) + \alpha |V|}$$
   $$z_{\text{LO}}(w) = \frac{\ln\!\left(\dfrac{p_1(w)}{1 - p_1(w)}\right) - \ln\!\left(\dfrac{p_2(w)}{1 - p_2(w)}\right)}{\sqrt{\dfrac{1}{c^+(w) + \alpha} + \dfrac{1}{c^-(w) + \alpha}}}$$
   The top 60 English ($c^+ \ge 5$) and top 45 Spanish ($c^+ \ge 3$) terms sorted by $z_{\text{LO}}(w)$ augment LLM block synthesis.
4. **In-memory Laplace specificity audit:** Candidate terms are evaluated locally on $(D^+, D^-)$ using document hit counts $h^+(t), h^-(t)$ and $\operatorname{spec}(t) = \frac{h^+(t) + \lambda}{h^+(t) + h^-(t) + 2\lambda}$ ($\lambda = 0.5$). Short wildcard stems ($L_{\min} < 4$) and generic academic stopwords are rejected. Acronyms $\le 3$ chars or terms failing specificity thresholds—specifically single tokens with total hits $\ge 20$ and $\operatorname{spec}(t) < 0.88$, high-frequency single tokens ($>8{,}500$ extrapolated snapshot hits) with $\operatorname{spec}(t) < 0.96$, wildcards with $\operatorname{spec}(t) < 0.50$, or any term ($\ge 40$ sample hits) with $\operatorname{spec}(t) < 0.18$—are restricted to proximity coupling (`COUPLE_PROXIMITY`, $W=5$ words), while passing terms enter free disjunction (`FREE_OR`).

### 3.3. Phase 1: Multi-Source Ingestion, Abstract Recovery, and 4-Level Union-Find Deduplication

Clean-room exports from Web of Science, Scopus, PubMed, and OpenAlex (or ClickHouse tables queried via batched `id IN (...)` with **zero SQL JOINs**) are harmonized (Mongeon & Paul-Hus, 2015; Visser, van Eck, & Waltman, 2021) using positive/negative affiliation regexes for country-scoped runs. Missing abstracts with DOIs traverse Semantic Scholar (Kinney et al., 2023), OpenAlex inverted indices, Europe PMC, and NCBI/PubMed (Sayers et al., 2023). Works are encoded into L2-normalized dense embeddings $\mathbf{x}_i \in \mathbb{R}^D$ using canonical **`Qwen3-Embedding-0.6B`** ($D = 1024$; Zhang et al., 2025), or configured `.env` alternatives such as `Nomic-Embed-v2-MoE` ($D = 768$; Nussbaum et al., 2025).

Record linkage (Fellegi & Sunter, 1969) executes **Union-Find with path compression** (Tarjan, 1975) across four ordered tiers: (1) normalized DOI, (2) normalized PMID, (3) exact normalized title ($\ge 12$ chars) + year, and (4) bilingual semantic deduplication within `(first_surname, year ± 1)` blocks (`2 <= block <= 40`) when $\langle \mathbf{x}_a, \mathbf{x}_b \rangle \ge \tau_{\text{dup}}$ ($\tau_{\text{dup}} = 0.95$). To prevent single-linkage transitive chaining across multi-part papers or records lacking IDs, the production script (`01_ingest_enrich.py`) tracks DOI sets, PMID sets, and part/volume markers per Union-Find component root and blocks merges whenever distinct identifiers or conflicting part numerals exist across components.

### 3.4. Phase 2: `Variante B` Contrastive Weak Supervision and Out-of-Fold Semantic Calibration

After removing safe-filtered homonyms (`filter_safe_homonyms`, preserving all core field terms $\ge 4$ chars), Phase 2 computes lexical diagnostics (`lex_score`, `title_free_hits`, `body_free_hits`, `topic_tier`, `pure_venue_flag`) strictly under **`Variante B`** (injecting OpenAlex topics/keywords into searchable text **only when `abstract_final` is empty**, eliminating bias against abstract-bearing literature) to sample balanced weak-supervision pseudo-anchors ($M_{\text{sem}} = 1{,}200$ default):
- **Positive anchors $S^+$:** Valid non-zero vectors without homonym hits satisfying either `(topic_tier == 2 & pure_venue_flag)` or lexical-structural convergence `((topic_tier == 2 & title_free_hits >= 1) | (pure_venue_flag & body_free_hits >= 1))`.
- **Hard negative anchors $S^-$ (Tiered 1 $\to$ 3):** Tier 1 (`title_free_hits == 0 & body_free_hits == 0 & !coupled & !pure_venue_flag & (topic_tier == -1 | homonym_hit)`), backfilled by Tier 2 (`body_free_hits <= 1`) and lowest-`lex_score` Tier 3 (`topic_tier <= 0`) up to $|S^+|$.
- **Round-2 Cross-Lingual Bootstrap:** Non-EN/ES records passing initial semantic margin $m_0 > 0.05$ with `topic_tier >= 1` (and negatives $m_0 < -0.02$ with `topic_tier == -1`) expand $S^+, S^-$ by up to $25\%$ into third languages.

For any unit vector $\mathbf{x}_i \in \mathbb{R}^D$, the **damped contrastive $k$-NN margin** ($k = 15$, $w = 0.35$; Cover & Hart, 1967) excludes self-inclusion via $\mathcal{N}_k(\mathbf{x}_i, A \setminus \{\mathbf{x}_i\})$:
$$m(\mathbf{x}_i) = \bar{s}_{k}(\mathbf{x}_i, S^+) - \left[\, w\,\bar{s}_{k}(\mathbf{x}_i, S^-) + (1 - w)\,\tilde{s}^- \,\right], \qquad \bar{s}_{k}(\mathbf{x}_i, A) = \frac{1}{\min(k, |A \setminus \{\mathbf{x}_i\}|)}\sum_{\mathbf{y} \in \mathcal{N}_k(\mathbf{x}_i, A \setminus \{\mathbf{x}_i\})} \langle \mathbf{x}_i, \mathbf{y} \rangle$$
where $\tilde{s}^- = \operatorname{median}_{j} \bar{s}_{k}(\mathbf{x}_j, S^-)$. Simultaneously, an L2-regularized balanced **`LogisticRegression`** ($C = 1.0$; Cox, 1958) is fit directly on full dense vectors $\mathbf{x}_i \in \mathbb{R}^D$ across 5 stratified OOF folds over $S^+ \cup S^-$ (computing OOF `PR-AUC` and abstract parity gap $\Delta_{\text{res}}^{\text{OOF}} = |\mathbb{E}[m \mid S^+, \text{abs}] - \mathbb{E}[m \mid S^+, \neg\text{abs}]|$) and refit on $S^+ \cup S^-$ to score all non-zero records $p_{\log,i} \equiv p_{\log}(\mathbf{x}_i) \in [0, 1]$ (`0.0` for zero vectors). Crucially, **while `Variante B` initializes $S^+/S^-$ using Phase 0–1 structural signals, all downstream hard cutoffs, Bradford flags, `lex_score`, and `RRF` ranks are discarded in Phases 3–4**, leaving only the regularized $\mathbb{R}^D$ semantic geometry ($p_{\log,i}$, $m(\mathbf{x}_i)$, and $\mathbf{x}_i$).

### 3.5. Phase 3: Intrinsic Dimension, Hierarchical UMAP, Leiden, and Cluster Canary Triage

To mitigate *hubness* (Radovanović, Nanopoulos, & Ivanović, 2010), we deduplicate non-zero vectors (subsampled to $N_u \le 15{,}000$) and compute ascending nearest-neighbor ratios $\mu_i = r_{i,2}/r_{i,1}$ with $10\%$ upper truncation ($N_{\text{trunc}} = \lfloor 0.90 N_u \rfloor$; Facco et al., 2017):
$$\hat{d}_{\text{TwoNN}} = \frac{\sum_{j=1}^{N_{\text{trunc}}} x_j y_j}{\sum_{j=1}^{N_{\text{trunc}}} x_j^2}, \qquad x_j = \ln \mu_{(j)}, \quad y_j = -\ln\!\left(1 - \frac{j}{N_u + 1}\right)$$
Target manifold dimension is fixed as $d_{\text{ID}} = \operatorname{clip}(\operatorname{round}(\hat{d}_{\text{TwoNN}}), 8, 32)$, while local Levina–Bickel `MLE` $p_{95}$ ($k_{\text{MLE}} = 20$; Levina & Bickel, 2004) is logged alongside as an upper-bound topological diagnostic. Hierarchical **UMAP** (McInnes, Healy, & Melville, 2018) projects $\mathbb{R}^D \xrightarrow{\text{cosine}, \delta_{\min}=0} \mathbb{R}^{d_{\text{ID}}} \xrightarrow{\text{Euclidean}, \delta_{\min}=0.12} \mathbb{R}^2$. Over $\mathbb{R}^{d_{\text{ID}}}$, a directed $k_{\text{graph}} = 30$ nearest-neighbor graph uses global median bandwidth $\sigma = \operatorname{median}_{i, j \in \mathcal{N}_{30}(i)} \|\mathbf{u}_i - \mathbf{u}_j\|_2$ and max-symmetrized Gaussian weights $w_{ij} = \max(w_{i \to j}, w_{j \to i})$ where $w_{i \to j} = \exp(-\|\mathbf{u}_i - \mathbf{u}_j\|_2^2 / 2\sigma^2)$. **Leiden** (Traag et al., 2019) optimizes **Reichardt–Bornholdt Modularity** (`RBConfigurationVertexPartition`) across $\gamma \in \{0.6, 0.8, 1.0, 1.2, 1.5\}$, selecting the $\gamma$ minimizing weighted seed conditional entropy (in bits) plus a **soft** micro-fragmentation penalty ($\lambda_{\text{frag}} = 0.15$):
$$\mathcal{J}(\gamma) = \sum_{c:\, n_{s,c} > 0} \frac{n_{s,c}}{N_s} H_2\!\left(\frac{n_{+,c}}{n_{s,c}}\right) + 0.15 \cdot \frac{1}{N} \sum_{c:\, |C_c| < 20} |C_c|$$
guaranteeing **0% orphan nodes** (while allowing cohesive small clusters $<20$ docs when justified by entropy reduction; empirically $18\%\text{--}34\%$ of communities are $<20$ documents, median size $66\text{--}165$, max size $1{,}167\text{--}10{,}369$).

Inspired by hierarchical active sampling (Dasgupta & Hsu, 2008), **`V3-Semantic`** replaces fixed `V1` zone heuristics via **Cluster Canary Triage**:
1. From each community $C_c$, $k_c = \min(6, |C_c|)$ random works are sampled uniformly without replacement and classified by the configured LLM (`cache_canary_leiden.jsonl`), yielding cluster positive rate $\hat{r}_c \in [0, 1]$.
2. Under the benchmark **`Canary_Fast_Gate`** policy, document $i \in C_c$ is routed into three zones:
   - **`GREEN_ZONE` (direct core inclusion):** $\hat{r}_c \ge 0.80$ (for $|C_c| \ge 6$, $\ge 5/6$ positive canaries).
   - **`RED_ZONE` (direct noise gate, bypassed by Phase 4 LLM):** $(\hat{r}_c = 0.0 \land p_{\log, i} < 0.50)$ or $(\hat{r}_c < 0.33 \land p_{\log, i} < 0.12)$.
   - **`GRAY_ZONE` (borderline / mixed):** all remaining items, evaluated individually in Phase 4.

*Small-sample binomial variance and production safeguard (`03_manifold_leiden.py`):* With fixed $k_c = 6$ for large clusters ($|C_c| \ge 6$), a genuinely mixed cluster with true relevance probability $r_c \in \{0.50, 0.60, 0.70\}$ has probability $10.94\%$, $23.33\%$, and $42.02\%$ respectively of producing $\ge 5/6$ positive probes ($\hat{r}_c \ge 0.80$) and triggering unreviewed promotion into `GREEN_ZONE`—while even tiny true-negative outliers inside mostly relevant clusters enter unreviewed if no individual probability floor is imposed. Our ablation comparator **`Canary_Balanced`** mitigates this via $\hat{r}_c \ge 0.83 \land p_{\log,i} \ge 0.20$ for `GREEN_ZONE` and $\hat{r}_c = 0 \land \operatorname{med}_c(p_{\log}) < 0.35 \land p_{\log,i} < 0.45$ for `RED_ZONE`. Confirming this risk empirically in Field `4B` (History, where `19.02%` of `GREEN_ZONE` fell below $p_{\log,i} < 0.20$ at only `14.7%` precision in `GT-3`), our updated production implementation (`03_manifold_leiden.py`) adds both an individual probability safety floor (`--green-logreg-floor 0.20`, routing `p_log < 0.20` inside green clusters to `GRAY_ZONE` for LLM verification) and optional log-scaled canary budgets (`--canary-k-mode adaptive`, $k_c \in [6, 12]$) with deterministic offline fallback to **`V3_Semantic_NoLLM_ClusterOrP65`** ($\operatorname{med}_c(p_{\log}) \ge 0.50 \lor p_{\log,i} \ge 0.65$) when no HTTP LLM endpoint is active. Tables 2–3 report the exact `k_c = \min(6, |C_c|)` `Canary_Fast_Gate` benchmark runs without post-hoc modification.

### 3.6. Phase 4: Contextualized Frontier Judging and 1-Hop Snowballing

Pending documents in `GRAY_ZONE` (reusing all canary classifications cached in Phase 3) undergo ternary adjudication (`INCLUDE_CORE`, `INCLUDE_PERIPHERY`, `EXCLUDE`) via recursive LLM batch splitting ($5 \to 2 \to 1$), supplying **`top3_green_neighbors`** (cosine nearest neighbors in $\mathbb{R}^D$ within `GREEN_ZONE` formatted as `[sim] Title (Topic)`) whenever abstracts are absent. Subsequently, batched ClickHouse reference lookups (`rag.works_flat`, zero JOINs) rescue **`RED_ZONE` candidates bypassed by Phase 4 judging** (i.e., `zona_triaje == "RED_ZONE"` with `llm_decision != "EXCLUDE"`) whose unnormalized **bidirectional 1-hop link count** to `GREEN_ZONE` satisfies $L_{\text{green}}(d) = \text{out\_to\_green}(d) + \text{in\_from\_green}(d) \ge \ell_{\min}$ ($\ell_{\min} = 2$) and semantic margin $m(\mathbf{x}_d) \ge \tau_{\text{cite}}$ ($\tau_{\text{cite}} = 0.05$). Agreement against human/cross-model calibration sets is evaluated via Cohen's $\kappa$ (Cohen, 1960).

### 3.7. Phase 5: Canonical Purification and Unbiased Horvitz–Thompson Audit

Retracted works, editorial paratexts, and conference proceedings are separated (`corpus_conferences.parquet`), missing languages and domains are deterministically imputed (`0` blind domains), and the canonical corpus (`corpus.parquet`) partitions into:
- **`STRICT_CORE`:** `GREEN_ZONE` $\cup$ (`GRAY_ZONE` judged `INCLUDE_CORE`).
- **`EXTENDED_INTERDISCIPLINARY`:** (`GRAY_ZONE` judged `INCLUDE_PERIPHERY`) $\cup$ (`RED_ZONE` with `snowball_rescued`).

External evaluation reports **`D_V3_Semantic_Full`** (`STRICT_CORE` $\cup$ `EXTENDED_INTERDISCIPLINARY`) and **`D_V3_Semantic_StrictCore`** (`STRICT_CORE` only) over disjoint post-stratified pools with per-document inclusion weights $w_i = w_{h(i)} = N_{h(i)} / n_{h(i)}$ and 500-replicate stratified bootstrap-with-replacement 95% CIs (Horvitz & Thompson, 1952; Efron, 1979):
$$\widehat{\text{Prec}}_{\text{HT}} = \frac{\sum_{i \in s} w_i y_i \hat{y}_i}{\sum_{i \in s} w_i \hat{y}_i}, \qquad \widehat{\text{Rec}}_{\text{HT}} = \frac{\sum_{i \in s} w_i y_i \hat{y}_i}{\sum_{i \in s} w_i y_i}, \qquad \widehat{F}_{1,\text{HT}} = \frac{2\,\widehat{\text{Prec}}_{\text{HT}}\,\widehat{\text{Rec}}_{\text{HT}}}{\widehat{\text{Prec}}_{\text{HT}} + \widehat{\text{Rec}}_{\text{HT}}}$$
Two-sided **Wilcoxon signed-rank tests** (Wilcoxon, 1945) compare methods across fields ($N_{\text{fields}} = 8$).

---

## 4. Experimental Evaluation and Results

> **Status Note:** All 2,800 `GT-3` pool annotations, `GT_ALL` completeness audits, cross-judge (`gpt-oss-120b` vs. `Gemini 4 Hydrogen High` vs. `OpenJEV 27B`), `SPECTER2` linear/non-linear ablations, `NO_ABSTRACT` enrichment experiments, `V3_Semantic_NoLLM`, and **all eight `V3-Semantic` field benchmarks (`1A`–`4B`)** are finalized below. Only the external 100-document clinical Pulmonology expert audit (`1A`) remains pending specialist return.

### 4.1. Benchmark Design (`snapshot_mx`), Post-Stratification (`w_post`), and Operational Judge

Experiments run on a national Mexican snapshot (**1,204,033 unique works, 1980–2025**; $23.3\%$ without abstracts) across **eight fields**:
- **Health Sciences:** `1A` Pulmonology and Respiratory Diseases; `1B` Cardiology and Cardiovascular Surgery.
- **Life Sciences:** `2A` Ecology, Biodiversity and Conservation; `2B` Microbial Biotechnology and Enzymes.
- **Physical Sciences & Engineering:** `3A` Materials Science, Membranes and Catalysis; `3B` Atmospheric Sciences and Air Quality.
- **Social Sciences & Humanities:** `4A` Education and Educational Policy; `4B` Latin American History and Social Studies.

Because conventional specialist-journal (`GT-1`: 16–37 journals/field) and national-institute (`GT-2`: 1–2 institutes/field) proxies (`GT_ALL = GT-1 \cup GT-2`) omit multidisciplinary literature, we construct **`GT-3`** ($N = 2,800$, $n = 350$ per field) from the hygienic union $\mathcal{U}_{\text{pool}}$ of initial `V1` (`D_Step6`) and Families `A`/`B`/`C`. Initial stratified allocation drew **100 `HIGH_CONSENSUS`** (retrieved by $\ge 3$ distinct families, or $\ge 2$ when $<100$), **75 `DISAGREEMENT_D_ONLY`**, **75 `DISAGREEMENT_ABC_ONLY`**, and **100 `BORDERLINE_NOABS_NONEN`** (no abstract or ES/PT/FR/DE/IT/CA). To guarantee mutually exclusive strata without zero-inclusion bias across overlapping borderline tags and evolving `V3` predictions, **`reconstruct_exact_disjoint_ht_weights`** cross-classifies $\mathcal{U}_{\text{pool}}$ into **7 exact disjoint cells** (`CONS`, `D_ONLY_BORD`, `D_ONLY_NOBORD`, `ABC_ONLY_BORD`, `ABC_ONLY_NOBORD`, `REM_BORD`, `REM_NOBORD`) and assigns exact post-stratified weights $w_{\text{post}, i} = N_{\text{cell}(i)} / n_{\text{cell}(i)}$ (min `5.9` to max `3,677.8` across fields; $\sum_{i \in s} w_i = |\mathcal{U}_{\text{pool}}|$). Blind annotation used `gpt-oss-120b` (`reasoning_effort="low"`, neutral field rubrics distinct from Phase 4 prompts; `0.0%` fallback rate, $10.75\text{ docs/s}$). Because **`gpt-oss-120b`** also executes Phases 3–4 of `V3-Semantic`, we pair `GT-3` results with **(i) all-8-field zero-LLM `V3_Semantic_NoLLM`**, **(ii) completely independent `Gemini 4 Hydrogen (High)` `1A` re-evaluation across all baseline families**, and **(iii) local `OpenJEV 27B` validation** to quantify any shared-model circularity.

### 4.2. Empirical Audit of Proxy Ground Truth (`GT_ALL`) and Phase 1 Capture Coverage

Table 1 reports both total candidate pool size $|\mathcal{U}_{\text{pool}}|$, estimated relevant total $\widehat{Y}_{\text{HT}} = \sum w_i y_i$, Phase 1 broad-harvest recall prior to Phase 2–4 filtering, and `GT_ALL` precision/recall with 95% bootstrap CIs:

| Field | $|\mathcal{U}_{\text{pool}}|$ | $\widehat{Y}_{\text{HT}}$ (Est.\ Rel.) | Phase 1 Rec.\ (`GT-3` / `GT_ALL`) | `GT_ALL` Prec.\ `[95% CI]` | `GT_ALL` Rec.\ `[95% CI]` | **True Share Missed** |
|---|---:|---:|---:|---|---|---:|
| `1A` Pulmonology | 84,386 | 19,437 | 77.15% / 66.39% | 0.7445 `[0.610, 0.875]` | 0.3613 `[0.243, 0.476]` | **63.87%** |
| `1B` Cardiology | 38,397 | 16,544 | 81.68% / 57.48% | 0.9868 `[0.965, 1.000]` | 0.5666 `[0.488, 0.653]` | **43.34%** |
| `2A` Ecology | 139,352 | 80,353 | 93.43% / 75.03% | 0.8306 `[0.660, 0.978]` | 0.2786 `[0.188, 0.374]` | **72.14%** |
| `2B` Biotechnology | 293,757 | 18,656 | 98.76% / 77.92% | 0.7354 `[0.545, 0.901]` | 0.1822 `[0.105, 0.283]` | **81.78%** |
| `3A` Materials | 96,349 | 64,604 | 96.85% / 74.71% | 0.8866 `[0.747, 0.981]` | 0.2480 `[0.174, 0.319]` | **75.20%** |
| `3B` Atmospheric | 176,170 | 10,727 | 80.90% / 85.33% | 0.8831 `[0.666, 1.000]` | 0.1313 `[0.042, 0.283]` | **86.87%** |
| `4A` Education | 67,757 | 50,640 | 68.98% / 45.69% | 0.9592 `[0.842, 1.000]` | 0.1429 `[0.082, 0.208]` | **85.71%** |
| `4B` History | 312,042 | 70,578 | 84.47% / 74.95% | 0.9941 `[0.981, 1.000]` | 0.1808 `[0.090, 0.286]` | **81.92%** |

While `GT_ALL` achieves high precision (`0.7354–0.9941`), it misses **43.34%–86.87%** of relevant works inside $\mathcal{U}_{\text{pool}}$. Meanwhile, Phase 1 harvesting captures **68.98%–98.76%** (mean **85.28%**) of $\widehat{Y}_{\text{HT}}(\mathcal{U}_{\text{pool}})$, with lower Phase 1 fractions in `4A` (`68.98%`) and `1A` (`77.15%`) occurring because external `B3` OpenAlex topic and `C4` SPECTER2 baselines contributed additional snapshot candidates to $\mathcal{U}_{\text{pool}}$ beyond Phase 1's query union.

### 4.3. Evolution from `V1` to `V3-Semantic + Canaries` (with 95% Bootstrap CIs)

Diagnostic tracing across `V1` intermediate outputs (`Step5` = Phase 3 Leiden without LLM; `Step6` = Phase 5 full) exposed two structural bottlenecks: (1) classical `GREEN_ZONE` heuristics admitted contaminated clusters in `1A` (precision $0.407$) and `2B` (precision $0.301$); and (2) rigid `RRF` / `RED_ZONE` gates discarded valid Phase 1 harvests without LLM review in `2A` ($62.9\%$ recall lost, discarded precision $0.510$), `3A` ($74.5\%$ lost, discarded precision $0.627$), and `4B` ($78.1\%$ lost, with `V1` collapsing during `Step5` at $F_1 = 0.0378$). Decoupling Phases 2–3 and applying `Canary_Fast_Gate` yields decisive improvements across all eight fields (Table 2; metrics reported to 4 decimal places with 95% bootstrap CIs):

| Field | `V1` (`D_Step6`) $F_1$ | `C4_SPECTER2` $F_1$ | Best Classical $F_1$ | `V3_NoLLM` $F_1$ `[CI]` | `V3_StrictCore` $F_1$ `[CI]` | **`V3_Semantic_Full` $F_1$ `[CI]`** | `V3` Prec / Rec |
|---|---:|---:|---:|---|---|---|---|
| **`1A`** | 0.4907 | **0.6491** | 0.4338 (`B3`) | 0.4580 `[0.378, 0.538]` | 0.6437 `[0.533, 0.738]` | **0.6382** `[0.533, 0.734]` | 0.6996 / 0.5866 |
| **`1B`** | 0.7260 | 0.7450 | 0.7407 (`B1`) | 0.7669 `[0.710, 0.828]` | 0.7968 `[0.739, 0.850]` | **0.8049** `[0.745, 0.855]` **(#1)** | 0.9528 / 0.6967 |
| **`2A`** | 0.4575 | 0.5122 | 0.7139 (`B1`) | 0.7966 `[0.718, 0.867]` | 0.8150 `[0.742, 0.881]` | **0.8385** `[0.763, 0.897]` **(#1)** | 0.8908 / 0.7921 |
| **`2B`** | 0.4513 | 0.5193 | 0.2604 (`B3`) | 0.5051 `[0.401, 0.607]` | 0.7970 `[0.683, 0.885]` | **0.8432** `[0.736, 0.913]` **(#1)** | 0.8683 / 0.8194 |
| **`3A`** | 0.3650 | 0.6104 | 0.7899 (`B1`) | 0.4925 `[0.419, 0.573]` | 0.8408 `[0.779, 0.895]` | **0.8453** `[0.783, 0.900]` **(#1)** | 0.8450 / 0.8457 |
| **`3B`** | 0.3254 | 0.4090 | 0.4007 (`B3`) | 0.2718 `[0.190, 0.388]` | 0.5963 `[0.400, 0.845]` | **0.5977** `[0.421, 0.815]` **(#1)** | 0.7473 / 0.4980 |
| **`4A`** | 0.1854 | 0.2485 | **0.6704** (`B3`) | **0.7510** `[0.681, 0.808]` | 0.5436 `[0.454, 0.628]` | **0.6532** `[0.573, 0.728]` | 0.9718 / 0.4920 |
| **`4B`** | 0.1055 | 0.5439 | 0.3561 (`A2`) | 0.5541 `[0.413, 0.670]` | **0.6159** `[0.498, 0.719]` **(#1)** | **0.6118** `[0.495, 0.716]` | 0.4919 / 0.8090 |

Table 3 aggregates all key methods across the eight fields (`GT-3` $N_{\text{fields}}=8$, paired two-sided Wilcoxon tests):

| Method | Fields | Mean HT Prec | Mean HT Rec | **Mean HT $F_1$** | Median HT $F_1$ | Wilcoxon $p$ (vs. `V3 Full`) |
|---|---:|---:|---:|---:|---:|---:|
| **`D_V3_Semantic_Full`** | 8 | 0.8084 | 0.6924 | **0.7291** | **0.7290** | — |
| **`D_V3_Semantic_StrictCore`** | 8 | **0.8373** | 0.6506 | 0.7061 | 0.7203 | 0.1094 |
| **`V3_Semantic_NoLLM` (Zero-LLM)** | 8 | 0.6446 | 0.6245 | **0.5745** | **0.5296** | 0.0547 |
| `C4_SPECTER2_cls_N100` | 8 | 0.7899 | 0.4395 | 0.5297 | 0.5316 | **0.0156** |
| `B1_Zitt_Bassecoulard` | 8 | 0.4147 | **0.8421** | 0.4640 | 0.4397 | **0.0078** |
| `A2_Boolean_EN_ES` | 8 | 0.4104 | 0.8141 | 0.4527 | 0.4264 | **0.0078** |
| `C1_DANN_N500` | 8 | 0.6765 | 0.3731 | 0.4412 | 0.4252 | — |
| `B3_OpenAlex_Topics_Core` | 8 | 0.7802 | 0.3140 | 0.4231 | 0.4173 | **0.0156** |
| `C3_SciNCL_N100` | 8 | 0.7496 | 0.3214 | 0.4016 | 0.4340 | — |
| `D_Step6_Full_Pipeline` (`V1`) | 8 | 0.5797 | 0.4284 | 0.3883 | 0.4082 | **0.0078** |
| `D_Step5_UMAP_Leiden_NoLLM` (`V1`) | 8 | 0.5453 | 0.3755 | 0.3374 | 0.3239 | **0.0078** |

Remarkably, **`V3_Semantic_NoLLM` (`0.5745`)—using zero LLM adjudication in Phases 3–4—outperforms every classical baseline (`0.4231–0.4640`) and frozen neural comparator (`0.4016–0.5297`), demonstrating that decoupling semantic geometry from lexical rules drives substantial gains independently of LLM self-preference**.

### 4.4. Ablations, Independent Cross-Judge Audit, and Sensitivity Analyses

1. **Ablation Policy Rules (`V3` vs. `Hybrid` and Canary Trade-offs on `{2B, 3A, 4B}`):**
   - `V3_Hybrid_NoLLM_ClusterGate`: `GREEN_ZONE` with cluster median $p_{\log} \ge 0.45$ or `GRAY_ZONE` in top 30% `RRF` (`0.4701`).
   - `V3_Semantic_NoLLM_ClusterOrP65`: zero-LLM pure semantic $\operatorname{med}_c(p_{\log}) \ge 0.50 \lor p_{\log,i} \ge 0.65$ (`0.5172` on `{2B,3A,4B}`; **`0.5745` across all 8 fields** vs. `V1` `D_Step5` `0.3374`).
   - *Canary Cost–Accuracy Frontier:* Across $7,205$ out-of-sample canary calls (`2B`: `2,838`, `3A`: `2,339`, `4B`: `2,028`), `Canary_Fast_Gate` reduced total LLM calls by **$64.9\%$** relative to broad judging ($p_{\log,i} \ge 0.12 \lor \operatorname{med}_c(p_{\log}) \ge 0.25$) at mean HT $F_1 = 0.7879$, while `Canary_Balanced` ($\hat{r}_c \ge 0.83 \land p_{\log,i} \ge 0.20$ green; $\hat{r}_c = 0 \land \operatorname{med}_c(p_{\log}) < 0.35 \land p_{\log,i} < 0.45$ red) reduced calls by **$44.8\%$** at HT $F_1 = 0.8064$. A zero-per-doc canary rule (`Canary_Only_ZeroDocLLM`: $\hat{r}_c \ge 0.66 \lor (\hat{r}_c \ge 0.16 \land p_{\log,i} \ge 0.60)$) cut LLM calls by $98.3\%$ (`2,402` calls/field) at HT $F_1 = 0.6089$.

2. **Independent Cross-Judge Evaluation (`Gemini 4 Hydrogen High` on `1A` & `OpenJEV 27B`):**
   - On `GT-3 1A` ($n = 350$), blind **Gemini 4 Hydrogen (High)** and `gpt-oss-120b` reached **$92.3\%$ binary agreement ($\kappa = 0.7898$)** and **$94.3\%$ ($\kappa = 0.8502$)** on `NO_ABSTRACT` ($n = 87$). Evaluating ALL major families under **independent Gemini labels** confirms both `V3`'s $+21.2$-point gain over `V1` and its competitiveness against frozen neural baselines (`C4_SPECTER2_cls_N100`: `0.6721` `[0.547, 0.771]`; `D_V3_Semantic_StrictCore`: `0.6235` `[0.510, 0.721]`; `D_V3_Semantic_Full`: `0.6077` `[0.496, 0.703]`; `D_Step2_Qwen3_Unilateral_kNN`: `0.5565`; `C3_SciNCL_N100`: `0.5025`; `C1_DANN_N500`: `0.4786`; `B3_OpenAlex_Topics_Core`: `0.4523`; `V3_Semantic_NoLLM`: `0.4330`; `D_Step6_Full_Pipeline`: `0.4117`; `A2_Boolean_EN_ES`: `0.3623`; `B1_Zitt_Bassecoulard`: `0.3620`).
   - On `{2B, 3A, 4B}` ($n = 1,050$), local `OpenJEV 27B` (Q4\_K\_M) via single-token `logprobs` (`enable_thinking=False`, $2.32\text{ docs/s}$) reached Leave-One-Field-Out $\kappa = 0.8322$ against `gpt-oss-120b` ($P(A)+P(B) > 0.95$).

3. **Linear vs. Non-Linear Classifiers on Frozen `SPECTER2` (`8` Fields, Same `Variante B` Seed Protocol):**
   Using exact nested subsamples ($n = 100, 500$ vs. `C4` $n=100$) drawn from Phase 2 $S^+/S^-$ (`common_baselines.py`) with OOF prevalence-adjusted thresholds: `SVM-RBF` ($0.4356$, Wilcoxon $p = 0.0156$), `HistGB` ($0.3422$, $p = 0.0391$), and `MLP-128` ($0.4876$) degraded relative to clean `SP2_LogReg_N100` ($0.5200$, corresponding benchmark ref `REF_C4_SPECTER2_cls_N100` $= 0.5297$), confirming overfitting when $p = 768 \gg n$. Conversely, linear `Concat(SPECTER2_cls, Qwen3)` (`CAT_SP2_QW_LogReg_N100`) improved mean HT $F_1$ to **`0.5553`** (notably $+19.8$ pts in Ecology `2A`).

4. **Metadata Enrichment on `NO_ABSTRACT` Works (`1A`, $n = 87$, Evaluated vs. Independent Gemini & `120B`):**
   Adding `top_3` OpenAlex topic names and ClickHouse-retrieved `top_6` reference titles boosted Phase 2 `Qwen3` classifier ranking by **`+16.3` to `+18.5` PR-AUC points** (`0.4620` $\to$ `0.6245` vs. Gemini; `0.4748` $\to$ `0.6600` vs. `120B`). Evaluating both LLM judges against **the same independent Gemini labels** showed `OpenJEV 27B` improving from $\kappa = 0.8850$ ($F_1 = 0.9167$) to $\kappa = 0.9126$ ($F_1 = 0.9362$), whereas `gpt-oss-120b` scored $\kappa = 0.8502$ ($F_1 = 0.8889$) pre-enrichment and $\kappa = 0.8176$ ($F_1 = 0.8636$, flipping $3/87$ items) with appended topics/references.

5. **Targeted Clinical Expert Audit (`1A` Pulmonology, $n = 100$):**
   - *[RESULTS_PLACEHOLDER: Paired McNemar test (`V3-Semantic` vs. `C4_SPECTER2_cls_N100`), human–`120B` / human–`Gemini` $\kappa$, and intra/inter-annotator reliability over the blind 100-document discrepancy sample pending specialist return.]*

---

## 5. Discussion, Limitations, and Epistemic Scope

1. **Instrumental coverage ceiling & ultra-minimal records:** Post-ingestion triage cannot recover works absent from queried databases (pre-1990 print journals, unindexed grey literature).
2. **Compound-topic sensitivity in automated prompts:** Failure to enforce union semantics ($A \lor B$) in Phase 0 caused severe recall collapse in `3A` (`0.2753` $\to$ `0.8453`) and `2B` (`0.4915` $\to$ `0.8432`).
3. **Conditional Horvitz–Thompson denominator:** $\widehat{\text{Rec}}_{\text{HT}}$ evaluates routing relative to $\mathcal{U}_{\text{pool}}$, preserving Phase 0–1 high-recall capture (`69.0%–98.8%`) as essential.
4. **Domain-specific precision–recall asymmetries and canary binomial variance:** In `3B` (`0.7473 / 0.4980`) and `4A` (`0.9718 / 0.4920`), out-of-harvest `B3`/Phase 1 limits cap recall; conversely, in `4B` (`0.4919 / 0.8090`), auditing `GREEN_ZONE` revealed `19.02%` ($15,213$ works) had $p_{\log,i} < 0.20$—representing `5/34` ($14.7\%$) true positives in `GT-3`—validating why our production safeguard (`--green-logreg-floor 0.20` and adaptive $k_c \in [6, 12]$) belongs in `03_manifold_leiden.py`.
5. **Single-model judge caveat:** Although zero-LLM `V3_Semantic_NoLLM` (`0.5745`) and independent Gemini `1A` (`0.6235`/`0.6077` vs. `V1` `0.4117`) mitigate self-preference concerns, multi-field non-`120B` adjudication (`OpenJEV`/Gemini across all 8 fields) and the specialist Pulmonology audit remain priorities for future validation.

---

## 6. Reproducibility and Software Availability

All pipeline scripts (`00_build_strategy.py` through `05_audit_and_canonicalize.py`), `.env`-driven credential templates, and PRISMA-S/GLOBAL manifests are publicly hosted at `https://github.com/chilti/sos-mcp-services` (directory `.agents/skills/hybrid-field-delineation/`). All benchmark scripts, baseline outputs, `GT-3` pooled annotations ($N = 2,800$), and evaluation metrics are archived at `https://github.com/chilti/experimentos_estrategia_busqueda` (base commit `16abfe3`). Where raw metadata from proprietary Web of Science and Scopus exports cannot be redistributed verbatim under license, reproducibility packages provide normalized open identifiers (OpenAlex IDs, DOIs, PMIDs), verbatim PRISMA-S query strings, and `.parquet` evaluation keys (with Zenodo DOI minting scheduled upon return of the clinical expert sheet).

---

## References (Verified)

- Bradford, S. C. (1976). CLASSIC PAPER: Sources of Information on Specific Subjects. *Collection Management*, 1(3–4), 95–104. DOI: `https://doi.org/10.1300/j105v01n03_06`.
- Brookes, B. C. (1985). "Sources of information on specific subjects" by S. C. Bradford. *Journal of Information Science*, 10(4), 173–175. DOI: `https://doi.org/10.1177/016555158501000406`.
- Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D., & Liu, Z. (2024). M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. *Findings of ACL 2024*. DOI: `https://doi.org/10.18653/v1/2024.findings-acl.137`.
- Cohan, A., Feldman, S., Beltagy, I., Downey, D., & Weld, D. S. (2020). SPECTER: Document-level Representation Learning using Citation-informed Transformers. *Proceedings of ACL 2020*. DOI: `https://doi.org/10.18653/v1/2020.acl-main.207`.
- Cohen, J. (1960). A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement*, 20(1), 37–46. DOI: `https://doi.org/10.1177/001316446002000104`.
- Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *Proceedings of SIGIR 2009*. DOI: `https://doi.org/10.1145/1571941.1572114`.
- Cover, T. M., & Hart, P. E. (1967). Nearest neighbor pattern classification. *IEEE Transactions on Information Theory*, 13(1), 21–27. DOI: `https://doi.org/10.1109/tit.1967.1053964`.
- Cox, D. R. (1958). The Regression Analysis of Binary Sequences. *Journal of the Royal Statistical Society: Series B (Methodological)*, 20(2), 215–232. DOI: `https://doi.org/10.1111/j.2517-6161.1958.tb00292.x`.
- Dasgupta, S., & Hsu, D. (2008). Hierarchical Sampling for Active Learning. *Proceedings of ICML 2008*, 208–215. DOI: `https://doi.org/10.1145/1390156.1390183`.
- Efron, B. (1979). Bootstrap Methods: Another Look at the Jackknife. *The Annals of Statistics*, 7(1), 1–26. DOI: `https://doi.org/10.1214/aos/1176344552`.
- Facco, E., D’Errico, M. N., Rodríguez, Á., & Laio, A. (2017). Estimating the intrinsic dimension of datasets by a minimal neighborhood information. *Scientific Reports*, 7, 12140. DOI: `https://doi.org/10.1038/s41598-017-11873-y`.
- Fellegi, I. P., & Sunter, A. B. (1969). A Theory for Record Linkage. *Journal of the American Statistical Association*, 64(328), 1183–1210. DOI: `https://doi.org/10.1080/01621459.1969.10501049`.
- Glänzel, W., & Thijs, B. (2011). Using ‘core documents’ for detecting and labelling new emerging topics. *Scientometrics*, 91(2), 399–416. DOI: `https://doi.org/10.1007/s11192-011-0591-7`.
- Glänzel, W., & Thijs, B. (2017). Using hybrid methods and ‘core documents’ for the representation of clusters and topics: the astronomy dataset. *Scientometrics*, 111(2), 1071–1087. DOI: `https://doi.org/10.1007/s11192-017-2301-6`.
- Guo, Y., Huang, L., & Porter, A. L. (2010). The research profiling method applied to nano-enhanced, thin-film solar cells. *R&D Management*, 40(2), 195–208. DOI: `https://doi.org/10.1111/j.1467-9310.2010.00600.x`.
- Hicks, D. M., Wouters, P. F., Waltman, L., de Rijcke, S., & Ràfols, I. (2015). Bibliometrics: The Leiden Manifesto for research metrics. *Nature*, 520(7548), 429–431. DOI: `https://doi.org/10.1038/520429a`.
- Horvitz, D. G., & Thompson, D. J. (1952). A Generalization of Sampling Without Replacement From a Finite Universe. *Journal of the American Statistical Association*, 47(260), 663–685. DOI: `https://doi.org/10.1080/01621459.1952.10483446`.
- Huang, C., Notten, A., & Rasters, N. (2010). Nanoscience and technology publications and patents: a review of social science studies and search strategies. *The Journal of Technology Transfer*, 36(2), 145–172. DOI: `https://doi.org/10.1007/s10961-009-9149-8`.
- Huang, Y., Schuehle, J., Porter, A. L., & Youtie, J. (2015). A systematic method to create search strategies for emerging technologies based on the Web of Science: illustrated for ‘Big Data’. *Scientometrics*, 105(3), 2005–2022. DOI: `https://doi.org/10.1007/s11192-015-1638-y`.
- Kandimalla, B., Rohatgi, S., Wu, J., & Giles, C. L. (2021). Large Scale Subject Category Classification of Scholarly Papers With Deep Attentive Neural Networks. *Frontiers in Research Metrics and Analytics*, 5, 600382. DOI: `https://doi.org/10.3389/frma.2020.600382`.
- Kinney, R., Anastasiades, C., Authur, R., Beltagy, I., Bragg, J., et al. (2023). The Semantic Scholar Open Data Platform. *arXiv preprint arXiv:2301.10140*. DOI: `https://doi.org/10.48550/arxiv.2301.10140`.
- Levina, E., & Bickel, P. J. (2004). Maximum Likelihood Estimation of Intrinsic Dimension. *Advances in Neural Information Processing Systems (NeurIPS)*.
- McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform Manifold Approximation and Projection for Dimension Reduction. *arXiv preprint arXiv:1802.03426*. DOI: `https://doi.org/10.48550/arxiv.1802.03426`.
- Mongeon, P., & Paul-Hus, A. (2015). The journal coverage of Web of Science and Scopus: a comparative analysis. *Scientometrics*, 106(1), 213–228. DOI: `https://doi.org/10.1007/s11192-015-1765-5`.
- Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' Words: Lexical Feature Selection and Evaluation for Identifying the Content of Political Conflict. *Political Analysis*, 16(4), 372–403. DOI: `https://doi.org/10.1093/pan/mpn018`.
- Ng, J. Y., Solmi, M., Ebrahimzadeh, S., Chen, C., Moher, D., Haustein, S., & Sabé, M. (2023). Guidance List for repOrting Bibliometric AnaLyses (GLOBAL). *OSF Preprints*. DOI: `https://doi.org/10.17605/osf.io/mtxbf`.
- Ng, J. Y., Liu, H., Masood, M., Syed, N., Zubashev, D., et al. (2026). Guidance List for repOrting Bibliometric AnaLyses (GLOBAL): A Reporting Guideline Informed by a Two-Round Modified Delphi Study. *arXiv preprint arXiv:2610.38748*. DOI: `https://doi.org/10.48550/arxiv.2610.38748`.
- Nussbaum, Z., Morris, J. X., Duderstadt, B., & Mulyar, A. (2025). Nomic Embed: Training a Reproducible Long Context Text Embedder. *Transactions on Machine Learning Research*. DOI: `https://doi.org/10.48550/arxiv.2402.01613`.
- Ostendorff, M., Rethmeier, N., Augenstein, I., Gipp, B., & Rehm, G. (2022). Neighborhood Contrastive Learning for Scientific Document Representations with Citation Embeddings. *Proceedings of EMNLP 2022*, 11670–11688. DOI: `https://doi.org/10.18653/v1/2022.emnlp-main.802`.
- Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T., et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ*, 372, n71. DOI: `https://doi.org/10.1136/bmj.n71`.
- Perianes-Rodríguez, A., Waltman, L., & van Eck, N. J. (2016). Constructing bibliometric networks: A comparison between full and fractional counting. *Journal of Informetrics*, 10(4), 1178–1195. DOI: `https://doi.org/10.1016/j.joi.2016.10.006`.
- Priem, J. R., Piwowar, H., & Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. *arXiv preprint arXiv:2205.01833*. DOI: `https://doi.org/10.48550/arxiv.2205.01833`.
- Radovanović, M., Nanopoulos, A., & Ivanović, M. (2010). Hubs in Space: Popular Nearest Neighbors in High-Dimensional Data. *Journal of Machine Learning Research*, 11, 2487–2531. DOI: `https://doi.org/10.5555/1756006.1953015`.
- Rethlefsen, M. L., Kirtley, S., Waffenschmidt, S., Ayala, A. P., Moher, D., et al. (2021). PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews*, 10, 39. DOI: `https://doi.org/10.1186/s13643-020-01542-z`.
- Robertson, S. E., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. DOI: `https://doi.org/10.1561/1500000019`.
- Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management*, 24(5), 513–523. DOI: `https://doi.org/10.1016/0306-4573(88)90021-0`.
- Sayers, E. W., Beck, J. D., Bolton, E., Brister, J. R., Chan, J., et al. (2023). Database resources of the National Center for Biotechnology Information. *Nucleic Acids Research*, 52(D1), D33–D43. DOI: `https://doi.org/10.1093/nar/gkad1044`.
- Singh, A., D’Arcy, M., Cohan, A., Downey, D., & Feldman, S. (2023). SciRepEval: A Multi-Format Benchmark for Scientific Document Representations. *Proceedings of EMNLP 2023*. DOI: `https://doi.org/10.18653/v1/2023.emnlp-main.338`.
- Tarjan, R. E. (1975). Efficiency of a Good But Not Linear Set Union Algorithm. *Journal of the ACM*, 22(2), 215–225. DOI: `https://doi.org/10.1145/321879.321884`.
- Traag, V. A., Waltman, L., & van Eck, N. J. (2019). From Louvain to Leiden: guaranteeing well-connected communities. *Scientific Reports*, 9, 5233. DOI: `https://doi.org/10.1038/s41598-019-41695-z`.
- Visser, M. S., van Eck, N. J., & Waltman, L. (2021). Large-scale comparison of bibliographic data sources: Scopus, Web of Science, Dimensions, Crossref, and Microsoft Academic. *Quantitative Science Studies*, 2(1), 20–41. DOI: `https://doi.org/10.1162/qss_a_00112`.
- Waltman, L., & van Eck, N. J. (2012). A new methodology for constructing a publication-level classification system of science. *Journal of the American Society for Information Science and Technology*, 63(12), 2378–2392. DOI: `https://doi.org/10.1002/asi.22748`.
- Wang, Q., & Waltman, L. (2016). Large-scale analysis of the accuracy of the journal classification systems of Web of Science and Scopus. *Journal of Informetrics*, 10(2), 347–364. DOI: `https://doi.org/10.1016/j.joi.2016.02.003`.
- Wilcoxon, F. (1945). Individual Comparisons by Ranking Methods. *Biometrics Bulletin*, 1(6), 80–83. DOI: `https://doi.org/10.2307/3001968`.
- Zhang, Y., Li, M., Long, D., Zhang, X., Lin, H., et al. (2025). Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models. *arXiv preprint arXiv:2506.05176*. DOI: `https://doi.org/10.48550/arxiv.2506.05176`.
- Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *Advances in Neural Information Processing Systems (NeurIPS)*. DOI: `https://doi.org/10.52202/075280-2020`.
- Zitt, M., & Bassecoulard, E. (2006). Delineating complex scientific fields by an hybrid lexical-citation method: An application to nanosciences. *Information Processing & Management*, 42(6), 1513–1531. DOI: `https://doi.org/10.1016/j.ipm.2006.03.016`.
- Zitt, M., & Bassecoulard, E. (2008). Challenges for scientometric indicators: data demining, knowledge-flow measurements and diversity issues. *Ethics in Science and Environmental Politics*, 8(1), 49–60. DOI: `https://doi.org/10.3354/esep00092`.
- Zitt, M., Lelu, A., Cadot, M., & Cabanac, G. (2019). Bibliometric Delineation of Scientific Fields. In W. Glänzel, H. F. Moed, U. Schmoch, & M. Thelwall (Eds.), *Springer Handbook of Science and Technology Indicators* (pp. 25–68). Cham: Springer International Publishing. DOI: `https://doi.org/10.1007/978-3-030-02511-3_2`.
