#!/usr/bin/env python3
"""CLI for `research-onboarding-kit` (inspect -> build -> audit).

Distills any scientometric / Science of Science workspace into a multilingual
5-level Progressive Research Onboarding Kit with 100% relative paths, 2 universal
interactive Role Briefs (Domain Specialist & Data Scientist), and an offline HTML
Portal with Base64 figures and autosaved feedback export.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

from media_compilers import (  # noqa: E402
    audit_pptx_geometry,
    build_intro_pptx,
    build_role_brief_files,
    synthesize_dialogue_audio,
)
from portal_renderer import _rel_path_from_kit, build_offline_portal_html  # noqa: E402

FORBIDDEN_SUPERLATIVES = [
    r"\brevolucionari[oa]s?\b",
    r"\bsin precedentes\b",
    r"\bextraordinari[oa]s?\b",
    r"\bespectacular(?:es)?\b",
    r"\babrumador(?:a|es|as)?\b",
    r"\basombros[oa]s?\b",
    r"\birrefutables?\b",
    r"\bunprecedented\b",
    r"\brevolutionary\b",
    r"\bextraordinary\b",
    r"\bspectacular\b",
    r"\boverwhelming\b",
    r"\bastonishing\b",
]


def _write_json(data: Any, output_file: Path) -> None:
    try:
        output_file.parent.mkdir(parents=True, exist_ok=True)
        output_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Success! Data written to: {output_file}")
    except (OSError, TypeError) as exc:
        print(f"Error writing {output_file}: {exc}", file=sys.stderr)
        sys.exit(1)


def _is_excluded(rel_path: str, exclude_globs: list[str]) -> bool:
    norm = rel_path.replace("\\", "/")
    parts = norm.split("/")
    for pat in exclude_globs:
        if fnmatch.fnmatch(norm, pat) or any(fnmatch.fnmatch(p, pat) for p in parts):
            return True
    return False


def _load_domain_context(workdir: Path) -> dict[str, Any]:
    dc_path = workdir / "domain_context.yaml"
    if not dc_path.exists():
        return {}
    txt = dc_path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(txt)
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        # Lightweight key-value fallback when PyYAML is unavailable
        out: dict[str, Any] = {}
        for key in ("topic_en", "topic_es", "archetype", "reporting_mode", "external_benchmark", "target_venue"):
            m = re.search(rf"^\s*{key}\s*:\s*[\"']?([^\"'\n#]+)", txt, flags=re.MULTILINE)
            if m:
                out[key] = m.group(1).strip()
        return out


def _detect_som_warnings(png_paths: list[Path], workdir: Path) -> list[dict[str, str]]:
    warnings: list[dict[str, str]] = []
    for p in png_paths:
        name = p.name
        if "_clusters_" in name:
            comp_cand = p.with_name(name.replace("_clusters_", "_component_planes_"))
            if comp_cand.exists():
                try:
                    from PIL import Image

                    with Image.open(p) as im:
                        w, h = im.size
                    ratio = h / max(1, w)
                    if ratio < 0.56:
                        warnings.append({
                            "cluster_figure": os.path.relpath(p, workdir).replace("\\", "/"),
                            "component_planes_sibling": os.path.relpath(comp_cand, workdir).replace("\\", "/"),
                            "warning": (
                                f"Aspect ratio h/w={ratio:.2f} suggests this cluster map does NOT embed the bottom strip "
                                "of LabSOM component planes; compose clusters + bottom component planes or link both."
                            ),
                        })
                except Exception:
                    pass
    return warnings


def cmd_inspect(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    if not workdir.exists():
        print(f"Error: workdir does not exist: {workdir}", file=sys.stderr)
        return 1

    exclude_globs = [g.strip() for g in args.exclude_glob.split(",") if g.strip()] if args.exclude_glob else []
    default_ignores = {"00_Kit_Equipo", "00_Team_Onboarding_Kit", ".git", "__pycache__", "node_modules"}

    all_pngs: list[Path] = []
    all_tables: list[str] = []
    manuscript_candidates: list[str] = []
    supplement_candidates: list[str] = []
    checkpoint_guides: list[str] = []

    for p in sorted(workdir.rglob("*")):
        if not p.is_file():
            continue
        rel = os.path.relpath(p, workdir).replace("\\", "/")
        if any(part in default_ignores for part in rel.split("/")):
            continue
        if _is_excluded(rel, exclude_globs):
            continue
        suf = p.suffix.lower()
        low = p.name.lower()
        if suf == ".png":
            all_pngs.append(p)
        elif suf in (".csv", ".parquet", ".json"):
            if p.stat().st_size > 0:
                all_tables.append(rel)
        elif suf in (".md", ".pdf", ".docx"):
            if "checkpoint" in low or "guia_especialistas" in low:
                checkpoint_guides.append(rel)
            elif "suplement" in low or "supplement" in low:
                supplement_candidates.append(rel)
            elif any(tok in low for tok in ("manuscrit", "manuscript", "draft", "reporte_", "informe_", "estudio_", "policy_brief", "radar")):
                manuscript_candidates.append(rel)

    dc = _load_domain_context(workdir)
    state = "post_manuscript" if manuscript_candidates else "pre_manuscript"
    lang = args.lang.lower()
    is_es = lang.startswith("es")

    topic = dc.get("topic_es" if is_es else "topic_en") or dc.get("topic_en") or workdir.name
    archetype = dc.get("archetype") or "general_scientometrics"

    # Build skeleton chart slots up to --max-figures
    chart_slots = []
    for i, png in enumerate(all_pngs[: args.max_figures], 1):
        rel = os.path.relpath(png, workdir).replace("\\", "/")
        chart_slots.append({
            "id": f"fig{i}",
            "tab_label": f"{'Figura' if is_es else 'Figure'} {i}",
            "title": png.stem.replace("_", " "),
            "rel_path": rel,
            "step1_axes": "[Fill: what axes, colors, and panels display in plain language]",
            "step2_look": "[Fill: focal point and exact numbers verified in workspace CSVs]",
            "step3_meaning": "[Fill: why this matters for the team or decision makers]",
        })

    def _pick_ext(cands: list[str], ext: str) -> str:
        for c in cands:
            if c.lower().endswith(ext):
                return c
        return ""

    spec: dict[str, Any] = {
        "schema_version": "1.0",
        "project_title": str(topic),
        "project_subtitle": (
            "Kit progresivo en 5 niveles para revisión y co-diseño del equipo"
            if is_es
            else "5-Level Progressive Research Onboarding Kit for Team Review"
        ),
        "lang": args.lang,
        "state": state,
        "archetype": archetype,
        "exclude_globs": exclude_globs,
        "target_manuscript": {
            "title": str(topic),
            "venue": str(dc.get("target_venue") or dc.get("reporting_mode") or "Target Journal / Decision Body"),
            "pdf_rel": _pick_ext(manuscript_candidates, ".pdf"),
            "docx_rel": _pick_ext(manuscript_candidates, ".docx"),
            "supplement_rel": _pick_ext(supplement_candidates, ".pdf"),
        },
        "kpis": [
            {"value": str(len(all_pngs)), "label": "Figuras detectadas" if is_es else "Detected figures"},
            {"value": str(len(all_tables)), "label": "Tablas/matrices" if is_es else "Tables & matrices"},
            {"value": state, "label": "Estado del flujo" if is_es else "Workflow state"},
        ],
        "core_takeaways": [
            {
                "title": "1. [Fill Headline Takeaway]" if not is_es else "1. [Completar Hallazgo Central]",
                "summary": "[Summarize in 2 plain sentences grounded in verified workspace files.]",
            }
        ],
        "dialogue_turns": [
            {
                "speaker": "Especialista en el Dominio" if is_es else "Domain Specialist",
                "text": "[Opening turn introducing the substantive research question in plain language.]",
            },
            {
                "speaker": "Científico de Datos" if is_es else "Data Scientist",
                "text": "[Reply summarizing corpus cleanup, verified metrics, and core dilemma.]",
            },
        ],
        "slides": [
            {
                "tag": "Nivel 1 · Panorama" if is_es else "Level 1 · Overview",
                "title": "[Replace with declarative takeaway title]",
                "subtitle": "[Scope and triangulation]",
                "img_path": chart_slots[0]["rel_path"] if chart_slots else "",
                "bullets": [
                    {"lead": "Scope:", "text": "[Concise bullet <= 25 words]"},
                    {"lead": "Key result:", "text": "[Concise bullet <= 25 words]"},
                    {"lead": "Next step:", "text": "[Open your 2-page Role Brief]"},
                ],
                "notes": "Conversational speaker notes summarizing slide takeaways and source files.",
            }
        ],
        "roles": [
            {
                "slug": "Ficha_Especialista_en_el_Dominio" if is_es else "Brief_Domain_Specialist",
                "role_id": "domain_specialist",
                "button_label": "Especialista en el Dominio" if is_es else "Domain Specialist",
                "tagline": "Perspectiva sustantiva · Referente externo · Prioridades" if is_es else "Domain lens · External benchmark · Priorities",
                "title": "Ficha por Rol (2 Páginas): Especialista en el Dominio" if is_es else "2-Page Role Brief: Domain Specialist",
                "subtitle": "Interpretación sustantiva · Nivel 2" if is_es else "Substantive interpretation · Level 2",
                "lead": "[Translate key findings into substantive domain questions grounded in external benchmarks.]",
                "sections": [
                    {"heading": "1. [Section 1 Heading]", "bullets": ["**[Highlight 1]:** [Verified metric and meaning]"]},
                    {"heading": "2. [Section 2 Heading]", "bullets": ["**[Highlight 2]:** [Blind spot or endogenous pole]"]},
                ],
                "questions_title": "3. Preguntas clave para el Especialista en el Dominio" if is_es else "3. Key Questions for the Domain Specialist",
                "questions": [
                    "1. **Historical milestones:** [Confirm 3–4 historical periods]",
                    "2. **Blind spots:** [Explain high-burden / low-research gaps]",
                    "3. **Network translation:** [Evaluate operational linkage recommendations]",
                    "4. **Vignettes:** [Suggest 2–3 seminal papers or case boxes]",
                ],
                "links": manuscript_candidates[:2] or checkpoint_guides[:2] or all_tables[:2],
            },
            {
                "slug": "Ficha_Cientifico_de_Datos" if is_es else "Brief_Data_Scientist",
                "role_id": "data_scientist",
                "button_label": "Científico de Datos" if is_es else "Data Scientist",
                "tagline": "SoS · Big SOM · Redes · Triangulación" if is_es else "SoS · Big SOM · Networks · Triangulation",
                "title": "Ficha por Rol (2 Páginas): Científico de Datos" if is_es else "2-Page Role Brief: Data Scientist",
                "subtitle": "Modelado, SOM, redes y curaduría · Nivel 2" if is_es else "Modeling, SOM, networks & curation · Level 2",
                "lead": "[Synthesize data cleaning, SOM/network quality metrics, econometrics, and curation criteria.]",
                "sections": [
                    {"heading": "1. [Data Hygiene, SOM & Networks]", "bullets": ["**[Audit & SOM]:** [Verified QE/TE/Sil and Leiden metrics]"]},
                    {"heading": "2. [Econometrics & Cross-Database Validation]", "bullets": ["**[Robustness]:** [Verified sensitivity and venue/OA audit]"]},
                ],
                "questions_title": "3. Decisiones técnicas para el Científico de Datos" if is_es else "3. Technical Decisions for the Data Scientist",
                "questions": [
                    "1. **Main vs. Supplement split:** [Confirm figures retained vs. moved to Supplement]",
                    "2. **Terminology calibration:** [Check clarity for domain reviewers]",
                    "3. **External triangulation caveats:** [Confirm exact coverage limits]",
                    "4. **Follow-up methodological paper:** [Assess spin-off scope]",
                ],
                "links": all_tables[:2],
            },
        ],
        "charts": chart_slots,
        "notebooklm_docs": [
            {
                "filename": "01_Scope_and_Methods.md",
                "content": f"# 01. {topic}\n\n[Populate clean self-contained synthesis grounded in workspace files.]\n",
            }
        ],
        "notebooklm_questions": [
            {"role": "Especialista en el Dominio" if is_es else "Domain Specialist", "question": "[Seed prompt contrasting field output against external reality.]"},
            {"role": "Científico de Datos" if is_es else "Data Scientist", "question": "[Seed prompt explaining SOM clusters, component planes, and sensitivity.]"},
        ],
        "traceability_rows": [
            {"section": "Section 3.1 / Fig. 1", "claim": "[Key claim]", "source_files": all_tables[0] if all_tables else "./"},
        ],
        "open_decisions": [
            "Define authorship order, affiliations, and target journal / policy brief framing.",
            "Validate historical eras and domain blind spots before final compilation.",
        ],
        "iceberg_rows": [
            {
                "tier": "paper" if state == "post_manuscript" else "core_candidate",
                "title": c["title"],
                "desc": "Candidate core visual figure.",
                "path": c["rel_path"],
            }
            for c in chart_slots[:5]
        ],
        "_inspection_inventory": {
            "total_pngs_found": len(all_pngs),
            "all_pngs": [os.path.relpath(p, workdir).replace("\\", "/") for p in all_pngs[:40]],
            "manuscript_candidates": manuscript_candidates,
            "supplement_candidates": supplement_candidates,
            "checkpoint_guides": checkpoint_guides,
            "domain_context_detected": dc,
            "som_warnings": _detect_som_warnings(all_pngs, workdir),
        },
    }

    _write_json(spec, Path(args.output))
    return 0


def _check_text_hygiene(text: str) -> list[str]:
    hits = []
    for pat in FORBIDDEN_SUPERLATIVES:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            hits.append(m.group(0))
    return hits


def cmd_build(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).resolve()
    if not spec_path.exists():
        print(f"Error: spec file not found: {spec_path}", file=sys.stderr)
        return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    lang = args.lang or spec.get("lang") or "es"
    spec["lang"] = lang
    is_es = lang.lower().startswith("es")

    kit_dir = Path(args.outdir).resolve()
    workdir = Path(args.workdir).resolve() if args.workdir else kit_dir.parent.resolve()
    mode = args.mode

    n1_dir = kit_dir / ("01_Nivel1_Inicio_10min" if is_es else "01_Level1_QuickStart_10min")
    n2_dir = kit_dir / ("02_Nivel2_Fichas_por_Rol_15min" if is_es else "02_Level2_Role_Briefs_15min")
    n3_dir = kit_dir / ("03_Nivel3_Paquete_NotebookLM" if is_es else "03_Level3_NotebookLM_Pack")
    n45_dir = kit_dir / ("04_Nivel4y5_Coautoria_Iceberg" if is_es else "04_Level4and5_Coauthorship_Iceberg")
    for d in (kit_dir, n1_dir, n2_dir, n3_dir, n45_dir):
        d.mkdir(parents=True, exist_ok=True)

    portal_name = "Portal_Bienvenida_Equipo.html" if is_es else "Team_Onboarding_Portal.html"
    leeme_name = "LEEME_PRIMERO.md" if is_es else "READ_ME_FIRST.md"
    build_info: dict[str, Any] = {"mode": mode, "lang": lang, "state": spec.get("state", "post_manuscript"), "role_files": [], "audio": {}}

    # Level 1 script & audio & PPTX
    dlg_name = "Guion_Dialogo_5min.md" if is_es else "Dialogue_Script_5min.md"
    dlg_md = n1_dir / dlg_name
    turns = spec.get("dialogue_turns", [])
    dlg_lines = [
        f"# {'Diálogo Introductorio' if is_es else '5-Minute Conversational Overview'}: {spec.get('project_title', '')}",
        "",
        *[f"**{t['speaker']}:** {t['text']}\n" for t in turns],
    ]
    dlg_md.write_text("\n".join(dlg_lines), encoding="utf-8")
    build_info["dialogue_md_rel"] = os.path.relpath(dlg_md, kit_dir).replace("\\", "/")

    if mode == "full":
        wav_path = n1_dir / ("Audio_Resumen_5min.wav" if is_es else "Audio_Overview_5min.wav")
        mp3_path = n1_dir / ("Audio_Resumen_5min.mp3" if is_es else "Audio_Overview_5min.mp3")
        audio_res = synthesize_dialogue_audio(
            turns=turns,
            lang=lang,
            out_wav=wav_path,
            out_mp3=mp3_path,
            voice_a=args.voice_a,
            voice_b=args.voice_b,
            reuse_existing=args.reuse_audio,
        )
        build_info["audio"] = {
            "ok": audio_res["ok"],
            "engine": audio_res["engine"],
            "web_speech_lang": audio_res["web_speech_lang"],
            "seconds": audio_res["seconds"],
            "wav_rel": os.path.relpath(audio_res["wav"], kit_dir).replace("\\", "/") if audio_res.get("wav") else None,
            "mp3_rel": os.path.relpath(audio_res["mp3"], kit_dir).replace("\\", "/") if audio_res.get("mp3") else None,
        }

        pptx_path = n1_dir / ("Presentacion_Intro_8_Laminas.pptx" if is_es else "Intro_Deck_8_Slides.pptx")
        footer = f"{spec.get('project_title', '')} | {spec.get('target_manuscript', {}).get('venue', '')}"
        pptx_audit = build_intro_pptx(spec, workdir, pptx_path, footer_text=footer[:110], lang=lang)
        build_info["pptx_audit"] = pptx_audit
        if not pptx_audit.get("skipped"):
            build_info["pptx_rel"] = os.path.relpath(pptx_path, kit_dir).replace("\\", "/")

        # Level 2: strictly 2 universal roles
        roles = spec.get("roles", [])[:2]
        expected_stems = {r["slug"] for r in roles}
        for old_f in n2_dir.glob("*"):
            if old_f.is_file() and old_f.stem not in expected_stems and old_f.suffix in (".md", ".docx", ".pdf"):
                old_f.unlink()
        for r in roles:
            res_r = build_role_brief_files(r, n2_dir, lang=lang)
            build_info["role_files"].append(res_r)

        # Level 3: NotebookLM files
        nb_instr_name = "INSTRUCCIONES_Y_PREGUNTAS_SEMILLA.md" if is_es else "INSTRUCTIONS_AND_SEED_PROMPTS.md"
        nb_instr_path = n3_dir / nb_instr_name
        nb_lines = [
            f"# {'Paquete Curado para Google NotebookLM' if is_es else 'Curated NotebookLM Pack'}",
            "",
            f"{'Sube los archivos numerados de esta carpeta a' if is_es else 'Upload the numbered files from this folder to'} [https://notebooklm.google.com](https://notebooklm.google.com).",
            "",
            f"## {'Preguntas Semilla' if is_es else 'Seed Prompts'}",
            "",
        ]
        for idx, item in enumerate(spec.get("notebooklm_questions", []), 1):
            nb_lines.append(f"{idx}. **[{item['role']}]** *\"{item['question']}\"*")
        nb_instr_path.write_text("\n".join(nb_lines) + "\n", encoding="utf-8")
        build_info["nb_instructions_rel"] = os.path.relpath(nb_instr_path, kit_dir).replace("\\", "/")

        for doc_obj in spec.get("notebooklm_docs", []):
            (n3_dir / doc_obj["filename"]).write_text(doc_obj["content"], encoding="utf-8")
        build_info["notebooklm_docs_count"] = len(spec.get("notebooklm_docs", []))

        # Level 4 & 5 markdown guides
        g_name = "Guia_Coautoria_y_Trazabilidad.md" if is_es else "Coauthorship_Traceability_Guide.md"
        g_path = n45_dir / g_name
        trace_md = [
            f"# {'Guía de Co-Autoría / Encuadre' if is_es else 'Co-Authorship & Framing Guide'}",
            "",
            f"## {'Mapa de Trazabilidad' if is_es else 'Traceability Map'}",
            "",
            "| Section / Axis | Verified Claim | Source File(s) |",
            "| :--- | :--- | :--- |",
            *[f"| {r['section']} | {r['claim']} | {r['source_files']} |" for r in spec.get("traceability_rows", [])],
            "",
            f"## {'Decisiones Abiertas' if is_es else 'Open Decisions'}",
            "",
            *[f"1. {d}" for d in spec.get("open_decisions", [])],
            "",
        ]
        g_path.write_text("\n".join(trace_md), encoding="utf-8")
        build_info["guide_md_rel"] = os.path.relpath(g_path, kit_dir).replace("\\", "/")

        ice_name = "Mapa_del_Iceberg.md" if is_es else "Iceberg_Map.md"
        ice_path = n45_dir / ice_name
        ice_lines = [
            f"# {'El Mapa del Iceberg' if is_es else 'The Iceberg Map'}",
            "",
            "| Layer | Item | Rationale | Relative Path |",
            "| :--- | :--- | :--- | :--- |",
            *[
                f"| {r.get('tier', '')} | {r['title']} | {r['desc']} | `{_rel_path_from_kit(kit_dir, workdir, r['path'])}` |"
                for r in spec.get("iceberg_rows", [])
            ],
            "",
        ]
        ice_path.write_text("\n".join(ice_lines), encoding="utf-8")
    else:
        # portal-only still includes light role metadata & instructions link if already on disk
        from media_compilers import resolve_voice_pair

        _, _, ws_lang = resolve_voice_pair(lang, args.voice_a, args.voice_b)
        build_info["audio"] = {"ok": False, "engine": "web-speech-only", "web_speech_lang": ws_lang, "seconds": 0.0}

    # Portal HTML
    portal_path = kit_dir / portal_name
    portal_info = build_offline_portal_html(spec, workdir, kit_dir, portal_path, build_info)
    build_info["portal"] = portal_info

    # Primer README
    leeme_path = kit_dir / leeme_name
    leeme_lines = [
        f"# {spec.get('project_title', '')}",
        "",
        f"> **{'Puerta de entrada recomendada' if is_es else 'Recommended entry point'}:** [{portal_name}](./{portal_name})",
        "",
        f"- **{'Nivel 1' if is_es else 'Level 1'}:** [`{build_info['dialogue_md_rel']}`](./{build_info['dialogue_md_rel']})",
    ]
    if build_info.get("pptx_rel"):
        leeme_lines.append(f"- **{'Presentación 8 láminas' if is_es else '8-slide Intro Deck'}:** [`{build_info['pptx_rel']}`](./{build_info['pptx_rel']})")
    for rf in build_info.get("role_files", []):
        rel_doc = os.path.relpath(rf.get("pdf") or rf["docx"], kit_dir).replace("\\", "/")
        leeme_lines.append(f"- **{'Rol' if is_es else 'Role'} ({rf['slug']}):** [`{rel_doc}`](./{rel_doc})")
    if build_info.get("guide_md_rel"):
        leeme_lines.append(f"- **{'Guía Nivel 4' if is_es else 'Level 4 Guide'}:** [`{build_info['guide_md_rel']}`](./{build_info['guide_md_rel']})")
    leeme_path.write_text("\n".join(leeme_lines) + "\n", encoding="utf-8")
    build_info["leeme"] = str(leeme_path)

    _write_json(build_info, Path(args.output))
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    kit_dir = Path(args.kit_dir).resolve()
    spec = json.loads(Path(args.spec).resolve().read_text(encoding="utf-8")) if args.spec else {}
    exclude_globs = spec.get("exclude_globs", [])

    broken_links: list[list[str]] = []
    abs_paths: list[list[str]] = []
    superlatives: list[list[str]] = []
    excluded_hits: list[str] = []
    pdf_over_budget: list[dict[str, Any]] = []
    pptx_errors: dict[str, Any] = {}
    js_errors: str = ""

    # 1. Markdown links & hygiene
    md_files = sorted(kit_dir.rglob("*.md"))
    for mf in md_files:
        txt = mf.read_text(encoding="utf-8")
        for hit in _check_text_hygiene(txt):
            superlatives.append([mf.name, hit])
        for g in exclude_globs:
            clean_g = g.strip("*")
            if clean_g and clean_g in txt:
                excluded_hits.append(f"{mf.name}:{clean_g}")
        for m in re.finditer(r"\]\(([^)]+)\)", txt):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            if re.match(r"^[A-Za-z]:[/\\]|^file://", target):
                abs_paths.append([mf.name, target])
                continue
            if not (mf.parent / target).resolve().exists():
                broken_links.append([mf.name, target])

    # 2. HTML relative paths & JS syntax check
    html_files = sorted(kit_dir.glob("*.html"))
    for hf in html_files:
        htxt = hf.read_text(encoding="utf-8")
        for m in re.finditer(r'(?:href|src)="([^"]+)"', htxt):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:", "data:", "#")) or "${" in target:
                continue
            if re.match(r"^[A-Za-z]:[/\\]|^file://", target):
                abs_paths.append([hf.name, target])
                continue
            if not (hf.parent / target).resolve().exists():
                broken_links.append([hf.name, target])
        for rel in re.findall(r'"(?:path|rel_path|pdf_rel|docx_rel|md_rel)":\s*"([^"]+)"', htxt):
            if not rel or rel.startswith(("http://", "https://")):
                continue
            if re.match(r"^[A-Za-z]:[/\\]|^file://", rel):
                abs_paths.append([f"{hf.name}#JS", rel])
                continue
            if not (hf.parent / rel).resolve().exists():
                broken_links.append([f"{hf.name}#JS", rel])

        # Node JS check if available
        m_js = re.search(r"<script>([\s\S]*)</script>", htxt)
        node_exe = shutil.which("node")
        if m_js and node_exe:
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
                tf.write(m_js.group(1))
                tmp_js = Path(tf.name)
            res = subprocess.run([node_exe, "--check", str(tmp_js)], capture_output=True, text=True)
            tmp_js.unlink(missing_ok=True)
            if res.returncode != 0:
                js_errors = res.stderr.strip()

    # 3. PPTX geometry & notes audit
    for pfile in kit_dir.rglob("*.pptx"):
        from pptx import Presentation

        prs = Presentation(str(pfile))
        geo = audit_pptx_geometry(prs)
        if geo["layout_issues"] or geo["peer_overlaps"] or geo["note_errs"] or geo["slides"] > 8:
            pptx_errors[pfile.name] = geo

    # 4. Role brief PDF page budget (<= 2 pages)
    for pdf_f in kit_dir.rglob("*.pdf"):
        try:
            import pypdf  # type: ignore

            n_p = len(pypdf.PdfReader(str(pdf_f)).pages)
            if n_p > 2:
                pdf_over_budget.append({"file": pdf_f.name, "pages": n_p})
        except Exception:
            pass

    ok = not (broken_links or abs_paths or superlatives or excluded_hits or pdf_over_budget or pptx_errors or js_errors)
    report = {
        "audit_passed": ok,
        "md_files_checked": len(md_files),
        "html_files_checked": len(html_files),
        "broken_links": broken_links,
        "absolute_paths": abs_paths,
        "forbidden_superlatives": superlatives,
        "excluded_path_hits": excluded_hits,
        "pdf_over_budget": pdf_over_budget,
        "pptx_errors": pptx_errors,
        "js_errors": js_errors,
    }
    _write_json(report, Path(args.output))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Progressive 5-Level Research Onboarding Kit CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ins = sub.add_parser("inspect", help="Inventory workspace and emit starter kit_spec.json")
    p_ins.add_argument("--workdir", default=".", help="Workspace root directory")
    p_ins.add_argument("--lang", default="es", help="Language code (es, en, pt-BR, fr, ...)")
    p_ins.add_argument("--max-figures", type=int, required=True, help="Maximum figures to include in starter chart slots")
    p_ins.add_argument("--exclude-glob", default="*_V1*,*_Archive*", help="Comma-separated directory/file globs to ignore")
    p_ins.add_argument("--output", required=True, help="Output kit_spec.json path")

    p_bld = sub.add_parser("build", help="Compile all requested onboarding kit levels from kit_spec.json")
    p_bld.add_argument("--spec", required=True, help="Populated kit_spec.json path")
    p_bld.add_argument("--workdir", default="", help="Workspace root (defaults to parent of --outdir)")
    p_bld.add_argument("--outdir", default="./00_Kit_Equipo", help="Output kit folder")
    p_bld.add_argument("--lang", default="", help="Override language code in spec")
    p_bld.add_argument("--mode", choices=["full", "portal-only"], default="full", help="Generation scope")
    p_bld.add_argument("--voice-a", default=None, help="Optional explicit edge-tts voice for Speaker 1")
    p_bld.add_argument("--voice-b", default=None, help="Optional explicit edge-tts voice for Speaker 2")
    p_bld.add_argument("--reuse-audio", action="store_true", help="Reuse existing WAV/MP3 files if present")
    p_bld.add_argument("--output", required=True, help="Output build_manifest.json path")

    p_aud = sub.add_parser("audit", help="Verify relative paths, JS syntax, PPTX geometry, PDF pages, and tone")
    p_aud.add_argument("--kit-dir", required=True, help="Generated kit directory")
    p_aud.add_argument("--spec", default="", help="kit_spec.json path for excluded-glob auditing")
    p_aud.add_argument("--output", required=True, help="Output audit_report.json path")

    args = parser.parse_args()
    if args.command == "inspect":
        return cmd_inspect(args)
    if args.command == "build":
        return cmd_build(args)
    if args.command == "audit":
        return cmd_audit(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
