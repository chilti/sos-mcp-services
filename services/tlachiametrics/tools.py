"""
MCP Tools wrapping TlachIAMetricsEngine and ClickHouse institutional benchmarking.
Shares EXPORTS_DIR with TlachIA Unified Backend via environment variables.
"""
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from openalex_indicators_engine import TlachIAMetricsEngine
from openalex_indicators_engine.core.config import EXPORTS_DIR
from openalex_indicators_engine.core.wos_parser import compile_wos_query

from shared.clickhouse import execute_safe_query


def _resolve_exports_dir() -> Path:
    raw = os.getenv("EXPORTS_DIR", "").strip()
    return Path(raw).expanduser().resolve() if raw else Path(EXPORTS_DIR).resolve()


def _normalize_ror(ror_id: str) -> str:
    raw = (ror_id or "").strip().rstrip("/")
    if not raw:
        return ""
    code = raw.split("/")[-1]
    return f"https://ror.org/{code}"


def tlachia_run_corpus_metrics(
    filters_or_wos_query: str,
    package_name: str,
    entities: Optional[List[str]] = None,
    year_from: int = 2021,
    year_to: int = 2025,
) -> Dict[str, Any]:
    """
    Compiles a WoS query (or SQL WHERE clause) and computes TlachIA Metrics indicators
    in ClickHouse pushdown mode, saving CSV/Parquet/ZIP into shared EXPORTS_DIR.
    """
    raw_query = (filters_or_wos_query or "").strip()
    if not raw_query:
        return {"status": "error", "message": "filters_or_wos_query is required."}

    if "=" in raw_query and any(tag in raw_query.upper() for tag in ("TS=", "TI=", "AB=", "WC=", "CU=", "PY=", "SO=", "AU=")):
        compiled = compile_wos_query(raw_query)
        where_sql = compiled.sql_where
    else:
        where_sql = raw_query

    safe_pkg = package_name.strip().replace(" ", "_")
    exports_dir = _resolve_exports_dir()
    out_dir = exports_dir / safe_pkg

    engine = TlachIAMetricsEngine()
    res = engine.process_and_export_package(
        package_name=safe_pkg,
        output_dir=out_dir,
        periods=[(int(year_from), int(year_to))],
        filters_sql=where_sql,
        selected_entities=entities,
    )
    return {
        "status": "success",
        "package_name": safe_pkg,
        "output_dir": str(out_dir),
        "zip_path": str(res.get("zip_path", "")),
        "total_works": res.get("total_works", 0),
    }


def tlachia_get_summary_table(
    package_name: str,
    entity: str = "organizations",
    period: str = "full",
    top_n: int = 20,
) -> Dict[str, Any]:
    """
    Reads an exported summary CSV/Parquet table from EXPORTS_DIR for an existing package.
    """
    safe_pkg = package_name.strip().replace(" ", "_")
    pkg_dir = _resolve_exports_dir() / safe_pkg
    csv_dir = pkg_dir / "csv_reports"
    if not csv_dir.exists():
        return {"status": "error", "message": f"Package '{safe_pkg}' not found in {pkg_dir}."}

    entity_norm = entity.strip().lower().replace(" ", "_")
    candidates = sorted(csv_dir.glob("*.csv"))
    matched = [
        p for p in candidates
        if entity_norm in p.stem.lower() and (period == "full" or period.lower() in p.stem.lower())
    ]
    if not matched:
        matched = [p for p in candidates if entity_norm in p.stem.lower()]
    if not matched:
        return {
            "status": "error",
            "message": f"No table found for entity '{entity}' in '{safe_pkg}'.",
            "available_files": [p.name for p in candidates],
        }

    df = pd.read_csv(matched[0]).head(max(1, min(100, int(top_n))))
    return {
        "status": "success",
        "package_name": safe_pkg,
        "file": matched[0].name,
        "columns": list(df.columns),
        "rows": df.fillna("").to_dict(orient="records"),
    }


def tlachia_benchmark_institutions(
    ror_ids: List[str],
    year_from: int = 2020,
    year_to: int = 2025,
) -> Dict[str, Any]:
    """
    Benchmarks multiple institutions by ROR ID over rag.inst_annual_mv (or rag.works_flat fallback).
    """
    norm_rors = [_normalize_ror(r) for r in ror_ids if r and r.strip()]
    if not norm_rors:
        return {"status": "error", "message": "At least one ROR ID is required."}

    ror_list_sql = ", ".join(f"'{r}'" for r in norm_rors)
    y_from, y_to = int(year_from), int(year_to)

    mv_sql = f"""
    SELECT
        institution_ror,
        sum(doc_count) AS num_documents,
        sum(cits_sum) AS times_cited,
        round(sum(fwci_sum) / nullIf(sum(doc_count), 0), 3) AS fwci_avg,
        round((sum(top_10_sum) / nullIf(sum(doc_count), 0)) * 100.0, 2) AS pct_top_10,
        round((sum(oa_total_sum) / nullIf(sum(doc_count), 0)) * 100.0, 2) AS pct_oa_total,
        round((sum(diamond_sum) / nullIf(sum(doc_count), 0)) * 100.0, 2) AS pct_oa_diamond,
        round(sum(apc_paid_usd_sum), 2) AS estimated_apc_paid_usd,
        round(sum(diamond_savings_usd_sum), 2) AS estimated_diamond_savings_usd
    FROM rag.inst_annual_mv
    WHERE institution_ror IN ({ror_list_sql})
      AND publication_year BETWEEN {y_from} AND {y_to}
    GROUP BY institution_ror
    ORDER BY num_documents DESC
    """
    res = execute_safe_query(mv_sql)
    if res.get("status") == "success":
        return res

    fallback_sql = f"""
    SELECT
        inst_ror AS institution_ror,
        count() AS num_documents,
        sum(cited_by_count) AS times_cited,
        round(avg(fwci), 3) AS fwci_avg,
        round((countIf(is_top_10 = 1 OR percentile >= 90.0) / nullIf(count(), 0)) * 100.0, 2) AS pct_top_10,
        round((countIf(is_oa = 1 OR lower(oa_status) IN ('gold', 'diamond', 'green', 'hybrid', 'bronze')) / nullIf(count(), 0)) * 100.0, 2) AS pct_oa_total,
        round((countIf(lower(oa_status) = 'diamond') / nullIf(count(), 0)) * 100.0, 2) AS pct_oa_diamond,
        round(sum(apc_paid_usd), 2) AS estimated_apc_paid_usd,
        round(countIf(lower(oa_status) = 'diamond') * 1800.0, 2) AS estimated_diamond_savings_usd
    FROM rag.works_flat
    ARRAY JOIN arrayDistinct(institution_rors) AS inst_ror
    WHERE inst_ror IN ({ror_list_sql})
      AND publication_year BETWEEN {y_from} AND {y_to}
    GROUP BY inst_ror
    ORDER BY num_documents DESC
    SETTINGS max_threads = 4, max_memory_usage = 8589934592
    """
    return execute_safe_query(fallback_sql)
