#!/usr/bin/env python3
"""CLI for transversal Domain-Expert Co-Design (`domain-expert-codesign`).

Manages `./domain_context.yaml` in any scientometric workspace (`./`) and exports
data-grounded Markdown guides for the 3 Expert-in-the-Loop Checkpoints without
hardcoding discipline-specific assumptions into core analytical engines.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None


ARCHETYPES: dict[str, dict[str, str]] = {
    "clinical_biomedical": {
        "label_es": "Biomédico y Clínico (Salud / Especialidades Médicas)",
        "label_en": "Clinical & Biomedical Sciences",
        "proceedings_policy": "separate_from_citable_core",
        "books_chapters_policy": "include_if_peer_reviewed",
        "patent_linkage_priority": "medium",
        "evidence_or_method_axis": "Clinical Evidence Pyramid (Guidelines, Meta-analyses, RCTs, Observational, Case Reports via PubMed/MeSH)",
        "consortium_industry_lens": "Multicenter clinical trials (pharma-sponsored recruitment vs. investigator-initiated clinical cohorts)",
        "external_benchmark_default": "National disease burden (mortality, DALYs, hospital morbidity) & local clinical guideline sovereignty",
        "outlet_examples_domain": "Specialty flagship journals (e.g., Archivos de Bronconeumología, Gaceta Médica de México, Respiratory Medicine)",
        "outlet_examples_policy": "The Lancet Regional Health – Americas, Salud Pública de México, BMJ Global Health",
    },
    "engineering_strategic_tech": {
        "label_es": "Ingeniería y Tecnologías Estratégicas (Semiconductores, IA, Energía)",
        "label_en": "Engineering & Strategic Technologies (Semiconductors, AI, Energy)",
        "proceedings_policy": "retain_flagship_peer_reviewed_proceedings_ieee_spie_acm",
        "books_chapters_policy": "optional_secondary",
        "patent_linkage_priority": "high",
        "evidence_or_method_axis": "Technological Maturity & Approach (Theory/TCAD-DFT Simulation, Materials Characterization, Device Prototyping, Systems/Packaging)",
        "consortium_industry_lens": "Foundry/corporate R&D co-authorship, patent citations, and international cleanroom/facility access vs. domestic academic labs",
        "external_benchmark_default": "Industrial value-chain stages (IC design/fabless, wafer fabrication, ATP/packaging), patent linkage & supply-chain demand",
        "outlet_examples_domain": "IEEE/ACM Transactions, specialized engineering reviews, Applied Physics / Materials flagships",
        "outlet_examples_policy": "Research Policy, Technovation, Technology in Society, Energy Policy",
    },
    "natural_physical_sciences": {
        "label_es": "Ciencias Naturales, Físicas y Químicas",
        "label_en": "Natural, Physical & Chemical Sciences",
        "proceedings_policy": "separate_abstracts_retain_deduplicated_preprints",
        "books_chapters_policy": "optional_secondary",
        "patent_linkage_priority": "medium",
        "evidence_or_method_axis": "Epistemic Mode (Analytical Theory, Computational Modeling, Benchtop Experiment, Mega-Facility Experiment)",
        "consortium_industry_lens": "Big Science experimental consortia (>=25/>=50 authors: accelerators, telescopes, synchrotrons) vs. endogenous theory/lab groups",
        "external_benchmark_default": "Installed experimental infrastructure, national laboratory capacity & advanced human-capital training",
        "outlet_examples_domain": "Society review & flagship journals (APS, ACS, RSC, IOP, Physics Reports)",
        "outlet_examples_policy": "Research Evaluation, Science and Public Policy",
    },
    "environmental_territory_agro": {
        "label_es": "Ciencias Ambientales, Territorio, Agua y Agroecología",
        "label_en": "Environmental, Territorial, Water & Agricultural Sciences",
        "proceedings_policy": "separate_short_abstracts_retain_full_papers",
        "books_chapters_policy": "include_technical_and_book_chapters",
        "patent_linkage_priority": "low",
        "evidence_or_method_axis": "Spatial & Intervention Scale (Lab/Plot, Watershed/Ecosystem Fieldwork, Remote Sensing/Modeling, Participatory/Policy)",
        "consortium_industry_lens": "Global monitoring networks (IPCC, Fluxnet, biodiversity consortia) vs. locally led territorial & community studies",
        "external_benchmark_default": "Territorial vulnerability indicators (water stress, emissions, biodiversity, crop yields) & SDG co-benefits",
        "outlet_examples_domain": "Environmental Science & Policy, Regional Environmental Change, Agricultural Systems",
        "outlet_examples_policy": "World Development, Sustainability Science, Land Use Policy",
    },
    "social_humanities_governance": {
        "label_es": "Ciencias Sociales, Economía, Educación y Humanidades",
        "label_en": "Social Sciences, Economics, Education & Humanities",
        "proceedings_policy": "separate_abstracts",
        "books_chapters_policy": "retain_books_and_book_chapters_as_core",
        "patent_linkage_priority": "low",
        "evidence_or_method_axis": "Methodological Paradigm (Econometric/Quantitative, Qualitative/Ethnographic, Comparative/Historical/Doctrinal)",
        "consortium_industry_lens": "Multilateral policy consortia (UN, OECD, World Bank) vs. endogenous national & regional Diamond OA scholarship",
        "external_benchmark_default": "Socioeconomic/educational/institutional indicators, legislative reforms & multilingual national circulation",
        "outlet_examples_domain": "Disciplinary & Ibero-American SciELO/Redalyc/JCR flagship journals and university monographs",
        "outlet_examples_policy": "Higher Education, Research Policy, Governance, Public Administration Review",
    },
}


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else {}
    return json.loads(text)


def _dump_yaml(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if yaml is not None:
        text = yaml.safe_dump(
            data,
            allow_unicode=True,
            sort_keys=False,
            default_flow_style=False,
            width=100,
        )
    else:
        text = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(text, encoding="utf-8")


def _detect_workspace_signals(workdir: Path) -> dict[str, Any]:
    """Inspect existing workspace files (`./`) without mutating anything."""
    signals: dict[str, Any] = {
        "delineation_config": None,
        "corpus_path": None,
        "corpus_rows": None,
        "pct_ge25": None,
        "top_fronts": [],
    }
    delin_path = workdir / "delineation_config.yaml"
    if delin_path.exists():
        signals["delineation_config"] = _load_yaml(delin_path)

    # Locate primary parquet corpus if present
    candidate_parquets = [
        workdir / "corpus.parquet",
        *sorted(workdir.glob("**/corpus_v3_full*.parquet")),
        *sorted(workdir.glob("**/corpus_cleaned*.parquet")),
    ]
    for pq in candidate_parquets:
        if pq.exists():
            signals["corpus_path"] = str(pq.relative_to(workdir))
            try:
                import pandas as pd  # type: ignore

                df = pd.read_parquet(pq)
                signals["corpus_rows"] = int(len(df))
                for col in ("author_count_final", "author_count", "n_authors"):
                    if col in df.columns:
                        ge25 = int((df[col].fillna(0) >= 25).sum())
                        signals["pct_ge25"] = round(100.0 * ge25 / max(len(df), 1), 2)
                        break
            except Exception:
                pass
            break

    # Locate detected research fronts CSV if present
    front_csvs = [
        *sorted(workdir.glob("**/fronts_stratification*.csv")),
        *sorted(workdir.glob("**/fronts_summary*.csv")),
    ]
    for fc in front_csvs:
        if fc.exists():
            try:
                import pandas as pd  # type: ignore

                fdf = pd.read_csv(fc).head(12)
                signals["fronts_csv"] = str(fc.relative_to(workdir))
                signals["top_fronts"] = fdf.to_dict(orient="records")
            except Exception:
                pass
            break

    return signals


def cmd_init(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    ctx_path = workdir / "domain_context.yaml"
    if ctx_path.exists() and not args.overwrite:
        print(f"EXISTS: {ctx_path} already exists (pass --overwrite to replace).")
        return 0

    signals = _detect_workspace_signals(workdir)
    dcfg = signals.get("delineation_config") or {}
    dom_block = dcfg.get("domain", {}) if isinstance(dcfg, dict) else {}
    scope_block = dcfg.get("scope", {}) if isinstance(dcfg, dict) else {}

    archetype_id = args.archetype
    if not archetype_id:
        is_bio = dom_block.get("is_biomedical", False)
        archetype_id = "clinical_biomedical" if is_bio else "engineering_strategic_tech"
    arch = ARCHETYPES[archetype_id]

    topic_en = args.topic_en or dom_block.get("seed_topic_en", "") or "Studied Domain"
    topic_es = args.topic_es or dom_block.get("seed_topic_es", "") or topic_en
    geo_scope = args.geo_scope or scope_block.get("geo_country_code", "") or "GLOBAL"
    year_start = int(args.year_start or scope_block.get("year_start", 1980))
    year_end = int(args.year_end or scope_block.get("year_end", 2025))

    data: dict[str, Any] = {
        "project": {
            "topic_en": topic_en,
            "topic_es": topic_es,
            "geo_scope": geo_scope,
            "year_start": year_start,
            "year_end": year_end,
            "analytical_intent": args.intent or "comprehensive_mapping",
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        },
        "team_profile": {
            "has_domain_experts": args.has_experts.lower() in ("true", "1", "yes", "si", "sí"),
            "expert_disciplines": args.expert_profile or "",
            "expert_roles": [
                "search_and_boundary_validation",
                "front_labeling_and_historical_periodization",
                "substantive_interpretation_and_coauthorship",
            ],
        },
        "domain_archetype": {
            "id": archetype_id,
            "proceedings_policy": arch["proceedings_policy"],
            "books_chapters_policy": arch["books_chapters_policy"],
            "patent_linkage_priority": arch["patent_linkage_priority"],
            "evidence_or_method_axis": arch["evidence_or_method_axis"],
            "consortium_industry_lens": arch["consortium_industry_lens"],
            "external_benchmark_default": arch["external_benchmark_default"],
        },
        "editorial_strategy": {
            "reporting_mode": args.reporting_mode,
            "target_journals_primary": [],
            "target_journals_secondary": [],
        },
        "domain_grounding": {
            "external_benchmark": args.external_benchmark or arch["external_benchmark_default"],
            "local_subfields_and_niches": [],
            "key_domain_venues_to_verify": [],
            "historical_eras": [],
            "renamed_fronts": {},
            "blind_spots_flagged_by_experts": [],
            "expert_vignettes": [],
            "notes": [],
        },
        "checkpoints": {
            "checkpoint_1_delineation": "pending",
            "checkpoint_2_fronts_history": "pending",
            "checkpoint_3_editorial_options": "pending",
        },
    }

    _dump_yaml(data, ctx_path)
    print(f"CREATED: {ctx_path} (archetype={archetype_id}, has_experts={data['team_profile']['has_domain_experts']})")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    ctx_path = workdir / "domain_context.yaml"
    if not ctx_path.exists():
        print(f"ERROR: {ctx_path} not found. Run `init` first.", file=sys.stderr)
        return 1

    data = _load_yaml(ctx_path)
    if args.reporting_mode:
        data.setdefault("editorial_strategy", {})["reporting_mode"] = args.reporting_mode
    if args.external_benchmark:
        data.setdefault("domain_grounding", {})["external_benchmark"] = args.external_benchmark
    if args.has_experts:
        data.setdefault("team_profile", {})["has_domain_experts"] = args.has_experts.lower() in (
            "true",
            "1",
            "yes",
            "si",
            "sí",
        )
    if args.expert_profile:
        data.setdefault("team_profile", {})["expert_disciplines"] = args.expert_profile

    dg = data.setdefault("domain_grounding", {})
    for niche in args.add_niche or []:
        if niche not in dg.setdefault("local_subfields_and_niches", []):
            dg["local_subfields_and_niches"].append(niche)
    for era in args.add_era or []:
        if era not in dg.setdefault("historical_eras", []):
            dg["historical_eras"].append(era)
    for venue in args.add_venue or []:
        if venue not in dg.setdefault("key_domain_venues_to_verify", []):
            dg["key_domain_venues_to_verify"].append(venue)
    for vignette in args.add_vignette or []:
        if vignette not in dg.setdefault("expert_vignettes", []):
            dg["expert_vignettes"].append(vignette)
    for note in args.add_note or []:
        dg.setdefault("notes", []).append(note)
    if args.mark_checkpoint:
        cp_key = f"checkpoint_{args.mark_checkpoint}"
        data.setdefault("checkpoints", {})[cp_key] = "completed"

    data.setdefault("project", {})["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    _dump_yaml(data, ctx_path)
    print(f"UPDATED: {ctx_path}")
    return 0


def cmd_export_checkpoint(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    ctx_path = workdir / "domain_context.yaml"
    if not ctx_path.exists():
        print(f"ERROR: {ctx_path} not found. Run `init` first.", file=sys.stderr)
        return 1

    ctx = _load_yaml(ctx_path)
    signals = _detect_workspace_signals(workdir)
    proj = ctx.get("project", {})
    arch_id = ctx.get("domain_archetype", {}).get("id", "clinical_biomedical")
    arch = ARCHETYPES.get(arch_id, ARCHETYPES["clinical_biomedical"])
    team = ctx.get("team_profile", {})
    dg = ctx.get("domain_grounding", {})
    es = args.lang.lower().startswith("es")

    topic = proj.get("topic_es" if es else "topic_en") or proj.get("topic_en", "Domain")
    period = f"{proj.get('year_start', '')}–{proj.get('year_end', '')}"
    geo = proj.get("geo_scope", "GLOBAL")
    out_dir = Path(args.out_dir).resolve() if args.out_dir else (workdir / "reports")
    out_dir.mkdir(parents=True, exist_ok=True)

    corpus_line = (
        f"`{signals['corpus_path']}` (`N = {signals['corpus_rows']:,}`"
        + (f", `>=25 aut. = {signals['pct_ge25']}%`" if signals.get("pct_ge25") is not None else "")
        + ")"
        if signals.get("corpus_rows") is not None
        else ("Pendiente de cosecha (`./corpus.parquet`)" if es else "Pending harvest (`./corpus.parquet`)")
    )

    if args.stage == "1_delineation":
        fname = "guia_especialistas_etapa1_delimitacion.md" if es else "expert_checkpoint_1_delineation.md"
        if es:
            md = f"""# Guía de Co-Diseño con Especialistas — Checkpoint 1: Delimitación y Canales ({topic})

