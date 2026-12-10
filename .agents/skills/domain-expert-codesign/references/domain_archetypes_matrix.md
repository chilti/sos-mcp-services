# Parametric Domain Archetypes Matrix (`domain-expert-codesign`)

To preserve **100% disciplinary generality** across `sos-mcp-services` while delivering deep, domain-credible interpretation in any field, every project maps onto one of **five parametric macro-archetypes** (customizable inside `./domain_context.yaml`).

---

## 1. Comparative Operational Rules by Macro-Archetype

| Dimension | `clinical_biomedical` (e.g., Pulmonology, Oncology) | `engineering_strategic_tech` (e.g., Semiconductors, AI, Energy) | `natural_physical_sciences` (e.g., Polaritons, HEP, Chemistry) | `environmental_territory_agro` (e.g., Climate, Water, Agroecology) | `social_humanities_governance` (e.g., Economics, Education, Law) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Conference Proceedings** | **Separate** meeting abstracts/proceedings into `corpus_conferences.parquet` to avoid diluting peer-reviewed clinical metrics. | **Retain** peer-reviewed flagship proceedings (IEEE, SPIE, ACM, USENIX) inside citable core; report journal vs. conference balance. | Separate meeting abstracts; **retain preprints** (arXiv) deduplicated against final journal versions. | Separate short abstracts; retain peer-reviewed proceedings and technical syntheses where relevant. | Separate short abstracts; **retain books and peer-reviewed book chapters** alongside journal articles. |
| **National / Regional Venues** | Audit coverage gap of national clinical/Diamond OA journals (SciELO, PubMed, Latindex) omitted by single WoS categories. | Track IEEE/SPIE societies, specialized engineering letters, and patent-citing applied venues. | Track flagship international society journals (APS, ACS, RSC, IOP) vs. commercial OA megajournals. | Track regional environmental/agricultural journals, technical bulletins, and multilingual circulation. | Audit SciELO, Redalyc, Latindex 2.0, DOAJ Diamond OA, and institutional university presses. |
| **Internal Evidence / Method Stratification** | **Clinical Evidence Pyramid** (Practice Guidelines, Meta-analyses, RCTs, Observational Cohorts, Case Reports via PubMed/MeSH). | **Technological Approach / TRL Proxy** (Theory & TCAD/DFT Simulation, Materials Characterization, Device Prototyping, Systems/Packaging). | **Epistemic Mode** (Analytical Theory, Computational Modeling, Benchtop Experiment, Mega-Facility Experiment). | **Scale of Analysis** (Plot/Lab Experiment, Watershed/Ecosystem Fieldwork, Remote Sensing/Modeling, Policy Design). | **Methodological Paradigm** (Econometric/Quantitative, Qualitative/Case Study, Comparative/Historical/Doctrinal). |
| **Consortium & Industry Lens** | Distinguish pharma-sponsored multicenter clinical trials (patient recruitment) from investigator-initiated regional cohorts. | Distinguish foundry/corporate R&D partnerships, patent citations, and international cleanroom access from academic-only labs. | Distinguish *Big Science* facility consortia (`>=25` or `>=50` authors: CERN, telescopes, synchrotrons) from endogenous theory/lab teams. | Distinguish global monitoring networks (IPCC/GBD/Fluxnet) from locally led territorial interventions. | Distinguish multilateral policy consortia (World Bank, UN, OECD) from endogenous national scholarship. |
| **External Real-World Benchmark** | National disease burden (**mortality, DALYs**, hospital morbidity) and local clinical guideline sovereignty. | **Value-chain stages** (design/fabless, wafer fab, ATP/packaging), **patent citations**, industrial relocation (*nearshoring*). | Installed **experimental infrastructure**, national lab capacity, and graduate training pipelines. | **Territorial vulnerability** (water stress, deforestation, emissions, crop yields) and SDG co-benefits. | **Socioeconomic/educational/legal indicators**, public policy reforms, and public-sphere uptake. |
| **Historical Periodization Anchor** | Shifts in disease epidemiology, diagnostic/therapeutic breakthroughs (biologics, immunotherapy), and health crises (COVID-19). | Technological nodes/waves (thin films $\to$ MEMS/optoelectronics $\to$ wide-bandgap GaN/SiC, chiplets, supply-chain geopolitics). | Theoretical predictions $\to$ first experimental observation $\to$ room-temperature/device regimes (e.g., *Polaritons*). | International treaties (Kyoto, Paris, Agenda 2030), extreme climate events, and national regulatory shifts. | Constitutional/institutional reforms, economic cycles, and disciplinary paradigm turns. |

---

## 2. Six Reusable Domain-Enrichment Modules (Applicable to Any Field)

When domain specialists participate in the team (or during Stage II Curation), offer these **six high-leverage enrichments** translated into the active archetype's vocabulary:

1. **Module A — Science vs. Real-World Sector Mismatch (*External Grounding*):**
   Cross detected thematic clusters against external sector indicators (e.g., *Disease Burden vs. Publications* in medicine; *Value-Chain Stage Demand vs. Academic Output* in semiconductors; *Territorial Vulnerability vs. Research Volume* in environment).
2. **Module B — Expert-Anchored Historical Periodization (3–4 Eras):**
   Pair statistical structural breaks (Chow tests, logistic inflection $\tau$, PathSOM regime shifts) with substantive milestones identified by domain specialists (creation of flagship institutes, new instrumentation, regulatory shifts, technological generations).
3. **Module C — Distinctive National/Local Subfields & Identity Niches:**
   Beyond generic global taxonomies, isolate research lines born from specific national conditions (e.g., *high-altitude physiology* or *biomass-smoke COPD* in Mexican pulmonology; *MEMS sensors, power electronics, or IC verification* in Mexican semiconductors; *endemic ecosystems* in environmental science).
4. **Module D — Qualitative Anatomy of Large Consortia & Industry Linkage:**
   Inspect high-author or industry-coauthored papers (`>=25` authors or InCites `% Industry`) with domain specialists to classify whether local institutions act as protocol co-designers, specialized measurement/modeling partners, or peripheral data/sample contributors.
5. **Module E — Subnational Territorial Equity & Institutional Brokerage:**
   Map geographic concentration across states/regions alongside network *bridging* nodes that connect domestic practitioner/teaching institutions (e.g., public hospital networks or state polytechnics) with global frontier hubs.
6. **Module F — 2 to 3 Embedded Specialist Vignettes (*Domain Case Boxes*):**
   Short qualitative synthesis boxes authored with the domain specialists explaining: (i) an exemplary case of **endogenous national excellence** (high impact + high local corresponding authorship), (ii) a **critical blind spot or post-shock displacement**, and (iii) an **actionable roadmap** for national societies, journals, R&D consortia, or funding agencies.
