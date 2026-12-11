#!/usr/bin/env python3
"""Standalone offline interactive HTML Portal renderer for `research-onboarding-kit`.

Builds a single-file portable HTML welcome portal with 100% relative links,
Base64-embedded figures for zero-network viewing, progressive 5-level navigation,
2-role interactive feedback boxes with localStorage autosave + 1-click exports,
3-step chart anatomy explorer, NotebookLM prompts, and searchable Iceberg table.
"""

from __future__ import annotations

import base64
import html
import io
import json
import os
import re
from pathlib import Path
from typing import Any

UI_STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "hero_badge": "Kit de Apropiación Progresiva · 5 Niveles (100% offline)",
        "tab1": "Nivel 1 · Café Inicial (5 min)",
        "tab2": "Nivel 2 · Fichas por Rol (15 min)",
        "tab3": "Nivel 3 · Gráficas y NotebookLM",
        "tab4_post": "Nivel 4 · Manuscrito y Decisiones",
        "tab4_pre": "Nivel 4 · Rutas Editoriales (Checkpoint 3)",
        "tab5": "Nivel 5 · El Mapa del Iceberg",
        "takeaways_title": "Ideas centrales en 5 minutos (sin fórmulas)",
        "quick_materials": "Materiales de arranque rápido",
        "btn_pptx": "Descargar Deck Intro (.pptx)",
        "btn_script": "Ver Guión (.md)",
        "audio_title": "Audio-resumen conversacional (5 minutos)",
        "audio_voice_lbl": "Síntesis neuronal adaptada al idioma:",
        "audio_mp3_btn": "Descargar MP3 para compartir",
        "audio_fallback": "Audio descargable no generado en este entorno; usa el lector de voz interactivo debajo.",
        "btn_speak": "Reproducir diálogo con voz del navegador (resaltado en vivo)",
        "btn_stop": "Detener lectura",
        "role_header": "Elige tu puerta de entrada (2 fichas ejecutivas por rol)",
        "role_sub": "Cada rol resume los hallazgos clave desde su perspectiva y ofrece preguntas editables con autoguardado local.",
        "role_reply_hint": "Responde directo aquí abajo: tus notas se guardan en este navegador y puedes copiarlas o descargarlas en un clic.",
        "ph_name": "Tu nombre (ej. Dra./Dr. ...)",
        "ph_inst": "Institución o servicio (ej. INER / UNAM...)",
        "ph_ans": "Escribe aquí tus observaciones, matices o referencias sugeridas (autoguardado local)...",
        "btn_copy": "Copiar respuestas (WhatsApp / Correo)",
        "btn_doc": "Descargar respuestas en Word (.doc)",
        "btn_md": "Descargar Markdown (.md)",
        "btn_mail": "Abrir en correo",
        "btn_clear": "Limpiar borrador",
        "autosave_ready": "Autoguardado local activo.",
        "autosave_done": "✓ Guardado automáticamente en este navegador.",
        "copied_ok": "✓ Respuestas copiadas al portapapeles.",
        "cleared_confirm": "¿Borrar tus borradores escritos para esta ficha?",
        "btn_role_pdf": "Abrir Ficha en PDF (2 págs.)",
        "btn_role_docx": "Descargar Ficha editable (.docx)",
        "btn_role_md": "Ver Ficha (.md)",
        "charts_title": "Anatomía guiada de las figuras principales (en 3 clics)",
        "charts_sub": "Selecciona cualquier figura (haz clic en la imagen para ampliarla) y recórrela en 3 pasos simples.",
        "step1": "1. ¿Qué muestran los ejes y colores?",
        "step2": "2. ¿Dónde mirar primero? (Dato clave)",
        "step3": "3. ¿Qué significa para el estudio?",
        "original_file": "Archivo original:",
        "click_zoom": "(clic para zoom)",
        "nb_title": "Paquete curado para Google NotebookLM (fuentes limpias)",
        "nb_sub": "Sube los archivos numerados de la carpeta Nivel 3 a notebooklm.google.com y prueba estas preguntas semilla:",
        "nb_btn": "Abrir Instrucciones y Preguntas (.md)",
        "copy_q": "Copiar pregunta",
        "l4_post_title": "Co-autoría activa sobre el documento principal",
        "l4_pre_title": "Decisión de enfoque antes de redactar (Checkpoint 3)",
        "l4_post_btn_pdf": "Abrir Documento Principal (.pdf)",
        "l4_post_btn_docx": "Descargar Word (.docx)",
        "l4_supp_btn": "Abrir Suplemento (.pdf)",
        "l4_guide_btn": "Abrir Guía de Trazabilidad (.md)",
        "decisions_title": "Decisiones abiertas para la reunión de equipo",
        "iceberg_title": "El Mapa del Iceberg: qué entró al texto principal y qué quedó en respaldo",
        "ice_all": "Todos",
        "ice_tier1_post": "En el Principal",
        "ice_tier2_post": "En Suplemento",
        "ice_tier3_post": "Archivado en Bóveda",
        "ice_tier1_pre": "Candidato Principal",
        "ice_tier2_pre": "Respaldo Técnico",
        "ice_tier3_pre": "Exploración Descartada",
        "ice_search_ph": "Filtrar por tema, tabla, SOM, métrica...",
        "th_tier": "Capa",
        "th_elem": "Elemento",
        "th_desc": "Propósito / Criterio Curatorial",
        "th_access": "Acceso",
        "open_lbl": "Abrir",
        "iam_lbl": "Soy",
        "no_comments": "(Sin comentarios todavía)",
    },
    "en": {
        "hero_badge": "Progressive Research Onboarding Kit · 5 Levels (100% Offline)",
        "tab1": "Level 1 · Quick Start (5 min)",
        "tab2": "Level 2 · Role Briefs (15 min)",
        "tab3": "Level 3 · Charts & NotebookLM",
        "tab4_post": "Level 4 · Manuscript & Decisions",
        "tab4_pre": "Level 4 · Editorial Routes (Checkpoint 3)",
        "tab5": "Level 5 · Iceberg Map",
        "takeaways_title": "Core findings in 5 minutes (equation-free)",
        "quick_materials": "Quick-start deliverables",
        "btn_pptx": "Download Intro Deck (.pptx)",
        "btn_script": "Open Dialogue Script (.md)",
        "audio_title": "Conversational audio summary (~5 minutes)",
        "audio_voice_lbl": "Language-adapted neural synthesis:",
        "audio_mp3_btn": "Download lightweight MP3",
        "audio_fallback": "Audio file not generated on this machine; use the live browser voice reader below.",
        "btn_speak": "Play dialogue with browser voice (live highlight)",
        "btn_stop": "Stop reading",
        "role_header": "Choose your entry brief (2 universal role briefs)",
        "role_sub": "Each brief curates what matters from your perspective and lets you write and export answers directly below.",
        "role_reply_hint": "Write directly below: notes autosave in this browser and can be copied or exported in one click.",
        "ph_name": "Your name",
        "ph_inst": "Institution / department",
        "ph_ans": "Write observations, caveats, or suggested references here (autosaved locally)...",
        "btn_copy": "Copy answers (WhatsApp / Email)",
        "btn_doc": "Download answers as Word (.doc)",
        "btn_md": "Download Markdown (.md)",
        "btn_mail": "Open in Email",
        "btn_clear": "Clear draft",
        "autosave_ready": "Local autosave active.",
        "autosave_done": "✓ Saved automatically in this browser.",
        "copied_ok": "✓ Answers copied to clipboard.",
        "cleared_confirm": "Clear your saved draft answers for this role?",
        "btn_role_pdf": "Open Role Brief PDF (2 pages)",
        "btn_role_docx": "Download editable Word (.docx)",
        "btn_role_md": "Open Markdown (.md)",
        "charts_title": "Guided 3-click anatomy of the main figures",
        "charts_sub": "Select any figure (click image to zoom) and walk through it in three plain-language steps.",
        "step1": "1. What do the axes and colors show?",
        "step2": "2. Where should I look first?",
        "step3": "3. What does this mean for the study?",
        "original_file": "Source file:",
        "click_zoom": "(click to zoom)",
        "nb_title": "Curated Google NotebookLM pack (clean Markdown sources)",
        "nb_sub": "Upload the numbered files from Level 3 to notebooklm.google.com and try these seed prompts:",
        "nb_btn": "Open Instructions & Seed Questions (.md)",
        "copy_q": "Copy prompt",
        "l4_post_title": "Active co-authorship & full data traceability",
        "l4_pre_title": "Editorial framing options before drafting (Checkpoint 3)",
        "l4_post_btn_pdf": "Open Main Manuscript (.pdf)",
        "l4_post_btn_docx": "Download Word (.docx)",
        "l4_supp_btn": "Open Supplement (.pdf)",
        "l4_guide_btn": "Open Traceability Guide (.md)",
        "decisions_title": "Open decisions for the team meeting",
        "iceberg_title": "The Iceberg Map: what made the main report vs. supplement vs. vault",
        "ice_all": "All",
        "ice_tier1_post": "Main Paper",
        "ice_tier2_post": "Supplement",
        "ice_tier3_post": "Archived in Vault",
        "ice_tier1_pre": "Core Candidate",
        "ice_tier2_pre": "Technical Backup",
        "ice_tier3_pre": "Parked Exploration",
        "ice_search_ph": "Filter by topic, SOM, table, metric...",
        "th_tier": "Layer",
        "th_elem": "Item",
        "th_desc": "Purpose / Curatorial Rationale",
        "th_access": "Open",
        "open_lbl": "Open",
        "iam_lbl": "Role:",
        "no_comments": "(No comments yet)",
    },
}
UI_STRINGS["pt"] = {**UI_STRINGS["en"], "tab1": "Nível 1 · Café Inicial", "tab2": "Nível 2 · Fichas por Perfil", "tab3": "Nível 3 · Gráficos e NotebookLM", "tab5": "Nível 5 · Mapa do Iceberg"}
UI_STRINGS["fr"] = {**UI_STRINGS["en"], "tab1": "Niveau 1 · Aperçu (5 min)", "tab2": "Niveau 2 · Fiches par Rôle", "tab3": "Niveau 3 · Figures & NotebookLM", "tab5": "Niveau 5 · Carte de l'Iceberg"}


