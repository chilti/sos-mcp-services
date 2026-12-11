#!/usr/bin/env python3
"""
CLI Helper: Neural Longitudinal Mapping (SOM Warm-Start Chaining)
Based on:
  Jimenez-Andrade, J. L., Marti-Lahera, Y., & Carrillo-Calvet, H. (2024).
  Neural longitudinal mapping of multidimensional performance profiles of Latin American universities.
  Iberoamerican Journal of Science Measurement and Communication, 4(1), 1-16.
"""

import sys
import os
import re
import json
import csv
import math
import argparse
from collections import defaultdict, Counter
from typing import Dict, List, Any, Optional, Tuple, Set

from pathlib import Path
import numpy as np
import pandas as pd

# Ensure knomap engine & shared SOS tools are in sys.path for direct local execution
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
SOS_ROOT = str(next((p for p in Path(__file__).resolve().parents if (p / "services" / "knomap" / "tools").exists()), Path(__file__).resolve().parents[4]))
if SOS_ROOT not in sys.path:
    sys.path.insert(0, SOS_ROOT)

ENGINE_CANDIDATES = [
    os.path.abspath(os.path.join(CURRENT_DIR, "..", "..", "..", "..", "services", "knomap", "engine")),
    os.path.abspath(os.path.join(CURRENT_DIR, "..", "..", "..")),
    "/home/labsom/knomap/engine"
]
for cand in ENGINE_CANDIDATES:
    if os.path.exists(os.path.join(cand, "main_engine.py")):
        if cand not in sys.path:
            sys.path.insert(0, cand)
        lib_cand = os.path.join(cand, "lib")
        if os.path.exists(lib_cand) and lib_cand not in sys.path:
            sys.path.insert(0, lib_cand)
        break

from services.knomap.tools.som_tools import suggest_grid_size, recluster_som
from services.knomap.tools.som_evidence import (
    normalize_matrix_with_audit,
    build_svd_audit,
    compute_som_quality_metrics,
    evaluate_clustering_curve,
    render_cluster_eval_figure,
    build_cluster_profiles,
)
from services.knomap.tools.viz_tools import render_knomap_som_dashboard


I18N = {
    "en": {
        "period_title": "Period {p_key}",
        "var_prefix": "Var {i}",
        "rep_title": "# Neurocomputational Longitudinal Dynamics Report (SOM)",
        "rep_slices": "**Analyzed Time Slices:** {slices} ({n} periods)",
        "rep_protocol": "**Methodological Protocol:** Jiménez-Andrade, Martí-Lahera & Carrillo-Calvet (2024), *IJSMC*.",
        "rep_tip_action": "> **KnoMap Direct Action:** You can interactively explore this temporal sequence in the **Temporal Player** and **Side-by-Side** view.",
        "sec1_title": "## 1. Macro Level: Systemic Evolution and Components",
        "sec1_desc": "Evolution of performance ranges across key dimensions:",
        "tbl_ind_header": "Indicator / Dimension",
        "tbl_mean_prefix": "Mean {p}",
        "sec1_growth_title": "### Intertemporal Growth Rates (Δ% of the mean):",
        "tbl_dim_header": "Dimension",
        "sec2_title": "## 2. Cohort Dynamics and Entity Retention",
        "tbl_pop_header": "| Transition | Previous Base | Retained | New Entrants | Departures | Retention Rate |",
        "b_persistent_core": "- **Persistent Core (Present in 100% of periods):** {n} entity(ies).",
        "b_transient_ents": "- **Transient Entities (1 single period):** {n} entity(ies).",
        "sec3_title": "## 3. Meso Level: Cluster Dynamics (Vesanto)",
        "sec3_desc": "Structural transitions of qualitative profiles between consecutive periods:",
        "sub_transition": "### Transition: `{t_name}`",
        "b_splits": "- **Profile Differentiation (Cluster Splitting):** {n} event(s).",
        "b_split_detail": "  - Source cluster #{c} splits across: {ents}...",
        "b_no_splits": "- *No major cluster splits recorded.*",
        "b_merges": "- **Profile Homogenization (Cluster Merging):** {n} event(s).",
        "b_merge_detail": "  - Convergence toward target cluster #{c}.",
        "sec4_title": "## 4. Micro Level: Trajectories and Singular Profiles",
        "sec4_sing_title": "### Singular Profiles per Period (Entities with a unique qualitative profile):",
        "no_singulars": "*(No isolated singular profiles)*",
        "sec4_disp_title": "### Largest Displacements on the Hexagonal Lattice (Δx, Δy):",
        "cluster_changed_tag": " ⚡ *(changed cluster)*",
        "disp_item": "- **{entity}**: Displacement = {disp} hex{alert}",
        "sec5_title": "## 5. Intertemporal Synaptic Drift (Adaptive Tension ΔW)",
        "tbl_drift_header": "| Transition | Maximum Drift (ΔW max) | Mean Drift |",
    },
    "es": {
        "period_title": "Periodo {p_key}",
        "var_prefix": "Var {i}",
        "rep_title": "# Reporte de Dinámica Neurocomputacional Longitudinal (SOM)",
        "rep_slices": "**Cortes Temporales Analizados:** {slices} ({n} periodos)",
        "rep_protocol": "**Protocolo Metodológico:** Jiménez-Andrade, Martí-Lahera & Carrillo-Calvet (2024), *IJSMC*.",
        "rep_tip_action": "> **Acción Directa KnoMap:** Puedes explorar interactivamente esta secuencia temporal en el **Reproductor Temporal** y la vista **Side-by-Side**.",
        "sec1_title": "## 1. Nivel Macro: Evolución Sistémica y Componentes",
        "sec1_desc": "Evolución de los rangos de desempeño en las dimensiones clave:",
        "tbl_ind_header": "Indicador / Dimensión",
        "tbl_mean_prefix": "Media {p}",
        "sec1_growth_title": "### Tasas de Crecimiento Intertemporal (Δ% de la media):",
        "tbl_dim_header": "Dimensión",
        "sec2_title": "## 2. Dinámica de Cohortes y Retención de Entidades",
        "tbl_pop_header": "| Transición | Base Anterior | Retenidas | Nuevos Ingresos | Salidas | Tasa Retención |",
        "b_persistent_core": "- **Núcleo Persistente (Presentes en el 100% de los periodos):** {n} entidad(es).",
        "b_transient_ents": "- **Entidades Transitorias (1 solo periodo):** {n} entidad(es).",
        "sec3_title": "## 3. Nivel Meso: Dinámica de Clusters (Vesanto)",
        "sec3_desc": "Transiciones estructurales de perfiles cualitativos entre periodos consecutivos:",
        "sub_transition": "### Transición: `{t_name}`",
        "b_splits": "- **Diferenciación de Perfiles (Escisión de clusters):** {n} evento(s).",
        "b_split_detail": "  - Cluster origen #{c} se divide entre: {ents}...",
        "b_no_splits": "- *No se registraron escisiones mayores de clusters.*",
        "b_merges": "- **Homogeneización de Perfiles (Fusión de clusters):** {n} evento(s).",
        "b_merge_detail": "  - Convergencia hacia cluster destino #{c}.",
        "sec4_title": "## 4. Nivel Micro: Trayectorias y Perfiles Singulares",
        "sec4_sing_title": "### Perfiles Singulares por Periodo (Entidades con perfil cualitativo único):",
        "no_singulars": "*(Sin perfiles singulares aislados)*",
        "sec4_disp_title": "### Mayores Desplazamientos en la Cuadrícula Hexagonal (Δx, Δy):",
        "cluster_changed_tag": " ⚡ *(cambió de cluster)*",
        "disp_item": "- **{entity}**: Desplazamiento = {disp} hex{alert}",
        "sec5_title": "## 5. Deriva Sináptica Intertemporal (Tensión Adaptativa ΔW)",
        "tbl_drift_header": "| Transición | Deriva Máxima (ΔW max) | Deriva Promedio |",
    },
}