- **Ámbito y periodo:** `{geo}` ({period}) | **Intención analítica:** `{proj.get('analytical_intent', '')}`
- **Arquetipo disciplinar activo:** `{arch_id}` — *{arch['label_es']}*
- **Especialistas en el equipo:** `{team.get('has_domain_experts')}` ({team.get('expert_disciplines') or 'por especificar'})
- **Estado del corpus en workspace:** {corpus_line}

## 1. Reglas paramétricas sugeridas para este dominio
- **Tratamiento de memorias de congreso (*proceedings*):** `{arch['proceedings_policy']}`
- **Libros y capítulos:** `{arch['books_chapters_policy']}`
- **Prioridad de cruce con patentes:** `{arch['patent_linkage_priority']}`
- **Eje interno de clasificación de evidencia/métodos:** {arch['evidence_or_method_axis']}

## 2. Preguntas clave para validar con los especialistas del área
1. **Frontera temática y falsos positivos:** ¿Qué términos ambiguos suelen contaminar las búsquedas en *{topic}* y qué áreas interdisciplinarias de frontera **sí** deben conservarse?
2. **Canales de publicación propios del campo:** ¿Qué revistas nacionales/regionales (Acceso Abierto Diamante) o congresos insignia (p. ej. IEEE/SPIE o sociedades nacionales) debemos verificar para asegurar 100% de cobertura?
3. **Líneas o nichos con identidad local propia:** ¿Qué subáreas emblemáticas desarrolladas en `{geo}` podrían quedar ocultas bajo categorías internacionales genéricas?
4. **Artículos semilla (*Golden Standard*):** Indiquen 3 a 5 trabajos canónicos indiscutibles producidos por la comunidad estudiada para auditar su recuperación.
"""
        else:
            md = f"""# Domain-Specialist Co-Design Guide — Checkpoint 1: Field Delineation ({topic})