def _get_ui(lang: str) -> dict[str, str]:
    base = lang.strip().lower().split("-")[0]
    return UI_STRINGS.get(base, UI_STRINGS["en"])


def encode_image_data_uri(img_path: Path, max_w: int = 1320) -> str:
    """Encode a PNG/JPG figure as an offline Web-optimized JPEG data URI."""
    from PIL import Image

    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        if rgb.width > max_w:
            new_h = int(rgb.height * (max_w / rgb.width))
            rgb = rgb.resize((max_w, new_h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=86, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _rel_path_from_kit(kit_dir: Path, workdir: Path, raw_rel: str) -> str:
    """Resolve raw path relative to workdir and re-express strictly relative to kit_dir."""
    if raw_rel.startswith(("http://", "https://")):
        return raw_rel
    p_cand = Path(raw_rel)
    if p_cand.is_absolute():
        target = p_cand.resolve()
    else:
        # Try relative to kit_dir first if it starts with ../ or ./0, else relative to workdir
        k_try = (kit_dir / raw_rel).resolve()
        w_try = (workdir / raw_rel).resolve()
        target = k_try if k_try.exists() else w_try
    rel = os.path.relpath(str(target), start=str(kit_dir.resolve())).replace("\\", "/")
    if not rel.startswith("."):
        rel = "./" + rel
    return rel


def build_offline_portal_html(
    spec: dict[str, Any],
    workdir: Path,
    kit_dir: Path,
    out_html: Path,
    build_info: dict[str, Any],
) -> dict[str, Any]:
    """Compile standalone multilingual offline HTML Welcome Portal."""
    lang = spec.get("lang", "es")
    ui = _get_ui(lang)
    state = spec.get("state", "post_manuscript")
    is_pre = state == "pre_manuscript"
    mode = build_info.get("mode", "full")

    # Charts payload with Base64 images + relative links
    charts_payload = []
    for ch in spec.get("charts", []):
        raw_rel = ch["rel_path"]
        rel_from_kit = _rel_path_from_kit(kit_dir, workdir, raw_rel)
        abs_img = (kit_dir / rel_from_kit).resolve()
        if not abs_img.exists():
            abs_img = (workdir / raw_rel).resolve()
        if not abs_img.exists():
            raise FileNotFoundError(f"Missing chart file for portal: {raw_rel} -> {abs_img}")
        charts_payload.append({
            "id": ch["id"],
            "tab_label": ch["tab_label"],
            "title": ch["title"],
            "rel_path": rel_from_kit,
            "data_uri": encode_image_data_uri(abs_img),
            "step1_axes": ch["step1_axes"],
            "step2_look": ch["step2_look"],
            "step3_meaning": ch["step3_meaning"],
        })

    # Roles payload (strictly 2 universal roles)
    roles_payload = []
    role_files = {r["slug"]: r for r in build_info.get("role_files", [])}
    for rb in spec.get("roles", [])[:2]:
        rf = role_files.get(rb["slug"], {})
        pdf_rel = os.path.relpath(rf["pdf"], kit_dir).replace("\\", "/") if rf.get("pdf") else ""
        docx_rel = os.path.relpath(rf["docx"], kit_dir).replace("\\", "/") if rf.get("docx") else ""
        md_rel = os.path.relpath(rf["md"], kit_dir).replace("\\", "/") if rf.get("md") else ""
        roles_payload.append({
            "slug": rb["slug"],
            "name": rb.get("button_label", rb["title"]),
            "tag": rb.get("tagline", ""),
            "pdf_rel": pdf_rel,
            "docx_rel": docx_rel,
            "md_rel": md_rel,
            "title": rb["title"],
            "lead": rb["lead"],
            "sections": [[s["heading"], s["bullets"]] for s in rb.get("sections", [])],
            "questions_title": rb["questions_title"],
            "questions": rb.get("questions", []),
        })

    # Normalize Iceberg tiers
    tier_map = {
        "paper": ("paper", ui["ice_tier1_post"]),
        "supp": ("supp", ui["ice_tier2_post"]),
        "discarded": ("discarded", ui["ice_tier3_post"]),
        "core_candidate": ("paper", ui["ice_tier1_pre"]),
        "technical_backup": ("supp", ui["ice_tier2_pre"]),
        "parked": ("discarded", ui["ice_tier3_pre"]),
    }
    iceberg_payload = []
    for row in spec.get("iceberg_rows", []):
        cls_key, tier_lbl = tier_map.get(row.get("tier", "paper"), ("paper", row.get("tier", "Item")))
        iceberg_payload.append({
            "tier": cls_key,
            "tier_label": row.get("tier_label") or tier_lbl,
            "title": row["title"],
            "desc": row["desc"],
            "path": _rel_path_from_kit(kit_dir, workdir, row["path"]),
        })

    kpis_html = "\n".join(
        f'<div class="kpi"><div class="num">{html.escape(str(k["value"]))}</div><div class="lbl">{html.escape(str(k["label"]))}</div></div>'
        for k in spec.get("kpis", [])[:6]
    )

    takeaways_html = "\n".join(
        f'<div class="card" style="margin:0; background:#f8fafc;"><h3>{html.escape(t["title"])}</h3><p class="muted">{html.escape(t["summary"])}</p></div>'
        for t in spec.get("core_takeaways", [])
    )

    # Level 1 quick buttons
    n1_btns = []
    if build_info.get("pptx_rel"):
        n1_btns.append(f'<a class="btn" href="./{html.escape(build_info["pptx_rel"])}">{html.escape(ui["btn_pptx"])}</a>')
    if build_info.get("dialogue_md_rel"):
        n1_btns.append(f'<a class="btn sec" href="./{html.escape(build_info["dialogue_md_rel"])}">{html.escape(ui["btn_script"])}</a>')
    n1_card = (
        f'<div class="card" style="margin:0; background:#eff6ff;"><h3>{html.escape(ui["quick_materials"])}</h3><div class="btn-row">{"".join(n1_btns)}</div></div>'
        if n1_btns else ""
    )

    # Audio player block
    audio_meta = build_info.get("audio", {})
    sources = []
    if audio_meta.get("mp3_rel"):
        sources.append(f'<source src="./{html.escape(audio_meta["mp3_rel"])}" type="audio/mpeg" />')
    if audio_meta.get("wav_rel"):
        sources.append(f'<source src="./{html.escape(audio_meta["wav_rel"])}" type="audio/wav" />')
    if sources:
        dl_mp3 = (
            f'<div class="btn-row" style="margin-top:4px; margin-bottom:10px;"><a class="btn sec" href="./{html.escape(audio_meta["mp3_rel"])}">{html.escape(ui["audio_mp3_btn"])}</a></div>'
            if audio_meta.get("mp3_rel") else ""
        )
        audio_html = (
            f'<p class="muted" style="margin:0 0 6px;">{html.escape(ui["audio_voice_lbl"])} <strong>{html.escape(audio_meta.get("engine", ""))}</strong>.</p>'
            f'<audio controls class="audio-player">{"".join(sources)}</audio>{dl_mp3}'
        )
    else:
        audio_html = f'<p class="muted">{html.escape(ui["audio_fallback"])}</p>'

    # Level 4 block (post_manuscript vs pre_manuscript)
    tm = spec.get("target_manuscript", {})
    l4_btns = []
    if not is_pre:
        if tm.get("pdf_rel"):
            l4_btns.append(f'<a class="btn" href="{html.escape(_rel_path_from_kit(kit_dir, workdir, tm["pdf_rel"]))}">{html.escape(ui["l4_post_btn_pdf"])}</a>')
        if tm.get("docx_rel"):
            l4_btns.append(f'<a class="btn sec" href="{html.escape(_rel_path_from_kit(kit_dir, workdir, tm["docx_rel"]))}">{html.escape(ui["l4_post_btn_docx"])}</a>')
        if tm.get("supplement_rel"):
            l4_btns.append(f'<a class="btn sec" href="{html.escape(_rel_path_from_kit(kit_dir, workdir, tm["supplement_rel"]))}">{html.escape(ui["l4_supp_btn"])}</a>')
    if build_info.get("guide_md_rel"):
        l4_btns.append(f'<a class="btn teal" href="./{html.escape(build_info["guide_md_rel"])}">{html.escape(ui["l4_guide_btn"])}</a>')

    trace_rows_html = "".join(
        f'<tr><td><strong>{html.escape(r["section"])}</strong></td><td>{html.escape(r["claim"])}</td><td><code>{html.escape(r["source_files"])}</code></td></tr>'
        for r in spec.get("traceability_rows", [])
    )
    decisions_html = "".join(
        f'<li>{html.escape(d)}</li>' for d in spec.get("open_decisions", [])
    )

    nb_btn_html = (
        f'<div class="btn-row" style="margin-bottom:12px;"><a class="btn sec" href="./{html.escape(build_info["nb_instructions_rel"])}">{html.escape(ui["nb_btn"])}</a></div>'
        if build_info.get("nb_instructions_rel") else ""
    )

    c_paper = sum(1 for r in iceberg_payload if r["tier"] == "paper")
    c_supp = sum(1 for r in iceberg_payload if r["tier"] == "supp")
    c_disc = sum(1 for r in iceberg_payload if r["tier"] == "discarded")
    ws_lang = audio_meta.get("web_speech_lang", lang)

    l4_title = ui["l4_pre_title"] if is_pre else ui["l4_post_title"]
    tab4_label = ui["tab4_pre"] if is_pre else ui["tab4_post"]
    proj_title = spec.get("project_title", "Research Project")
    proj_sub = spec.get("project_subtitle", "")
    storage_prefix = re.sub(r"[^a-zA-Z0-9]+", "_", proj_title[:24]).strip("_").lower()

    page_html = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(proj_title)} — Portal</title>
  <style>
    :root {{
      --bg: #f4f7fb; --surface: #ffffff; --surface-alt: #f8fafc; --border: #cbd5e1;
      --text: #0f172a; --muted: #475569; --primary: #1e3a8a; --teal: #0f766e;
      --amber: #b45309; --crimson: #be123c; --pill-bg: #eff6ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.55; }}
    .hero {{ background: linear-gradient(120deg, #0f172a 0%, #1e3a8a 60%, #0f766e 100%); color: #fff; padding: 26px 24px 20px; border-bottom: 4px solid #14b8a6; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; }}
    .hero h1 {{ margin: 0 0 6px; font-size: 1.55rem; letter-spacing: -0.01em; }}
    .hero p {{ margin: 0; color: #e2e8f0; font-size: 0.96rem; max-width: 920px; }}
    .kpi-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 10px; margin-top: 16px; }}
    .kpi {{ background: rgba(255,255,255,0.11); border: 1px solid rgba(255,255,255,0.22); border-radius: 10px; padding: 10px 12px; }}
    .kpi .num {{ font-size: 1.25rem; font-weight: 700; color: #fff; }}
    .kpi .lbl {{ font-size: 0.78rem; color: #cbd5e1; }}
    .nav-bar {{ position: sticky; top: 0; z-index: 30; background: var(--surface); border-bottom: 1px solid var(--border); box-shadow: 0 2px 8px rgba(15,23,42,0.05); }}
    .tabs {{ display: flex; gap: 8px; overflow-x: auto; padding: 10px 24px; max-width: 1228px; margin: 0 auto; }}
    .tab-btn {{ border: 1px solid var(--border); background: var(--surface-alt); color: var(--text); padding: 9px 14px; border-radius: 999px; cursor: pointer; font-weight: 600; font-size: 0.87rem; white-space: nowrap; transition: all 0.15s ease; }}
    .tab-btn:hover {{ border-color: var(--primary); color: var(--primary); }}
    .tab-btn.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
    main {{ max-width: 1180px; margin: 22px auto 48px; padding: 0 20px; }}
    .panel {{ display: none; }}
    .panel.active {{ display: block; }}
    .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 18px 20px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(15,23,42,0.04); }}
    .card h2 {{ margin: 0 0 8px; font-size: 1.2rem; color: var(--primary); }}
    .card h3 {{ margin: 0 0 6px; font-size: 1.03rem; color: var(--teal); }}
    .muted {{ color: var(--muted); font-size: 0.91rem; }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 14px; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }}
    .pill {{ display: inline-block; padding: 2px 9px; border-radius: 999px; font-size: 0.76rem; font-weight: 700; background: var(--pill-bg); color: var(--primary); border: 1px solid #bfdbfe; margin-bottom: 6px; }}
    .pill.paper {{ background: #dcfce7; color: #166534; border-color: #86efac; }}
    .pill.supp {{ background: #dbeafe; color: #1e40af; border-color: #93c5fd; }}
    .pill.discarded {{ background: #f1f5f9; color: #475569; border-color: #cbd5e1; }}
    .btn {{ display: inline-flex; align-items: center; gap: 6px; padding: 8px 13px; border-radius: 8px; border: 1px solid var(--primary); background: var(--primary); color: #fff; text-decoration: none; font-weight: 600; font-size: 0.86rem; cursor: pointer; }}
    .btn.sec {{ background: var(--surface); color: var(--primary); }}
    .btn.teal {{ background: var(--teal); border-color: var(--teal); }}
    .btn-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }}
    .audio-player {{ width: 100%; margin: 10px 0; }}
    .turn-item {{ padding: 9px 12px; border-left: 3px solid var(--border); margin-bottom: 8px; background: var(--surface-alt); border-radius: 0 8px 8px 0; font-size: 0.92rem; }}
    .turn-item.speaking {{ border-left-color: var(--crimson); background: #fff1f2; }}
    .role-btn {{ flex: 1 1 240px; text-align: left; padding: 13px 15px; border-radius: 10px; border: 2px solid var(--border); background: var(--surface); cursor: pointer; transition: all 0.15s ease; }}
    .role-btn strong {{ display: block; font-size: 1rem; color: var(--text); }}
    .role-btn span {{ font-size: 0.82rem; color: var(--muted); }}
    .role-btn.active {{ border-color: var(--primary); background: #eff6ff; }}
    .resp-item {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 11px 13px; margin-top: 10px; }}
    .resp-textarea {{ width: 100%; min-height: 74px; margin-top: 7px; padding: 9px 11px; border: 1px solid #94a3b8; border-radius: 8px; font-family: inherit; font-size: 0.92rem; line-height: 1.45; resize: vertical; background: #f8fafc; }}
    .resp-textarea:focus {{ outline: 2px solid var(--teal); background: #fff; }}
    .resp-meta {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin: 10px 0 6px; }}
    .resp-input {{ width: 100%; padding: 8px 10px; border: 1px solid #94a3b8; border-radius: 8px; font-family: inherit; font-size: 0.9rem; }}
    .resp-status {{ font-size: 0.82rem; color: var(--teal); font-weight: 600; margin-top: 6px; }}
    .chart-tabs {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }}
    .chart-tab {{ padding: 6px 11px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface-alt); cursor: pointer; font-size: 0.82rem; font-weight: 600; color: var(--text); }}
    .chart-tab.active {{ background: var(--teal); color: #fff; border-color: var(--teal); }}
    .chart-stage {{ display: grid; grid-template-columns: minmax(280px, 1.45fr) minmax(260px, 1fr); gap: 18px; align-items: start; }}
    @media (max-width: 860px) {{ .chart-stage {{ grid-template-columns: 1fr; }} }}
    .chart-img-box {{ border: 1px solid var(--border); border-radius: 10px; padding: 8px; background: #fff; text-align: center; }}
    .chart-img-box img {{ width: 100%; height: auto; border-radius: 6px; cursor: zoom-in; }}
    .step-btn {{ width: 100%; text-align: left; padding: 10px 12px; margin-bottom: 8px; border-radius: 8px; border: 1px solid var(--border); background: var(--surface-alt); cursor: pointer; font-weight: 600; font-size: 0.88rem; }}
    .step-btn.active {{ border-color: var(--primary); background: #eff6ff; color: var(--primary); }}
    .step-answer {{ background: #f0fdfa; border-left: 4px solid var(--teal); padding: 12px 14px; border-radius: 0 8px 8px 0; font-size: 0.93rem; min-height: 110px; }}
    .search-input {{ width: 100%; max-width: 340px; padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px; font-size: 0.9rem; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.88rem; }}
    th, td {{ border-bottom: 1px solid #e2e8f0; padding: 9px 10px; text-align: left; vertical-align: top; }}
    th {{ background: #f1f5f9; color: var(--text); font-weight: 700; }}
    .modal {{ display: none; position: fixed; inset: 0; background: rgba(15,23,42,0.85); z-index: 90; padding: 24px; align-items: center; justify-content: center; }}
    .modal.open {{ display: flex; }}
    .modal img {{ max-width: 96vw; max-height: 92vh; border-radius: 8px; background: #fff; padding: 6px; }}
    code {{ background: #f1f5f9; padding: 2px 5px; border-radius: 4px; font-size: 0.84em; }}
  </style>
</head>
<body>
  <header class="hero">
    <div class="wrap">
      <div class="pill" style="background:rgba(255,255,255,0.16); color:#fff; border-color:rgba(255,255,255,0.3);">{html.escape(ui["hero_badge"])}</div>
      <h1>{html.escape(proj_title)}</h1>
      <p>{html.escape(proj_sub)}</p>
      <div class="kpi-strip">{kpis_html}</div>
    </div>
  </header>

  <nav class="nav-bar">
    <div class="tabs">
      <button class="tab-btn active" onclick="openTab('tab1', this)">{html.escape(ui["tab1"])}</button>
      <button class="tab-btn" onclick="openTab('tab2', this)">{html.escape(ui["tab2"])}</button>
      <button class="tab-btn" onclick="openTab('tab3', this)">{html.escape(ui["tab3"])}</button>
      <button class="tab-btn" onclick="openTab('tab4', this)">{html.escape(tab4_label)}</button>
      <button class="tab-btn" onclick="openTab('tab5', this)">{html.escape(ui["tab5"])}</button>
    </div>
  </nav>

  <main>
    <section id="tab1" class="panel active">
      <div class="card">
        <h2>{html.escape(ui["takeaways_title"])}</h2>
        <div class="grid-3">{takeaways_html}{n1_card}</div>
      </div>
      <div class="card">
        <h2>{html.escape(ui["audio_title"])}</h2>
        {audio_html}
        <div class="btn-row">
          <button class="btn teal" onclick="toggleSpeech()">{html.escape(ui["btn_speak"])}</button>
          <button class="btn sec" onclick="stopSpeech()">{html.escape(ui["btn_stop"])}</button>
        </div>
        <div id="transcript-box" style="margin-top:14px;"></div>
      </div>
    </section>

    <section id="tab2" class="panel">
      <div class="card">
        <h2>{html.escape(ui["role_header"])}</h2>
        <p class="muted">{html.escape(ui["role_sub"])}</p>
        <div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:12px;" id="role-buttons"></div>
      </div>
      <div class="card" id="role-detail"></div>
    </section>

    <section id="tab3" class="panel">
      <div class="card">
        <h2>{html.escape(ui["charts_title"])}</h2>
        <p class="muted">{html.escape(ui["charts_sub"])}</p>
        <div class="chart-tabs" id="chart-tabs"></div>
        <div class="chart-stage">
          <div class="chart-img-box">
            <img id="chart-img" src="" alt="Chart" onclick="openZoom(this.src)" />
            <div class="muted" id="chart-caption" style="margin-top:6px;"></div>
          </div>
          <div>
            <h3 id="chart-title" style="margin-bottom:10px;"></h3>
            <button class="step-btn active" onclick="showChartStep(1, this)">{html.escape(ui["step1"])}</button>
            <button class="step-btn" onclick="showChartStep(2, this)">{html.escape(ui["step2"])}</button>
            <button class="step-btn" onclick="showChartStep(3, this)">{html.escape(ui["step3"])}</button>
            <div class="step-answer" id="chart-step-text"></div>
          </div>
        </div>
      </div>
      <div class="card">
        <h2>{html.escape(ui["nb_title"])}</h2>
        <p class="muted">{html.escape(ui["nb_sub"])} <a href="https://notebooklm.google.com" target="_blank" rel="noopener">notebooklm.google.com</a></p>
        {nb_btn_html}
        <div id="nb-questions-grid" class="grid-2"></div>
      </div>
    </section>

    <section id="tab4" class="panel">
      <div class="card">
        <h2>{html.escape(l4_title)}</h2>
        <div class="btn-row">{"".join(l4_btns)}</div>
        <table>
          <thead><tr><th>Sección / Eje</th><th>Afirmación / Hallazgo</th><th>Archivo(s) fuente</th></tr></thead>
          <tbody>{trace_rows_html}</tbody>
        </table>
      </div>
      <div class="card">
        <h2>{html.escape(ui["decisions_title"])}</h2>
        <ol style="padding-left:20px; margin:8px 0;">{decisions_html}</ol>
      </div>
    </section>

    <section id="tab5" class="panel">
      <div class="card">
        <h2>{html.escape(ui["iceberg_title"])}</h2>
        <div style="display:flex; flex-wrap:wrap; gap:8px; align-items:center; justify-content:space-between; margin:12px 0;">
          <div style="display:flex; flex-wrap:wrap; gap:6px;">
            <button class="chart-tab active" onclick="filterIceberg('all', this)">{html.escape(ui["ice_all"])} ({len(iceberg_payload)})</button>
            <button class="chart-tab" onclick="filterIceberg('paper', this)">{html.escape(ui["ice_tier1_pre"] if is_pre else ui["ice_tier1_post"])} ({c_paper})</button>
            <button class="chart-tab" onclick="filterIceberg('supp', this)">{html.escape(ui["ice_tier2_pre"] if is_pre else ui["ice_tier2_post"])} ({c_supp})</button>
            <button class="chart-tab" onclick="filterIceberg('discarded', this)">{html.escape(ui["ice_tier3_pre"] if is_pre else ui["ice_tier3_post"])} ({c_disc})</button>
          </div>
          <input id="iceberg-search" class="search-input" type="search" placeholder="{html.escape(ui["ice_search_ph"])}" oninput="renderIceberg()" />
        </div>
        <table>
          <thead><tr><th>{html.escape(ui["th_tier"])}</th><th>{html.escape(ui["th_elem"])}</th><th>{html.escape(ui["th_desc"])}</th><th>{html.escape(ui["th_access"])}</th></tr></thead>
          <tbody id="iceberg-tbody"></tbody>
        </table>
      </div>
    </section>
  </main>

  <div id="zoom-modal" class="modal" onclick="this.classList.remove('open')">
    <img id="zoom-img" src="" alt="Zoom" />
  </div>

  <script>
    const UI = {json.dumps(ui, ensure_ascii=False)};
    const PROJ_TITLE = {json.dumps(proj_title, ensure_ascii=False)};
    const STORAGE_PREFIX = {json.dumps(storage_prefix)};
    const WS_LANG = {json.dumps(ws_lang)};
    const DIALOGUE = {json.dumps(spec.get("dialogue_turns", []), ensure_ascii=False)};
    const ROLES = {json.dumps(roles_payload, ensure_ascii=False)};
    const CHARTS = {json.dumps(charts_payload, ensure_ascii=False)};
    const ICEBERG = {json.dumps(iceberg_payload, ensure_ascii=False)};
    const NB_Q = {json.dumps(spec.get("notebooklm_questions", []), ensure_ascii=False)};

    let currentChartIdx = 0;
    let currentStep = 1;
    let icebergTier = 'all';
    let speechActive = false;

    function openTab(id, btn) {{
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }}

    function renderTranscript() {{
      const box = document.getElementById('transcript-box');
      box.innerHTML = DIALOGUE.map((t, i) =>
        `<div class="turn-item" id="turn-${{i}}"><strong>${{t.speaker}}:</strong> ${{t.text}}</div>`
      ).join('');
    }}

    function stopSpeech() {{
      speechActive = false;
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      document.querySelectorAll('.turn-item').forEach(el => el.classList.remove('speaking'));
    }}

    function toggleSpeech() {{
      if (!('speechSynthesis' in window)) {{ alert('Web Speech API unavailable.'); return; }}
      stopSpeech();
      if (!DIALOGUE.length) return;
      speechActive = true;
      let i = 0;
      const firstSp = DIALOGUE[0].speaker;
      function speakNext() {{
        if (!speechActive || i >= DIALOGUE.length) {{ stopSpeech(); return; }}
        document.querySelectorAll('.turn-item').forEach(el => el.classList.remove('speaking'));
        const cur = document.getElementById('turn-' + i);
        if (cur) {{ cur.classList.add('speaking'); cur.scrollIntoView({{behavior:'smooth', block:'nearest'}}); }}
        const u = new SpeechSynthesisUtterance(DIALOGUE[i].text);
        u.lang = WS_LANG;
        u.rate = 1.04;
        u.pitch = DIALOGUE[i].speaker === firstSp ? 1.05 : 0.92;
        u.onend = () => {{ i++; speakNext(); }};
        window.speechSynthesis.speak(u);
      }}
      speakNext();
    }}

    function fmtMdInline(str) {{
      return str.replace(/\\*\\*([^*]+)\\*\\*/g,'<strong>$1</strong>').replace(/\\*([^*]+)\\*/g,'<em>$1</em>').replace(/`([^`]+)`/g,'<code>$1</code>');
    }}

    function plainTextQ(str) {{
      return str.replace(/\\*\\*/g, '').replace(/\\*/g, '').replace(/`/g, '');
    }}

    function roleStorageKey(slug, suffix) {{ return STORAGE_PREFIX + '_' + slug + '_' + suffix; }}
    function saveRoleField(slug, suffix, value) {{
      try {{ localStorage.setItem(roleStorageKey(slug, suffix), value); }} catch (e) {{}}
      const st = document.getElementById('resp-status');
      if (st) st.textContent = UI.autosave_done;
    }}
    function getRoleField(slug, suffix) {{
      try {{ return localStorage.getItem(roleStorageKey(slug, suffix)) || ''; }} catch (e) {{ return ''; }}
    }}

    function buildRoleFeedbackPayload(roleIdx, asHtml = false) {{
      const r = ROLES[roleIdx];
      const authorName = (document.getElementById('resp-author')?.value || '').trim() || '-';
      const instName = (document.getElementById('resp-inst')?.value || '').trim() || '-';
      const nowStr = new Date().toISOString().slice(0, 10);
      if (!asHtml) {{
        const lines = [`# Feedback — ${{r.title}}`, `- **Participant:** ${{authorName}}`, `- **Affiliation:** ${{instName}}`, `- **Date:** ${{nowStr}}`, ''];
        r.questions.forEach((q, qi) => {{
          const ans = (document.getElementById('resp-q-' + qi)?.value || '').trim() || UI.no_comments;
          lines.push(`## ${{plainTextQ(q)}}`, ans, '');
        }});
        return lines.join('\\n');
      }}
      const qBlocks = r.questions.map((q, qi) => {{
        const ans = ((document.getElementById('resp-q-' + qi)?.value || '').trim() || UI.no_comments).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/\\n/g,'<br/>');
        const qSafe = plainTextQ(q).replace(/&/g,'&amp;').replace(/</g,'&lt;');
        return `<h3>${{qSafe}}</h3><p style="background:#f8fafc;border:1px solid #cbd5e1;padding:10px;">${{ans}}</p>`;
      }}).join('');
      return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${{r.name}}</title></head><body style="font-family:Calibri,Arial,sans-serif;"><h1>${{r.title}}</h1><p><strong>Participant:</strong> ${{authorName}} | <strong>Affiliation:</strong> ${{instName}} | <strong>Date:</strong> ${{nowStr}}</p><hr/>${{qBlocks}}</body></html>`;
    }}

    function copyRoleFeedback(roleIdx) {{
      const txt = buildRoleFeedbackPayload(roleIdx, false);
      const st = document.getElementById('resp-status');
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(txt).then(() => {{ if (st) st.textContent = UI.copied_ok; }});
      }} else {{ prompt('Ctrl+C:', txt); }}
    }}

    function downloadRoleFeedback(roleIdx, fmt) {{
      const r = ROLES[roleIdx];
      const isDoc = fmt === 'doc';
      const content = buildRoleFeedbackPayload(roleIdx, isDoc);
      const blob = new Blob([content], {{ type: isDoc ? 'application/msword;charset=utf-8' : 'text/markdown;charset=utf-8' }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = `Respuestas_${{r.slug}}.${{isDoc ? 'doc' : 'md'}}`;
      document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    }}

    function emailRoleFeedback(roleIdx) {{
      const r = ROLES[roleIdx];
      window.location.href = `mailto:?subject=${{encodeURIComponent(PROJ_TITLE + ' — ' + r.name)}}&body=${{encodeURIComponent(buildRoleFeedbackPayload(roleIdx, false))}}`;
    }}

    function clearRoleFeedback(roleIdx) {{
      const r = ROLES[roleIdx];
      if (!confirm(UI.cleared_confirm)) return;
      try {{
        localStorage.removeItem(roleStorageKey(r.slug, 'author'));
        localStorage.removeItem(roleStorageKey(r.slug, 'inst'));
        r.questions.forEach((_, qi) => localStorage.removeItem(roleStorageKey(r.slug, 'q_' + qi)));
      }} catch (e) {{}}
      renderRoles(roleIdx);
    }}

    function renderRoles(selectedIdx = 0) {{
      if (!ROLES.length) return;
      document.getElementById('role-buttons').innerHTML = ROLES.map((r, i) =>
        `<button class="role-btn ${{i===selectedIdx?'active':''}}" onclick="renderRoles(${{i}})"><strong>${{UI.iam_lbl}} ${{r.name}}</strong><span>${{r.tag}}</span></button>`
      ).join('');
      const r = ROLES[selectedIdx];
      const secs = r.sections.map(s => `<div style="margin-bottom:14px;"><h3>${{s[0]}}</h3><ul>${{s[1].map(li => `<li>${{fmtMdInline(li)}}</li>`).join('')}}</ul></div>`).join('');
      const savedAuthor = getRoleField(r.slug, 'author').replace(/"/g, '&quot;');
      const savedInst = getRoleField(r.slug, 'inst').replace(/"/g, '&quot;');
      const qs = r.questions.map((q, qi) => {{
        const val = getRoleField(r.slug, 'q_' + qi).replace(/</g, '&lt;');
        return `<div class="resp-item"><div>${{fmtMdInline(q)}}</div><textarea id="resp-q-${{qi}}" class="resp-textarea" placeholder="${{UI.ph_ans}}" oninput="saveRoleField('${{r.slug}}', 'q_${{qi}}', this.value)">${{val}}</textarea></div>`;
      }}).join('');
      const dlLinks = [
        r.pdf_rel ? `<a class="btn" href="./${{r.pdf_rel}}">${{UI.btn_role_pdf}}</a>` : '',
        r.docx_rel ? `<a class="btn sec" href="./${{r.docx_rel}}">${{UI.btn_role_docx}}</a>` : '',
        r.md_rel ? `<a class="btn sec" href="./${{r.md_rel}}">${{UI.btn_role_md}}</a>` : '',
      ].filter(Boolean).join('');
      document.getElementById('role-detail').innerHTML = `
        <h2>${{r.title}}</h2><p>${{r.lead}}</p>${{secs}}
        <div style="background:#f0fdfa; border:1px solid #99f6e4; border-radius:10px; padding:14px 16px;">
          <h3>${{r.questions_title}}</h3>
          <p class="muted" style="margin:4px 0 8px;">${{UI.role_reply_hint}}</p>
          <div class="resp-meta">
            <input id="resp-author" class="resp-input" type="text" placeholder="${{UI.ph_name}}" value="${{savedAuthor}}" oninput="saveRoleField('${{r.slug}}', 'author', this.value)" />
            <input id="resp-inst" class="resp-input" type="text" placeholder="${{UI.ph_inst}}" value="${{savedInst}}" oninput="saveRoleField('${{r.slug}}', 'inst', this.value)" />
          </div>
          ${{qs}}
          <div class="btn-row" style="margin-top:12px;">
            <button class="btn teal" onclick="copyRoleFeedback(${{selectedIdx}})">${{UI.btn_copy}}</button>
            <button class="btn" onclick="downloadRoleFeedback(${{selectedIdx}}, 'doc')">${{UI.btn_doc}}</button>
            <button class="btn sec" onclick="downloadRoleFeedback(${{selectedIdx}}, 'md')">${{UI.btn_md}}</button>
            <button class="btn sec" onclick="emailRoleFeedback(${{selectedIdx}})">${{UI.btn_mail}}</button>
            <button class="btn sec" onclick="clearRoleFeedback(${{selectedIdx}})">${{UI.btn_clear}}</button>
          </div>
          <div id="resp-status" class="resp-status">${{UI.autosave_ready}}</div>
        </div>
        ${{dlLinks ? `<div class="btn-row" style="margin-top:14px;">${{dlLinks}}</div>` : ''}}
      `;
    }}

    function renderCharts(idx = 0) {{
      if (!CHARTS.length) return;
      currentChartIdx = idx;
      document.getElementById('chart-tabs').innerHTML = CHARTS.map((c, i) =>
        `<button class="chart-tab ${{i===idx?'active':''}}" onclick="renderCharts(${{i}})">${{c.tab_label}}</button>`
      ).join('');
      const c = CHARTS[idx];
      document.getElementById('chart-img').src = c.data_uri;
      document.getElementById('chart-title').textContent = c.title;
      document.getElementById('chart-caption').innerHTML = `${{UI.original_file}} <a href="${{c.rel_path}}">${{c.rel_path.split('/').pop()}}</a> ${{UI.click_zoom}}`;
      const btns = document.querySelectorAll('#tab3 .step-btn');
      showChartStep(currentStep, btns[currentStep - 1]);
    }}

    function showChartStep(stepNum, btnEl) {{
      currentStep = stepNum;
      document.querySelectorAll('#tab3 .step-btn').forEach(b => b.classList.remove('active'));
      if (btnEl) btnEl.classList.add('active');
      if (!CHARTS.length) return;
      const c = CHARTS[currentChartIdx];
      document.getElementById('chart-step-text').textContent = stepNum === 1 ? c.step1_axes : (stepNum === 2 ? c.step2_look : c.step3_meaning);
    }}

    function renderNbQuestions() {{
      document.getElementById('nb-questions-grid').innerHTML = NB_Q.map((item, idx) => `
        <div class="card" style="margin:0; background:#f8fafc;">
          <div class="pill">${{item.role}}</div>
          <p style="margin:4px 0 10px; font-size:0.9rem;">${{item.question}}</p>
          <button class="btn sec" style="padding:5px 10px; font-size:0.8rem;" onclick="copyNbPrompt(${{idx}}, this)">${{UI.copy_q}}</button>
        </div>
      `).join('');
    }}

    function copyNbPrompt(idx, btn) {{
      navigator.clipboard?.writeText(NB_Q[idx].question);
      const old = btn.textContent; btn.textContent = '✓'; setTimeout(() => {{ btn.textContent = old; }}, 1200);
    }}

    function filterIceberg(tier, btn) {{
      icebergTier = tier;
      document.querySelectorAll('#tab5 .chart-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      renderIceberg();
    }}

    function renderIceberg() {{
      const q = (document.getElementById('iceberg-search').value || '').toLowerCase().trim();
      const rows = ICEBERG.filter(r =>
        (icebergTier === 'all' || r.tier === icebergTier) &&
        (!q || (r.title + ' ' + r.desc + ' ' + r.tier_label).toLowerCase().includes(q))
      );
      document.getElementById('iceberg-tbody').innerHTML = rows.map(r => `
        <tr>
          <td><span class="pill ${{r.tier}}">${{r.tier_label}}</span></td>
          <td><strong>${{r.title}}</strong></td>
          <td>${{r.desc}}</td>
          <td><a class="btn sec" style="padding:4px 9px; font-size:0.8rem;" href="${{r.path}}">${{UI.open_lbl}}</a></td>
        </tr>
      `).join('');
    }}

    function openZoom(src) {{ document.getElementById('zoom-img').src = src; document.getElementById('zoom-modal').classList.add('open'); }}

    renderTranscript();
    renderRoles(0);
    renderCharts(0);
    renderNbQuestions();
    renderIceberg();
  </script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page_html, encoding="utf-8")
    return {
        "html": str(out_html),
        "bytes": out_html.stat().st_size,
        "embedded_charts": len(charts_payload),
        "mode": mode,
    }