def extract_year(val: Any) -> Optional[int]:
    """Extracts a valid 4-digit calendar year (1800-2100) from diverse formats."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        try:
            if not math.isnan(val) and 1800 <= int(val) <= 2100:
                return int(val)
        except (ValueError, TypeError):
            pass
        return None
    val_str = str(val).strip()
    if not val_str:
        return None
    m = re.search(r'\b(1[89]\d\d|20\d\d)\b', val_str)
    if m:
        return int(m.group(1))
    return None


def parse_period_string(period_str: str) -> Tuple[int, int, str]:
    """Parses 'YYYY-YYYY', 'YYYY:YYYY', or 'YYYY' into (start_year, end_year, label)."""
    p = str(period_str).strip()
    if "-" in p:
        parts = p.split("-")
        s, e = int(parts[0].strip()), int(parts[1].strip())
        return min(s, e), max(s, e), f"{min(s, e)}-{max(s, e)}"
    elif ":" in p:
        parts = p.split(":")
        s, e = int(parts[0].strip()), int(parts[1].strip())
        return min(s, e), max(s, e), f"{min(s, e)}-{max(s, e)}"
    else:
        y = int(p)
        return y, y, str(y)


def generate_period_windows(
    years_list: List[int],
    window_size: int = 5,
    step_size: Optional[int] = None
) -> List[Tuple[str, int, int]]:
    """
    Generates sequence of windows [(label, start_year, end_year), ...].
    If step_size is None or equal to window_size, windows are consecutive/disjoint.
    If step_size < window_size, windows are sliding/overlapping.
    """
    clean_years = sorted(list({y for y in years_list if y and 1800 <= y <= 2100}))
    if not clean_years:
        return []

    w = max(1, int(window_size))
    s = max(1, int(step_size)) if step_size is not None else w

    if w == 1 and s == 1:
        return [(str(y), y, y) for y in clean_years]

    min_y = clean_years[0]
    max_y = clean_years[-1]

    windows = []
    cur_start = min_y
    while cur_start <= max_y:
        cur_end = min(cur_start + w - 1, max_y)
        label = f"{cur_start}-{cur_end}" if cur_start != cur_end else str(cur_start)
        if any(cur_start <= y <= cur_end for y in clean_years):
            windows.append((label, cur_start, cur_end))
        if cur_start + s > max_y:
            break
        cur_start += s

    return windows


def cmd_prepare(args):
    """
    Ingests tabular CSV, Parquet, or JSON dataset and formats it into the standard
    longitudinal periods structure for KnoMap.
    Supports temporal windowing (--window, --step, --periods) and indicator aggregation.
    """
    input_path = args.input
    if not os.path.exists(input_path):
        sys.stderr.write(f"Error: Input file does not exist: {input_path}\n")
        sys.exit(1)

    periods_data: Dict[str, Dict[str, Any]] = {}
    indicators: List[str] = []
    lower_path = input_path.lower()

    if lower_path.endswith(".json"):
        with open(input_path, "r", encoding="utf-8") as f:
            raw_json = json.load(f)

        if isinstance(raw_json, dict) and "periods_data" in raw_json:
            periods_data = raw_json["periods_data"]
            indicators = raw_json.get("indicators", [])
        elif isinstance(raw_json, dict) and any(isinstance(v, dict) and "data" in v for v in raw_json.values()):
            periods_data = raw_json
        else:
            records = raw_json.get("results") or raw_json.get("records") or raw_json.get("data") if isinstance(raw_json, dict) else raw_json
            if isinstance(records, list) and records and isinstance(records[0], dict):
                rows = records
                fieldnames = list(records[0].keys())
            else:
                sys.stderr.write("Error: Unrecognized JSON structure for longitudinal data.\n")
                sys.exit(1)
            return _process_tabular_rows(rows, fieldnames, args)

    elif lower_path.endswith(".parquet"):
        import pandas as pd
        df = pd.read_parquet(input_path)
        fieldnames = list(df.columns)
        rows = df.to_dict(orient="records")
        return _process_tabular_rows(rows, fieldnames, args)

    elif lower_path.endswith(".csv"):
        with open(input_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            rows = list(reader)
        return _process_tabular_rows(rows, fieldnames, args)

    else:
        sys.stderr.write(f"Error: Unsupported file extension for input: {input_path} (Use .parquet, .csv, or .json)\n")
        sys.exit(1)

    sorted_periods = sorted(list(periods_data.keys()))
    if len(sorted_periods) < 2:
        sys.stderr.write(f"Error: Longitudinal analysis requires at least 2 distinct periods. Found: {sorted_periods}\n")
        sys.exit(1)

    prepared_payload = {
        "periods": sorted_periods,
        "indicators": indicators,
        "periods_data": periods_data
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(prepared_payload, f, indent=2, ensure_ascii=False)

    print(f"Success! Prepared longitudinal series with {len(sorted_periods)} periods ({sorted_periods[0]} to {sorted_periods[-1]}).")
    print(f"File written to: {args.output}")


def _process_tabular_rows(rows: List[Dict[str, Any]], fieldnames: List[str], args):
    """Processes tabular rows into longitudinal periods_data."""
    entity_col = args.entity_col or next(
        (c for c in fieldnames if c.lower() in ["entity", "university", "institution", "name", "id", "universidad", "researcher", "author"]),
        None
    )
    period_col = args.period_col or next(
        (c for c in fieldnames if c.lower() in ["period", "year", "anio", "periodo", "fecha", "time", "publication_year"]),
        None
    )

    if not entity_col or not period_col:
        sys.stderr.write(f"Error: Could not identify entity column ({entity_col}) or period column ({period_col}). Specify via --entity-col and --period-col.\n")
        sys.exit(1)

    excluded_meta_cols = {
        entity_col, period_col, "entity", "period", "year", "publication_year",
        "start_year", "end_year", "first_year", "last_year", "level", "country",
        "country_code", "is_global_south", "id", "ror"
    }
    if args.indicator_cols:
        indicators = [c.strip() for c in args.indicator_cols.split(",") if c.strip() in fieldnames]
    else:
        indicators = [c for c in fieldnames if c not in excluded_meta_cols and c.lower() not in excluded_meta_cols]

    valid_indicators = []
    sample_rows = rows[:200]
    for ind in indicators:
        has_valid_num = False
        for r in sample_rows:
            val = r.get(ind)
            if val is not None and str(val).strip() != "":
                try:
                    float(val)
                    has_valid_num = True
                    break
                except (ValueError, TypeError):
                    pass
        if has_valid_num:
            valid_indicators.append(ind)
    indicators = valid_indicators

    if not indicators:
        sys.stderr.write("Error: No numeric indicator columns found for longitudinal analysis.\n")
        sys.exit(1)

    periods_data: Dict[str, Dict[str, Any]] = {}
    use_windowing = bool(args.window or args.periods or args.last_years)
    agg_method = args.agg or "mean"

    if use_windowing:
        all_years = [extract_year(r.get(period_col)) for r in rows if extract_year(r.get(period_col)) is not None]
        if not all_years:
            sys.stderr.write(f"Error: Could not extract integer publication years from column '{period_col}' for windowing.\n")
            sys.exit(1)

        if args.periods:
            windows = [(lbl, s, e) for s, e, lbl in (parse_period_string(p) for p in args.periods.split(",") if p.strip())]
        else:
            if args.last_years and args.last_years > 0:
                max_y = max(all_years)
                all_years = [y for y in all_years if y >= max_y - args.last_years + 1]
            windows = generate_period_windows(all_years, window_size=args.window or 5, step_size=args.step)

        for label, start_yr, end_yr in windows:
            period_rows = [
                r for r in rows
                if extract_year(r.get(period_col)) is not None and start_yr <= extract_year(r.get(period_col)) <= end_yr
            ]
            if not period_rows:
                continue

            entity_rows = defaultdict(list)
            for r in period_rows:
                ent_name = str(r.get(entity_col, "")).strip()
                if ent_name:
                    entity_rows[ent_name].append(r)

            sorted_entities = sorted(list(entity_rows.keys()))
            data_matrix = []
            for ent in sorted_entities:
                e_items = entity_rows[ent]
                row_vec = []
                for ind in indicators:
                    vals = []
                    for it in e_items:
                        try:
                            v = float(it.get(ind, 0.0))
                            if not math.isnan(v):
                                vals.append(v)
                        except (ValueError, TypeError):
                            pass

                    if not vals:
                        val = 0.0
                    elif agg_method == "sum":
                        val = sum(vals)
                    elif agg_method == "last":
                        val = vals[-1]
                    else:
                        val = sum(vals) / len(vals)
                    row_vec.append(round(val, 4))
                data_matrix.append(row_vec)

            periods_data[label] = {
                "data": data_matrix,
                "labels": sorted_entities,
                "doc_count": len(sorted_entities),
                "start_year": start_yr,
                "end_year": end_yr
            }

    else:
        period_groups: Dict[str, List[Dict[str, Any]]] = {}
        for r in rows:
            p_val = str(r[period_col]).strip()
            if not p_val:
                continue
            period_groups.setdefault(p_val, []).append(r)

        for p_key in sorted(period_groups.keys()):
            group = period_groups[p_key]
            labels = []
            data_matrix = []
            for item in group:
                ent_name = str(item.get(entity_col, "")).strip()
                row_vec = []
                for ind in indicators:
                    try:
                        val = float(item.get(ind, 0.0))
                        if math.isnan(val):
                            val = 0.0
                    except (ValueError, TypeError):
                        val = 0.0
                    row_vec.append(round(val, 4))
                labels.append(ent_name)
                data_matrix.append(row_vec)

            periods_data[p_key] = {
                "data": data_matrix,
                "labels": labels,
                "doc_count": len(labels)
            }

    sorted_periods = sorted(list(periods_data.keys()))
    if len(sorted_periods) < 2:
        sys.stderr.write(f"Error: Longitudinal analysis requires at least 2 distinct periods. Found: {sorted_periods}\n")
        sys.exit(1)

    # Global normalization with scale-factor audit across all stacked period rows
    norm_method = getattr(args, "norm", "divmax") or "divmax"
    all_raw_rows = [row for p in sorted_periods for row in periods_data[p]["data"]]
    raw_stack = np.asarray(all_raw_rows, dtype=float)
    norm_stack, norm_audit = normalize_matrix_with_audit(raw_stack, indicators, method=norm_method)

    offset_idx = 0
    for p in sorted_periods:
        raw_mat = periods_data[p]["data"]
        cnt = len(raw_mat)
        periods_data[p]["raw_data"] = raw_mat
        periods_data[p]["data"] = np.round(norm_stack[offset_idx:offset_idx + cnt], 6).tolist()
        offset_idx += cnt

    # Panel Balance Audit
    all_entity_sets = [set(periods_data[p]["labels"]) for p in sorted_periods]
    total_unique_entities = len(set.union(*all_entity_sets))
    core_entities = len(set.intersection(*all_entity_sets))
    is_balanced = (core_entities == total_unique_entities)

    prepared_payload = {
        "periods": sorted_periods,
        "indicators": indicators,
        "periods_data": periods_data,
        "metadata": {
            "entity_column": entity_col,
            "period_column": period_col,
            "total_unique_entities": total_unique_entities,
            "core_persistent_entities": core_entities,
            "balanced_panel": is_balanced,
            "aggregation": agg_method if use_windowing else "direct",
            "normalization": norm_audit,
        }
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(prepared_payload, f, indent=2, ensure_ascii=False)

    balance_str = "Balanced" if is_balanced else f"Unbalanced ({core_entities}/{total_unique_entities} persistent)"
    print(f"Success! Prepared longitudinal series with {len(sorted_periods)} periods ({sorted_periods[0]} to {sorted_periods[-1]}).")
    print(f"Entities: {total_unique_entities} unique [{balance_str}]. Indicators: {len(indicators)} dimensions.")
    print(f"File written to: {args.output}")


def cmd_train(args):
    """
    Trains Longitudinal SOM using Warm-Start Chaining protocol (or reclusters existing results).
    Persists full evidence: SVD sizing, QE/TE per period, K=2..max_k evaluation, and cluster profiles.
    """
    if not os.path.exists(args.input):
        sys.stderr.write(f"Error: Input file does not exist: {args.input}\n")
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        prep_data = json.load(f)

    out_abs = os.path.abspath(args.output)
    out_dir = os.path.dirname(out_abs)
    os.makedirs(out_dir, exist_ok=True)
    stem_prefix = os.path.join(out_dir, os.path.splitext(os.path.basename(out_abs))[0].replace("_results", "") or "longitudinal")
    recluster_mode = bool(getattr(args, "recluster_from", None))

    if recluster_mode:
        with open(args.recluster_from, "r", encoding="utf-8") as f:
            results = json.load(f)
        prep_ref = results.get("periods_data")
        periods_data = prep_ref if prep_ref else prep_data.get("periods_data", {})
        hp = results.get("hyperparameters", {})
        rows = int(hp.get("rows", 10))
        cols = int(hp.get("cols", 20))
        svd_audit = (results.get("methodology_audit") or {}).get("svd_sizing", {})
        norm_audit = (results.get("methodology_audit") or {}).get("normalization", {})
        indicators = results.get("indicators", prep_data.get("indicators", []))
    else:
        periods_data = prep_data.get("periods_data", prep_data)
        indicators = prep_data.get("indicators", [])
        norm_audit = (prep_data.get("metadata") or {}).get("normalization", {})

        # Stack period data for SVD spectral sizing
        sorted_p = sorted(list(periods_data.keys()))
        stacked = np.asarray([row for p in sorted_p for row in periods_data[p].get("data", [])], dtype=float)
        grid_type = getattr(args, "grid_type", "big") or "big"
        suggestion = suggest_grid_size(stacked.tolist()) if stacked.size > 0 else {}
        explicit_override = bool(args.rows and args.cols)
        if explicit_override:
            rows = int(args.rows)
            cols = int(args.cols)
        else:
            rec_key = "big_som_recommendation" if grid_type == "big" else "small_som_recommendation"
            rec = suggestion.get(rec_key, {"rows": 10, "cols": 20})
            rows = int(rec.get("rows", 10))
            cols = int(rec.get("cols", 20))
        svd_audit = build_svd_audit(stacked, suggestion, grid_type, rows, cols, explicit_override=explicit_override)

        base_epochs = int(args.base_epochs)
        refine_epochs = int(args.refine_epochs)
        base_lr = float(args.base_lr)
        refine_lr = float(args.refine_lr)
        grid_avg = (rows + cols) / 2.0
        base_sigma = args.base_sigma if args.base_sigma is not None else round(0.5 * grid_avg, 2)
        refine_sigma = args.refine_sigma if args.refine_sigma is not None else round(0.125 * grid_avg, 3)

        payload = {
            "periods_data": periods_data,
            "rows": rows,
            "cols": cols,
            "iterations": base_epochs,
            "refine_iterations": refine_epochs,
            "method": "basic",
            "learning_rate": base_lr,
            "refine_learning_rate": refine_lr,
            "sigma": base_sigma,
            "refine_sigma": refine_sigma,
            "clustering_algorithm": args.clustering or "hierarchical",
            "n_clusters": args.n_clusters if args.n_clusters > 0 else 4,
            "eps": args.eps or 0.5,
            "min_samples": args.min_samples or 3,
            "run_umap": False
        }

        results = None
        if args.api_url:
            import urllib.request
            import urllib.error
            url = args.api_url.rstrip("/")
            if not url.endswith("/api/som/train-longitudinal"):
                url = f"{url}/api/som/train-longitudinal"
            req_data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(url, data=req_data, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=300) as resp:
                    results = json.loads(resp.read().decode("utf-8"))
            except Exception as e:
                sys.stderr.write(f"Warning: Failed to train via HTTP API ({url}): {e}\nFalling back to local Python engine.\n")

        if results is None:
            try:
                from main_engine import handle_train_longitudinal
                results = handle_train_longitudinal(payload)
            except ImportError as e:
                sys.stderr.write(f"Error: Could not import handle_train_longitudinal from KnoMap engine: {e}\n")
                sys.exit(1)

        if not results or not results.get("success"):
            err_msg = results.get("error", "Unknown engine error") if results else "Empty response"
            sys.stderr.write(f"Error during longitudinal training: {err_msg}\n")
            sys.exit(1)

        results["hyperparameters"] = {
            "rows": rows,
            "cols": cols,
            "base_epochs": base_epochs,
            "refine_epochs": refine_epochs,
            "base_lr": base_lr,
            "refine_lr": refine_lr,
            "base_sigma": base_sigma,
            "refine_sigma": refine_sigma,
            "grid_avg": grid_avg,
        }
        if indicators:
            results["indicators"] = indicators
        if "metadata" in prep_data:
            results["metadata"] = prep_data["metadata"]

    # Full Evidence-First per period: QE, TE, K=2..max_k evaluation, re-cluster, and cluster profiles
    max_k = int(getattr(args, "max_k", 15))
    cluster_strategy = getattr(args, "cluster_strategy", "global_max")
    min_clusters = int(getattr(args, "min_clusters", 2))
    manual_k = int(args.n_clusters) if getattr(args, "n_clusters", 0) and int(args.n_clusters) > 0 else 0
    cl_algo = (getattr(args, "clustering", "hierarchical") or "hierarchical").lower()

    maps = results.get("maps", {})
    sorted_periods = sorted(list(maps.keys()))
    all_eval_rows: List[Dict[str, Any]] = []
    all_profile_rows: List[Dict[str, Any]] = []
    quality_by_period: Dict[str, Any] = {}
    clustering_eval_by_period: Dict[str, Any] = {}
    profiles_by_period: Dict[str, Any] = {}
    last_curve_evals: List[Dict[str, Any]] = []

    for p_key in sorted_periods:
        m = maps[p_key]
        w_list = m.get("weights", [])
        w_np = np.asarray(w_list, dtype=float)
        p_obj = periods_data.get(p_key, {}) if isinstance(periods_data, dict) else {}
        norm_mat = np.asarray(p_obj.get("data", []), dtype=float)
        raw_mat = np.asarray(p_obj.get("raw_data", p_obj.get("data", [])), dtype=float)
        p_labels = list(p_obj.get("labels", []))

        curve = evaluate_clustering_curve(
            weights=w_np,
            max_k=max_k,
            cluster_strategy="manual" if manual_k > 0 else cluster_strategy,
            min_clusters=min_clusters,
            manual_k=manual_k,
        )
        sel_k = int(curve["selected_k"])
        last_curve_evals = curve["evaluations"]
        if (cl_algo in ("hierarchical", "vesanto", "kmeans") or recluster_mode or manual_k > 0) and curve["evaluations"]:
            lbls_k = curve["labels_by_k"].get(str(sel_k))
            if lbls_k and len(lbls_k) == len(w_list) and cl_algo != "kmeans":
                m["clustering"] = lbls_k
            else:
                rc = recluster_som(w_list, algorithm="kmeans" if cl_algo == "kmeans" else "hierarchical", n_clusters=sel_k)
                if rc.get("status") == "success":
                    m["clustering"] = rc["cluster_assignments"]
            m["n_clusters"] = sel_k
            m["silhouette_score"] = curve["selected_silhouette"]

        for ev in curve["evaluations"]:
            all_eval_rows.append({"period": p_key, **ev})
        clustering_eval_by_period[p_key] = {
            "selected_k": sel_k,
            "selected_silhouette": curve["selected_silhouette"],
            "global_max_k": curve["global_max_k"],
            "local_max_gt2_k": curve["local_max_gt2_k"],
            "strategy": curve["strategy"],
            "evaluations": curve["evaluations"],
        }
        m["clustering_evaluation"] = curve["evaluations"]

        qm = compute_som_quality_metrics(norm_mat, w_np, rows, cols) if norm_mat.size > 0 else {}
        q_clean = {k: v for k, v in qm.items() if k not in ("per_sample_qe", "bmu_indices", "second_bmu_indices")}
        m["quality_metrics"] = q_clean
        quality_by_period[p_key] = q_clean

        if raw_mat.size > 0 and norm_mat.size > 0 and p_labels and indicators:
            bmus = qm.get("bmu_indices", [])
            profs, flat_profs, _ = build_cluster_profiles(
                raw_X=raw_mat,
                norm_X=norm_mat,
                entity_labels=p_labels,
                indicator_cols=indicators,
                bmu_indices=bmus,
                neuron_clusters=m.get("clustering", []),
            )
            profiles_by_period[p_key] = profs
            m["cluster_profiles"] = profs
            for fp in flat_profs:
                all_profile_rows.append({"period": p_key, **fp})

    eval_csv_abs = f"{stem_prefix}_cluster_eval.csv"
    eval_png_en_abs = f"{stem_prefix}_cluster_eval_en.png"
    eval_png_es_abs = f"{stem_prefix}_cluster_eval_es.png"
    profiles_csv_abs = f"{stem_prefix}_cluster_profiles.csv"
    manifest_abs = f"{stem_prefix}_run_manifest.json"

    if all_eval_rows:
        pd.DataFrame(all_eval_rows).to_csv(eval_csv_abs, index=False)
    if last_curve_evals:
        dpi_val = getattr(args, "dpi", 300)
        render_cluster_eval_figure(last_curve_evals, eval_png_en_abs, lang="en", dpi=dpi_val)
        render_cluster_eval_figure(last_curve_evals, eval_png_es_abs, lang="es", dpi=dpi_val)
    if all_profile_rows:
        pd.DataFrame(all_profile_rows).to_csv(profiles_csv_abs, index=False)

    results["periods_data"] = periods_data
    results["quality_metrics_by_period"] = quality_by_period
    results["clustering_evaluation_by_period"] = clustering_eval_by_period
    results["cluster_profiles_by_period"] = profiles_by_period
    results["methodology_audit"] = {
        "normalization": norm_audit,
        "svd_sizing": svd_audit,
        "hyperparameters": results.get("hyperparameters", {}),
        "clustering_algorithm": cl_algo,
        "cluster_strategy": cluster_strategy,
        "max_k_evaluated": max_k,
        "min_clusters": min_clusters,
    }
    results["artifacts"] = {
        "longitudinal_results_json": out_abs,
        "cluster_eval_csv": eval_csv_abs,
        "cluster_eval_en_png": eval_png_en_abs,
        "cluster_eval_es_png": eval_png_es_abs,
        "cluster_profiles_csv": profiles_csv_abs,
        "run_manifest_json": manifest_abs,
    }

    if not getattr(args, "no_html", False):
        target_html_dir = getattr(args, "html_dir", None) or getattr(args, "plot_dir", None) or os.path.dirname(out_abs)
        max_lpn = getattr(args, "max_labels_per_neuron", 1)
        max_tot = getattr(args, "max_total_labels", 0)
        html_paths = render_longitudinal_html_dashboards(
            results=results,
            html_dir=target_html_dir,
            title_prefix=getattr(args, "title", None),
            max_labels_per_neuron=max_lpn,
            max_total_labels=(max_tot if max_tot and max_tot > 0 else None),
        )
        results["artifacts"]["html_dashboards"] = html_paths

    with open(out_abs, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    with open(manifest_abs, "w", encoding="utf-8") as f:
        json.dump({
            "pipeline": "neural-longitudinal-mapping",
            "recluster_mode": recluster_mode,
            "methodology_audit": results["methodology_audit"],
            "quality_metrics_by_period": quality_by_period,
            "artifacts": results["artifacts"],
        }, f, indent=2, ensure_ascii=False)

    print(f"Success! Trained/updated {len(maps)} longitudinal SOM maps ({rows}x{cols}).")
    for pk, qv in quality_by_period.items():
        if qv:
            print(f"  - [{pk}] QE={qv.get('mean_quantization_error')} | TE={qv.get('topological_error')} | K={clustering_eval_by_period.get(pk, {}).get('selected_k')}")
    print(f"Output saved to: {out_abs}")
    print(f"Cluster Eval CSV/PNG: {eval_csv_abs}")
    print(f"Cluster Profiles CSV: {profiles_csv_abs}")
    print(f"Run Audit Manifest: {manifest_abs}")

    if getattr(args, "plot_dir", None):
        render_longitudinal_publication_figures(results, args.plot_dir, dpi=getattr(args, "dpi", 300))


def render_longitudinal_publication_figures(results: Dict[str, Any], plot_dir: str, dpi: int = 300):
    """
    Renders clean publication-ready 300 DPI figures in English (som_longitudinal_en.png)
    and Spanish (som_longitudinal_es.png) with one stacked block per period: each block pairs
    the period's Cluster Map (with black cluster borders, medoid badges, and scaled labels)
    directly with its own Component Planes grid using a shared intertemporal color scale per indicator.
    """
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection, LineCollection
    from matplotlib.colors import LinearSegmentedColormap
    import matplotlib.patheffects as pe
    import colorsys

    os.makedirs(plot_dir, exist_ok=True)
    maps = results.get("maps", {})
    sorted_periods = sorted(list(maps.keys()))
    if not sorted_periods:
        return
    indicators = results.get("indicators", [])
    hp = results.get("hyperparameters", {})
    rows = int(hp.get("rows", 10))
    cols = int(hp.get("cols", 20))

    R = 1.0
    apotema = math.sqrt(3) / 2.0
    avanceX = 1.5 * R
    avanceY = 2.0 * apotema * R

    coords: List[Tuple[float, float]] = []
    for i in range(rows):
        for j in range(cols):
            x = j * avanceX
            y = i * avanceY + (apotema if j % 2 != 0 else 0.0)
            coords.append((x, y))

    def get_hex_points(xc: float, yc: float) -> List[Tuple[float, float]]:
        return [
            (xc + R, yc),
            (xc + 0.5 * R, yc + apotema * R),
            (xc - 0.5 * R, yc + apotema * R),
            (xc - R, yc),
            (xc - 0.5 * R, yc - apotema * R),
            (xc + 0.5 * R, yc - apotema * R),
        ]

    hex_verts = np.asarray([get_hex_points(xc, yc) for xc, yc in coords], dtype=float)
    min_x = min(c[0] for c in coords) - 1.5
    max_x = max(c[0] for c in coords) + 1.5
    min_y = min(c[1] for c in coords) - 1.5
    max_y = max(c[1] for c in coords) + 1.5
    aspect = (max_y - min_y) / (max_x - min_x) if (max_x - min_x) > 0 else 0.55

    neighbors_map = {
        "n1": lambda r, c: (r if c % 2 == 0 else r + 1, c + 1, (0, 1)),
        "n2": lambda r, c: (r + 1, c, (1, 2)),
        "n3": lambda r, c: (r if c % 2 == 0 else r + 1, c - 1, (2, 3)),
        "n4": lambda r, c: (r - 1 if c % 2 == 0 else r, c - 1, (3, 4)),
        "n5": lambda r, c: (r - 1, c, (4, 5)),
        "n6": lambda r, c: (r - 1 if c % 2 == 0 else r, c + 1, (5, 0)),
    }

    def compute_borders_and_centroids(clustering: List[int]) -> Tuple[List[Tuple[Tuple[float, float], Tuple[float, float]]], Dict[int, Tuple[float, float]]]:
        borders = []
        c_map: Dict[int, List[int]] = {}
        for i in range(rows):
            for j in range(cols):
                idx = j + i * cols
                cid = int(clustering[idx]) if idx < len(clustering) and clustering[idx] is not None else 0
                if cid != -1:
                    c_map.setdefault(cid, []).append(idx)
                pts = hex_verts[idx]
                for fn in neighbors_map.values():
                    nr, nc, edge = fn(i, j)
                    oob = nr < 0 or nr >= rows or nc < 0 or nc >= cols
                    n_idx = nc + nr * cols if not oob else -1
                    n_cid = int(clustering[n_idx]) if (not oob and n_idx < len(clustering) and clustering[n_idx] is not None) else 0
                    if oob or n_cid != cid:
                        borders.append((tuple(pts[edge[0]]), tuple(pts[edge[1]])))
        centroids = {}
        for cid, indices in c_map.items():
            avg_x = sum(coords[idx][0] for idx in indices) / len(indices)
            avg_y = sum(coords[idx][1] for idx in indices) / len(indices)
            best_idx = min(indices, key=lambda idx: (coords[idx][0] - avg_x) ** 2 + (coords[idx][1] - avg_y) ** 2)
            centroids[cid] = coords[best_idx]
        return borders, centroids

    def get_cluster_rgb(cid: int) -> Tuple[float, float, float]:
        if cid is None or cid == -1:
            return (0.18, 0.22, 0.28)
        hue = (int(cid) * 137.5) % 360
        r, g, b = colorsys.hls_to_rgb(hue / 360.0, 0.60, 0.75)
        return (r, g, b)

    # Determine shared intertemporal [vmin, vmax] per indicator across all periods
    first_weights = maps[sorted_periods[0]].get("weights", [])
    n_vars = len(first_weights[0]) if first_weights and isinstance(first_weights[0], list) else 0
    global_vbounds: List[Tuple[float, float]] = []
    for v_idx in range(n_vars):
        vals = []
        for p_key in sorted_periods:
            w_p = maps[p_key].get("weights", [])
            for row_w in w_p:
                if v_idx < len(row_w):
                    vals.append(float(row_w[v_idx]))
        vmin = min(vals) if vals else 0.0
        vmax = max(vals) if vals else 1.0
        if vmax <= vmin:
            vmax = vmin + 1.0
        global_vbounds.append((vmin, vmax))

    comp_cmap = LinearSegmentedColormap.from_list("labsom_comp", ["#38a169", "#ecc94b", "#e53e3e"], N=256)
    ind_labels_map = {
        "en": {
            "num_documents": "Documents (N)",
            "cites_per_doc": "Citations / Doc",
            "h_index": "H-Index",
            "fwci_avg": "Mean FWCI",
            "avg_percentile": "Avg Percentile",
            "pct_top_10": "% Top 10%",
            "pct_top_1": "% Top 1%",
            "pct_oa": "% Open Access",
            "pct_oa_diamond": "% Diamond OA",
            "pct_oa_green": "% Green OA",
            "pct_oa_gold": "% Gold OA",
            "pct_international": "% Int. Collab.",
            "avg_authors_per_doc": "Authors / Doc",
        },
        "es": {
            "num_documents": "Documentos (N)",
            "cites_per_doc": "Citas / Documento",
            "h_index": "Índice H",
            "fwci_avg": "FWCI Promedio",
            "avg_percentile": "Percentil Promedio",
            "pct_top_10": "% Top 10%",
            "pct_top_1": "% Top 1%",
            "pct_oa": "% Acceso Abierto",
            "pct_oa_diamond": "% AA Diamante",
            "pct_oa_green": "% AA Verde",
            "pct_oa_gold": "% AA Dorado",
            "pct_international": "% Colab. Internac.",
            "avg_authors_per_doc": "Autores / Doc",
        },
    }

    n_periods = len(sorted_periods)
    n_comp_cols = 5 if n_vars >= 5 else max(1, n_vars)
    n_comp_rows = math.ceil(n_vars / n_comp_cols) if n_vars > 0 else 0

    fig_w = 16.0
    h_cluster = max(2.8, fig_w * aspect * 0.85)
    h_per_comp_row = max(1.1, (fig_w / n_comp_cols) * aspect * 1.18) if n_comp_rows > 0 else 0.0
    block_h = h_cluster + (n_comp_rows * h_per_comp_row) + (0.9 if n_comp_rows > 0 else 0.4)

    # Auto-scale label size cleanly for both Small SOM and wide Big SOM grids
    lbl_fs = max(2.8, min(7.2, 330.0 / max(cols, 1)))
    lbl_stroke = max(0.9, lbl_fs * 0.34)
    lbl_max_chars = 14 if cols > 80 else 18
    badge_fs = max(7.5, min(11.0, 520.0 / max(cols, 1)))

    for lang in ["en", "es"]:
        t = I18N[lang]
        name_dict = ind_labels_map[lang]
        var_names = [
            name_dict.get(ind, str(ind).replace("_", " ").title())
            for ind in (indicators if indicators and len(indicators) == n_vars else [t["var_prefix"].format(i=i + 1) for i in range(n_vars)])
        ]

        fig_h = block_h * n_periods + (0.65 * max(0, n_periods - 1)) + 0.5
        fig = plt.figure(figsize=(fig_w, fig_h), dpi=dpi, facecolor="white")
        outer_gs = fig.add_gridspec(n_periods, 1, height_ratios=[block_h] * n_periods, hspace=0.16)

        for p_idx, p_key in enumerate(sorted_periods):
            m = maps[p_key]
            clustering = m.get("clustering", [0] * (rows * cols))
            mapped_labels = m.get("mappedLabels") or m.get("mapped_labels") or []
            w_arr = np.asarray(m.get("weights", []), dtype=float)
            borders, centroids = compute_borders_and_centroids(clustering)

            if n_comp_rows > 0:
                inner_gs = outer_gs[p_idx].subgridspec(
                    1 + n_comp_rows,
                    n_comp_cols,
                    height_ratios=[h_cluster] + ([h_per_comp_row] * n_comp_rows),
                    hspace=0.34,
                    wspace=0.10,
                )
                ax_main = fig.add_subplot(inner_gs[0, :])
            else:
                inner_gs = outer_gs[p_idx].subgridspec(1, 1)
                ax_main = fig.add_subplot(inner_gs[0, 0])

            ax_main.set_facecolor("white")
            c_rgbs = [get_cluster_rgb(clustering[idx] if idx < len(clustering) else 0) for idx in range(len(coords))]
            p_coll = PolyCollection(hex_verts, facecolors=c_rgbs, edgecolors="#475569", linewidths=0.28, alpha=0.92)
            ax_main.add_collection(p_coll)

            if borders:
                ax_main.add_collection(LineCollection(borders, colors="#000000", linewidths=1.55, zorder=4))

            for cid, (cx, cy) in centroids.items():
                ax_main.text(
                    cx, cy, f"C{cid}",
                    color="white", fontsize=badge_fs, fontweight="black",
                    ha="center", va="center", zorder=5,
                    path_effects=[pe.withStroke(linewidth=max(2.2, badge_fs * 0.30), foreground="black")],
                )

            for idx, labs in enumerate(mapped_labels):
                if not labs or idx >= len(coords):
                    continue
                xc, yc = coords[idx]
                raw_lbl = str(labs[0])
                disp = raw_lbl[:lbl_max_chars] + (".." if len(raw_lbl) > lbl_max_chars else "")
                if len(labs) > 1:
                    disp += f" (+{len(labs) - 1})"
                ax_main.text(
                    xc, yc, disp,
                    ha="center", va="center", fontsize=lbl_fs, fontweight="bold",
                    color="#ffffff", zorder=6,
                    path_effects=[pe.withStroke(linewidth=lbl_stroke, foreground="#0f172a")],
                )

            k_c = m.get("n_clusters") or len(set(c for c in clustering if c != -1))
            sil_v = m.get("silhouette_score")
            p_base = t["period_title"].format(p_key=p_key)
            if isinstance(sil_v, (int, float)):
                p_title = f"{p_base} — {'Clusters' if lang == 'en' else 'Clusters'} (K={k_c}, Sil={sil_v:.3f})"
            else:
                p_title = f"{p_base} — K={k_c}"
            ax_main.set_title(p_title, fontsize=12.5, fontweight="bold", color="#0f172a", pad=8)
            ax_main.set_xlim(min_x, max_x)
            ax_main.set_ylim(max_y, min_y)
            ax_main.set_aspect("equal")
            ax_main.axis("off")

            # Period's own Component Planes directly underneath its Cluster Map
            if n_comp_rows > 0 and w_arr.size > 0:
                for v_idx in range(n_vars):
                    r_sub = 1 + (v_idx // n_comp_cols)
                    c_sub = v_idx % n_comp_cols
                    ax_c = fig.add_subplot(inner_gs[r_sub, c_sub])
                    ax_c.set_facecolor("white")

                    w_col = w_arr[:, v_idx] if v_idx < w_arr.shape[1] else np.zeros(len(coords))
                    vmin, vmax = global_vbounds[v_idx]
                    norm_c = plt.Normalize(vmin=vmin, vmax=vmax)
                    pc_c = PolyCollection(hex_verts, cmap=comp_cmap, norm=norm_c, edgecolors="#334155", linewidths=0.12, alpha=0.95)
                    pc_c.set_array(w_col[:len(coords)])
                    ax_c.add_collection(pc_c)

                    if borders:
                        ax_c.add_collection(LineCollection(borders, colors="#000000", linewidths=0.45, alpha=0.45, zorder=4))

                    ax_c.set_xlim(min_x, max_x)
                    ax_c.set_ylim(max_y, min_y)
                    ax_c.set_aspect("equal")
                    ax_c.axis("off")
                    ax_c.set_title(var_names[v_idx][:28], fontsize=7.8, fontweight="bold", color="#1e293b", pad=3)

                for empty_idx in range(n_vars, n_comp_rows * n_comp_cols):
                    r_sub = 1 + (empty_idx // n_comp_cols)
                    c_sub = empty_idx % n_comp_cols
                    ax_empty = fig.add_subplot(inner_gs[r_sub, c_sub])
                    ax_empty.axis("off")

        scale_note = (
            "Component planes share a common intertemporal min–max color scale per indicator (Green = Low → Yellow = Mid → Red = High)."
            if lang == "en" else
            "Los planos de componentes comparten una escala intertemporal común por indicador (Verde = Bajo → Amarillo = Medio → Rojo = Alto)."
        )
        fig.text(0.5, 0.005, scale_note, ha="center", va="bottom", fontsize=8.5, style="italic", color="#475569")

        out_file = os.path.join(plot_dir, f"som_longitudinal_{lang}.png")
        fig.savefig(out_file, dpi=dpi, bbox_inches="tight", facecolor="white", pad_inches=0.18)
        plt.close(fig)
        print(f"Saved longitudinal publication figure ({lang.upper()}): {out_file}")


def render_longitudinal_html_dashboards(
    results: Dict[str, Any],
    html_dir: str,
    title_prefix: Optional[str] = None,
    max_labels_per_neuron: Optional[int] = 1,
    max_total_labels: Optional[int] = None,
) -> Dict[str, str]:
    """Render per-period interactive KnoMap hexagonal HTML dashboards from longitudinal_results."""
    os.makedirs(html_dir, exist_ok=True)
    maps = results.get("maps", {})
    sorted_periods = sorted(list(maps.keys()))
    if not sorted_periods:
        return {}

    hp = results.get("hyperparameters", {})
    rows = int(hp.get("rows", 10))
    cols = int(hp.get("cols", 12))
    indicators = list(results.get("indicators", []))
    meth_audit = results.get("methodology_audit", {})
    base_title = title_prefix or "KnoMap Longitudinal SOM Dashboard"

    generated: Dict[str, str] = {}
    for p_key in sorted_periods:
        m = maps[p_key]
        slice_state: Dict[str, Any] = {
            "rows": int(m.get("rows", rows)),
            "cols": int(m.get("cols", cols)),
            "weights": m.get("weights", []),
            "umatrix": m.get("umatrix") or m.get("uMatrix") or m.get("u_matrix") or [],
            "clustering": m.get("clustering", []),
            "frequencies": m.get("frequencies", []),
            "mapped_labels": m.get("mapped_labels") if m.get("mapped_labels") is not None else (m.get("mappedLabels") or []),
            "cluster_names": m.get("cluster_names") or m.get("clusterNames"),
            "indicators": m.get("indicators") or indicators,
            "quality_metrics": m.get("quality_metrics", {}),
            "clustering_evaluation": m.get("clustering_evaluation", []),
            "methodology_audit": meth_audit,
        }
        safe_period = re.sub(r"[^A-Za-z0-9._-]+", "_", str(p_key)).strip("_") or "period"
        out_html = os.path.abspath(os.path.join(html_dir, f"dashboard_som_{safe_period}.html"))
        render_knomap_som_dashboard(
            som_state=slice_state,
            output_path=out_html,
            title=f"{base_title} ({p_key})",
            max_labels_per_neuron=max_labels_per_neuron,
            max_total_labels=max_total_labels,
        )
        generated[str(p_key)] = out_html
        print(f"Saved longitudinal HTML dashboard [{p_key}]: {out_html}")
    return generated


def cmd_analyze(args):
    """
    Performs Macro, Meso, and Micro level evolutionary analysis on the trained maps,
    including intertemporal growth rates (Delta %) and cohort turnover / persistence dynamics.
    """
    if not os.path.exists(args.input):
        sys.stderr.write(f"Error: Results file does not exist: {args.input}\n")
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8") as f:
        res = json.load(f)

    maps = res.get("maps", {})
    drift_metrics = res.get("drift_metrics", {})
    indicators = res.get("indicators", [])
    sorted_periods = sorted(list(maps.keys()))

    if len(sorted_periods) < 2:
        sys.stderr.write("Error: Need at least 2 period maps to analyze longitudinal dynamics.\n")
        sys.exit(1)

    # 1. Macro Analysis: Indicator boundaries and inter-period Delta %
    macro_analysis = {}
    for p_key in sorted_periods:
        m = maps[p_key]
        weights = m.get("weights", [])
        if weights and indicators:
            dim_stats = {}
            for d_idx, ind_name in enumerate(indicators):
                col_vals = [w[d_idx] for w in weights if len(w) > d_idx]
                if col_vals:
                    dim_stats[ind_name] = {
                        "min": round(min(col_vals), 2),
                        "mean": round(sum(col_vals) / len(col_vals), 2),
                        "max": round(max(col_vals), 2)
                    }
            macro_analysis[p_key] = dim_stats

    # Macro Transitions (Growth Rates Delta %)
    macro_transitions = {}
    for i in range(len(sorted_periods) - 1):
        p_prev = sorted_periods[i]
        p_curr = sorted_periods[i + 1]
        t_key = f"{p_prev} -> {p_curr}"
        t_stats = {}
        for ind in indicators:
            prev_m = macro_analysis.get(p_prev, {}).get(ind, {}).get("mean")
            curr_m = macro_analysis.get(p_curr, {}).get(ind, {}).get("mean")
            if prev_m is not None and curr_m is not None:
                growth = round(((curr_m - prev_m) / prev_m) * 100.0, 2) if prev_m != 0 else 0.0
                t_stats[ind] = {
                    "prev_mean": prev_m,
                    "curr_mean": curr_m,
                    "growth_pct": growth,
                    "delta": round(curr_m - prev_m, 3)
                }
        macro_transitions[t_key] = t_stats

    # 2. Meso Analysis: Cluster dynamics (Vesanto splits & merges)
    meso_analysis = []
    # 3. Micro Analysis: Entity displacements and singular profiles
    micro_analysis = {"displacements": {}, "singular_profiles": {}}
    # 4. Population Dynamics: Cohort turnover, persistence, entrants, and departures
    population_dynamics = {}
    all_period_entity_sets = []

    for i in range(len(sorted_periods) - 1):
        p_prev = sorted_periods[i]
        p_curr = sorted_periods[i + 1]
        m_prev = maps[p_prev]
        m_curr = maps[p_curr]

        # Support both camelCase (C# API) and snake_case (local Python engine)
        prev_labels = m_prev.get("mappedLabels") or m_prev.get("mapped_labels") or []
        curr_labels = m_curr.get("mappedLabels") or m_curr.get("mapped_labels") or []
        prev_hex = m_prev.get("hexGrid") or m_prev.get("hex_grid") or []
        curr_hex = m_curr.get("hexGrid") or m_curr.get("hex_grid") or []
        prev_clustering = m_prev.get("clustering") or []
        curr_clustering = m_curr.get("clustering") or []

        # Map entity -> neuron index -> cluster
        entity_pos_prev = {}
        for n_idx, labs in enumerate(prev_labels):
            hex_pt = prev_hex[n_idx] if n_idx < len(prev_hex) else {"x": 0.0, "y": 0.0}
            c_id = prev_clustering[n_idx] if n_idx < len(prev_clustering) else 0
            for lab in labs:
                entity_pos_prev[lab] = {"neuron": n_idx, "cluster": c_id, "x": hex_pt.get("x", 0.0), "y": hex_pt.get("y", 0.0)}

        entity_pos_curr = {}
        for n_idx, labs in enumerate(curr_labels):
            hex_pt = curr_hex[n_idx] if n_idx < len(curr_hex) else {"x": 0.0, "y": 0.0}
            c_id = curr_clustering[n_idx] if n_idx < len(curr_clustering) else 0
            for lab in labs:
                entity_pos_curr[lab] = {"neuron": n_idx, "cluster": c_id, "x": hex_pt.get("x", 0.0), "y": hex_pt.get("y", 0.0)}

        if i == 0:
            all_period_entity_sets.append(set(entity_pos_prev.keys()))
        all_period_entity_sets.append(set(entity_pos_curr.keys()))

        prev_entities = set(entity_pos_prev.keys())
        curr_entities = set(entity_pos_curr.keys())
        common_entities = prev_entities.intersection(curr_entities)
        entrants = sorted(list(curr_entities - prev_entities))
        departures = sorted(list(prev_entities - curr_entities))

        transition_key = f"{p_prev} -> {p_curr}"

        retention_rate = round(len(common_entities) / max(1, len(prev_entities)), 3)
        turnover_rate = round((len(entrants) + len(departures)) / max(1, len(prev_entities) + len(curr_entities)), 3)

        population_dynamics[transition_key] = {
            "prev_count": len(prev_entities),
            "curr_count": len(curr_entities),
            "retained_count": len(common_entities),
            "entrants_count": len(entrants),
            "departures_count": len(departures),
            "retention_rate": retention_rate,
            "turnover_rate": turnover_rate,
            "entrants_sample": entrants[:10],
            "departures_sample": departures[:10]
        }

        # Micro: Euclidean movement of entities
        moves = []
        for ent in common_entities:
            p0 = entity_pos_prev[ent]
            p1 = entity_pos_curr[ent]
            dx = p1["x"] - p0["x"]
            dy = p1["y"] - p0["y"]
            dist = (dx**2 + dy**2) ** 0.5
            c_change = (p0["cluster"] != p1["cluster"])
            moves.append({
                "entity": ent,
                "prev_cluster": p0["cluster"],
                "curr_cluster": p1["cluster"],
                "displacement": round(dist, 3),
                "cluster_changed": c_change
            })
        moves.sort(key=lambda x: x["displacement"], reverse=True)
        micro_analysis["displacements"][transition_key] = moves

        # Meso: Cluster transitions (splits & merges)
        cluster_transitions: Dict[int, Dict[int, List[str]]] = {}
        for ent in common_entities:
            c0 = entity_pos_prev[ent]["cluster"]
            c1 = entity_pos_curr[ent]["cluster"]
            cluster_transitions.setdefault(c0, {}).setdefault(c1, []).append(ent)

        splits = []
        for c0, dests in cluster_transitions.items():
            if len(dests) > 1:
                splits.append({
                    "from_cluster": c0,
                    "split_into": {c_dest: len(ents) for c_dest, ents in dests.items()},
                    "entities": dests
                })

        reverse_transitions: Dict[int, Dict[int, List[str]]] = {}
        for ent in common_entities:
            c0 = entity_pos_prev[ent]["cluster"]
            c1 = entity_pos_curr[ent]["cluster"]
            reverse_transitions.setdefault(c1, {}).setdefault(c0, []).append(ent)

        merges = []
        for c1, sources in reverse_transitions.items():
            if len(sources) > 1:
                merges.append({
                    "to_cluster": c1,
                    "merged_from": {c_src: len(ents) for c_src, ents in sources.items()},
                    "entities": sources
                })

        meso_analysis.append({
            "transition": transition_key,
            "splits_differentiation": splits,
            "merges_homogenization": merges
        })

    if all_period_entity_sets:
        persistent_core = sorted(list(set.intersection(*all_period_entity_sets)))
        entity_freq = Counter()
        for s in all_period_entity_sets:
            for e in s:
                entity_freq[e] += 1
        transient_entities = sorted([e for e, c in entity_freq.items() if c == 1])
    else:
        persistent_core = []
        transient_entities = []

    # Detect Singular Profiles per period
    for p_key in sorted_periods:
        m = maps[p_key]
        labs = m.get("mappedLabels") or m.get("mapped_labels") or []
        clustering = m.get("clustering") or []
        cluster_members: Dict[int, List[str]] = {}
        for n_idx, l_list in enumerate(labs):
            c_id = clustering[n_idx] if n_idx < len(clustering) else 0
            cluster_members.setdefault(c_id, []).extend(l_list)

        singulars = [ents[0] for c_id, ents in cluster_members.items() if len(ents) == 1]
        micro_analysis["singular_profiles"][p_key] = singulars

    analysis_result = {
        "periods": sorted_periods,
        "indicators": indicators,
        "macro": macro_analysis,
        "macro_transitions": macro_transitions,
        "meso": meso_analysis,
        "micro": micro_analysis,
        "population_dynamics": population_dynamics,
        "global_cohorts": {
            "persistent_core": persistent_core,
            "persistent_core_count": len(persistent_core),
            "transient_entities_count": len(transient_entities),
            "transient_entities_sample": transient_entities[:15]
        },
        "synaptic_drift": drift_metrics,
        "quality_metrics_by_period": res.get("quality_metrics_by_period", {}),
        "clustering_evaluation_by_period": res.get("clustering_evaluation_by_period", {}),
        "cluster_profiles_by_period": res.get("cluster_profiles_by_period", {}),
        "methodology_audit": res.get("methodology_audit", {}),
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(analysis_result, f, indent=2, ensure_ascii=False)

    print("Success! Evolutionary analysis computed across Macro (Delta %), Meso, Micro, and Population Dynamics.")
    print(f"Persistent Core Entities: {len(persistent_core)} | Transient Entities: {len(transient_entities)}")
    print(f"Analysis saved to: {args.output}")


def cmd_report(args):
    """
    Generates a publication-grade Markdown report summarizing the longitudinal dynamics,
    including Macro indicators, cluster transitions, population retention, and synaptic drift.
    """
    if not os.path.exists(args.analysis):
        sys.stderr.write(f"Error: Analysis file not found: {args.analysis}\n")
        sys.exit(1)

    with open(args.analysis, "r", encoding="utf-8") as f:
        analysis = json.load(f)

    lang = getattr(args, "lang", "en") or "en"
    t = I18N.get(lang, I18N["en"])

    periods = analysis.get("periods", [])
    macro = analysis.get("macro", {})
    macro_trans = analysis.get("macro_transitions", {})
    meso = analysis.get("meso", [])
    micro = analysis.get("micro", {})
    pop = analysis.get("population_dynamics", {})
    cohorts = analysis.get("global_cohorts", {})
    drifts = analysis.get("synaptic_drift", {})

    lines = []
    lines.append(t["rep_title"])
    lines.append("")
    lines.append(t["rep_slices"].format(slices=", ".join(periods), n=len(periods)))
    lines.append(t["rep_protocol"])
    lines.append("")

    if args.mode == "knomap_internal":
        lines.append("> [!TIP]")
        lines.append(t["rep_tip_action"])
        lines.append("> `NavigateToTab: longitudinal`")
        lines.append("")

    # Macro Section
    lines.append(t["sec1_title"])
    lines.append(t["sec1_desc"])
    lines.append("")

    first_p = periods[0] if periods else ""
    inds = []
    if first_p in macro:
        inds = list(macro[first_p].keys())
        lines.append(f"| {t['tbl_ind_header']} | " + " | ".join([t["tbl_mean_prefix"].format(p=p) for p in periods]) + " |")
        lines.append("| :--- | " + " | ".join([":---:" for _ in periods]) + " |")
        for ind in inds:
            row = [f"**{ind}**"]
            for p in periods:
                mean_val = macro.get(p, {}).get(ind, {}).get("mean", "-")
                row.append(str(mean_val))
            lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # Macro Transitions (Growth Rates)
    if macro_trans and inds:
        lines.append(t["sec1_growth_title"])
        trans_keys = list(macro_trans.keys())
        lines.append(f"| {t['tbl_dim_header']} | " + " | ".join([f"Δ% `{tr}`" for tr in trans_keys]) + " |")
        lines.append("| :--- | " + " | ".join([":---:" for _ in trans_keys]) + " |")
        for ind in inds:
            row = [f"**{ind}**"]
            for tr in trans_keys:
                g_val = macro_trans.get(tr, {}).get(ind, {}).get("growth_pct", "-")
                prefix = "+" if isinstance(g_val, (int, float)) and g_val > 0 else ""
                row.append(f"{prefix}{g_val}%" if g_val != "-" else "-")
            lines.append("| " + " | ".join(row) + " |")
        lines.append("")

    # Population Dynamics Section
    if pop or cohorts:
        lines.append(t["sec2_title"])
        if pop:
            lines.append(t["tbl_pop_header"])
            lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
            for t_name, p_data in pop.items():
                lines.append(
                    f"| `{t_name}` | {p_data['prev_count']} | {p_data['retained_count']} | "
                    f"+{p_data['entrants_count']} | -{p_data['departures_count']} | {round(p_data['retention_rate']*100, 1)}% |"
                )
            lines.append("")

        if cohorts:
            p_core = cohorts.get("persistent_core", [])
            lines.append(t["b_persistent_core"].format(n=len(p_core)))
            if p_core:
                lines.append(f"  *{', '.join(p_core[:15])}{'...' if len(p_core) > 15 else ''}*")
            lines.append(t["b_transient_ents"].format(n=cohorts.get("transient_entities_count", 0)))
            lines.append("")

    # Meso Section
    lines.append(t["sec3_title"])
    lines.append(t["sec3_desc"])
    lines.append("")
    for trans in meso:
        t_name = trans.get("transition", "")
        splits = trans.get("splits_differentiation", [])
        merges = trans.get("merges_homogenization", [])

        lines.append(t["sub_transition"].format(t_name=t_name))
        if splits:
            lines.append(t["b_splits"].format(n=len(splits)))
            for sp in splits[:3]:
                ents_flat = [e for group in sp.get("entities", {}).values() for e in group]
                lines.append(t["b_split_detail"].format(c=sp["from_cluster"], ents=", ".join(ents_flat[:4])))
        else:
            lines.append(t["b_no_splits"])

        if merges:
            lines.append(t["b_merges"].format(n=len(merges)))
            for mg in merges[:3]:
                lines.append(t["b_merge_detail"].format(c=mg["to_cluster"]))
        lines.append("")

    # Micro Section
    lines.append(t["sec4_title"])
    lines.append("")
    lines.append(t["sec4_sing_title"])
    singulars = micro.get("singular_profiles", {})
    for p, sing_list in singulars.items():
        if sing_list:
            lines.append(f"- **{p}:** {', '.join(sing_list)}")
        else:
            lines.append(f"- **{p}:** {t['no_singulars']}")
    lines.append("")

    # Top displacements
    displacements = micro.get("displacements", {})
    if displacements:
        lines.append(t["sec4_disp_title"])
        for t_name, moves in displacements.items():
            lines.append(f"**{t_name}:**")
            top_moves = moves[:5]
            for m in top_moves:
                c_alert = t["cluster_changed_tag"] if m.get("cluster_changed") else ""
                lines.append(t["disp_item"].format(entity=m["entity"], disp=m["displacement"], alert=c_alert))
        lines.append("")

    # Synaptic Drift Section
    lines.append(t["sec5_title"])
    lines.append(t["tbl_drift_header"])
    lines.append("| :--- | :---: | :---: |")
    for t_name, d_obj in drifts.items():
        max_d = d_obj.get("max_drift", "-")
        mean_d = round(sum(d_obj.get("raw_drift", [0])) / max(1, len(d_obj.get("raw_drift", [1]))), 3) if "raw_drift" in d_obj else "-"
        lines.append(f"| `{t_name}` | {max_d} | {mean_d} |")
    lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print("Success! Generated publication-grade longitudinal report.")
    print(f"Report written to: {args.output}")


def main():
    parser = argparse.ArgumentParser(description="Neural Longitudinal Mapping CLI (SOM Warm-Start Chaining)")
    parser.add_argument("--lang", choices=["en", "es"], default="en", help="Output language for reports and labels (default: en)")
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # Subcommand: prepare
    p_prep = subparsers.add_parser("prepare", help="Prepare longitudinal dataset from Parquet, CSV, or JSON")
    p_prep.add_argument("--input", required=True, help="Path to input Parquet, CSV, or JSON")
    p_prep.add_argument("--entity-col", help="Column name for entity/university identifier")
    p_prep.add_argument("--period-col", help="Column name for year/period identifier")
    p_prep.add_argument("--indicator-cols", help="Comma-separated list of indicator column names")
    p_prep.add_argument("--window", type=int, default=None, help="Window size in years (e.g. 5 or 10)")
    p_prep.add_argument("--step", type=int, default=None, help="Step size in years (default: same as window)")
    p_prep.add_argument("--periods", type=str, default=None, help="Explicit periods list (e.g. '2010-2014,2015-2019')")
    p_prep.add_argument("--last-years", type=int, default=None, help="Filter last N years relative to max year")
    p_prep.add_argument("--agg", choices=["mean", "sum", "last"], default="mean", help="Indicator aggregation method per entity window (default: mean)")
    p_prep.add_argument("--norm", choices=["divmax", "zscore", "minmax", "robust", "none"], default="divmax", help="Normalization rule with audit factors (default: divmax)")
    p_prep.add_argument("--output", required=True, help="Path to write prepared_series.json")
    p_prep.add_argument("--lang", choices=["en", "es"], default=argparse.SUPPRESS, help="Output language (en or es)")
    p_prep.set_defaults(func=cmd_prepare)

    # Subcommand: train
    p_train = subparsers.add_parser("train", help="Train longitudinal SOMs using Warm-Start Chaining")
    p_train.add_argument("--input", required=True, help="Path to prepared_series.json")
    p_train.add_argument("--grid-type", choices=["small", "big"], default="big", help="Automatic SVD sizing rule when --rows/--cols omitted (default: big)")
    p_train.add_argument("--rows", default=None, type=int, help="Grid rows (overrides --grid-type)")
    p_train.add_argument("--cols", default=None, type=int, help="Grid cols (overrides --grid-type)")
    p_train.add_argument("--base-epochs", default=1000, type=int, help="Epochs for Period 1 (default: 1000)")
    p_train.add_argument("--refine-epochs", default=200, type=int, help="Epochs for refinement (default: 200)")
    p_train.add_argument("--base-lr", default=0.9, type=float, help="Base learning rate alpha_0 (default: 0.9)")
    p_train.add_argument("--refine-lr", default=0.1, type=float, help="Refine learning rate alpha (default: 0.1)")
    p_train.add_argument("--base-sigma", type=float, help="Base sigma (default: auto 0.5 * grid_avg)")
    p_train.add_argument("--refine-sigma", type=float, help="Refine sigma (default: auto 0.125 * grid_avg)")
    p_train.add_argument("--clustering", default="hierarchical", help="Clustering algorithm (default: hierarchical / Vesanto)")
    p_train.add_argument("--n-clusters", default=0, type=int, help="Target clusters K (0 = automatic via --cluster-strategy)")
    p_train.add_argument("--max-k", default=15, type=int, help="Maximum K evaluated in Silhouette/DB/CH curve (default: 15)")
    p_train.add_argument("--cluster-strategy", choices=["global_max", "local_max_gt2", "manual"], default="global_max", help="Cluster selection strategy")
    p_train.add_argument("--min-clusters", default=2, type=int, help="Minimum K allowed during automatic selection")
    p_train.add_argument("--recluster-from", default=None, help="Existing longitudinal_results.json to re-cluster without retraining")
    p_train.add_argument("--eps", default=0.5, type=float, help="DBSCAN eps")
    p_train.add_argument("--min-samples", default=3, type=int, help="DBSCAN min_samples")
    p_train.add_argument("--api-url", help="Optional KnoMap HTTP backend URL (e.g. http://localhost:5015)")
    p_train.add_argument("--output", required=True, help="Path to write longitudinal_results.json")
    p_train.add_argument("--plot-dir", default=None, help="Directory to export 300 DPI bilingual figures (som_longitudinal_es.png / _en.png)")
    p_train.add_argument("--html-dir", default=None, help="Directory for per-period HTML dashboards (default: --plot-dir or --output directory)")
    p_train.add_argument("--no-html", action="store_true", help="Skip automatic per-period HTML dashboard generation")
    p_train.add_argument("--title", default=None, help="Optional title prefix for per-period HTML dashboards")
    p_train.add_argument("--max-labels-per-neuron", type=int, default=1, help="Max entity labels drawn per neuron in HTML dashboards (default: 1; 0 = all)")
    p_train.add_argument("--max-total-labels", type=int, default=0, help="Global cap on HTML SVG entity labels (default: 0 = unlimited / all occupied neurons)")
    p_train.add_argument("--dpi", type=int, default=300, help="Resolution in DPI for static PNG figures (default: 300)")
    p_train.add_argument("--lang", choices=["en", "es"], default=argparse.SUPPRESS, help="Output language (en or es)")
    p_train.set_defaults(func=cmd_train)

    # Subcommand: plot
    def cmd_plot(args):
        with open(args.input, "r", encoding="utf-8") as f:
            results = json.load(f)
        render_longitudinal_publication_figures(results, args.plot_dir, dpi=args.dpi)
        if not getattr(args, "no_html", False):
            target_html_dir = getattr(args, "html_dir", None) or args.plot_dir
            max_lpn = getattr(args, "max_labels_per_neuron", 1)
            max_tot = getattr(args, "max_total_labels", 0)
            render_longitudinal_html_dashboards(
                results=results,
                html_dir=target_html_dir,
                title_prefix=getattr(args, "title", None),
                max_labels_per_neuron=max_lpn,
                max_total_labels=(max_tot if max_tot and max_tot > 0 else None),
            )

    p_plot = subparsers.add_parser("plot", help="Render 300 DPI bilingual publication figures and per-period HTML dashboards")
    p_plot.add_argument("--input", required=True, help="Path to longitudinal_results.json")
    p_plot.add_argument("--plot-dir", required=True, help="Directory to save som_longitudinal_es.png and som_longitudinal_en.png")
    p_plot.add_argument("--html-dir", default=None, help="Directory for per-period HTML dashboards (default: --plot-dir)")
    p_plot.add_argument("--no-html", action="store_true", help="Skip per-period HTML dashboard generation")
    p_plot.add_argument("--title", default=None, help="Optional title prefix for per-period HTML dashboards")
    p_plot.add_argument("--max-labels-per-neuron", type=int, default=1, help="Max entity labels drawn per neuron in HTML dashboards (default: 1; 0 = all)")
    p_plot.add_argument("--max-total-labels", type=int, default=0, help="Global cap on HTML SVG entity labels (default: 0 = unlimited / all occupied neurons)")
    p_plot.add_argument("--dpi", type=int, default=300, help="Resolution in DPI (default: 300)")
    p_plot.add_argument("--lang", choices=["en", "es"], default=argparse.SUPPRESS, help="Output language (en or es)")
    p_plot.set_defaults(func=cmd_plot)

    # Subcommand: analyze
    p_ana = subparsers.add_parser("analyze", help="Compute Macro, Meso, Micro, and Population dynamics")
    p_ana.add_argument("--input", required=True, help="Path to longitudinal_results.json")
    p_ana.add_argument("--output", required=True, help="Path to write dynamics_analysis.json")
    p_ana.add_argument("--lang", choices=["en", "es"], default=argparse.SUPPRESS, help="Output language (en or es)")
    p_ana.set_defaults(func=cmd_analyze)

    # Subcommand: report
    p_rep = subparsers.add_parser("report", help="Generate publication-ready markdown report")
    p_rep.add_argument("--analysis", "--input", "-i", dest="analysis", required=True, help="Path to dynamics_analysis.json")
    p_rep.add_argument("--mode", choices=["knomap_internal", "external_mcp"], default="external_mcp", help="Report mode")
    p_rep.add_argument("--output", required=True, help="Path to write report.md")
    p_rep.add_argument("--lang", choices=["en", "es"], default=argparse.SUPPRESS, help="Output language for markdown report (default: en)")
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