- **Geography & Period:** `{geo}` ({period}) | **Analytical Intent:** `{proj.get('analytical_intent', '')}`
- **Active Macro-Archetype:** `{arch_id}` — *{arch['label_en']}*
- **Domain Specialists on Team:** `{team.get('has_domain_experts')}` ({team.get('expert_disciplines') or 'unspecified'})
- **Workspace Corpus Status:** {corpus_line}

## 1. Parametric Rules Activated for This Domain
- **Conference Proceedings Policy:** `{arch['proceedings_policy']}`
- **Books & Book Chapters Policy:** `{arch['books_chapters_policy']}`
- **Patent Linkage Priority:** `{arch['patent_linkage_priority']}`
- **Internal Evidence / Method Axis:** {arch['evidence_or_method_axis']}

## 2. Four Questions for Domain Specialists
1. **Thematic Boundary & Polysemy:** Which ambiguous terms contaminate searches in *{topic}*, and which interdisciplinary intersections must be retained?
2. **Flagship & Local Venues:** Which national/regional Diamond OA journals or flagship conferences must be verified for 100% recall?
3. **Distinctive Local Subfields:** Which subfields or local schools in `{geo}` require explicit tracking beyond generic global taxonomies?
4. **Canonical Seed Papers:** Name 3–5 landmark papers from the studied community to audit seed recall.
"""

    elif args.stage == "2_fronts_history":
        fname = "guia_especialistas_etapa2_frentes_historia.md" if es else "expert_checkpoint_2_fronts_history.md"
        fronts_rows = signals.get("top_fronts") or []
        fronts_md = ""
        if fronts_rows:
            cols = list(fronts_rows[0].keys())[:6]
            header = "| " + " | ".join(cols) + " |"
            sep = "| " + " | ".join(["---"] * len(cols)) + " |"
            body = "\n".join(
                "| " + " | ".join(str(r.get(c, ""))[:48] for c in cols) + " |" for r in fronts_rows[:10]
            )
            fronts_md = f"\nSource: `{signals.get('fronts_csv')}`\n\n{header}\n{sep}\n{body}\n"
        else:
            fronts_md = (
                "\n*(Aún no se detecta tabla `fronts_*.csv` en el workspace; ejecutar detección de frentes antes de la reunión o poblar con los clústeres preliminares).* \n"
                if es
                else "\n*(No `fronts_*.csv` detected yet in workspace; run front detection first or populate preliminary clusters).* \n"
            )

        if es:
            md = f"""# Guía de Co-Diseño con Especialistas — Checkpoint 2: Lectura de Frentes, Hitos y Consorcios ({topic})

