#!/usr/bin/env python3
"""CLI unificado de post-procesamiento y empaquetado para radar-cientifico-integrado."""

import argparse
import base64
import gzip
import html
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import markdown
import networkx as nx
import numpy as np
import pandas as pd
from PIL import Image

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_ROOT / "assets"
SQRT3 = math.sqrt(3.0)
HALF_SQRT3 = SQRT3 / 2.0


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def shorten_label(s: str, max_len: int = 24) -> str:
    s = str(s).strip()
    repl = [
        ("Universidad Nacional Autónoma de México", "UNAM"),
        ("Instituto Politécnico Nacional", "IPN"),
        ("Center for Research and Advanced Studies of the National Polytechnic Institute", "CINVESTAV (EN)"),
        ("Centro de Investigación y de Estudios Avanzados", "CINVESTAV"),
        ("Benemérita Universidad Autónoma de Puebla", "BUAP"),
        ("National Institute of Astrophysics, Optics and Electronics", "INAOE"),
        ("Centro de Investigación en Materiales Avanzados", "CIMAV"),
        ("Universidad Autónoma de Nuevo León", "UANL"),
        ("Universidad Autónoma del Estado de Morelos", "UAEM Morelos"),
        ("Universidad Autónoma de San Luis Potosí", "UASLP"),
        ("Universidad de Guadalajara", "UdeG"),
        ("Tecnológico Nacional de México", "TecNM"),
        ("Universidad de Sonora", "UNISON"),
        ("Tecnológico de Monterrey", "Tec de Monterrey"),
        ("Universidad Autónoma de Querétaro", "UAQ"),
        ("Universidad de Guanajuato", "UGto"),
        ("Universidad Veracruzana", "UV"),
        ("Universidad Autónoma Metropolitana", "UAM"),
        ("Centre National de la Recherche Scientifique", "CNRS"),
        ("The University of Texas at Dallas", "UT Dallas"),
        ("Instituto Tecnológico de", "IT"),
        ("Universidad Autónoma de", "U.A."),
        ("Universidad Tecnológica de", "U.Tec."),
        ("Universidad Politécnica de", "U.Pol."),
        ("Universidad de ", "U. "),
        ("University of ", "U. "),
    ]
    for a, b in repl:
        if a in s:
            s = s.replace(a, b)
    if len(s) > max_len:
        s = s[: max_len - 1].rstrip() + "…"
    return s


def fix_som_dashboards(rep_dir: Path) -> dict:
    results = {}
    for som_dir in sorted(rep_dir.glob("som_*")):
        if not som_dir.is_dir():
            continue
        html_path = som_dir / "som_dashboard.html"
        state_path = som_dir / "som_state.json"
        if not (html_path.exists() and state_path.exists()):
            continue

        st = json.loads(state_path.read_text(encoding="utf-8"))
        cols = int(st["cols"])
        bmus = st["bmus"]
        elabels = st["entity_labels"]
        raw_mat = st["raw_matrix"]

        cell_ents = defaultdict(list)
        for idx, bmu in enumerate(bmus):
            vol = float(raw_mat[idx][0]) if idx < len(raw_mat) else 0.0
            cell_ents[int(bmu)].append((vol, str(elabels[idx])))

        cells_ranked = []
        for cell_idx, lst in cell_ents.items():
            lst_sorted = sorted(lst, key=lambda x: -x[0])
            top_vol, top_lbl = lst_sorted[0]
            r, c = cell_idx // cols, cell_idx % cols
            xc = 1.5 * c
            yc = r * SQRT3 + (HALF_SQRT3 if (c % 2 == 1) else 0.0)
            disp = shorten_label(top_lbl, 22 if "snii" in som_dir.name else 24)
            disp_tag = f"{disp} (+{len(lst_sorted)-1})" if len(lst_sorted) > 1 else disp
            cells_ranked.append((top_vol, cell_idx, xc, yc, disp_tag))

        cells_ranked.sort(key=lambda x: -x[0])
        fs = 0.56 if cols <= 45 else (0.92 if cols <= 75 else 1.22)
        sw = round(fs * 0.28, 3)

        txt = html_path.read_text(encoding="utf-8")
        placed_boxes = []
        bm = re.search(r'<g class="cluster-badges"[^>]*>(.*?)</g>', txt, re.S)
        if bm:
            for bx_m in re.finditer(r'x="([^"]+)"\s+y="([^"]+)"', bm.group(1)):
                bx, by = float(bx_m.group(1)), float(bx_m.group(2))
                placed_boxes.append((bx - 6.0, by - 2.2, bx + 6.0, by + 2.2))

        smart_nodes, extra_nodes = [], []
        max_x_grid = (cols - 1) * 1.5
        for _, _, xc, yc, disp_tag in cells_ranked:
            w = max(2.2, len(disp_tag) * fs * 0.56)
            h = fs * 1.32
            if xc <= 4.5:
                anchor, x_draw = "start", max(-0.8, xc - 0.5)
                x0, x1 = x_draw, x_draw + w
            elif xc >= max_x_grid - 4.5:
                anchor, x_draw = "end", min(max_x_grid + 0.8, xc + 0.5)
                x0, x1 = x_draw - w, x_draw
            else:
                anchor, x_draw = "middle", xc
                x0, x1 = xc - w / 2.0, xc + w / 2.0
            y0, y1 = yc - h / 2.0, yc + h / 2.0
            pad_x, pad_y = fs * 0.35, fs * 0.30
            collides = any(
                not (x1 + pad_x < bx0 or x0 - pad_x > bx1 or y1 + pad_y < by0 or y0 - pad_y > by1)
                for bx0, by0, bx1, by1 in placed_boxes
            )
            esc = html.escape(disp_tag)
            if not collides:
                placed_boxes.append((x0, y0, x1, y1))
                smart_nodes.append(
                    f'  <text class="som-lbl-smart" x="{x_draw:.3f}" y="{yc:.3f}" text-anchor="{anchor}" dominant-baseline="middle" '
                    f'fill="#ffffff" stroke="#050508" stroke-width="{sw}" paint-order="stroke fill" '
                    f'font-size="{fs:.2f}" font-weight="800" font-family="system-ui, -apple-system, sans-serif" '
                    f'data-base-size="{fs:.2f}">{esc}</text>'
                )
            else:
                extra_nodes.append(
                    f'  <text class="som-lbl-extra" style="display:none;" x="{x_draw:.3f}" y="{yc:.3f}" text-anchor="{anchor}" dominant-baseline="middle" '
                    f'fill="#f8fafc" stroke="#050508" stroke-width="{sw}" paint-order="stroke fill" '
                    f'font-size="{fs * 0.85:.2f}" font-weight="700" font-family="system-ui, -apple-system, sans-serif" '
                    f'data-base-size="{fs * 0.85:.2f}">{esc}</text>'
                )

        new_group = '<g class="cell-labels" pointer-events="none">\n' + "\n".join(smart_nodes + extra_nodes) + "\n</g>"
        txt = re.sub(r'<link[^>]+fonts\.(googleapis|gstatic)\.com[^>]*>\s*', "", txt)
        txt, cnt = re.subn(r'<g class="cell-labels"[^>]*>.*?</g>', new_group, txt, count=1, flags=re.S)
        if cnt == 1:
            btn_t = '<button class="btn-ctrl" onclick="toggleLabels()" id="btn-toggle-labels">🏷️ Labels</button>'
            btn_r = (
                '<button class="btn-ctrl" onclick="toggleLabels()" id="btn-toggle-labels">🏷️ Etiquetas</button>\n'
                f'        <button class="btn-ctrl" onclick="toggleAllLabels()" id="btn-all-labels">Mostrar Todas ({len(cells_ranked)})</button>'
            )
            if 'id="btn-all-labels"' not in txt:
                txt = txt.replace(btn_t, btn_r, 1)
            old_fn = """    function toggleLabels() {
      const labels = document.querySelectorAll('.cell-labels');
      labels.forEach(l => {
        l.style.display = (l.style.display === 'none') ? 'block' : 'none';
      });
    }"""
            new_fn = """    let showAllCellLabels = false;
    function toggleLabels() {
      const labels = document.querySelectorAll('.cell-labels');
      labels.forEach(l => {
        l.style.display = (l.style.display === 'none') ? 'block' : 'none';
      });
    }
    function toggleAllLabels() {
      showAllCellLabels = !showAllCellLabels;
      document.querySelectorAll('.som-lbl-extra').forEach(t => {
        t.style.display = showAllCellLabels ? 'block' : 'none';
      });
      const btn = document.getElementById('btn-all-labels');
      if (btn) btn.textContent = showAllCellLabels ? 'Sin Empalme (""" + str(len(smart_nodes)) + """)' : 'Mostrar Todas (""" + str(len(cells_ranked)) + """)';
    }"""
            if "function toggleAllLabels()" not in txt:
                txt = txt.replace(old_fn, new_fn, 1)
            html_path.write_text(txt, encoding="utf-8")
            results[som_dir.name] = {"cells": len(cells_ranked), "smart": len(smart_nodes)}
    return results


