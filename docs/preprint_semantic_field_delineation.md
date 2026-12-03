# Decoupled High-Recall Harvest and Semantic-Cluster Canary Adjudication: A Bilingual, Circularity-Free Methodology for Scientific Field Delineation

**Authors:**  
José Luis Jiménez Andrade (ORCID: [0000-0003-3453-7159](https://orcid.org/0000-0003-3453-7159))¹  
Humberto Andrés Carrillo Calvet (ORCID: [0000-0003-3659-6769](https://orcid.org/0000-0003-3659-6769))¹  
Ricardo Arencibia Jorge (ORCID: [0000-0001-8907-2454](https://orcid.org/0000-0001-8907-2454))¹  

¹ *Faculty of Sciences and Center for Complexity Sciences (C3), Universidad Nacional Autónoma de México (UNAM), Mexico City, Mexico.*

---

## Abstract

Scientific field delineation requires isolating a domain-specific corpus $\mathcal{C}(\mathcal{D}, \mathcal{I})$ from a heterogeneous bibliographic universe $\mathcal{U}$ while balancing two asymmetric errors: **bibliographic silence** (low recall across emerging, interdisciplinary, non-English, or abstract-less records) and **topical contamination** (low precision caused by lexical polysemy, homonyms, and coarse journal classifications). We introduce a six-phase, circularity-free methodology (**Phases 0–5**) and trace its empirical refinement from an initial rigid lexical–semantic hybrid pipeline (**V1–V2**) to a decoupled architecture (**V3-Semantic + Cluster Canaries**). In **V3**, classical Boolean queries, Bradford journal discovery, Dirichlet Log-Odds pearl growing, and multi-source ingestion are retained strictly as a *broad capture layer* (achieving 93%–99% recall in Phase 1), but **classical lexical and journal-based heuristics are completely removed from downstream filtering and ranking**—eliminating circularity with journal-defined proxies and preventing lexical collapse in humanities and non-English corpora. Instead, document inclusion is governed by weakly supervised contrastive embeddings (`Qwen3-Embedding`), intrinsic-dimension topological compression (`TwoNN` / `MLE` $\to$ hierarchical `UMAP`), zero-orphan multi-resolution Leiden community partitioning, and **stochastic Cluster Canary triage** ($k = \min(6, |C_c|)$ random probes per community evaluated via LLM-as-a-Judge) coupled with bounded 1-hop citation snowballing. We benchmark the methodology across a national snapshot of **1,204,033 Mexican scholarly works (1980–2025)** spanning eight fields against classical and neural baselines using post-stratified **Horvitz–Thompson** estimation ($\hat{\tau}_{\text{HT}}$) over a blind pooled audit (`GT-3`, $N = 2,800$). Audit of conventional journal- and institution-based proxy ground truths (`GT_ALL`) reveals that proxies miss **43.3%–86.9%** of relevant literature inside the pooled universe. Across all eight fields, **`D_V3_Semantic_Full`** achieves a mean HT precision of **0.8084**, recall of **0.6924**, and **$F_1 = 0.7291$** (median **0.7290**), ranking #1 in 6 of 8 fields (reaching `0.8453` in Materials Science, `0.8432` in Microbial Biotechnology, `0.8385` in Ecology, `0.8049` in Cardiology, `0.6532` in Education, `0.6382` in Pulmonology, `0.6118` in Latin American History, and `0.5977` in Atmospheric Sciences). This significantly outperforms both our initial `V1` hybrid pipeline (`0.3883`, $+34.1$ pts, two-sided Wilcoxon $p = 0.0078$) and frozen linear `SPECTER2` (`0.5297`, $+19.9$ pts, $p = 0.0156$), while reducing per-document LLM calls by `64.9%` via Cluster Canaries.

**Keywords:** field delineation; scientometrics; semantic manifolds; Leiden clustering; cluster canary triage; LLM-as-a-Judge; Horvitz–Thompson estimation; multilingual bibliometrics.

---

## 1. Introduction

Delineating a scientific field or emerging technology consists of isolating, from a heterogeneous bibliographic universe $\mathcal{U}$, the subset $\mathcal{C}(\mathcal{D}, \mathcal{I}) \subset \mathcal{U}$ of documents belonging legitimately to a thematic domain $\mathcal{D}$ under an explicit **analytical intent** $\mathcal{I}$ (e.g., comprehensive discipline mapping, institutional evaluation, public-policy design, or technological foresight) and defined temporal and geographic bounds. As formalized by Zitt and Bassecoulard (2006, 2008) and Zitt, Lelu, Cadot, and Cabanac (2019), field delineation faces an asymmetric duality between two error modes:

1. **Bibliographic silence (false negatives, low recall):** omission of relevant works using emerging terminology, cross-disciplinary metaphors, non-English nomenclature, or journals outside traditional disciplinary cores.
2. **Topical contamination (false positives, low precision):** inclusion of unrelated literature triggered by lexical polysemy, interdisciplinary homonyms, short acronyms, or permissive wildcard truncations.

Extensive empirical work shows that no single unimodal technique resolves this trade-off:
- **Journal-level classification schemes** (e.g., Web of Science subject categories or Scopus ASJC) introduce systematic error in multidisciplinary or emerging domains due to coarse journal-wide assignment and article-level dispersion (Wang & Waltman, 2016).
- **Static Boolean queries** depend heavily on analyst intuition and degrade rapidly as terminology fragments across subfields (Huang, Notten, & Rasters, 2010; Guo, Huang, & Porter, 2010; Huang, Schuehle, Porter, & Youtie, 2015).
- **Purely citation-based expansion or clustering** (unbounded snowballing or global direct-citation partitioning; Waltman & van Eck, 2012) suffers either thematic drift into methodological neighbors without density filters (Zitt & Bassecoulard, 2006; Glänzel & Thijs, 2011, 2017) or low recall among recent, uncited, and regional publications.
- **Frozen neural document encoders** (e.g., SPECTER, SciNCL, SPECTER2, BGE-M3; Cohan et al., 2020; Singh et al., 2023; Chen et al., 2024) provide strong linear separability in English when paired with clean training seeds, yet degrade across non-English corpora, records lacking abstracts, or heterogeneous multi-axis domains.

Beyond unimodal failure modes, bibliometric benchmarks suffer from two pervasive methodological traps: **epistemic circularity** (using the same journal lists or lexical descriptors both to construct candidate sets and to define proxy ground truth) and **evaluation distortion** (evaluating against incomplete proxy ground truths composed of specialist journals and single institutions, which penalizes genuine out-of-core recall as false positives).

In national or bilingual research systems such as Mexico ($23.3\%$ of records lacking abstracts and substantial Spanish-language output in our 1.2M-work snapshot), these biases interact severely. Through systematic benchmarking across eight diverse fields (`V1` $\to$ `V2` $\to$ `V3`), we observed a critical architectural insight: **while classical Boolean, Bradford journal, and OpenAlex topic signals are indispensable for high-recall initial harvesting (capturing 95%–99% of relevant works), retaining lexical scores, Bradford journal flags, and Reciprocal Rank Fusion (RRF) inside downstream triage degrades performance**—collapsing precision in contaminated "green" clusters (e.g., Biotechnology `2B`, Pulmonology `1A`), discarding valid candidates into "red" zones without review (e.g., Ecology `2A`, Materials Science `3A`), and breaking recall in humanities corpora (History `4B`).

To solve this, we propose a **decoupled six-phase architecture (`V3-Semantic + Cluster Canaries`)** anchored by two strict epistemic separation controls: (i) internal weakly supervised calibration without cross-fold leakage (Phase 2), and (ii) circularity-free external probabilistic auditing via stratified Horvitz–Thompson estimation (Phase 5).

---

## 2. Related Work and Baseline Taxonomy

Existing field delineation approaches fall into three methodological families, which we organize as formal baseline comparators alongside our pipeline ablations:

1. **Family A — Lexical, Taxonomic, and Query-Based Methods:** Journal-core Bradford concentration filters (Bradford, 1976; Brookes, 1985); fixed taxonomic subfield assignments (Priem, Piwowar, & Orr, 2022); bilingual Boolean search strategies constructed from orthogonal conceptual blocks (Huang et al., 2015); and lexical ranking via sublinear TF-IDF (Salton & Buckley, 1988) or BM25 (Robertson & Zaragoza, 2009) over positive seed sets.
2. **Family B — Citation-Graph and Topic-Structure Methods:** Hybrid lexical-query and citation-expansion frameworks (Zitt & Bassecoulard, 2006), global publication-level direct-citation clustering using modularity/CPM optimization with Leiden (Waltman & van Eck, 2012; Traag, Waltman, & van Eck, 2019), and core citation-density filtering (Glänzel & Thijs, 2011, 2017).
3. **Family C — Neural Document Representations:** Citation-informed transformers (`allenai/specter`, `malteos/scincl`, `allenai/specter2` proximity and classification adapters evaluated under `SciRepEval`; Cohan et al., 2020; Singh et al., 2023), multilingual dense-sparse encoders (`BAAI/bge-m3`; Chen et al., 2024), long-context multilingual embeddings (`Qwen3-Embedding`, `Nomic-Embed`; Zhang et al., 2025; Nussbaum et al., 2025), and TF-IDF-ordered bidirectional GRU classifiers (`DANN`).

For evaluation and reporting, our framework aligns with **PRISMA 2020** (Page et al., 2021), **PRISMA-S** (Rethlefsen et al., 2021), **GLOBAL** (Ng et al., 2023, 2026), full vs. fractional counting compatibility (Perianes-Rodríguez, Waltman, & van Eck, 2016), and the **Leiden Manifesto** (Hicks et al., 2015).

---

## 3. Methodology: Decoupled Semantic-Cluster Delineation (`V3`)

The pipeline separates **wide multi-modal acquisition** (Phases 0–1) from **purely semantic manifold triage and LLM-as-a-Judge verification** (Phases 2–5). Figure 1 summarizes the workflow.

```mermaid
flowchart TD
    subgraph CAP["I. Broad Multi-Modal Harvest (No Macro-Domain Pruning)"]
        F0["Phase 0: Multilingual Strategy, Union Scope Rules, Bradford & Log-Odds"] --> F1["Phase 1: Multi-Source Harmonization, Abstract Cascade & 4-Level Dedup"]
    end
    subgraph SEM["II. Weakly Supervised Semantic Geometry (No Classic Lexical/Venue Filtering)"]
        F1 --> F2["Phase 2: Contrastive S+/S- Anchors, OOF Calibration & Semantic Score"]
        F2 --> F3["Phase 3: TwoNN/MLE Intrinsic Dim, Hierarchical UMAP & Leiden Communities"]
    end
    subgraph CAN["III. Cluster Canary Triage, Frontier LLM Judging & Unbiased Audit"]
        F3 -->|"Canary Sampling (k=6/cluster)"| CANARY["LLM Canary Gate (fast_gate)"]
        CANARY -->|"Rate >= 0.80 (GREEN_ZONE)"| CORE["Direct Core Inclusion"]
        CANARY -->|"Mixed/Boundary (GRAY_ZONE)"| F4["Phase 4: LLM-as-a-Judge + 1-Hop Snowballing"]
        CANARY -->|"Noise Gate (RED_ZONE)"| ROJA["Direct Exclusion"]
        CORE --> F5["Phase 5: Canonical Corpus & Stratified Horvitz-Thompson Audit"]
        F4 --> F5
        ROJA -.->|"Audit Stratum"| F5
    end
```

### 3.1. Epistemic Scope, Analytical Intent ($\mathcal{I}$), and Compound-Field Union Rule

Scientific fields lack natural discrete boundaries; whether borderline topics (e.g., ambient $\text{PM}_{2.5}$ exposure in pulmonology) belong in the core depends on $\mathcal{I}$. The pipeline requires explicit declaration of `analytical_intent` (`comprehensive_mapping`, `disciplinary_evaluation`, `public_policy`, or `tech_foresight`), which propagates deterministically to Phase 0 rubric synthesis, Phase 4 LLM judging, and Phase 5 instructions. Moreover, empirical testing revealed that compound field definitions separated by commas or conjunctions (e.g., *"Materials Science, Membranes and Catalysis"* or *"Microbial Biotechnology and Enzymes"*) cause LLMs in Phase 0 to generate **intersective** rubrics (requiring $A \land B$) unless explicitly instructed otherwise. In `V3`, Phase 0 enforces an **inclusive union constraint** ($A \lor B \lor C$) across both topic discovery and judging rubrics.

### 3.2. Phase 0: Multilingual High-Recall Strategy Design

Research domains are decomposed into conjunctive conceptual blocks $F_1 \land F_2 \land \dots \land F_k$ (Huang et al., 2015), combining bilingual synonyms, controlled descriptors (OpenAlex topics and MeSH terms when biomedical), and multi-script translations (`--extra-langs`). Macro-discipline filters in OpenAlex are explicitly prohibited to avoid cross-disciplinary omission.

1. **Atomic sub-axis topic discovery:** Because OpenAlex `/topics` search applies strict conjunctive token matching, compound queries are split into atomic 1–2 word sub-axes with token-level fallback until at least 35 candidate topics are discovered.
2. **Bradford core source discovery (for Phase 0–1 harvest & structural seeding only):** Given core topic count $c_{\text{core}}(s)$ and total output $N_{\text{total}}(s)$ for venue $s$, specialization is $\rho_{\text{core}}(s) = c_{\text{core}}(s) / \max(1, N_{\text{total}}(s))$, flagging specialized venues at $\rho_{\text{core}}(s) \ge \tau_{\text{rev}}$ ($\tau_{\text{rev}} = 0.50$; Bradford, 1976; Brookes, 1985).
3. **Differential pearl growing via Dirichlet Log-Odds:** Sampling positive records $D^+$ from core topics and contrast records $D^-$ excluding core topics, informative unigrams and bigrams are ranked via the stabilized log-odds ratio z-score with uniform Dirichlet prior $\alpha = 10.0$ (Monroe, Colaresi, & Quinn, 2008):
   $$p_1(w) = \frac{c^+(w) + \alpha}{\sum_{v \in V} c^+(v) + \alpha |V|}, \qquad p_2(w) = \frac{c^-(w) + \alpha}{\sum_{v \in V} c^-(v) + \alpha |V|}$$
   $$z_{\text{LO}}(w) = \frac{\ln\!\left(\dfrac{p_1(w)}{1 - p_1(w)}\right) - \ln\!\left(\dfrac{p_2(w)}{1 - p_2(w)}\right)}{\sqrt{\dfrac{1}{c^+(w) + \alpha} + \dfrac{1}{c^-(w) + \alpha}}}$$
4. **In-memory Laplace specificity audit:** Candidate terms are evaluated locally on $(D^+, D^-)$ using $\operatorname{spec}(t) = \frac{h^+(t) + \lambda}{h^+(t) + h^-(t) + 2\lambda}$ ($\lambda = 0.5$). Short stems ($L_{\min} < 4$) and generic academic stopwords are rejected; ambiguous acronyms ($\le 3$ chars) or low-specificity terms are restricted to proximity coupling ($W = 5$ words) with domain anchors, while high-specificity terms emit into free disjunction (`FREE_OR`).

### 3.3. Phase 1: Multi-Source Ingestion, Abstract Recovery Cascade, and 4-Level Deduplication

Clean-room exports from Web of Science, Scopus, PubMed, and OpenAlex (or local ClickHouse snapshots queried strictly via batched `id IN (...)` without relational JOINs) are harmonized into a unified schema (Mongeon & Paul-Hus, 2015; Visser, van Eck, & Waltman, 2021), preserving geographic disambiguation (positive/negative affiliation regexes). Records with DOIs but missing abstracts pass through an open recovery cascade querying Semantic Scholar (Kinney et al., 2023), OpenAlex inverted indices, Europe PMC, and NCBI/PubMed (Sayers et al., 2023).

Record linkage (Fellegi & Sunter, 1969) runs via **Union-Find with path compression** (Tarjan, 1975) across four ordered levels: (1) normalized DOI, (2) normalized PMID, (3) exact normalized title ($\ge 12$ chars) + publication year, and (4) bilingual semantic deduplication within first-author surname and $\pm 1$-year blocks when L2-normalized embedding cosine similarity satisfies $\langle \mathbf{x}_a, \mathbf{x}_b \rangle \ge \tau_{\text{dup}}$ ($\tau_{\text{dup}} = 0.95$). Dense vectors $\mathbf{x}_i \in \mathbb{R}^D$ are encoded using `Qwen3-Embedding-0.6B` ($D = 1024$; Zhang et al., 2025) or `Nomic-Embed-v2-MoE` ($D = 768$; Nussbaum et al., 2025).

### 3.4. Phase 2: Contrastive Weak Supervision and Out-of-Fold Semantic Calibration

After deterministic homonym purging (`filter_safe_homonyms`), balanced pseudo-anchor pools ($S^+, S^-$, default $M_{\text{sem}} = 1\,200$ each) are sampled without human labels using independent structural and lexical convergence (`Variante B`, injecting OpenAlex descriptors only when abstracts are missing) plus cross-lingual bootstrap over non-EN/ES records. For every unit vector $\mathbf{x}_i$, the **damped contrastive $k$-NN margin** ($k = 15$, $w = 0.35$; Cover & Hart, 1967) and out-of-fold regularized logistic probability $p_{\text{log}}(\mathbf{x}_i)$ (5-fold stratified CV; Cox, 1958) are computed:

$$m(\mathbf{x}_i) = \bar{s}_{k}(\mathbf{x}_i, S^+) - \left[\, w\,\bar{s}_{k}(\mathbf{x}_i, S^-) + (1 - w)\,\tilde{s}^- \,\right], \qquad \bar{s}_{k}(\mathbf{x}_i, A) = \frac{1}{\min(k, |A|)}\sum_{\mathbf{y} \in \mathcal{N}_k(\mathbf{x}_i, A)} \langle \mathbf{x}_i, \mathbf{y} \rangle$$

where $\tilde{s}^-$ is the population median negative similarity. Semantic parity between abstract-present and abstract-absent positive anchors is audited via $\Delta_{\text{res}}^{\text{OOF}} < 0.03$, and zero-norm vectors are penalized to prevent neutral-boundary drift. Crucially, **in `V3-Semantic`, downstream clustering and triage rely strictly on $p_{\text{log}}(\mathbf{x}_i)$ and semantic embeddings**, decoupling document selection from `lex_score`, Bradford `pure_venue_flag`, and RRF ranks (which are logged solely for diagnostic ablation).

### 3.5. Phase 3: Intrinsic-Dimension Manifold, Leiden Partitioning, and Cluster Canary Triage

Direct dimensionality reduction from $\mathbb{R}^{1024} \to \mathbb{R}^2$ distorts neighborhoods due to distance concentration and *hubness* (Radovanović, Nanopoulos, & Ivanović, 2010). We estimate effective manifold dimensionality $d_{\text{ID}}$ on unique L2-normalized vectors (subsampled to $\le 15\,000$) using **TwoNN** (Facco et al., 2017) with $10\%$ upper truncation and **MLE** $p_{95}$ (Levina & Bickel, 2004), clipped to $[8, 32]$:

$$\hat{d}_{\text{TwoNN}} = \frac{\sum_{i=1}^{c} x_i y_i}{\sum_{i=1}^{c} x_i^2}, \qquad x_i = \ln \mu_{(i)}, \quad y_i = -\ln\left(1 - \frac{i}{N+1}\right), \quad \mu_i = \frac{r_{i,2}}{r_{i,1}}$$

Hierarchical **UMAP** (McInnes, Healy, & Melville, 2018) projects $\mathbb{R}^D \xrightarrow{\text{cosine}, \delta_{\min}=0} \mathbb{R}^{d_{\text{ID}}} \xrightarrow{\text{Euclidean}, \delta_{\min}=0.12} \mathbb{R}^2$. Over $\mathbb{R}^{d_{\text{ID}}}$, a symmetric $k$-NN graph ($k_{\text{graph}} = 30$) with adaptive Gaussian weights $w_{ij} = \exp(-\|\mathbf{u}_i - \mathbf{u}_j\|_2^2 / 2\sigma^2)$ is partitioned using **Leiden** (Traag, Waltman, & van Eck, 2019) over $\gamma \in \{0.6, 0.8, 1.0, 1.2, 1.5\}$ minimizing seed conditional entropy plus micro-fragmentation penalty ($\lambda_{\text{frag}} = 0.15$, $m_{\min} = 20$), guaranteeing **0% orphan nodes**.

To eliminate heuristic `V1–V2` zone rules without evaluating hundreds of thousands of candidates individually via LLM, **`V3-Semantic` introduces Cluster Canary Triage**:
1. From each Leiden cluster $C_c$, $k_c = \min(6, |C_c|)$ random documents are sampled uniformly and evaluated by the configured LLM (`cache_canary_leiden.jsonl`), yielding empirical cluster positive rate $\hat{r}_c \in [0, 1]$.
2. Under the standard **`fast_gate`** policy, every document $i \in C_c$ is routed to three zones:
   - **`GREEN_ZONE` (direct core inclusion):** $\hat{r}_c \ge 0.80$.
   - **`RED_ZONE` (direct noise exclusion):** $(\hat{r}_c = 0.0 \land p_{\text{log}, i} < 0.50)$ or $(\hat{r}_c < 0.33 \land p_{\text{log}, i} < 0.12)$.
   - **`GRAY_ZONE` (ambiguous/mixed clusters):** all remaining items, forwarded to Phase 4.

### 3.6. Phase 4: Contextualized Frontier Judging and 1-Hop Citation Snowballing

Pending documents in `GRAY_ZONE` (reusing all canary decisions cached in Phase 3) undergo ternary classification (`INCLUDE_CORE`, `INCLUDE_PERIPHERY`, `EXCLUDE`) via **LLM-as-a-Judge** (Zheng et al., 2023) using recursive batch splitting ($5 \to 2 \to 1$) and `top3_green_neighbors` semantic context for abstract-less works. When reference links are available from ClickHouse (`rag.works_flat`, zero JOINs), non-excluded candidates outside `GREEN_ZONE` satisfying bidirectional 1-hop link density $L_{\text{green}}(d) \ge \ell_{\min}$ ($\ell_{\min}=2$) and $m(\mathbf{x}_d) \ge \tau_{\text{cite}}$ ($\tau_{\text{cite}}=0.05$) are rescued into `EXTENDED_INTERDISCIPLINARY` (Zitt & Bassecoulard, 2006; Glänzel & Thijs, 2011, 2017). Agreement against human or cross-model calibration sets is tracked via Cohen's $\kappa$ (Cohen, 1960).

### 3.7. Phase 5: Canonical Purification and Unbiased Horvitz–Thompson Evaluation

Retracted works, editorial paratexts, and conference proceedings are segregated (`corpus_conferences.parquet`), missing languages and domains are deterministically imputed (`0` blind domains), and the citable corpus (`corpus.parquet`) is stratified into `STRICT_CORE` and `EXTENDED_INTERDISCIPLINARY`. External accuracy is estimated over disjoint stratified pools without circularity using the **Horvitz–Thompson estimator** (Horvitz & Thompson, 1952) with inverse inclusion weights $w_h = N_h / n_h$ and 500–1,000-replicate stratified bootstrap 95% confidence intervals (Efron, 1979):

$$\widehat{\text{Prec}}_{\text{HT}} = \frac{\sum_{i \in s} w_i y_i \hat{y}_i}{\sum_{i \in s} w_i \hat{y}_i}, \qquad \widehat{\text{Rec}}_{\text{HT}} = \frac{\sum_{i \in s} w_i y_i \hat{y}_i}{\sum_{i \in s} w_i y_i}, \qquad \widehat{F}_{1,\text{HT}} = \frac{2\,\widehat{\text{Prec}}_{\text{HT}}\,\widehat{\text{Rec}}_{\text{HT}}}{\widehat{\text{Prec}}_{\text{HT}} + \widehat{\text{Rec}}_{\text{HT}}}$$

Field-level differences across paired methods are tested via two-sided **Wilcoxon signed-rank tests** (Wilcoxon, 1945) treating fields ($N_{\text{fields}} = 8$) as the statistical unit of inference.

---

## 4. Experimental Evaluation and Results

> **Status Note:** All 2,800 `GT-3` pool annotations, `GT_ALL` completeness audits, cross-judge (`gpt-oss-120b` vs. `Gemini 4 Hydrogen High` vs. `OpenJEV`) calibrations, `SPECTER2` linear vs. non-linear ablations, `NO_ABSTRACT` enrichment experiments, and **all 8 `V3-Semantic` field benchmarks (`1A`–`4B`)** are finalized below. Only the external 100-document clinical Pulmonology expert audit (`1A`) remains marked as a placeholder pending specialist return.

### 4.1. Benchmark Design (`snapshot_mx` & `GT-3`)

We evaluate on a national Mexican bibliographic snapshot containing **1,204,033 unique works (1980–2025)** ($23.3\%$ lacking abstracts), spanning **eight target fields across four broad domains**:
- **Health Sciences:** `1A` Pulmonology and Respiratory Diseases; `1B` Cardiology and Cardiovascular Surgery.
- **Life Sciences:** `2A` Ecology, Biodiversity and Conservation; `2B` Microbial Biotechnology and Enzymes.
- **Physical Sciences & Engineering:** `3A` Materials Science, Membranes and Catalysis; `3B` Atmospheric Sciences and Air Quality.
- **Social Sciences & Humanities:** `4A` Education and Educational Policy; `4B` Latin American History and Social Studies.

To overcome the known incompleteness of journal- and institution-proxy ground truths (`GT-1`: 16–37 specialist journals per field; `GT-2`: 1–2 national research institutes per field; `GT_ALL = GT-1 \cup GT-2`), we construct **`GT-3`**: a blind, post-stratified TREC-style pooled benchmark of **$N = 2,800$ documents** ($350$ per field) sampled across consensus, method-disagreement (`D_ONLY`, `ABC_ONLY`), and borderline (`NO_ABSTRACT` / non-English) strata, adjudicated blindly under strictly neutral domain rubrics using `gpt-oss-120b` (`0.0%` fallback rate, $10.75\text{ docs/s}$) with exact post-stratified disjoint Horvitz–Thompson weights $w_{\text{post}}$.

### 4.2. Empirical Audit of Proxy Ground Truth (`GT_ALL`)

Evaluating `GT-1`, `GT-2`, and `GT_ALL` directly against `GT-3` reveals why conventional bibliometric proxy benchmarks underestimate recall and penalize high-coverage methods:

| Field | Est. Pool Size (`GT3_ALL`) | `GT_ALL` Precision | `GT_ALL` Recall | **True Field Share Missed by `GT_ALL`** |
|---|---:|---:|---:|---:|
| `1A` Pulmonology | 19,437 | 0.7445 | 0.3613 | **63.87%** |
| `1B` Cardiology | 16,544 | 0.9868 | 0.5666 | **43.34%** |
| `2A` Ecology & Biodiversity | 80,353 | 0.8306 | 0.2786 | **72.14%** |
| `2B` Microbial Biotechnology | 18,656 | 0.7354 | 0.1822 | **81.78%** |
| `3A` Materials, Membranes & Catalysis | 64,604 | 0.8866 | 0.2480 | **75.20%** |
| `3B` Atmospheric Sciences | 10,727 | 0.8831 | 0.1313 | **86.87%** |
| `4A` Education & Policy | 50,640 | 0.9592 | 0.1429 | **85.71%** |
| `4B` Latin American History | 70,578 | 0.9941 | 0.1808 | **81.92%** |

While `GT_ALL` exhibits high precision (`0.735–0.994`), it omits **43.3% to 86.9%** of relevant works in the pooled universe, explaining why uncalibrated evaluations against `GT_ALL` previously compressed F1 scores across all methods around `~0.20`.

### 4.3. Evolution from `V1` to `V3-Semantic + Canaries` (`GT-3` Horvitz–Thompson)

Diagnostic tracing across `V1` intermediate artifacts exposed two structural bottlenecks: (1) classical `GREEN_ZONE` rules admitted unverified noise clusters in `1A` (precision $0.407$) and `2B` (precision $0.301$); and (2) rigid RRF / `RED_ZONE` thresholds discarded valid Phase 1 harvests without LLM review in `2A` ($62.9\%$ recall lost, discarded precision $0.510$), `3A` ($74.5\%$ lost, discarded precision $0.627$), and `4B` ($78.1\%$ lost). Additionally, `V1` collapsed in `4B` during `Step5` ($F_1 = 0.0378$).

Removing classical/lexical/Bradford filtering from Phases 2–3 and introducing **Cluster Canary triage (`Canary_Fast_Gate`)** yields major gains across finalized fields:

| Field | `V1` (`D_Step6`) HT $F_1$ | `C4_SPECTER2_cls_N100` HT $F_1$ | Best Classical (`A2`/`B1`/`B3`) HT $F_1$ | **`V3-Semantic` (`D_V3_Full`) HT $F_1$** | `V3` Prec / Rec |
|---|---:|---:|---:|---:|---|
| **`1A` Pulmonology** | 0.4907 | **0.6491** | 0.4338 (`B3`) | **0.6382** *(Core: 0.6437)* | 0.700 / 0.587 |
| **`1B` Cardiology** | 0.7260 | 0.7450 | 0.7407 (`B1`) | **0.8049** *(**#1**)* | 0.953 / 0.697 |
| **`2A` Ecology** | 0.4575 | 0.5122 | 0.7139 (`B1`) | **0.8385** *(**#1**)* | 0.891 / 0.792 |
| **`2B` Biotechnology** | 0.4513 | 0.5193 | 0.2604 (`B3`) | **0.8432** *(**#1**)* | 0.868 / 0.819 |
| **`3A` Materials** | 0.3650 | 0.6104 | 0.7899 (`B1`) | **0.8453** *(**#1**)* | 0.845 / 0.846 |
| **`3B` Atmospheric** | 0.3254 | 0.4090 | 0.4007 (`B3`) | **0.5977** *(**#1**)* | 0.747 / 0.498 |
| **`4A` Education** | 0.1854 | 0.2485 | **0.6704** (`B3`) | **0.6532** | 0.972 / 0.492 |
| **`4B` History** | 0.1055 | 0.5439 | 0.3561 (`A2`) | **0.6118** *(Core: 0.6159, **#1**)* | 0.492 / 0.809 |
| **8-Field Mean** | **0.3883** | **0.5297** | — | **0.7291** *(Median: 0.7290)* | **0.808 / 0.692** |

Across all eight fields, paired two-sided Wilcoxon signed-rank tests confirm statistically significant superiority of `D_V3_Semantic_Full` over `SPECTER2` and all classical and `V1` baselines:

| Method | Fields | Mean HT Prec | Mean HT Rec | **Mean HT $F_1$** | Median HT $F_1$ | Wilcoxon $p$ (vs. `V3 Full`) |
|---|---:|---:|---:|---:|---:|---:|
| **`D_V3_Semantic_Full`** | 8 | 0.8084 | 0.6924 | **0.7291** | **0.7290** | — |
| **`D_V3_Semantic_StrictCore`** | 8 | **0.8373** | 0.6506 | 0.7061 | 0.7203 | 0.1094 |
| `C4_SPECTER2_cls_N100` | 8 | 0.7899 | 0.4395 | 0.5297 | 0.5316 | **0.0156** |
| `B1_Zitt_Bassecoulard` | 8 | 0.4147 | **0.8421** | 0.4640 | 0.4397 | **0.0078** |
| `A2_Boolean_EN_ES` | 8 | 0.4104 | 0.8141 | 0.4527 | 0.4264 | **0.0078** |
| `B3_OpenAlex_Topics_Core` | 8 | 0.7802 | 0.3140 | 0.4231 | 0.4173 | **0.0156** |
| `D_Step6_Full_Pipeline` (`V1`) | 8 | 0.5797 | 0.4284 | 0.3883 | 0.4082 | **0.0078** |
| `D_Step5_UMAP_Leiden_NoLLM` (`V1`) | 8 | 0.5453 | 0.3755 | 0.3374 | 0.3239 | **0.0078** |

### 4.4. Completed Ablation and Sensitivity Analyses

1. **Hybrid (`RRF`) vs. Pure Semantic (`V3-Semantic`) and Cluster Canaries (`2B`, `3A`, `4B`):**
   - *LLM-free comparison (zero judge-model circularity):* Pure semantic `V3_Semantic_NoLLM_ClusterOrP65` achieved mean HT $F_1 = 0.5172$ across `{2B, 3A, 4B}`, nearly doubling `V1` No-LLM (`0.2640`) and outperforming `V3_Hybrid_NoLLM_ClusterGate` (`0.4701`)—most notably in History `4B` (`0.5541` vs. `0.0378`).
   - *Canary efficiency:* Across `{2B, 3A, 4B}` ($7,205$ out-of-sample canary calls), `Canary_Fast_Gate` reduced total LLM calls by **$64.9\%$** relative to broad per-document evaluation while achieving mean HT $F_1 = 0.7879$ (`Canary_Balanced`: $-44.8\%$ calls, HT $F_1 = 0.8064$).
2. **Cross-Judge Validation (`gpt-oss-120b` vs. Independent `Gemini 4 Hydrogen High` & `OpenJEV 27B`):**
   - On `GT-3 1A` ($n = 350$), blind **Gemini 4 Hydrogen (High)** and `gpt-oss-120b` achieved **$92.3\%$ binary agreement ($\kappa = 0.7898$)**—rising to **$94.3\%$ ($\kappa = 0.8502$)** on abstract-less records ($n = 87$). Using Gemini as an independent ground truth confirmed `V3-Semantic`'s $+21.2$-point jump over `V1` (`0.6235` StrictCore / `0.6077` Full vs. `0.4117`).
   - On `{2B, 3A, 4B}` ($n = 1,050$), local `openjev` (27B Q4_K_M) via single-token `logprobs` (`enable_thinking=False`, $2.32\text{ docs/s}$) reached $\kappa = 0.8322$ against `gpt-oss-120b` under Leave-One-Field-Out threshold calibration ($P(A)+P(B) > 0.95$).
3. **Linear vs. Non-Linear Classifiers on Frozen `SPECTER2` (`8` Fields):**
   - Across all 8 fields (`N=100` and `N=500` seeds), non-linear heads (`SVM-RBF` $F_1 = 0.4356$, $p = 0.0156$; `HistGB` $0.3422$, $p = 0.0391$; `MLP-128` $0.4876$) degraded relative to balanced `LogisticRegression` (`0.5200` / ref `0.5297`), confirming high-dimensional overfitting ($p = 768 \gg n$). Conversely, linear concatenation of `SPECTER2_cls + Qwen3` (`CAT_SP2_QW_LogReg_N100`) improved mean HT $F_1$ to **`0.5553`** (notably `+19.8` pts in `2A`).
4. **Enrichment Sensitivity on Abstract-Less Works (`1A`, $n = 87$):**
   - Incorporating `top_3` OpenAlex topic names and ClickHouse-retrieved `top_6` reference titles (ranked by title similarity and in-corpus specificity / citations) boosted Phase 2 `Qwen3` classifier ranking by **`+16.3` to `+18.5` PR-AUC points** (`0.4620` $\to$ `0.6245` vs. Gemini; `0.4748` $\to$ `0.6600` vs. `120B`) and improved `OpenJEV` judging ($\kappa: 0.8850 \to 0.9126$, $F_1: 0.9167 \to 0.9362$), whereas `gpt-oss-120b` was already near ceiling ($\kappa = 0.8502$).
5. **Targeted Clinical Expert Audit (`1A` Pulmonology, $n = 100$):**
   - *[RESULTS_PLACEHOLDER: Paired McNemar test (`V3-Semantic` vs. `C4_SPECTER2_cls_N100`), human–`120B` / human–`Gemini` $\kappa$, and intra/inter-annotator reliability over the blind 100-document discrepancy sample pending specialist return.]*

---

## 5. Discussion, Limitations, and Epistemic Scope

Three structural boundaries govern the valid interpretation of corpora delineated by this methodology:

1. **Instrumental coverage ceiling:** No post-ingestion filter can recover works absent from every queried database (unindexed grey literature, pre-1990 regional print journals without DOIs). Moreover, although `V3` eliminates downstream reliance on abstracts via semantic clusters and neighbor context, ultra-minimal records lacking abstracts, DOIs, and indexed references remain bounded by title specificity.
2. **Compound-topic sensitivity in automated prompt synthesis:** Automated Phase 0 rubric generation must enforce union semantics ($A \lor B$) for multi-subfield queries; failure to do so caused large recall drops in `3A` (`0.2753` $\to$ `0.8453`) and `2B` (`0.4915` $\to$ `0.8432`) prior to fixing the union constraint.
3. **Conditional scope of Horvitz–Thompson recall:** $\widehat{\text{Rec}}_{\text{HT}}$ is unbiased conditional on the union of baseline and pipeline candidates ($\mathcal{U}_{\text{pool}}$), quantifying boundary routing accuracy rather than unharvested external literature; hence high-recall multi-source acquisition in Phases 0–1 remains essential.

---

## 6. Reproducibility and Software Availability

All scripts (`00_build_strategy.py` through `05_audit_and_canonicalize.py`), configuration schemas, PRISMA-S/GLOBAL manifests, and environment templates (`.env`-driven LLM and embedding endpoints) are maintained in `sos-mcp-services` (`.agents/skills/hybrid-field-delineation/`). Benchmark replication data and evaluation scripts are archived in `experimentos_estrategia_busqueda`.

---

## References (OpenAlex-Verified)

- Bradford, S. C. (1976). CLASSIC PAPER: Sources of Information on Specific Subjects. *Collection Management*, 1(3–4), 95–104. DOI: `https://doi.org/10.1300/j105v01n03_06`. OpenAlex: `https://openalex.org/W2112571068`.
- Brookes, B. C. (1985). "Sources of information on specific subjects" by S.C. Bradford. *Journal of Information Science*, 10(4), 173–175. DOI: `https://doi.org/10.1177/016555158501000406`. OpenAlex: `https://openalex.org/W1969949383`.
- Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D., & Liu, Z. (2024). M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. *Findings of the Association for Computational Linguistics: ACL*. DOI: `https://doi.org/10.18653/v1/2024.findings-acl.137`. OpenAlex: `https://openalex.org/W4402670856`.
- Cohan, A., Feldman, S., Beltagy, I., Downey, D., & Weld, D. S. (2020). SPECTER: Document-level Representation Learning using Citation-informed Transformers. *Proceedings of ACL 2020*. DOI: `https://doi.org/10.18653/v1/2020.acl-main.207`. OpenAlex: `https://openalex.org/W3016913119`.
- Cohen, J. (1960). A Coefficient of Agreement for Nominal Scales. *Educational and Psychological Measurement*, 20(1), 37–46. DOI: `https://doi.org/10.1177/001316446002000104`. OpenAlex: `https://openalex.org/W2053154970`.
- Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal rank fusion outperforms condorcet and individual rank learning methods. *Proceedings of SIGIR 2009*. DOI: `https://doi.org/10.1145/1571941.1572114`. OpenAlex: `https://openalex.org/W2148972377`.
- Cover, T. M., & Hart, P. E. (1967). Nearest neighbor pattern classification. *IEEE Transactions on Information Theory*, 13(1), 21–27. DOI: `https://doi.org/10.1109/tit.1967.1053964`. OpenAlex: `https://openalex.org/W2122111042`.
- Cox, D. R. (1958). The Regression Analysis of Binary Sequences. *Journal of the Royal Statistical Society: Series B (Methodological)*, 20(2), 215–232. DOI: `https://doi.org/10.1111/j.2517-6161.1958.tb00292.x`. OpenAlex: `https://openalex.org/W2903950532`.
- Efron, B. (1979). Bootstrap Methods: Another Look at the Jackknife. *The Annals of Statistics*, 7(1), 1–26. DOI: `https://doi.org/10.1214/aos/1176344552`. OpenAlex: `https://openalex.org/W2117897510`.
- Facco, E., D’Errico, M. N., Rodríguez, Á., & Laio, A. (2017). Estimating the intrinsic dimension of datasets by a minimal neighborhood information. *Scientific Reports*, 7, 12140. DOI: `https://doi.org/10.1038/s41598-017-11873-y`. OpenAlex: `https://openalex.org/W2754478492`.
- Fellegi, I. P., & Sunter, A. B. (1969). A Theory for Record Linkage. *Journal of the American Statistical Association*, 64(328), 1183–1210. DOI: `https://doi.org/10.1080/01621459.1969.10501049`. OpenAlex: `https://openalex.org/W2073471108`.
- Glänzel, W., & Thijs, B. (2011). Using ‘core documents’ for detecting and labelling new emerging topics. *Scientometrics*, 91(2), 399–416. DOI: `https://doi.org/10.1007/s11192-011-0591-7`. OpenAlex: `https://openalex.org/W1981340255`.
- Glänzel, W., & Thijs, B. (2017). Using hybrid methods and ‘core documents’ for the representation of clusters and topics: the astronomy dataset. *Scientometrics*, 111(2), 1071–1087. DOI: `https://doi.org/10.1007/s11192-017-2301-6`. OpenAlex: `https://openalex.org/W2595052243`.
- Guo, Y., Huang, L., & Porter, A. L. (2010). The research profiling method applied to nano-enhanced, thin-film solar cells. *R&D Management*, 40(2), 195–208. DOI: `https://doi.org/10.1111/j.1467-9310.2010.00600.x`. OpenAlex: `https://openalex.org/W2028802751`.
- Hicks, D. M., Wouters, P. F., Waltman, L., de Rijcke, S., & Ràfols, I. (2015). Bibliometrics: The Leiden Manifesto for research metrics. *Nature*, 520(7548), 429–431. DOI: `https://doi.org/10.1038/520429a`. OpenAlex: `https://openalex.org/W2068452509`.
- Horvitz, D. G., & Thompson, D. J. (1952). A Generalization of Sampling Without Replacement From a Finite Universe. *Journal of the American Statistical Association*, 47(260), 663–685. DOI: `https://doi.org/10.1080/01621459.1952.10483446`. OpenAlex: `https://openalex.org/W4233471163`.
- Huang, C., Notten, A., & Rasters, N. (2010). Nanoscience and technology publications and patents: a review of social science studies and search strategies. *The Journal of Technology Transfer*, 36(2), 145–172. DOI: `https://doi.org/10.1007/s10961-009-9149-8`. OpenAlex: `https://openalex.org/W2094898550`.
- Huang, Y., Schuehle, J., Porter, A. L., & Youtie, J. (2015). A systematic method to create search strategies for emerging technologies based on the Web of Science: illustrated for ‘Big Data’. *Scientometrics*, 105(3), 2005–2022. DOI: `https://doi.org/10.1007/s11192-015-1638-y`. OpenAlex: `https://openalex.org/W916305875`.
- Kinney, R., Anastasiades, C., Authur, R., Beltagy, I., Bragg, J., et al. (2023). The Semantic Scholar Open Data Platform. *arXiv*. DOI: `https://doi.org/10.48550/arxiv.2301.10140`. OpenAlex: `https://openalex.org/W4318146754`.
- Levina, E., & Bickel, P. J. (2004). Maximum Likelihood Estimation of Intrinsic Dimension. *Advances in Neural Information Processing Systems (NeurIPS)*. OpenAlex: `https://openalex.org/W2157169955`.
- McInnes, L., Healy, J., & Melville, J. (2018). UMAP: Uniform Manifold Approximation and Projection for Dimension Reduction. *arXiv*. DOI: `https://doi.org/10.48550/arxiv.1802.03426`. OpenAlex: `https://openalex.org/W2786672974`.
- Mongeon, P., & Paul-Hus, A. (2015). The journal coverage of Web of Science and Scopus: a comparative analysis. *Scientometrics*, 106(1), 213–228. DOI: `https://doi.org/10.1007/s11192-015-1765-5`. OpenAlex: `https://openalex.org/W1767272795`.
- Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' Words: Lexical Feature Selection and Evaluation for Identifying the Content of Political Conflict. *Political Analysis*, 16(4), 372–403. DOI: `https://doi.org/10.1093/pan/mpn018`. OpenAlex: `https://openalex.org/W2038411619`.
- Ng, J. Y., Solmi, M., Ebrahimzadeh, S., Chen, C., Moher, D., Haustein, S., & Sabé, M. (2023). Guidance List for repOrting Bibliometric AnaLyses (GLOBAL). *OSF Preprints*. DOI: `https://doi.org/10.17605/osf.io/mtxbf`. OpenAlex: `https://openalex.org/W6906336540`.
- Ng, J. Y., Liu, H., Masood, M., Syed, N., Zubashev, D., et al. (2026). Guidance List for repOrting Bibliometric AnaLyses (GLOBAL): A Reporting Guideline Informed by a Two-Round Modified Delphi Study. *arXiv*. DOI: `https://doi.org/10.48550/arxiv.2610.38748`. OpenAlex: `https://openalex.org/W7224917902`.
- Nussbaum, Z., Morris, J. X., Duderstadt, B., & Mulyar, A. (2025). Nomic Embed: Training a Reproducible Long Context Text Embedder. *Transactions on Machine Learning Research*. DOI: `https://doi.org/10.48550/arxiv.2402.01613`. OpenAlex: `https://openalex.org/W4391556800`.
- Page, M. J., McKenzie, J. E., Bossuyt, P. M., Boutron, I., Hoffmann, T., et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. *BMJ*, 372, n71. DOI: `https://doi.org/10.1136/bmj.n71`. OpenAlex: `https://openalex.org/W3118615836`.
- Perianes-Rodríguez, A., Waltman, L., & van Eck, N. J. (2016). Constructing bibliometric networks: A comparison between full and fractional counting. *Journal of Informetrics*, 10(4), 1178–1195. DOI: `https://doi.org/10.1016/j.joi.2016.10.006`. OpenAlex: `https://openalex.org/W2486654687`.
- Priem, J. R., Piwowar, H., & Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. *arXiv*. DOI: `https://doi.org/10.48550/arxiv.2205.01833`. OpenAlex: `https://openalex.org/W4229010617`.
- Radovanović, M., Nanopoulos, A., & Ivanović, M. (2010). Hubs in Space: Popular Nearest Neighbors in High-Dimensional Data. *Journal of Machine Learning Research*, 11, 2487–2531. DOI: `https://doi.org/10.5555/1756006.1953015`. OpenAlex: `https://openalex.org/W2157133710`.
- Rethlefsen, M. L., Kirtley, S., Waffenschmidt, S., Ayala, A. P., Moher, D., et al. (2021). PRISMA-S: an extension to the PRISMA Statement for Reporting Literature Searches in Systematic Reviews. *Systematic Reviews*, 10, 39. DOI: `https://doi.org/10.1186/s13643-020-01542-z`. OpenAlex: `https://openalex.org/W3123497531`.
- Robertson, S. E., & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. DOI: `https://doi.org/10.1561/1500000019`.
- Salton, G., & Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing & Management*, 24(5), 513–523. DOI: `https://doi.org/10.1016/0306-4573(88)90021-0`. OpenAlex: `https://openalex.org/W1978394996`.
- Sayers, E. W., Beck, J. D., Bolton, E., Brister, J. R., Chan, J., et al. (2023). Database resources of the National Center for Biotechnology Information. *Nucleic Acids Research*, 52(D1), D33–D43. DOI: `https://doi.org/10.1093/nar/gkad1044`. OpenAlex: `https://openalex.org/W4388928506`.
- Singh, A., D’Arcy, M., Cohan, A., Downey, D., & Feldman, S. (2023). SciRepEval: A Multi-Format Benchmark for Scientific Document Representations. *Proceedings of EMNLP 2023*. DOI: `https://doi.org/10.18653/v1/2023.emnlp-main.338`. OpenAlex: `https://openalex.org/W4389524502`.
- Tarjan, R. E. (1975). Efficiency of a Good But Not Linear Set Union Algorithm. *Journal of the ACM*, 22(2), 215–225. DOI: `https://doi.org/10.1145/321879.321884`. OpenAlex: `https://openalex.org/W32552433`.
- Traag, V. A., Waltman, L., & van Eck, N. J. (2019). From Louvain to Leiden: guaranteeing well-connected communities. *Scientific Reports*, 9, 5233. DOI: `https://doi.org/10.1038/s41598-019-41695-z`. OpenAlex: `https://openalex.org/W2897249806`.
- Visser, M. S., van Eck, N. J., & Waltman, L. (2021). Large-scale comparison of bibliographic data sources: Scopus, Web of Science, Dimensions, Crossref, and Microsoft Academic. *Quantitative Science Studies*, 2(1), 20–41. DOI: `https://doi.org/10.1162/qss_a_00112`. OpenAlex: `https://openalex.org/W3123554164`.
- Waltman, L., & van Eck, N. J. (2012). A new methodology for constructing a publication-level classification system of science. *Journal of the American Society for Information Science and Technology*, 63(12), 2378–2392. DOI: `https://doi.org/10.1002/asi.22748`.
- Wang, Q., & Waltman, L. (2016). Large-scale analysis of the accuracy of the journal classification systems of Web of Science and Scopus. *Journal of Informetrics*, 10(2), 347–364. DOI: `https://doi.org/10.1016/j.joi.2016.02.003`. OpenAlex: `https://openalex.org/W1934095247`.
- Wilcoxon, F. (1945). Individual Comparisons by Ranking Methods. *Biometrics Bulletin*, 1(6), 80–83. DOI: `https://doi.org/10.2307/3001968`.
- Zhang, Y., Li, M., Long, D., Zhang, X., Lin, H., et al. (2025). Qwen3 Embedding: Advancing Text Embedding and Reranking Through Foundation Models. *arXiv*. DOI: `https://doi.org/10.48550/arxiv.2506.05176`. OpenAlex: `https://openalex.org/W4417252869`.
- Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. *Advances in Neural Information Processing Systems (NeurIPS)*. DOI: `https://doi.org/10.52202/075280-2020`. OpenAlex: `https://openalex.org/W7133239970`.
- Zitt, M., & Bassecoulard, E. (2006). Delineating complex scientific fields by an hybrid lexical-citation method: An application to nanosciences. *Information Processing & Management*, 42(6), 1513–1531. DOI: `https://doi.org/10.1016/j.ipm.2006.03.016`. OpenAlex: `https://openalex.org/W2054602743`.
- Zitt, M., & Bassecoulard, E. (2008). Challenges for scientometric indicators: data demining, knowledge-flow measurements and diversity issues. *Ethics in Science and Environmental Politics*, 8(1), 49–60. DOI: `https://doi.org/10.3354/esep00092`. OpenAlex: `https://openalex.org/W2138828952`.
- Zitt, M., Lelu, A., Cadot, M., & Cabanac, G. (2019). Bibliometric Delineation of Scientific Fields. In *Springer Handbook of Science and Technology Indicators* (pp. 25–68). DOI: `https://doi.org/10.1007/978-3-030-02511-3_2`. OpenAlex: `https://openalex.org/W2903823384`.