- **Corpus analizado:** {corpus_line} | **Periodo:** {period} (`{geo}`)
- **Lente sobre consorcios e industria:** {arch['consortium_industry_lens']}

## 1. Frentes de investigación detectados algorítmicamente (muestra principal)
{fronts_md}
## 2. Cuatro aportes solicitados a los especialistas del área
1. **Renombramiento conceptual experto:** ¿Cómo nombrarían estos frentes en la terminología técnica/clínica exacta de la especialidad?
2. **Periodización histórica (3 a 4 etapas):** Al observar la evolución `{period}` y sus puntos de quiebre estadísticos, ¿qué 3 o 4 eras históricas e hitos reales (fundación de grupos/institutos, nuevas tecnologías/terapias, reformas o crisis como COVID-19/relocalización industrial) explican los cambios?
3. **Puntos ciegos (*Blind Spots*):** ¿Qué problemas urgentes del área en `{geo}` aparecen subrepresentados o perdieron cuota recientemente?
4. **Anatomía real de los consorcios e industria:** En los artículos multi-institucionales grandes (`>=25` autores o coautoría industrial), ¿cuál suele ser el rol sustantivo de los grupos locales (codiseño intelectual, caracterización/modelado especializado o aportación de muestras/pacientes)?
"""
        else:
            md = f"""# Domain-Specialist Co-Design Guide — Checkpoint 2: Research Fronts, Eras & Consortia ({topic})

