"""
Phase 3: Intrinsic Dimension Estimation (TwoNN / MLE p95), UMAP(d_ID -> 2D) Hierarchical Projection,
Multi-Resolution Leiden Partitioning (0% orphans), 2-Pass Cluster-Aware Active Seeding,
Red Zone Outlier Rescue, and English Interactive + Static Map Export.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import igraph as ig
import leidenalg
import numpy as np
import pandas as pd
import requests
import umap
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_io import load_env_vars, load_or_create_config, phase_dir, probe_llm_endpoint, resolve_llm_credentials, resolve_workdir

SPANISH_STOPWORDS = {
    "de", "la", "que", "el", "en", "y", "a", "los", "del", "se", "las", "por", "un", "para",
    "con", "no", "una", "su", "al", "lo", "como", "mas", "más", "pero", "sus", "le", "ya", "o",
    "este", "sí", "si", "porque", "esta", "entre", "cuando", "muy", "sin", "sobre", "también",
    "tambien", "me", "hasta", "hay", "donde", "quien", "desde", "todo", "nos", "durante",
    "todos", "uno", "les", "ni", "contra", "otros", "ese", "eso", "ante", "ellos", "e", "esto",
    "mi", "antes", "algunos", "que", "unos", "yo", "otro", "otras", "otra", "él", "tanto",
    "esa", "estos", "mucho", "quienes", "nada", "muchos", "cual", "poco", "ella", "estar",
    "estas", "algunas", "algo", "nosotros", "estudio", "analisis", "análisis", "mediante",
}
BILINGUAL_STOPWORDS = sorted(set(ENGLISH_STOP_WORDS) | SPANISH_STOPWORDS)


def estimate_intrinsic_dimensions(vecs: np.ndarray) -> dict[str, float]:
    valid = np.linalg.norm(vecs, axis=1) > 0.1
    X = vecs[valid]
    _, uniq_idx = np.unique(np.round(X, 5), axis=0, return_index=True)
    Xu = X[np.sort(uniq_idx)]
    if len(Xu) > 15000:
        Xu = Xu[np.random.default_rng(42).choice(len(Xu), size=15000, replace=False)]

    k_nn = min(21, max(4, len(Xu) - 1))
    nn = NearestNeighbors(n_neighbors=k_nn, metric="euclidean", n_jobs=-1).fit(Xu)
    dists, _ = nn.kneighbors(Xu)
    r1 = np.maximum(dists[:, 1], 1e-7)
    r2 = np.maximum(dists[:, min(2, k_nn - 1)], 1e-7)
    mu = np.sort(r2 / r1)
    cut = max(3, int(0.90 * len(mu)))
    F = np.arange(1, cut + 1, dtype=np.float64) / (len(mu) + 1.0)
    x_tw = np.log(np.maximum(mu[:cut], 1.000001))
    y_tw = -np.log(np.maximum(1.0 - F, 1e-9))
    d_twonn = float(np.dot(x_tw, y_tw) / np.maximum(np.dot(x_tw, x_tw), 1e-9))

    dk = np.maximum(dists[:, 1:], 1e-7)
    local_mle = (dk.shape[1] - 1) / np.maximum(np.log(dk[:, -1:] / dk[:, :-1]).sum(axis=1), 1e-6)
    d_mle_p95 = float(np.percentile(local_mle, 95))

    d_skdim = None
    if importlib.util.find_spec("skdim") is not None and len(Xu) >= 50:
        try:
            import skdim
            d_skdim = float(skdim.id.TwoNN().fit_transform(Xu))
        except Exception:
            pass

    chosen = int(np.clip(round(d_skdim if d_skdim else d_twonn), 8, min(32, max(8, len(Xu) - 2))))
    return {
        "n_unique_vectors_used": int(len(Xu)),
        "d_twonn": round(d_twonn, 2),
        "d_skdim_twonn": round(d_skdim, 2) if d_skdim else None,
        "d_mle_p95_k20": round(d_mle_p95, 2),
        "umap_d_id_selected": chosen,
    }


def build_knn_igraph(coords: np.ndarray, k: int = 30) -> ig.Graph:
    k_eff = min(k, max(2, len(coords) - 1))
    dists, idxs = NearestNeighbors(n_neighbors=k_eff + 1, metric="euclidean", n_jobs=-1).fit(coords).kneighbors(coords)
    dists, idxs = dists[:, 1:], idxs[:, 1:]
    sigma = float(np.median(dists)) or 1.0
    weights_mat = np.exp(- (dists ** 2) / (2.0 * (sigma ** 2)))

    seen: dict[tuple[int, int], float] = {}
    for i in range(len(coords)):
        for j_pos in range(k_eff):
            j = int(idxs[i, j_pos])
            if i == j:
                continue
            pair = (i, j) if i < j else (j, i)
            w = float(weights_mat[i, j_pos])
            if pair not in seen or w > seen[pair]:
                seen[pair] = w
    G = ig.Graph(n=len(coords), edges=list(seen.keys()), directed=False)
    G.es["weight"] = list(seen.values())
    return G


def select_optimal_leiden_gamma(G: ig.Graph, seed_roles: np.ndarray, gammas: list[float]) -> tuple[np.ndarray, pd.DataFrame, float]:
    rows, best_gamma, best_obj, best_labels = [], gammas[0], 1e9, None
    is_pos, is_neg = seed_roles == "S_POS", seed_roles == "S_NEG"

    for g in gammas:
        part = leidenalg.find_partition(G, leidenalg.RBConfigurationVertexPartition, resolution_parameter=float(g), weights="weight", seed=42)
        labels = np.array(part.membership, dtype=np.int32)
        sizes = np.bincount(labels)
        small_share = float(sizes[sizes < 20].sum() / len(labels))
        tot_s, cond_ent = 0, 0.0
        for cid in range(int(labels.max() + 1)):
            m = labels == cid
            np_c, nn_c = int(is_pos[m].sum()), int(is_neg[m].sum())
            ns = np_c + nn_c
            if ns == 0:
                continue
            tot_s += ns
            p = np_c / ns
            if 0.0 < p < 1.0:
                cond_ent += ns * (-(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p)))
        mean_ent = cond_ent / max(1, tot_s)
        obj = mean_ent + 0.15 * small_share
        rows.append({"gamma": float(g), "n_clusters": int(labels.max() + 1), "modularity": round(float(part.modularity), 4), "cond_entropy_S_pos_neg": round(mean_ent, 4), "small_clusters_share": round(small_share, 4), "objective": round(obj, 4)})
        if obj < best_obj:
            best_obj, best_gamma, best_labels = obj, float(g), labels
    assert best_labels is not None
    return best_labels, pd.DataFrame(rows), best_gamma


def extract_cluster_keywords(titles: pd.Series, labels: np.ndarray, top_k: int = 6) -> dict[int, str]:
    vec = TfidfVectorizer(max_features=3000, stop_words=BILINGUAL_STOPWORDS, ngram_range=(1, 2), min_df=2)
    try:
        X = vec.fit_transform(titles.fillna("").astype(str))
        terms = np.array(vec.get_feature_names_out())
    except Exception:
        return {}
    out: dict[int, str] = {}
    for cid in np.unique(labels):
        m = labels == cid
        mean_tf = np.asarray(X[m].mean(axis=0)).ravel()
        top_i = np.argsort(mean_tf)[::-1][:top_k]
        out[int(cid)] = ", ".join(terms[i] for i in top_i if mean_tf[i] > 0)
    return out


def triage_clusters_and_rescue(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    th = cfg["thresholds"]
    labels = df["leiden_cluster"].values
    kw_map = extract_cluster_keywords(df["title"], labels)

    seed_eff = df["seed_role"].astype(str).copy()
    p_prom = n_prom = 0
    for cid in sorted(np.unique(labels)):
        sub = df[labels == cid]
        if int(sub["seed_role"].isin(["S_POS", "S_NEG"]).sum()) >= 5:
            continue
        none_idx = sub.index[sub["seed_role"] == "NONE"]
        if len(none_idx) == 0:
            continue
        sn = df.loc[none_idx]
        p_idx = none_idx[((sn["logreg_prob"] >= 0.82) & (sn["margin_score"] >= 0.045) & (~sn["homonym_hit"]) & ((sn["title_free_hits"] >= 1) | (sn["topic_tier"] == 2) | sn["pure_venue_flag"])).values][:8]
        n_idx = none_idx[((sn["logreg_prob"] <= 0.18) & (sn["margin_score"] <= -0.015) & (sn["title_free_hits"] == 0) & (~sn["pure_venue_flag"]) & ((sn["topic_tier"] <= 0) | sn["homonym_hit"])).values][:8]
        if len(p_idx) > 0:
            seed_eff.loc[p_idx] = "S_POS"
            p_prom += len(p_idx)
        if len(n_idx) > 0:
            seed_eff.loc[n_idx] = "S_NEG"
            n_prom += len(n_idx)
    df["seed_role_cluster_aware"] = seed_eff
    print(f"   [Cluster-Aware Active Seeding] Promoted +{p_prom} S_POS, +{n_prom} S_NEG anchors.")

    cards, zone_by_cid = [], {}
    for cid in sorted(np.unique(labels)):
        sub = df[labels == cid]
        n_sp = int((sub["seed_role_cluster_aware"] == "S_POS").sum())
        n_sn = int((sub["seed_role_cluster_aware"] == "S_NEG").sum())
        ns = n_sp + n_sn
        pct_sp, pct_sn = 100.0 * n_sp / max(1, ns), 100.0 * n_sn / max(1, ns)
        med_m = float(sub["margin_score"].median())
        med_lr = float(sub["logreg_prob"].median()) if "logreg_prob" in sub.columns else 0.5
        pct_th = float((sub["title_free_hits"] >= 1).mean() * 100.0)
        pct_pv = float(sub["pure_venue_flag"].mean() * 100.0) if "pure_venue_flag" in sub.columns else 0.0

        if ns >= 5:
            is_green_seeds = (
                pct_sp >= th["green_zone_min_pos_pct"]
                and (pct_sn <= th["green_zone_max_neg_pct"] or n_sn <= 1)
                and med_m > 0.0
            ) or (pct_sp >= 78.0 and pct_sn <= 15.0 and med_m >= 0.06)
            is_green_anchored = (med_lr >= 0.68) and (pct_th >= 18.0 or pct_pv >= 12.0 or med_m >= 0.075)
            is_green_hi_conf = (med_lr >= 0.72 and med_m >= 0.05 and (pct_th >= 18.0 or pct_pv >= 12.0) and (pct_sn <= th["green_zone_max_neg_pct"] or n_sn <= 1))
            if (is_green_seeds and is_green_anchored) or is_green_hi_conf:
                zone = "ZONA_VERDE"
            elif (
                pct_sn >= th["red_zone_min_neg_pct"]
                and pct_sp <= th["red_zone_max_pos_pct"]
                and ((med_m < -0.015) or (med_m < 0.005 and pct_th < 12.0) or (med_lr <= 0.35 and pct_th < 12.0))
            ) or (pct_sp <= 15.0 and med_lr <= 0.25 and pct_th < 8.0 and pct_pv < 5.0) or (med_lr <= 0.22 and med_m <= 0.01 and pct_sp <= 20.0):
                zone = "ZONA_ROJA"
            else:
                zone = "ZONA_GRIS"
        else:
            if med_m >= 0.055 and med_lr >= 0.72 and n_sn == 0 and (pct_th >= 28.0 or pct_pv >= 18.0):
                zone = "ZONA_VERDE"
            elif (
                (pct_sn == 100.0 and med_m < -0.01)
                or (med_m <= 0.005 and pct_th < 10.0)
                or (med_m < -0.02)
                or (med_lr <= 0.25 and pct_th < 8.0 and pct_pv < 5.0)
                or (med_lr <= 0.22 and med_m <= 0.01 and pct_sp <= 20.0)
            ):
                zone = "ZONA_ROJA"
            else:
                zone = "ZONA_GRIS"

        zone_by_cid[int(cid)] = zone
        cards.append({
            "leiden_cluster": int(cid), "zona_inicial": zone, "n_docs": int(len(sub)),
            "n_s_pos": n_sp, "n_s_neg": n_sn, "pct_s_pos_seeded": round(pct_sp, 1),
            "pct_s_neg_seeded": round(pct_sn, 1), "median_margin": round(med_m, 4),
            "median_logreg_prob": round(med_lr, 4),
            "median_rrf": round(float(sub["rrf_score"].median()), 6),
            "pct_title_free_hits": round(pct_th, 1),
            "pct_pure_venue": round(pct_pv, 1),
            "top_topics": json.dumps(sub["topic"].replace("", pd.NA).dropna().value_counts().head(3).to_dict(), ensure_ascii=False),
            "c_tfidf_terms": kw_map.get(int(cid), ""),
        })

    df["zona_cluster"] = df["leiden_cluster"].map(zone_by_cid)
    df["zona_triaje"] = df["zona_cluster"].copy()
    weak_tail_mask = (
        (df["zona_cluster"] == "ZONA_GRIS")
        & (df.get("via_captacion", pd.Series("", index=df.index)) == "BORDERLINE_WEAK")
        & (df.get("topic_tier", pd.Series(0, index=df.index)) <= 0)
        & (df["title_free_hits"] == 0)
        & (df.get("body_free_hits", pd.Series(0, index=df.index)) == 0)
        & (~df.get("coupled_match", pd.Series(False, index=df.index)).astype(bool))
        & (~df.get("pure_venue_flag", pd.Series(False, index=df.index)).astype(bool))
        & (df.get("logreg_prob", pd.Series(0.5, index=df.index)) < 0.35)
        & (df["margin_score"] <= 0.0)
    )
    df.loc[weak_tail_mask, "zona_triaje"] = "ZONA_ROJA"
    df["red_outlier_rescued"] = False
    rescue_mask = (df["zona_cluster"] == "ZONA_ROJA") & ((df["title_free_hits"] >= 1) | df["coupled_match"] | df["pure_venue_flag"]) & (df["margin_score"] > float(th["red_zone_outlier_rescue_margin"]))
    df.loc[rescue_mask, "zona_triaje"] = "ZONA_GRIS"
    df.loc[rescue_mask, "red_outlier_rescued"] = True
    return df, pd.DataFrame(cards)


def triage_v3_semantic_canary(
    df: pd.DataFrame,
    cfg: dict,
    wd: Path,
    canary_policy: str = "fast_gate",
    canary_k_mode: str = "adaptive",
    green_logreg_floor: float = 0.20,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    concurrency: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """V3-Semantic triage: pure semantic logreg_prob + Leiden clusters + live Cluster Canary gate (with offline ClusterOrP65 fallback)."""
    if llm_base_url:
        cfg.setdefault("endpoints", {})["llm_base_url"] = llm_base_url
    if llm_model:
        cfg.setdefault("endpoints", {})["llm_model"] = llm_model
    env = load_env_vars(wd, cfg)
    llm_url, api_key, model_lbl, auto_conc = resolve_llm_credentials(cfg, env)
    eff_conc = concurrency if concurrency > 0 else auto_conc

    f0_dir = phase_dir(wd, "fase0_estrategia")
    f4_dir = phase_dir(wd, "fase4_llm_snowball")
    facets_init = json.loads((f0_dir / "facets_init.json").read_text(encoding="utf-8")) if (f0_dir / "facets_init.json").exists() else {}

    spec = importlib.util.spec_from_file_location("judge04", Path(__file__).resolve().parent / "04_judge_snowball.py")
    assert spec and spec.loader
    judge04 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge04)
    sys_p = judge04.build_dynamic_judge_prompt(cfg, facets_init)

    cache_path = f4_dir / "cache_canary_leiden.jsonl"
    cached: dict[str, dict[str, str]] = {}
    if cache_path.exists():
        for ln in cache_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if ln.strip():
                try:
                    o = json.loads(ln)
                    cached[o["work_uid"]] = o
                except Exception:
                    pass

    rng = np.random.default_rng(42)
    labels = df["leiden_cluster"].values
    canary_indices_by_cid: dict[int, list[int]] = {}
    pending_idx: list[int] = []
    for cid in sorted(np.unique(labels)):
        c_idx = np.where(labels == cid)[0]
        if canary_k_mode == "adaptive":
            k_target = min(12, max(6, int(round(2.0 * math.log2(max(2, len(c_idx)))))))
        else:
            k_target = 6
        k = min(k_target, len(c_idx))
        picked = rng.choice(c_idx, size=k, replace=False).tolist() if k < len(c_idx) else c_idx.tolist()
        canary_indices_by_cid[int(cid)] = [int(i) for i in picked]
        for i in picked:
            if df.at[int(i), "work_uid"] not in cached:
                pending_idx.append(int(i))

    offline_fallback = False
    if pending_idx and not probe_llm_endpoint(llm_url, api_key):
        print("   [V3 Offline Fallback] LLM endpoint unreachable/unconfigured; applying pure semantic ClusterOrP65 triage instead of fake EXCLUDE fallbacks.", flush=True)
        offline_fallback = True
    elif pending_idx:
        url = llm_url.rstrip("/") + "/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
        has_auth_kw = "author_keywords" in df.columns

        def _parse(raw_txt: str, target_uids: list[str]) -> dict[str, dict[str, str]]:
            txt = re.sub(r"<think>.*?</think>", "", raw_txt or "", flags=re.DOTALL).strip()
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.IGNORECASE | re.DOTALL).strip()
            m = re.search(r"\{.*\}", txt, flags=re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict):
                        decs = parsed.get("decisions", parsed)
                        if isinstance(decs, dict) and any(u in decs for u in target_uids):
                            return decs
                except Exception:
                    pass
            salvaged: dict[str, dict[str, str]] = {}
            for uid in target_uids:
                pat = re.compile(rf'"{re.escape(uid)}"\s*:\s*\{{[^}}]*?"label"\s*:\s*"(INCLUDE_CORE|INCLUDE_PERIPHERY|EXCLUDE)"(?:[^}}]*?"reason"\s*:\s*"([^"]*)")?', re.IGNORECASE)
                hit = pat.search(txt)
                if hit:
                    salvaged[uid] = {"label": hit.group(1).upper(), "reason": (hit.group(2) or "regex_salvaged")[:160]}
            return salvaged

        def _query_batch(bidx: list[int]) -> dict[str, dict[str, str]]:
            if not bidx:
                return {}
            items = []
            for i in bidx:
                kw_val = str(df.at[i, "author_keywords"] or "").strip() if has_auth_kw else ""
                if not kw_val:
                    kw_val = str(df.at[i, "keywords"] or "").strip()
                items.append({
                    "work_uid": df.at[i, "work_uid"],
                    "title": str(df.at[i, "title"])[:260],
                    "venue": str(df.at[i, "source_venue"])[:100],
                    "topic": str(df.at[i, "topic"])[:100],
                    "keywords": kw_val[:150],
                    "abstract": str(df.at[i, "abstract_final"] or "")[:750] or "[NO ABSTRACT]",
                })
            uids = [it["work_uid"] for it in items]
            payload: dict[str, object] = {
                "model": model_lbl,
                "temperature": 0.0,
                "max_tokens": max(700, 260 * len(bidx)),
                "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": json.dumps(items, ensure_ascii=False)}],
            }
            if "gpt-oss" in model_lbl.lower():
                payload["reasoning_effort"] = "low"
            for att in range(3):
                try:
                    resp = requests.post(url, headers=headers, json=payload, timeout=90)
                    if resp.status_code == 200:
                        decs = _parse(resp.json()["choices"][0]["message"].get("content") or "", uids)
                        if decs and (len(decs) >= len(bidx) or len(bidx) == 1):
                            return decs
                except Exception:
                    time.sleep(0.5 * (att + 1))
            if len(bidx) > 1:
                mid = len(bidx) // 2
                left = _query_batch(bidx[:mid])
                left.update(_query_batch(bidx[mid:]))
                return left
            return {}

        batches = [pending_idx[s : s + 5] for s in range(0, len(pending_idx), 5)]
        print(f"   [V3 Canary] Evaluating {len(pending_idx)} cluster canary docs via {model_lbl} (conc={eff_conc})...", flush=True)
        with cache_path.open("a", encoding="utf-8") as fout:
            with ThreadPoolExecutor(max_workers=eff_conc) as ex:
                futs = {ex.submit(_query_batch, b): b for b in batches}
                for fut in as_completed(futs):
                    bidx = futs[fut]
                    decs = fut.result()
                    for i in bidx:
                        uid = df.at[i, "work_uid"]
                        d = decs.get(uid, {}) if isinstance(decs, dict) else {}
                        if isinstance(d, str):
                            d = {"label": d.strip(), "reason": "str_label"}
                        lbl = str(d.get("label", "")).upper().strip() if isinstance(d, dict) else ""
                        ok = lbl in ("INCLUDE_CORE", "INCLUDE_PERIPHERY", "EXCLUDE")
                        rec = {
                            "work_uid": uid,
                            "label": lbl if ok else "EXCLUDE",
                            "reason": str(d.get("reason", "canary_fallback") if ok else "canary_fallback")[:180],
                            "judge": model_lbl if ok else "canary_fallback",
                        }
                        cached[uid] = rec
                        fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fout.flush()

    kw_map = extract_cluster_keywords(df["title"], labels)
    cl_med_map = df.groupby("leiden_cluster")["logreg_prob"].median().to_dict()
    canary_rate_map: dict[int, float] = {}
    cards: list[dict[str, object]] = []
    for cid in sorted(np.unique(labels)):
        cid_i = int(cid)
        picked = canary_indices_by_cid[cid_i]
        sub = df[labels == cid]
        med_lr = float(cl_med_map[cid_i])
        if offline_fallback:
            n_pos = 0
            rate = float("nan")
            z_init = "ZONA_VERDE" if med_lr >= 0.50 else ("ZONA_ROJA" if med_lr < 0.35 else "ZONA_GRIS")
        else:
            n_pos = sum(1 for i in picked if cached.get(df.at[i, "work_uid"], {}).get("label") in ("INCLUDE_CORE", "INCLUDE_PERIPHERY"))
            rate = n_pos / max(1, len(picked))
            z_init = "ZONA_VERDE" if rate >= 0.80 else ("ZONA_ROJA" if rate == 0.0 and med_lr < 0.50 else "ZONA_GRIS")
        canary_rate_map[cid_i] = rate
        cards.append({
            "leiden_cluster": cid_i,
            "zona_inicial": z_init,
            "n_docs": int(len(sub)),
            "canary_n": 0 if offline_fallback else len(picked),
            "canary_pos": n_pos,
            "cluster_canary_rate": None if offline_fallback else round(rate, 4),
            "median_logreg_prob": round(med_lr, 4),
            "median_margin": round(float(sub["margin_score"].median()), 4),
            "pct_title_free_hits": round(float((sub["title_free_hits"] >= 1).mean() * 100.0), 1) if "title_free_hits" in sub.columns else 0.0,
            "pct_pure_venue": round(float(sub["pure_venue_flag"].mean() * 100.0), 1) if "pure_venue_flag" in sub.columns else 0.0,
            "median_rrf": round(float(sub["rrf_score"].median()), 6) if "rrf_score" in sub.columns else 0.0,
            "top_topics": json.dumps(sub["topic"].replace("", pd.NA).dropna().value_counts().head(3).to_dict(), ensure_ascii=False),
            "c_tfidf_terms": kw_map.get(cid_i, ""),
        })

    df["seed_role_cluster_aware"] = df["seed_role"].astype(str)
    df["cl_med_logreg"] = df["leiden_cluster"].map(cl_med_map).astype(float)
    df["cluster_canary_rate"] = df["leiden_cluster"].map(canary_rate_map).astype(float)
    df["red_outlier_rescued"] = False

    lr = df["logreg_prob"].fillna(0.0).to_numpy()
    cr = df["cluster_canary_rate"].to_numpy()
    cl_lr = df["cl_med_logreg"].to_numpy()
    lr_floor = float(green_logreg_floor)
    if offline_fallback:
        green_m = (cl_lr >= 0.50) | (lr >= 0.65)
        red_m = (~green_m) & (cl_lr < 0.35) & (lr < 0.35)
    elif canary_policy == "balanced":
        green_m = (cr >= 0.83) & (lr >= lr_floor)
        red_m = (~green_m) & (cr == 0.0) & (cl_lr < 0.35) & (lr < 0.45)
    else:
        green_m = (cr >= 0.80) & (lr >= lr_floor)
        red_m = (~green_m) & (((cr == 0.0) & (lr < 0.50)) | ((cr < 0.33) & (lr < 0.12)))

    zonas = np.where(green_m, "ZONA_VERDE", np.where(red_m, "ZONA_ROJA", "ZONA_GRIS"))
    df["zona_cluster"] = zonas
    df["zona_triaje"] = zonas
    return df, pd.DataFrame(cards)


def write_manifold_figures(df: pd.DataFrame, out_html: Path, d_id: int) -> None:
    zone_map = {"ZONA_VERDE": "GREEN ZONE", "ZONA_GRIS": "GRAY ZONE", "ZONA_ROJA": "RED ZONE"}
    df_p = df.copy()
    df_p["triage_zone"] = df_p["zona_triaje"].map(lambda z: zone_map.get(z, z))
    try:
        import plotly.express as px
        samp = df_p.sample(n=min(18000, len(df_p)), random_state=42) if len(df_p) > 18000 else df_p
        fig = px.scatter(
            samp, x="umap_x", y="umap_y", color="triage_zone",
            color_discrete_map={"GREEN ZONE": "#059669", "GRAY ZONE": "#eab308", "RED ZONE": "#dc2626"},
            labels={"umap_x": f"UMAP-1 (from {d_id}D manifold)", "umap_y": f"UMAP-2 (from {d_id}D manifold)", "triage_zone": "Triage Zone"},
            hover_data={"title": True, "topic": True, "language": True, "leiden_cluster": True, "margin_score": ":.3f", "via_captacion": True, "umap_x": False, "umap_y": False},
            title=f"UMAP(d_ID={d_id}D -> 2D) Manifold + Multi-Resolution Leiden — 3-Zone Triage",
            opacity=0.65, width=1200, height=780,
        )
        fig.update_traces(marker={"size": 4})
        plot_frag = fig.to_html(full_html=False, include_plotlyjs="cdn")
        wrapped_manifold = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Phase 3: UMAP(d_ID={d_id}D -> 2D) Manifold &amp; 3-Zone Triage</title>
  <style>
    body {{ margin: 0; padding: 24px 32px; font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f8fafc; color: #0f172a; line-height: 1.5; }}
    .header-bar {{ background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); color: #fff; padding: 20px 24px; border-radius: 12px; margin-bottom: 16px; }}
    .header-bar h1 {{ margin: 0 0 6px 0; font-size: 1.35rem; }}
    .header-desc {{ margin: 8px 0 0 0; color: #e2e8f0; font-size: 0.88rem; line-height: 1.5; }}
    .guide {{ background: #ffffff; border: 1px solid #e2e8f0; border-left: 4px solid #0284c7; border-radius: 8px; padding: 11px 14px; margin-bottom: 16px; font-size: 0.84rem; color: #334155; }}
    .card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px; }}
  </style>
</head>
<body>
  <div class="header-bar">
    <h1>Phase 3: Hierarchical UMAP({d_id}D &rarr; 2D) Manifold &amp; Leiden 3-Zone Triage</h1>
    <div class="header-desc">Interactive semantic landscape built by estimating the intrinsic manifold dimension (d_ID={d_id}D), clustering in d_ID via Leiden (0% orphans), and projecting the exact manifold structure into 2D for visual inspection.</div>
  </div>
  <div class="guide"><strong>How to read:</strong> <strong>GREEN ZONE</strong> islands represent high-purity disciplinary core clusters promoted automatically; <strong>GRAY ZONE</strong> clusters (yellow) contain mixed/interdisciplinary boundaries sent to Phase 4 adjudication; <strong>RED ZONE</strong> islands isolate off-topic homonyms and noise. Click legend items to isolate zones and hover points for title, topic, Leiden cluster, margin score, and capture pathway.</div>
  <div class="card">{plot_frag}</div>
</body>
</html>"""
        out_html.write_text(wrapped_manifold, encoding="utf-8")
    except Exception as exc:
        print(f"  [Plotly warning] {exc}")
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=220)
        for z_raw, z_lbl, col, alp, sz in [("ZONA_GRIS", "GRAY ZONE", "#eab308", 0.35, 4), ("ZONA_ROJA", "RED ZONE", "#dc2626", 0.45, 5), ("ZONA_VERDE", "GREEN ZONE", "#059669", 0.55, 6)]:
            sub = df[df["zona_triaje"] == z_raw]
            ax.scatter(sub["umap_x"], sub["umap_y"], c=col, s=sz, alpha=alp, edgecolors="none", label=f"{z_lbl} (n={len(sub):,})")
        ax.set_title(f"UMAP(d_ID={d_id}D -> 2D) Manifold + Multi-Resolution Leiden — 3-Zone Triage", fontsize=12, fontweight="bold")
        ax.set_xlabel(f"UMAP-1 (from {d_id}D manifold)")
        ax.set_ylabel(f"UMAP-2 (from {d_id}D manifold)")
        ax.legend(markerscale=3, frameon=True, loc="best")
        ax.grid(True, alpha=0.2)
        plt.tight_layout()
        plt.savefig(out_html.with_suffix(".png"), dpi=220)
        plt.close(fig)
    except Exception as exc:
        print(f"  [PNG warning] {exc}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workdir", type=str, default=".")
    parser.add_argument("--config", type=str, default=None)
    parser.add_argument("--reuse-umap", action="store_true")
    parser.add_argument("--triage-mode", choices=["v3_semantic", "classic_hybrid"], default="v3_semantic")
    parser.add_argument("--canary-policy", choices=["fast_gate", "balanced"], default="fast_gate")
    parser.add_argument("--canary-k-mode", choices=["adaptive", "fixed6"], default="adaptive", help="adaptive: k in [6, 12] scaled by log2(|C|); fixed6: k=min(6, |C|)")
    parser.add_argument("--green-logreg-floor", type=float, default=0.20, help="Individual OOF logreg_prob floor for direct GREEN_ZONE promotion (default 0.20; 0.0 disables guard)")
    parser.add_argument("--llm-base-url", type=str, default=None)
    parser.add_argument("--llm-model", type=str, default=None)
    parser.add_argument("--concurrency", type=int, default=0)
    args = parser.parse_args()

    wd = resolve_workdir(args.workdir)
    cfg, _ = load_or_create_config(wd, config_path=args.config)
    th = cfg["thresholds"]

    f1_dir = phase_dir(wd, "fase1_corpus")
    f2_dir = phase_dir(wd, "fase2_scoring")
    out_dir = phase_dir(wd, "fase3_manifold")
    rep_dir = wd / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(f2_dir / "corpus_scored_rrf.parquet")
    vecs = np.load(f1_dir / "embeddings_dense.npy")

    if args.reuse_umap and (out_dir / "fase3_manifold_metrics.json").exists():
        id_stats = json.loads((out_dir / "fase3_manifold_metrics.json").read_text(encoding="utf-8"))["intrinsic_dimension"]
        d_id = id_stats["umap_d_id_selected"]
        coords_id = np.load(out_dir / f"umap_{d_id}d_coords.npy")
        coords_2d = np.load(out_dir / f"umap_2d_from_{d_id}d_coords.npy")
    else:
        id_stats = estimate_intrinsic_dimensions(vecs)
        d_id = id_stats["umap_d_id_selected"]
        nn_eff = min(int(th["umap_n_neighbors"]), max(5, len(df) - 2))
        coords_id = umap.UMAP(n_components=min(d_id, max(2, len(df) - 2)), n_neighbors=nn_eff, min_dist=float(th["umap_min_dist"]), metric="cosine", random_state=42).fit_transform(vecs)
        np.save(out_dir / f"umap_{d_id}d_coords.npy", coords_id.astype(np.float32))
        coords_2d = umap.UMAP(n_components=2, n_neighbors=nn_eff, min_dist=0.12, metric="euclidean", random_state=42).fit_transform(coords_id)
        np.save(out_dir / f"umap_2d_from_{d_id}d_coords.npy", coords_2d.astype(np.float32))

    df["umap_x"] = coords_2d[:, 0].astype(np.float32)
    df["umap_y"] = coords_2d[:, 1].astype(np.float32)

    G = build_knn_igraph(coords_id, k=30)
    labels, gamma_df, best_gamma = select_optimal_leiden_gamma(G, df["seed_role"].values, th["leiden_resolutions"])
    df["leiden_cluster"] = labels
    gamma_df.to_csv(out_dir / "leiden_multigamma_selection.csv", index=False)

    if args.triage_mode == "v3_semantic":
        df, cards_df = triage_v3_semantic_canary(
            df, cfg, wd,
            canary_policy=args.canary_policy,
            canary_k_mode=args.canary_k_mode,
            green_logreg_floor=args.green_logreg_floor,
            llm_base_url=args.llm_base_url,
            llm_model=args.llm_model,
            concurrency=args.concurrency,
        )
    else:
        df, cards_df = triage_clusters_and_rescue(df, cfg)
    cards_df.to_csv(out_dir / "leiden_cluster_cards.csv", index=False)
    df.to_parquet(out_dir / "corpus_triaged_leiden.parquet", index=False)
    write_manifold_figures(df, rep_dir / "fase3_manifold_zones.html", d_id)

    summary = {
        "triage_mode": args.triage_mode,
        "canary_policy": args.canary_policy if args.triage_mode == "v3_semantic" else None,
        "canary_k_mode": args.canary_k_mode if args.triage_mode == "v3_semantic" else None,
        "green_logreg_floor": args.green_logreg_floor if args.triage_mode == "v3_semantic" else None,
        "intrinsic_dimension": id_stats,
        "best_gamma": best_gamma,
        "n_clusters": int(len(np.unique(labels))),
        "orphans_pct": 0.0,
        "red_zone_outliers_rescued": int(df["red_outlier_rescued"].sum()),
        "zone_counts": df["zona_triaje"].value_counts().to_dict(),
    }
    (out_dir / "fase3_manifold_metrics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))

    from visual_artifacts import generate_phase_visuals
    generate_phase_visuals(3, wd, cfg)


if __name__ == "__main__":
    main()