def fix_snii_vosviewer_overlay(rep_dir: Path) -> bool:
    p = rep_dir / "red_colaboracion_snii_vosviewer.html"
    if not p.exists():
        return False
    txt = p.read_text(encoding="utf-8")
    txt = txt.replace('<button class="active" data-mode="network">Network</button>', '<button data-mode="network">Network</button>')
    txt = txt.replace('<button data-mode="overlay">Overlay</button>', '<button class="active" data-mode="overlay">Overlay</button>')
    txt = txt.replace('<div id="leg-ovl" style="display:none; margin-top:6px;">', '<div id="leg-ovl" style="display:block; margin-top:6px;">')
    txt = txt.replace("let visualMode = 'network';", "let visualMode = 'overlay';")
    p.write_text(txt, encoding="utf-8")
    return True


def fix_keywords_vosviewer(rep_dir: Path) -> dict:
    vk_path = rep_dir / "vosviewer_keywords.json"
    html_path = rep_dir / "red_keywords_vosviewer.html"
    if not vk_path.exists():
        return {}
    vk = json.loads(vk_path.read_text(encoding="utf-8"))
    items = vk["network"]["items"]
    links = vk["network"]["links"]

    G = nx.Graph()
    for it in items:
        G.add_node(it["id"], occ=float(it["weights"].get("Occurrences", 1)))
    for l in links:
        G.add_edge(l["source_id"], l["target_id"], weight=math.pow(max(0.1, float(l.get("strength", 1.0))), 0.65))
    pos = nx.spring_layout(G, weight="weight", k=1.85, iterations=450, seed=42)
    ids = sorted(G.nodes())
    coords = np.array([pos[i] for i in ids], dtype=float)
    coords -= coords.mean(axis=0)
    coords /= (np.max(np.abs(coords)) or 1.0)
    coords *= 0.88
    occ_map = {it["id"]: float(it["weights"].get("Occurrences", 1)) for it in items}
    vmax = max(occ_map.values()) or 1.0
    radii = np.array([0.045 + 0.068 * math.sqrt(occ_map[i] / vmax) for i in ids])
    for _ in range(140):
        moved = False
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                dx, dy = coords[i, 0] - coords[j, 0], coords[i, 1] - coords[j, 1]
                d = math.hypot(dx, dy) + 1e-6
                md = (radii[i] + radii[j]) * 1.32
                if d < md:
                    push = (md - d) * 0.40
                    coords[i] += [dx / d * push, dy / d * push]
                    coords[j] -= [dx / d * push, dy / d * push]
                    moved = True
        if not moved:
            break
    coords -= coords.mean(axis=0)
    coords /= (np.max(np.abs(coords)) or 1.0)
    coords *= 0.92
    pos_map = {ids[i]: (round(float(coords[i, 0]), 4), round(float(coords[i, 1]), 4)) for i in range(len(ids))}
    for it in items:
        it["x"], it["y"] = pos_map[it["id"]]
        it["scores"]["Occurrences"] = it["weights"].get("Occurrences", 0)
    vk_path.write_text(json.dumps(vk, ensure_ascii=False, indent=2), encoding="utf-8")

    # Render clean GobMX Canvas VOSviewer HTML if template isn't already updated
    if html_path.exists():
        cur = html_path.read_text(encoding="utf-8")
        if "colorScaleGob" not in cur:
            # Replace legacy NaN-prone script with bounded payload viewer
            cl_tops = defaultdict(list)
            for it in sorted(items, key=lambda r: -r["weights"]["Occurrences"]):
                cl_tops[int(it["cluster"])].append(it["label"])
            html_path.write_text(_render_kw_vos_html(vk, cl_tops), encoding="utf-8")
    return {"items": len(items), "links": len(links)}


