"""
Global OpenAlex ClickHouse tools (unrestricted by country) over rag.works_flat and rag.cube_*.
"""
from typing import Any, Dict, List, Optional

from shared.clickhouse import execute_safe_query


def _escape_sql(val: str) -> str:
    return str(val).replace("\\", "\\\\").replace("'", "\\'")


def _normalize_ror(ror_id: str) -> str:
    raw = (ror_id or "").strip().rstrip("/")
    if not raw:
        return ""
    code = raw.split("/")[-1]
    return f"https://ror.org/{code}"


def openalex_global_search_works(
    query: str = "",
    institution_ror: str = "",
    country_code: str = "",
    year_from: int = 2015,
    year_to: int = 2026,
    oa_status: str = "",
    limit: int = 25,
) -> Dict[str, Any]:
    """
    Searches global OpenAlex works in rag.works_flat without country restrictions.
    Enforces governed LIMIT and zero relational JOINs.
    """
    safe_limit = max(1, min(100, int(limit)))
    clauses: List[str] = [
        f"publication_year BETWEEN {int(year_from)} AND {int(year_to)}"
    ]

    if query and query.strip():
        q = _escape_sql(query.strip())
        clauses.append(f"(ilike(title, '%{q}%') OR ilike(topic, '%{q}%'))")
    if institution_ror and institution_ror.strip():
        ror = _escape_sql(_normalize_ror(institution_ror))
        clauses.append(f"has(institution_rors, '{ror}')")
    if country_code and country_code.strip():
        cc = _escape_sql(country_code.strip().upper())
        clauses.append(f"has(country_codes, '{cc}')")
    if oa_status and oa_status.strip():
        oa = _escape_sql(oa_status.strip().lower())
        clauses.append(f"lower(oa_status) = '{oa}'")

    where_sql = " AND ".join(clauses)
    sql = f"""
    SELECT
        id, doi, title, publication_year, type, cited_by_count,
        round(fwci, 3) AS fwci, oa_status, topic, field, country_codes
    FROM rag.works_flat
    WHERE {where_sql}
    ORDER BY cited_by_count DESC, publication_year DESC
    LIMIT {safe_limit}
    SETTINGS max_threads = 4, max_memory_usage = 8589934592
    """
    return execute_safe_query(sql)


def openalex_global_aggregate(
    group_by: str = "publication_year",
    institution_ror: str = "",
    country_code: str = "",
    year_from: int = 2015,
    year_to: int = 2026,
    limit: int = 50,
) -> Dict[str, Any]:
    """
    Aggregates global OpenAlex production and impact metrics from precomputed cubes
    (cube_countries_yearly, cube_institutions_yearly, cube_topics_yearly) or works_flat.
    """
    safe_limit = max(1, min(200, int(limit)))
    y_from = int(year_from)
    y_to = int(year_to)

    if group_by == "country_code" and not institution_ror:
        where_cc = f"AND country_code = '{_escape_sql(country_code.upper())}'" if country_code else ""
        sql = f"""
        SELECT
            country_code AS dimension,
            sum(doc_count) AS total_works,
            sum(cits_sum) AS total_citations,
            round(sum(fwci_sum) / nullIf(sum(doc_count), 0), 3) AS avg_fwci,
            round((sum(oa_total_sum) / nullIf(sum(doc_count), 0)) * 100.0, 2) AS pct_oa
        FROM rag.cube_countries_yearly
        WHERE publication_year BETWEEN {y_from} AND {y_to} {where_cc}
        GROUP BY country_code
        ORDER BY total_works DESC
        LIMIT {safe_limit}
        """
        return execute_safe_query(sql)

    if group_by == "topic_id" and not institution_ror and not country_code:
        sql = f"""
        SELECT
            topic_id AS dimension,
            sum(doc_count) AS total_works,
            sum(cits_sum) AS total_citations,
            round(sum(fwci_sum) / nullIf(sum(doc_count), 0), 3) AS avg_fwci
        FROM rag.cube_topics_yearly
        WHERE publication_year BETWEEN {y_from} AND {y_to}
        GROUP BY topic_id
        ORDER BY total_works DESC
        LIMIT {safe_limit}
        """
        return execute_safe_query(sql)

    allowed_cols = {"publication_year", "oa_status", "type", "domain", "field", "subfield", "topic"}
    col = group_by if group_by in allowed_cols else "publication_year"
    clauses = [f"publication_year BETWEEN {y_from} AND {y_to}"]
    if institution_ror and institution_ror.strip():
        ror = _escape_sql(_normalize_ror(institution_ror))
        clauses.append(f"has(institution_rors, '{ror}')")
    if country_code and country_code.strip():
        cc = _escape_sql(country_code.strip().upper())
        clauses.append(f"has(country_codes, '{cc}')")

    sql = f"""
    SELECT
        toString({col}) AS dimension,
        count() AS total_works,
        sum(cited_by_count) AS total_citations,
        round(avg(fwci), 3) AS avg_fwci,
        round(sum(apc_paid_usd), 2) AS total_apc_paid_usd
    FROM rag.works_flat
    WHERE {' AND '.join(clauses)}
    GROUP BY dimension
    ORDER BY total_works DESC
    LIMIT {safe_limit}
    SETTINGS max_threads = 4, max_memory_usage = 8589934592
    """
    return execute_safe_query(sql)