- **Analyzed Corpus:** {corpus_line} | **Period:** {period} (`{geo}`)
- **Consortium & Industry Lens:** {arch['consortium_industry_lens']}

## 1. Algorithmically Detected Research Fronts (Top Sample)
{fronts_md}
## 2. Four Inputs Requested from Domain Specialists
1. **Expert Terminology:** How should these algorithmic clusters be named in authentic disciplinary language?
2. **Historical Periodization (3–4 Eras):** Which 3–4 historical stages and real-world milestones explain the quantitative inflections across `{period}`?
3. **Blind Spots:** Which urgent real-world problems in `{geo}` appear underrepresented or recently displaced?
4. **Role Inside Large Consortia & Industry Papers:** In large multi-author or corporate-linked papers, when do local teams co-lead design versus contribute recruitment/testing?
"""

    else:  # 3_editorial_options
        fname = (
            "guia_especialistas_etapa3_estrategia_editorial.md"
            if es
            else "expert_checkpoint_3_editorial_options.md"
        )
        ext_bench = dg.get("external_benchmark") or arch["external_benchmark_default"]
        if es:
            md = f"""# Guía de Co-Diseño con Especialistas — Checkpoint 3: Opciones de Publicación y Enriquecimiento ({topic})

- **Corpus verificado:** {corpus_line} | **Ámbito:** `{geo}` ({period})
- **Arquetipo:** `{arch_id}` (*{arch['label_es']}*)
- **Referente externo sugerido:** {ext_bench}

