# Hybrid Field Delineation — Methodology, Canonical Bridge & Budget Design

## 1. Seven-Stage Architecture (Modes A / B)

1. **Phase 0 (`00_build_strategy.py`):** Captures the user topic (`--topic-en`, `--topic-es`) together with the explicit **Analytical Intent** (`--intent {comprehensive_mapping, disciplinary_evaluation, public_policy, tech_foresight}` + `--intent-notes`), decomposes discovery facets calibrated to that objective, queries OpenAlex `/topics` and Bradford `/sources` without `domain_name` cutoffs, pulls MeSH descriptors when `is_biomedical: true`, performs bilingual differential Pearl Growing (`Log-Odds` Dirichlet), enforces short-acronym proximity rules ($\le 3$ characters $\rightarrow$ `COUPLE_PROXIMITY`) and wildcard safety ($\ge 4$ stem chars), and compiles synchronized queries for **OpenAlex Web UI (manual 1-click links)**, **OpenAlex REST API (`cursor=*`)**, **PubMed**, **Scopus**, **Web of Science**, and optional **ClickHouse SQL (`ZERO JOINs`)**.
2. **Phase 1 (`01_ingest_enrich.py`):** Harvests and normalizes multi-database clean-room inputs (`WoS`, `Scopus`, `PubMed`, `OpenAlex API/manual/snapshot`), applies geographic anti-false-positive disambiguation (when a country filter is configured), recovers missing abstracts via an **Open-Source Recovery Cascade** (Semantic Scholar Graph Batch API `400 DOIs/POST` + Europe PMC/OpenAlex DOI fallback), computes `1024d` (or local `sentence-transformers`) semantic embeddings with SHA-1 caching, and runs **4-level hybrid deduplication** (`DOI -> PMID -> Title+Year -> Bilingual Semantic Cosine >= 0.95`).
3. **Phase 2 (`02_seeds_rrf.py`):** Co-constructs stratified positive (`S+`) and hard-negative (`S-`) seed pools (`Variante B`), runs 5-fold OOF calibration (`PR-AUC`, `ROC-AUC`, `FPR@Rec90`, `Abstract vs. No-Abstract Gap`), computes out-of-fold `logreg_prob` and damped contrastive $k$-NN `margin_score` (excluding self-similarity for anchors), and logs `RRF(k=60)` diagnostics.
4. **Phase 3 (`03_manifold_leiden.py`):** Selects intrinsic dimension `d_ID` via truncated `TwoNN` (logging Levina-Bickel `MLE_p95` as upper diagnostic), projects hierarchical `UMAP(d_ID -> 2D)`, optimizes multi-gamma `Leiden` (`RBConfigurationVertexPartition` Modularity, `0%` orphans), and runs **`V3-Semantic` Cluster Canary Triage (`fast_gate` + `logreg_prob >= 0.20` safety floor + adaptive $k_c \in [6, 12]$)** with clean offline `ClusterOrP65` fallback (`--triage-mode classic_hybrid` remains optional legacy).
5. **Phase 4 (`04_judge_snowball.py`):** Evaluates `GRAY ZONE` works (`--max-llm-docs 250000` default, reusing Phase 3 canary decisions) via configured OpenAI-compatible LLM (`--judge-mode local_llm`, default) or Host-Agent (`--judge-mode agent`) under the declared **Analytical Intent** (`JUDGE_RUBRIC.txt`), enriched with Top-3 Green Zone semantic neighbors in $\mathbb{R}^D$, checks Cohen's $\kappa$, and applies 1-hop citation snowballing ($L_{\text{green}} \ge 2$ bidirectional Green links + `margin_score >= 0.05`).
6. **Phase 5 (`05_audit_and_canonicalize.py`):** Separates conference proceedings/abstracts (`./corpus_conferences.parquet`), removes retracted/paratext records, infers missing `language` and scientific `domain` deterministically (`0` blind domains), generates stratified Horvitz-Thompson blind audit packages (`n=360` + `auditoria_ciega_instrucciones.md` documenting the analytical intent for blind human reviewers), and exports canonical **`./corpus.parquet`** matching `shared/canonical_schema.py` (`CANONICAL_COLUMNS`) plus provenance layers (`final_corpus_layer`).

## 2. Canonical Bridge (`./corpus.parquet`)

Downstream skills in `sos-mcp-services` (`tlachia-metrics-engine`, `bibliometric-network-analyst`, `topics-research-fronts-intelligence`, `classical-bibliometrics-laws`, `open-access-monitor`, `sdg-impact-intelligence`, `som-*`) read `./corpus.parquet` expecting the 27 columns defined in `shared/canonical_schema.py`:

| Canonical Column | Populated From Delineation Corpus | Notes |
|---|---|---|
| `id` | `oa_id` (or `work_uid` fallback) | Normalized `W...` or UID |
| `doi`, `pmid`, `pmcid` | `doi_norm`, `pmid_norm`, `pmcid` | Normalized identifiers |
| `title`, `abstract` | `title`, `abstract_final` | Post open-cascade recovery |
| `publication_year` | `publication_year` (`Int64`) | Year filter applied |
| `journal_name` | `source_venue` | Source / journal display name |
| `cited_by_count`, `fwci`, `is_oa`, `oa_status`, `apc_paid_usd` | Respective numeric/bool fields | Type-cast to canonical pandas dtypes |
| `author_names`, `countries`, `keywords`, `topics`, `references` | Parsed lists (`list[str]`) | Converted from delimited strings/arrays |
| `source_harvester` | `sources_list` | e.g., `oa_cleanroom_api|pubmed_broad|wos_cleanroom` |
| *Extra Audit Columns* | `final_corpus_layer`, `zona_triaje`, `margin_score`, `rrf_score`, `domain`, `field`, `subfield`, `language`, `doc_type_norm` | Preserved for stratified filtering downstream |