def _render_kw_vos_html(vk: dict, cl_tops: dict) -> str:
    clusters_set = sorted(cl_tops.keys())
    cl_leg = {c: f"Clúster {c} ({', '.join(cl_tops[c][:2])})" for c in clusters_set}
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><title>Red VOSviewer Palabras Clave</title>
<style>:root{{--bg:#F8F1E5;--canvas:#FDFBF6;--panel:#FFF;--border:#E3D8C6;--ink:#3A3A3A;--muted:#6B645C;--cafe:#8F6339;--guinda:#AE2A5A}}
*{{box-sizing:border-box;margin:0;padding:0;font-family:'Noto Sans',sans-serif}}body{{background:var(--canvas);color:var(--ink);height:100vh;display:flex;flex-direction:column;overflow:hidden}}
header{{background:var(--bg);border-bottom:1.5px solid var(--border);padding:8px 16px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}}
h1{{font-family:'Noto Serif',serif;font-size:14.5px}}p{{font-size:11px;color:var(--muted)}}
.controls{{display:flex;gap:6px;align-items:center;flex-wrap:wrap}}.seg{{display:flex;background:#fff;border:1px solid var(--border);border-radius:999px;padding:2px}}
.seg button{{border:none;background:transparent;padding:4px 9px;border-radius:999px;font-size:10.5px;font-weight:600;color:var(--muted);cursor:pointer}}
.seg button.active{{background:var(--guinda);color:#fff}}select,input{{border:1px solid var(--cafe);border-radius:6px;padding:3px 6px;font-size:10.5px}}
main{{flex:1;position:relative}}canvas{{width:100%;height:100%;display:block}}
#legend{{position:absolute;left:14px;bottom:14px;background:rgba(253,251,246,.95);border:1px solid var(--border);border-radius:8px;padding:8px 12px;font-size:10.5px}}</style></head>
<body><header><div><h1>Red VOSviewer de Palabras Clave</h1><p>{len(vk['network']['items'])} descriptores &bull; {len(vk['network']['links'])} enlaces</p></div>
<div class="controls"><div class="seg" id="vt"><button class="active" data-m="network">Network</button><button data-m="overlay">Overlay</button></div>
<select id="sm"><option value="Occurrences">Ocurrencias</option><option value="Total link strength">Fuerza enlaces</option></select>
<input id="sb" placeholder="Buscar..."></div></header>
<main><canvas id="c"></canvas><div id="legend">{' | '.join(cl_leg.values())}</div></main>
<script>
const P={json.dumps(vk, ensure_ascii=False)};const items=P.network.items,links=P.network.links,imap=new Map(items.map(i=>[i.id,i]));
const CL={{1:'#1F6B98',2:'#3F7A44',3:'#A9482F',4:'#AE2A5A',5:'#8F6339'}};
const c=document.getElementById('c'),x=c.getContext('2d');let W=0,H=0,sm='Occurrences',vm='network',q='';
function rs(){{W=c.width=c.clientWidth;H=c.height=c.clientHeight;dr();}}window.onresize=rs;
function pt(a,b){{const s=Math.min(W,H)*0.42;return[W/2+a*s,H/2+b*s];}}
function dr(){{x.fillStyle='#FDFBF6';x.fillRect(0,0,W,H);const vmax=Math.max(...items.map(i=>i.weights[sm]||1));
links.slice(0,800).forEach(l=>{{if(l.strength<140)return;const u=imap.get(l.source_id),v=imap.get(l.target_id);if(!u||!v)return;
const[ux,uy]=pt(u.x,u.y),[vx,vy]=pt(v.x,v.y);x.beginPath();x.moveTo(ux,uy);x.lineTo(vx,vy);x.strokeStyle='rgba(143,99,57,0.16)';x.stroke();}});
items.forEach(i=>{{const[sx,sy]=pt(i.x,i.y),r=5+Math.sqrt((i.weights[sm]||1)/vmax)*18;
x.beginPath();x.arc(sx,sy,r,0,Math.PI*2);x.fillStyle=CL[i.cluster]||'#1F6B98';x.globalAlpha=(!q||i.label.toLowerCase().includes(q))?0.9:0.2;x.fill();
x.globalAlpha=1;x.font='600 10px sans-serif';x.fillStyle='#3A3A3A';x.textAlign='center';x.fillText(i.label,sx,sy-r-3);}});}}
document.getElementById('sm').onchange=e=>{{sm=e.target.value;dr();}};document.getElementById('sb').oninput=e=>{{q=e.target.value.toLowerCase();dr();}};rs();
</script></body></html>"""


def cmd_patch_visuals(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rep_dir = ws / "reportes"
    if not rep_dir.exists():
        die(f"No existe {rep_dir}")
    summary = {}
    if args.fix_all or args.fix_som:
        summary["som"] = fix_som_dashboards(rep_dir)
    if args.fix_all or args.fix_vosviewer:
        summary["snii_overlay"] = fix_snii_vosviewer_overlay(rep_dir)
        summary["keywords_vosviewer"] = fix_keywords_vosviewer(rep_dir)
    out_log = rep_dir / "patch_visuals_summary.json"
    out_log.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK: Parches visuales aplicados. Resumen en {out_log}")


def _strip_authors_md(md_text: str) -> str:
    # Remove explicit author blocks / SNII researcher tables when --sin-autores is requested
    md_text = re.sub(r"(?im)^\*\*Autores?:\*\*.*$", "", md_text)
    md_text = re.sub(r"(?is)###\s*5\.1\.[^\n]*\n.*?(?=###\s*5\.2\.|##\s*6\.)", "### 5.1. Base Nacional SNII y Topología de Colaboración (Anonimizada)\n\nSe omiten identidades individuales conforme al modo `--sin-autores`, conservando métricas institucionales y de red.\n\n", md_text)
    return md_text


def cmd_build_docx_pdf(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    md_path = Path(args.md).resolve()
    if not md_path.exists():
        die(f"No existe manuscrito Markdown: {md_path}")
    tema = re.sub(r"[^A-Za-z0-9_]+", "_", args.tema.upper()).strip("_")
    md_text = md_path.read_text(encoding="utf-8")
    if args.sin_autores:
        md_text = _strip_authors_md(md_text)

    html_body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    # Resolve relative image paths so headless Chrome & LibreOffice embed them reliably
    html_body = re.sub(
        r'src="(?:\./)?(reportes/[^"]+)"',
        lambda m: f'src="file://{(ws / m.group(1)).as_posix()}"',
        html_body,
    )
    is_acad = getattr(args, "theme", "gobmx") == "academic"
    h2_col = "#1E3A8A" if is_acad else "#AE2A5A"
    rule_col = "#1E3A8A" if is_acad else "#8F6339"
    th_bg = "#EFF6FF" if is_acad else "#EBDCC9"
    td_bd = "#CBD5E1" if is_acad else "#E3D8C6"
    font_body = "'Inter', 'Liberation Sans', sans-serif" if is_acad else "'Noto Sans', sans-serif"
    font_head = "'Inter', 'Liberation Sans', sans-serif" if is_acad else "'Noto Serif', serif"

    html_doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><style>
    @page {{ size: letter; margin: 20mm 18mm; }}
    body {{ font-family: {font_body}; color: #0F172A; line-height: 1.55; font-size: 10.5pt; }}
    h1,h2,h3 {{ font-family: {font_head}; color: #0F172A; }}
    h2 {{ color: {h2_col}; border-bottom: 1.5px solid {rule_col}; padding-bottom: 4px; margin-top: 18pt; }}
    table {{ width: 100%; border-collapse: collapse; margin: 10pt 0; font-size: 9pt; }}
    th {{ background: {th_bg}; text-align: left; padding: 6pt; border-bottom: 1.5px solid {rule_col}; }}
    td {{ padding: 5pt 6pt; border-bottom: 1px solid {td_bd}; }}
    img {{ max-width: 100%; height: auto; display: block; margin: 10pt auto; }}
    </style></head><body>{html_body}</body></html>"""

    tmp_html = ws / f".tmp_compile_{tema}.html"
    tmp_html.write_text(html_doc, encoding="utf-8")
    pdf_out = ws / f"REPORTE_RADAR_{tema}.pdf"
    docx_out = ws / f"REPORTE_RADAR_{tema}.docx"

    try:
        subprocess.run(
            ["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
             "--no-pdf-header-footer", f"--print-to-pdf={pdf_out}", tmp_html.as_uri()],
            check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["libreoffice", "--headless", "--infilter=HTML (StarWriter)", "--convert-to", "docx", "--outdir", str(ws), str(tmp_html)],
            check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
        gen_docx = ws / f".tmp_compile_{tema}.docx"
        if gen_docx.exists():
            shutil.move(str(gen_docx), str(docx_out))
        if not docx_out.exists() or docx_out.stat().st_size == 0:
            raise RuntimeError(f"LibreOffice no produjo {docx_out.name}")
    except Exception as exc:
        die(f"Fallo al compilar DOCX/PDF: {exc}")
    finally:
        if tmp_html.exists():
            tmp_html.unlink()

    print(f"OK: Generados {docx_out} y {pdf_out}")


def cmd_build_portal_html(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rep_dir = ws / "reportes"
    md_path = Path(args.md).resolve()
    if not md_path.exists():
        die(f"No existe manuscrito Markdown: {md_path}")

    tema = re.sub(r"[^A-Za-z0-9_]+", "_", args.tema.upper()).strip("_")
    out_html = Path(args.output).resolve() if args.output else ws / f"REPORTE_INTEGRADO_{tema}.html"
    md_text = md_path.read_text(encoding="utf-8")
    if args.sin_autores:
        md_text = _strip_authors_md(md_text)

    body_html = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    # Embed PNGs as WebP base64
    def embed_img(m):
        rel = m.group(1)
        p = ws / rel
        if not p.exists():
            return m.group(0)
        im = Image.open(p).convert("RGB")
        if im.width > 1400:
            im = im.resize((1400, int(im.height * 1400 / im.width)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="WEBP", quality=85, method=6)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f'src="data:image/webp;base64,{b64}"'

    body_html = re.sub(r'src="([^"]+\.(?:png|jpg|webp))"', embed_img, body_html)
    body_html = body_html.replace("<table>", '<div class="tbl-wrap"><table class="rep-tbl">').replace("</table>", "</table></div>")

    # Pack available interactive HTML modules via gzip+base64
    def first_existing(paths):
        for pp in paths:
            if pp.exists():
                return pp
        return None

    candidates = {
        "vos_snii": rep_dir / "red_colaboracion_snii_vosviewer.html",
        "alluvial": first_existing([
            rep_dir / "alluvial_lineages.html",
            rep_dir / "fronts" / "alluvial_lineages.html",
        ]),
        "fronts_vos": first_existing([
            rep_dir / "fronts_coupling_vosviewer.html",
            rep_dir / "fronts" / "fronts_coupling_vosviewer.html",
        ]),
        "som_frentes": rep_dir / "som_frentes" / "som_dashboard.html",
        "som_inst": first_existing([
            rep_dir / "som_instituciones" / "som_dashboard.html",
            rep_dir / "som_dashboard.html",
        ]),
        "som_snii": rep_dir / "som_snii" / "som_dashboard.html",
        "som_traj": first_existing([
            rep_dir / "som_trajectories.html",
            rep_dir / "som_instituciones" / "som_trajectories.html",
            rep_dir / "som_frentes" / "som_trajectories.html",
        ]),
        "som_long": first_existing([
            rep_dir / "longitudinal_dashboard.html",
            rep_dir / "neural_longitudinal_dashboard.html",
            rep_dir / "som_longitudinal" / "som_dashboard.html",
        ]),
        "kw_vos": first_existing([
            rep_dir / "red_keywords_vosviewer.html",
            rep_dir / "network_keywords.html",
        ]),
        "kw_knomap": first_existing([
            rep_dir / "red_keywords_knomap.html",
            rep_dir / "network_keywords_knomap.html",
        ]),
        "geo": rep_dir / "geopolitical_dashboard.html",
        "sdg": rep_dir / "sdg_impact_dashboard.html",
        "oa": rep_dir / "oa_breakdown.html",
        "growth": rep_dir / "growth_kinetics.html",
    }
    if args.sin_autores:
        candidates.pop("vos_snii", None)
        candidates.pop("som_snii", None)

    mods_gz = {}
    for k, p in candidates.items():
        if p is not None and p.exists():
            mods_gz[k] = base64.b64encode(gzip.compress(p.read_bytes(), compresslevel=9)).decode("ascii")

    # Auto-load multi-dataset searchable tables (Dependencias, Instituciones, Frentes, SNII)
    def load_table_glob(patterns, limit=1500):
        for pat in patterns:
            for p in sorted(ws.glob(pat)):
                try:
                    df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
                    return df.head(limit).fillna("").to_dict("records")
                except Exception:
                    continue
        return []

    table_data = {}
    table_labels = {}
    dep_rows = load_table_glob(["matrices/*dependen*.parquet", "matrices/*dependen*.csv", "matrices/*depto*.parquet", "matrices/*depto*.csv", "reportes/*dependen*.csv"])
    if dep_rows:
        table_data["dependencias"] = dep_rows
        table_labels["dependencias"] = f"Dependencias / Deptos ({len(dep_rows)})"
    inst_rows = load_table_glob(["matrices/*instituc*.parquet", "matrices/*instituc*.csv", "matrices/*peer*.parquet", "matrices/*peer*.csv"])
    if inst_rows:
        table_data["instituciones"] = inst_rows
        table_labels["instituciones"] = f"Instituciones / Pares ({len(inst_rows)})"
    fronts_rows = load_table_glob(["reportes/exploracion/coupling/fronts_summary.csv"])
    if fronts_rows:
        table_data["fronts"] = fronts_rows
        table_labels["fronts"] = f"Frentes de Investigación ({len(fronts_rows)})"
    if not args.sin_autores:
        snii_rows = load_table_glob(["matrices/*snii*.parquet", "matrices/*snii*.csv"])
        if snii_rows:
            table_data["snii"] = snii_rows
            table_labels["snii"] = f"Claustro SNII ({len(snii_rows)})"

    theme_name = getattr(args, "theme", "gobmx")
    if theme_name == "academic":
        theme_path = SKILL_ROOT.parent / "template-informe-tecnico-institucional" / "assets" / "theme_academic_portal.css"
    else:
        theme_path = ASSETS_DIR / "theme_gobmx_portal.css"
    theme_css = theme_path.read_text(encoding="utf-8")

    ds_opts = "".join(f'<option value="{k}">{html.escape(lbl)}</option>' for k, lbl in table_labels.items())
    has_tables = bool(table_data)
    tab_btns = ['<button class="active" data-tab="report">1. Informe</button>']
    panes = [f'<section class="pane active" id="tab-report"><div class="scroll-doc"><article class="paper-sheet">{body_html}</article></div></section>']
    if has_tables:
        tab_btns.append('<button data-tab="tables">2. Tablas Buscables</button>')
        panes.append(
            f'<section class="pane" id="tab-tables"><div class="explorer"><div class="exp-bar">'
            f'<select id="dt-ds">{ds_opts}</select>'
            f'<input id="dt-q" placeholder="Buscar registro..." style="flex:1;">'
            f'<span id="dt-cnt" style="font-size:12px;font-weight:700;color:var(--gob-guinda);"></span>'
            f'<button id="dt-csv">Descargar CSV</button></div>'
            f'<div class="exp-tbl-box"><table class="dt" id="dt"><thead></thead><tbody></tbody></table></div></div></section>'
        )

    for mk, lbl in [("vos_snii", "Red VOSviewer SNII"), ("alluvial", "Aluvial AMI"), ("fronts_vos", "Frentes VOSviewer"),
                    ("som_frentes", "SOM Frentes"), ("som_inst", "SOM Instituciones"), ("som_snii", "SOM SNII"),
                    ("som_traj", "Trayectorias SOM"), ("som_long", "SOM Longitudinal"),
                    ("kw_vos", "Palabras Clave VOS"), ("geo", "Geopolítica"), ("oa", "Acceso Abierto"), ("sdg", "ODS")]:
        if mk in mods_gz:
            tab_btns.append(f'<button data-tab="{mk}">{lbl}</button>')
            panes.append(f'<section class="pane" id="tab-{mk}"><iframe class="mod-frame" data-mod="{mk}"></iframe></section>')

    portal = f"""<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{html.escape(args.tema)}</title>
<style>{theme_css}
*{{box-sizing:border-box;margin:0;padding:0;font-family:var(--font-sans)}}body{{background:var(--canvas-cover);color:var(--ink-primary);height:100vh;display:flex;flex-direction:column;overflow:hidden}}
header.topbar{{background:var(--canvas-cover);border-top:5px solid var(--gob-cafe);border-bottom:1.5px solid var(--border-warm);padding:12px 22px 10px;display:flex;flex-direction:column;gap:8px}}
.kicker-top{{font-size:10.5px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--gob-cafe)}}
header h1{{font-family:var(--font-serif);font-size:20px}}nav.tabs{{display:flex;flex-wrap:wrap;gap:6px}}
nav.tabs button{{background:#fff;color:var(--ink-secondary);border:1px solid var(--border-warm);border-radius:999px;padding:5px 12px;font-size:11.5px;font-weight:600;cursor:pointer}}
nav.tabs button.active{{background:var(--gob-guinda);color:#fff;border-color:var(--gob-guinda)}}
main.stage{{flex:1;overflow:hidden}}section.pane{{display:none;width:100%;height:100%}}section.pane.active{{display:flex;flex-direction:column}}
.scroll-doc{{flex:1;overflow-y:auto;padding:24px}}.paper-sheet{{max-width:1060px;margin:0 auto;background:var(--canvas-slide);padding:38px 48px;border-radius:10px;border:1px solid var(--border-warm);border-top:5px solid var(--gob-cafe);line-height:1.62}}
.paper-sheet h1,.paper-sheet h2{{font-family:var(--font-serif)}}.paper-sheet h2{{color:var(--gob-guinda);border-bottom:2px solid var(--gob-cafe);padding-bottom:5px;margin:24px 0 12px}}
.paper-sheet img{{max-width:100%;border-radius:8px;border:1px solid var(--border-warm);margin:14px auto;display:block}}
.tbl-wrap{{overflow-x:auto;margin:14px 0}}table.rep-tbl,table.dt{{width:100%;border-collapse:collapse;font-size:12px;background:#fff}}
table.rep-tbl th,table.dt th{{background:var(--surface-sand);padding:8px;text-align:left;border-bottom:2px solid var(--gob-cafe)}}
table.rep-tbl td,table.dt td{{padding:7px 8px;border-bottom:1px solid var(--border-warm)}}
.explorer{{flex:1;display:flex;flex-direction:column;padding:16px;gap:10px;overflow:hidden}}.exp-bar{{display:flex;gap:10px;align-items:center;background:#fff;padding:10px;border-radius:8px;border:1px solid var(--border-warm)}}
.exp-bar select,.exp-bar input{{border:1px solid var(--gob-cafe);border-radius:6px;padding:6px 10px;font-size:12px}}.exp-bar button{{background:var(--gob-verde);color:#fff;border:none;border-radius:999px;padding:6px 14px;font-weight:700;cursor:pointer}}
.exp-tbl-box{{flex:1;overflow:auto;border:1px solid var(--border-warm);border-radius:8px}}iframe.mod-frame{{flex:1;width:100%;height:100%;border:none;background:#fff}}
</style></head><body>
<header class="topbar"><div class="kicker-top">{html.escape(args.tema.upper())}</div>
<h1>{html.escape(args.tema)}</h1>
<nav class="tabs" id="mt">{''.join(tab_btns)}</nav></header>
<main class="stage">{''.join(panes)}</main>
<script>
const SUB_HTML_GZ_B64={json.dumps(mods_gz)};const TABLE_DATA={json.dumps(table_data, ensure_ascii=False)};const cache={{}};
async function dec(k){{if(cache[k])return cache[k];const b=atob(SUB_HTML_GZ_B64[k]),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
return cache[k]=await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).text();}}
document.querySelectorAll('#mt button').forEach(b=>b.onclick=async()=>{{document.querySelectorAll('#mt button').forEach(x=>x.classList.remove('active'));
document.querySelectorAll('section.pane').forEach(p=>p.classList.remove('active'));b.classList.add('active');
const p=document.getElementById('tab-'+b.dataset.tab);p.classList.add('active');
for(const f of p.querySelectorAll('iframe.mod-frame')){{if(!f.dataset.loaded){{f.dataset.loaded='1';f.srcdoc=await dec(f.dataset.mod);}}}}}});
function curRows(){{const dsEl=document.getElementById('dt-ds');if(!dsEl)return[];const q=(document.getElementById('dt-q').value||'').toLowerCase();
return (TABLE_DATA[dsEl.value]||[]).filter(r=>!q||JSON.stringify(r).toLowerCase().includes(q));}}
function rdt(){{const rows=curRows(),cnt=document.getElementById('dt-cnt');if(cnt)cnt.textContent=rows.length+' registros';
const cols=rows.length?Object.keys(rows[0]):[];document.querySelector('#dt thead').innerHTML='<tr>'+cols.map(c=>`<th>${{c}}</th>`).join('')+'</tr>';
document.querySelector('#dt tbody').innerHTML=rows.slice(0,400).map(r=>'<tr>'+cols.map(c=>`<td>${{r[c]??''}}</td>`).join('')+'</tr>').join('');}}
if(document.getElementById('dt-ds')){{document.getElementById('dt-ds').onchange=rdt;document.getElementById('dt-q').oninput=rdt;
document.getElementById('dt-csv').onclick=()=>{{const ds=document.getElementById('dt-ds').value,rows=curRows();if(!rows.length)return;
const cols=Object.keys(rows[0]),csv=[cols.join(',')].concat(rows.map(r=>cols.map(c=>`"${{String(r[c]??'').replace(/"/g,'""')}}"`).join(','))).join('\\n');
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{{type:'text/csv'}}));a.download=ds+'.csv';a.click();}};rdt();}}
</script></body></html>"""
    out_html.write_text(portal, encoding="utf-8")
    print(f"OK: Portal HTML generado en {out_html} ({len(mods_gz)} módulos comprimidos)")


def cmd_build_deck(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rep_dir = ws / "reportes"
    tema = re.sub(r"[^A-Za-z0-9_]+", "_", args.tema.upper()).strip("_")
    html_out = Path(args.output).resolve() if args.output else ws / f"PRESENTACION_{tema}.html"
    pdf_out = Path(args.pdf_out).resolve() if args.pdf_out else ws / f"PRESENTACION_{tema}.pdf"

    from_html = getattr(args, "from_html", None)
    if from_html:
        src_html = Path(from_html).resolve()
        if not src_html.exists():
            die(f"No existe HTML personalizado para deck: {src_html}")
        if src_html != html_out:
            shutil.copyfile(src_html, html_out)
    else:
        theme_name = getattr(args, "theme", "gobmx")
        if theme_name == "academic":
            tpl = SKILL_ROOT.parent / "template-informe-tecnico-institucional" / "assets" / "plantilla_presentacion_academic_16_9.html"
        else:
            tpl = ASSETS_DIR / "plantilla_presentacion_16_9.html"
        if not tpl.exists():
            die(f"No existe plantilla 16:9: {tpl}")
        txt = tpl.read_text(encoding="utf-8")
        txt = txt.replace("Título principal de la presentación:", f"{html.escape(args.tema)}")
        txt = txt.replace("Institución o Dependencia Evaluada", f"{html.escape(args.tema)}")
        txt = txt.replace("PROYECTO O DOCUMENTO SECTORIAL · SUBTÍTULO DE REFERENCIA", f"{html.escape(args.tema.upper())}")

        # Auto-populate real KPIs and figure from workspace artifacts when available
        corpus_p = ws / "corpus.parquet"
        oa_p = rep_dir / "oa_breakdown.json"
        sdg_p = rep_dir / "sdg_impact_summary.json"
        if corpus_p.exists():
            try:
                cdf = pd.read_parquet(corpus_p)
                n_docs = len(cdf)
                fwci_avg = float(pd.to_numeric(cdf["fwci"], errors="coerce").mean()) if "fwci" in cdf.columns else 0.0
                pct_oa = float((cdf["oa_status"].fillna("closed").str.lower() != "closed").mean() * 100) if "oa_status" in cdf.columns else 0.0
                txt = txt.replace('<div class="kpi-val">0,000</div>', f'<div class="kpi-val">{n_docs:,}</div>')
                txt = txt.replace('<div class="kpi-val">0.00 FWCI</div>', f'<div class="kpi-val">{fwci_avg:.2f} FWCI</div>')
                if sdg_p.exists():
                    sdg_cov = json.loads(sdg_p.read_text(encoding="utf-8")).get("coverage_pct", 0.0)
                    txt = txt.replace('<div class="kpi-val">000 SNII</div>', f'<div class="kpi-val">{pct_oa:.1f}% OA</div>')
                    txt = txt.replace("Claustro Verificado", "Acceso Abierto & ODS")
                    txt = txt.replace("Niveles C–E y cobertura por departamento", f"Cobertura Agenda 2030: {sdg_cov}%")
                elif oa_p.exists():
                    oa_pct = json.loads(oa_p.read_text(encoding="utf-8")).get("oa_percentage", pct_oa)
                    txt = txt.replace('<div class="kpi-val">000 SNII</div>', f'<div class="kpi-val">{oa_pct:.1f}% OA</div>')
            except Exception:
                pass
        for fig_cand in [rep_dir / "som_clusters_es.png", rep_dir / "som_instituciones" / "som_clusters_es.png", rep_dir / "som_trajectories_es.png", rep_dir / "sdg_grid_es.png"]:
            if fig_cand.exists():
                b64_fig = base64.b64encode(fig_cand.read_bytes()).decode("ascii")
                txt = re.sub(
                    r'<div class="placeholder-chart">.*?</div>',
                    f'<img src="data:image/png;base64,{b64_fig}" alt="{html.escape(fig_cand.name)}" />',
                    txt,
                    flags=re.DOTALL,
                )
                break
        html_out.write_text(txt, encoding="utf-8")

    subprocess.run(
        ["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
         "--no-pdf-header-footer", f"--print-to-pdf={pdf_out}", html_out.as_uri()],
        check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    print(f"OK: Presentación 16:9 generada en {html_out} y {pdf_out}")


def cmd_verify_all(args: argparse.Namespace) -> None:
    ws = Path(args.workspace).resolve()
    rep_dir = ws / "reportes"
    tema = re.sub(r"[^A-Za-z0-9_]+", "_", args.tema.upper()).strip("_")
    perfil = getattr(args, "perfil", "radar")
    checks = {
        "md": ws / f"REPORTE_RADAR_{tema}.md",
        "docx": ws / f"REPORTE_RADAR_{tema}.docx",
        "pdf": ws / f"REPORTE_RADAR_{tema}.pdf",
        "portal_html": ws / f"REPORTE_INTEGRADO_{tema}.html",
        "deck_html": ws / f"PRESENTACION_{tema}.html",
        "deck_pdf": ws / f"PRESENTACION_{tema}.pdf",
    }
    report = {"perfil": perfil}
    errors = []
    for k, p in checks.items():
        exists = p.exists() and p.stat().st_size > 0
        report[k] = {"path": str(p), "ok": exists, "bytes": p.stat().st_size if p.exists() else 0}
        if not exists:
            errors.append(f"Faltante o vacío: {p}")

    mods_found = []
    if checks["portal_html"].exists():
        txt = checks["portal_html"].read_text(encoding="utf-8")
        m = re.search(r"const SUB_HTML_GZ_B64\s*=\s*(\{.*?\});", txt)
        if m:
            mods = json.loads(m.group(1))
            for mk, mv in mods.items():
                if len(gzip.decompress(base64.b64decode(mv))) < 200:
                    errors.append(f"Módulo corrupto en portal HTML: {mk}")
            mods_found = list(mods.keys())
            report["portal_modules"] = mods_found
        else:
            errors.append("No se encontró SUB_HTML_GZ_B64 en el portal HTML")

    if perfil in ("institucion_intl", "institucion_mx"):
        req_mods = ["alluvial", "fronts_vos", "som_frentes", "som_inst", "som_traj", "kw_vos", "kw_knomap", "geo", "sdg", "oa", "growth"]
        if perfil == "institucion_mx":
            req_mods.extend(["vos_snii", "som_snii"])
        missing_mods = [m for m in req_mods if m not in mods_found]
        report["missing_required_modules"] = missing_mods
        if missing_mods:
            errors.append(f"Módulos faltantes para perfil {perfil}: {', '.join(missing_mods)}")

        req_pngs = ["sdg_grid_es.png", "oa_breakdown_es.png", "growth_kinetics_es.png", "lotka_es.png"]
        missing_pngs = [fn for fn in req_pngs if not (rep_dir / fn).exists()]
        if not ((rep_dir / "som_clusters_es.png").exists() or (rep_dir / "som_instituciones" / "som_clusters_es.png").exists()):
            missing_pngs.append("som_clusters_es.png")
        report["missing_required_pngs"] = missing_pngs
        if missing_pngs:
            errors.append(f"Gráficos 300 DPI faltantes para perfil {perfil}: {', '.join(missing_pngs)}")

        if checks["deck_html"].exists():
            d_txt = checks["deck_html"].read_text(encoding="utf-8")
            for bad_tok in ("0,000", "0.00 FWCI", "Reemplace por"):
                if bad_tok in d_txt:
                    errors.append(f"Placeholder sin poblar detectado en deck HTML: '{bad_tok}'")

    if checks["deck_pdf"].exists():
        info = subprocess.check_output(["pdfinfo", str(checks["deck_pdf"])], text=True)
        m_sz = re.search(r"Page size:\s*(.+)", info)
        page_sz = m_sz.group(1).strip() if m_sz else ""
        report["deck_page_size"] = page_sz
        if "960 x 540" not in page_sz:
            errors.append(f"Tamaño de página inesperado en deck PDF: {page_sz}")

    out_qa = rep_dir / "qa_entregables.json"
    out_qa.parent.mkdir(parents=True, exist_ok=True)
    out_qa.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if errors:
        die(" | ".join(errors))
    print(f"OK: Verificación completa exitosa. Reporte QA en {out_qa}")


def main() -> None:
    ap = argparse.ArgumentParser(description="CLI unificado de radar-cientifico-integrado")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("patch-visuals", help="Corrige SOM labels, VOSviewer y Aluvial")
    p1.add_argument("--workspace", required=True)
    p1.add_argument("--fix-all", action="store_true")
    p1.add_argument("--fix-som", action="store_true")
    p1.add_argument("--fix-vosviewer", action="store_true")

    p2 = sub.add_parser("build-docx-pdf", help="Compila DOCX y PDF desde Markdown")
    p2.add_argument("--workspace", required=True)
    p2.add_argument("--md", required=True)
    p2.add_argument("--tema", required=True)
    p2.add_argument("--theme", choices=["gobmx", "academic"], default="gobmx")
    p2.add_argument("--sin-autores", action="store_true")

    p3 = sub.add_parser("build-portal-html", help="Genera portal HTML único")
    p3.add_argument("--workspace", required=True)
    p3.add_argument("--md", required=True)
    p3.add_argument("--tema", required=True)
    p3.add_argument("--output")
    p3.add_argument("--theme", choices=["gobmx", "academic"], default="gobmx")
    p3.add_argument("--sin-autores", action="store_true")

    p4 = sub.add_parser("build-deck", help="Genera presentación 16:9 HTML + PDF")
    p4.add_argument("--workspace", required=True)
    p4.add_argument("--tema", required=True)
    p4.add_argument("--output")
    p4.add_argument("--pdf-out")
    p4.add_argument("--from-html", help="Opcional: HTML 16:9 ya poblado para compilar a PDF")
    p4.add_argument("--theme", choices=["gobmx", "academic"], default="gobmx")

    p5 = sub.add_parser("verify-all", help="Audita paridad y salud de todos los entregables")
    p5.add_argument("--workspace", required=True)
    p5.add_argument("--tema", required=True)
    p5.add_argument("--perfil", choices=["radar", "institucion_intl", "institucion_mx"], default="radar")

    args = ap.parse_args()
    if args.cmd == "patch-visuals":
        cmd_patch_visuals(args)
    elif args.cmd == "build-docx-pdf":
        cmd_build_docx_pdf(args)
    elif args.cmd == "build-portal-html":
        cmd_build_portal_html(args)
    elif args.cmd == "build-deck":
        cmd_build_deck(args)
    elif args.cmd == "verify-all":
        cmd_verify_all(args)


if __name__ == "__main__":
    main()