## 1. Cuatro rutas posibles para reportar la investigación

| Ruta editorial | Pregunta rectora | Revistas / destino objetivo | Papel de la cienciometría y modelos SoS |
| :--- | :--- | :--- | :--- |
| **1. Evolución histórica y sustantiva de la especialidad** | ¿Cómo se desarrolló *{topic}* en `{geo}` durante `{period}`, dónde hay excelencia endógena y hacia dónde va? | {arch['outlet_examples_domain']} | Las series longitudinales, frentes y trayectorias SOM sirven de columna vertebral cuantitativa narrada desde los hitos del dominio. |
| **2. Política sectorial y brecha ciencia–realidad** | ¿Se alinea la producción científica con las necesidades reales del sector ({ext_bench}) y quién lidera esa agenda? | {arch['outlet_examples_policy']} | Contrasta volumen/liderazgo por frente contra indicadores externos, flujos APC/financiamiento, industria y brechas estratégicas. |
| **3. Calidad de evidencia/métodos y redes institucionales** | ¿Qué nivel de evidencia o madurez técnica se produce ({arch['evidence_or_method_axis']}) y qué instituciones articulan redes puente? | Revistas de evaluación disciplinar, gestión tecnológica o academias nacionales | Destaca la estratificación metodológica interna, la brecha entre instituciones operativas y nodos puente, y alianzas accionables. |
| **4. *Science of Science* puro — o Estrategia Dual (2 papers)** | ¿Qué mecanismos explican la paradoja impacto–soberanía, el desacoplamiento de redes y el sesgo de bases de datos? | *Quantitative Science Studies*, *Scientometrics*, *Journal of Informetrics* (o **Paper 1 en Rutas 1–3 + Paper 2 en Ruta 4**) | Reserva para el paper SoS (o Material Suplementario) la econometría KOB, modularidad social vs. cognitiva, sesgo ROR/InCites y topología Big SOM/PathSOM. |

## 2. Seis enriquecimientos de alto valor con los especialistas (sobre el corpus ya construido)
1. **Contraste Ciencia vs. Realidad Externa:** cruzar los frentes detectados contra `{ext_bench}`.
2. **Periodización en 3–4 Eras Históricas:** anclar los quiebres estadísticos y trayectorias SOM en hitos técnicos/clínicos reales.
3. **Subáreas con Identidad Local Propia:** aislar nichos distintivos de `{geo}` ocultos en taxonomías globales.
4. **Tipología Cualitativa de Consorcios e Industria:** clasificar en una muestra experta el rol real de los grupos locales.
5. **Equidad Territorial Subnacional y Nodos Puente:** mapear concentración regional/estatal y alianzas entre instituciones operativas y centros puente.
6. **2 a 3 Recuadros de Caso (*Domain Vignettes*):** síntesis breves redactadas por los especialistas (un caso de excelencia endógena, un punto ciego urgente y una recomendación editorial/sectorial).
"""
        else:
            md = f"""# Domain-Specialist Co-Design Guide — Checkpoint 3: Editorial Routes & Enrichments ({topic})

- **Verified Corpus:** {corpus_line} | **Scope:** `{geo}` ({period})
- **Archetype:** `{arch_id}` (*{arch['label_en']}*)
- **Suggested External Benchmark:** {ext_bench}

## 1. Four Manuscript Framing Routes

| Framing Route | Core Question | Target Outlets | Role of Scientometrics / SoS |
| :--- | :--- | :--- | :--- |
| **1. Historical & Substantive Evolution of the Field** | How did *{topic}* evolve in `{geo}` across `{period}`, where did endogenous leadership emerge, and where is it heading? | {arch['outlet_examples_domain']} | Time series, fronts, and SOM trajectories act as quantitative backbone narrated via domain milestones. |
| **2. Sectoral Policy & Science–Reality Mismatch** | Does scholarly output match real sectoral priorities ({ext_bench}), and who leads or funds the agenda? | {arch['outlet_examples_policy']} | Contrasts thematic output against external sector indicators, OA/APC flows, industry ties, and strategic gaps. |
| **3. Methodological / Evidence Architecture & Brokerage** | What level of evidence/maturity ({arch['evidence_or_method_axis']}) is produced, and which institutions act as global brokers? | Domain evaluation, clinical epidemiology, R&D management, or national academy outlets | Foregrounds internal method hierarchy, operational vs. bridging institutions, and network alliances. |
| **4. Pure Science of Science — or Dual Two-Paper Strategy** | What mechanisms govern the impact–sovereignty paradox, social–cognitive decoupling, and database coverage bias? | *Quantitative Science Studies*, *Scientometrics*, *Journal of Informetrics* (or **Paper 1 [Routes 1–3] + Paper 2 [Route 4]**) | Places econometric decomposition, modularity decoupling, ROR/InCites bias, and Big SOM/PathSOM topology in a dedicated SoS paper. |

## 2. Six High-Value Domain Enrichments (Directly on Existing Workspace Corpus)
1. **Science vs. External Sector Reality Mismatch:** cross thematic clusters against `{ext_bench}`.
2. **Expert-Anchored Historical Periodization (3–4 Eras):** pair statistical breaks and SOM trajectories with real milestones.
3. **Distinctive Local Subfields & Niches:** isolate emblematic local research lines hidden by generic taxonomies.
4. **Qualitative Anatomy of Consortia & Industry Ties:** expert-classify local roles in large multi-author/corporate works.
5. **Subnational Territorial Equity & Institutional Brokerage:** map regional concentration and domestic-to-global broker alliances.
6. **2–3 Embedded Specialist Vignettes (*Case Boxes*):** concise expert boxes on endogenous excellence, desplazamientos/blind spots, and policy/editorial action.
"""

    out_path = out_dir / fname
    out_path.write_text(md, encoding="utf-8")
    ctx.setdefault("checkpoints", {})[f"checkpoint_{args.stage}"] = f"exported:{out_path.name}"
    _dump_yaml(ctx, ctx_path)
    print(f"EXPORTED_CHECKPOINT: {out_path}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    ctx_path = workdir / "domain_context.yaml"
    signals = _detect_workspace_signals(workdir)
    print(f"Workspace: {workdir}")
    print(f"domain_context.yaml exists: {ctx_path.exists()}")
    if ctx_path.exists():
        print(json.dumps(_load_yaml(ctx_path), ensure_ascii=False, indent=2))
    print("Detected workspace signals:", json.dumps({k: v for k, v in signals.items() if k != "top_fronts"}, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Domain-Expert Co-Design workspace CLI")
    sub = p.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize ./domain_context.yaml")
    p_init.add_argument("--workdir", default=".")
    p_init.add_argument("--topic-en", default="")
    p_init.add_argument("--topic-es", default="")
    p_init.add_argument("--geo-scope", default="")
    p_init.add_argument("--year-start", type=int, default=0)
    p_init.add_argument("--year-end", type=int, default=0)
    p_init.add_argument("--intent", default="comprehensive_mapping")
    p_init.add_argument("--archetype", choices=list(ARCHETYPES.keys()), default="")
    p_init.add_argument("--has-experts", default="false")
    p_init.add_argument("--expert-profile", default="")
    p_init.add_argument(
        "--reporting-mode",
        choices=[
            "undecided",
            "domain_specialty_journal",
            "sectoral_policy_outlet",
            "science_of_science",
            "dual_parallel_papers",
        ],
        default="undecided",
    )
    p_init.add_argument("--external-benchmark", default="")
    p_init.add_argument("--lang", default="es")
    p_init.add_argument("--overwrite", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_upd = sub.add_parser("update", help="Record specialist feedback into ./domain_context.yaml")
    p_upd.add_argument("--workdir", default=".")
    p_upd.add_argument("--reporting-mode", default="")
    p_upd.add_argument("--external-benchmark", default="")
    p_upd.add_argument("--has-experts", default="")
    p_upd.add_argument("--expert-profile", default="")
    p_upd.add_argument("--add-niche", action="append")
    p_upd.add_argument("--add-era", action="append")
    p_upd.add_argument("--add-venue", action="append")
    p_upd.add_argument("--add-vignette", action="append")
    p_upd.add_argument("--add-note", action="append")
    p_upd.add_argument(
        "--mark-checkpoint",
        choices=["1_delineation", "2_fronts_history", "3_editorial_options"],
        default="",
    )
    p_upd.set_defaults(func=cmd_update)

    p_exp = sub.add_parser("export-checkpoint", help="Export Markdown discussion guide for domain specialists")
    p_exp.add_argument("--workdir", default=".")
    p_exp.add_argument(
        "--stage",
        required=True,
        choices=["1_delineation", "2_fronts_history", "3_editorial_options"],
    )
    p_exp.add_argument("--lang", default="es")
    p_exp.add_argument("--out-dir", default="")
    p_exp.set_defaults(func=cmd_export_checkpoint)

    p_st = sub.add_parser("status", help="Inspect ./domain_context.yaml and workspace signals")
    p_st.add_argument("--workdir", default=".")
    p_st.set_defaults(func=cmd_status)
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
