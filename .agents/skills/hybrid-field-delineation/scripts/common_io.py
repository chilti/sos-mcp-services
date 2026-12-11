"""
Shared Workspace-First utilities, environment/config resolution, embedded QueryValidator fallback,
canonical schema bridge (CANONICAL_COLUMNS), and local-first embedding client.
"""
from __future__ import annotations

import importlib.util
import os
import re
import socket
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_CFG = SKILL_DIR / "configs" / "template_domain.yaml"

CANONICAL_COLUMNS = [
    "id", "doi", "pmid", "pmcid", "title", "abstract", "publication_year",
    "publication_date", "journal_name", "issn", "publisher", "cited_by_count",
    "is_oa", "oa_status", "apc_paid_usd", "author_names", "author_ids",
    "affiliations", "countries", "keywords", "mesh_terms", "topics",
    "fwci", "is_top_10", "references", "source_harvester",
]

ANALYTICAL_INTENT_PROFILES: dict[str, dict[str, str]] = {
    "comprehensive_mapping": {
        "label": "Comprehensive Field Mapping",
        "phase0_guidance": "Capture both canonical disciplinary foundations and substantive interdisciplinary bridges connected to the domain.",
        "core_rule": "Direct theoretical, empirical, clinical, or methodological studies centered on the target field.",
        "periphery_rule": "Substantive interdisciplinary bridges connecting the target field with adjacent scientific, environmental, or socio-technical domains.",
        "exclude_rule": "Incidental mentions, lexical homonyms, or works where the domain is neither studied nor substantively connected.",
    },
    "disciplinary_evaluation": {
        "label": "Strict Disciplinary / Institutional Evaluation",
        "phase0_guidance": "Prioritize canonical specialty mechanisms and core domain venues; treat external macro-determinants or downstream applications in other fields as adjacent/peripheral rather than core.",
        "core_rule": "Strictly specialized studies whose primary object, clinical population, or mechanism belongs directly to the canonical discipline or specialty.",
        "periphery_rule": "Direct translational or collaborative studies co-analyzing the target specialty alongside an adjacent discipline (purely external determinants without specialty-specific analysis are excluded from core).",
        "exclude_rule": "Broader environmental, social, or general studies where domain terms appear only as secondary motivation, comorbidity lists, or background context.",
    },
    "public_policy": {
        "label": "Public Policy, Collective Health & Socio-Environmental Mission",
        "phase0_guidance": "Actively include upstream environmental and social determinants, epidemiology, regulation, health/public systems, and population-level interventions directly affecting outcomes in the target domain.",
        "core_rule": "Studies directly investigating domain outcomes, INCLUDING population epidemiology, environmental exposures (e.g., pollutants/urban hazards with domain outcomes), system burden, prevention, and public policy interventions.",
        "periphery_rule": "Upstream regulatory, socioeconomic, or environmental monitoring studies linked to risk governance, exposure pathways, or vulnerability in the target domain.",
        "exclude_rule": "Studies with no epidemiological, clinical, socio-environmental, or policy link to domain outcomes, as well as lexical homonyms.",
    },
    "tech_foresight": {
        "label": "Technology Foresight, R&D & Instrumentation",
        "phase0_guidance": "Emphasize emerging methods, devices, materials, computational models, diagnostics, and transferable engineering solutions targeting the domain.",
        "core_rule": "Novel devices, materials, algorithms, diagnostic/therapeutic platforms, or engineering methods designed for or validated on the target domain.",
        "periphery_rule": "Enabling foundational technologies, sensors, or computational architectures demonstrating concrete transferability to the target domain.",
        "exclude_rule": "Routine descriptive reports without technological or methodological relevance, lexical homonyms, or unrelated engineering applications.",
    },
}

_INTENT_ALIASES: dict[str, str] = {
    "comprehensive": "comprehensive_mapping",
    "mapping": "comprehensive_mapping",
    "default": "comprehensive_mapping",
    "disciplinary": "disciplinary_evaluation",
    "institutional": "disciplinary_evaluation",
    "clinical": "disciplinary_evaluation",
    "policy": "public_policy",
    "mission": "public_policy",
    "foresight": "tech_foresight",
    "technology": "tech_foresight",
    "tech": "tech_foresight",
}


def resolve_analytical_intent(cfg: dict[str, Any] | None) -> dict[str, str]:
    """Resolves the researcher's analytical intent profile and custom boundary notes from config."""
    dom = (cfg or {}).get("domain") or {}
    raw_key = str(dom.get("analytical_intent") or "comprehensive_mapping").strip().lower()
    norm_key = _INTENT_ALIASES.get(raw_key, raw_key)
    notes = str(dom.get("intent_notes") or "").strip()
    if norm_key in ANALYTICAL_INTENT_PROFILES:
        prof = dict(ANALYTICAL_INTENT_PROFILES[norm_key])
        prof["key"] = norm_key
    else:
        prof = dict(ANALYTICAL_INTENT_PROFILES["comprehensive_mapping"])
        prof["key"] = "comprehensive_mapping"
        notes = f"{raw_key}. {notes}".strip(". ").strip() if raw_key else notes
    prof["notes"] = notes
    return prof


class EmbeddedQueryValidator:
    """Self-contained PRESS/GLOBAL syntax validator when bibliometric-search-strategist is absent."""

    @staticmethod
    def validate(query: str, lang: str = "en") -> dict[str, Any]:
        errors, warnings = [], []
        stack = []
        for i, ch in enumerate(query):
            if ch == "(":
                stack.append(i)
            elif ch == ")":
                if not stack:
                    errors.append(f"Orphan closing parenthesis at {i}")
                else:
                    stack.pop()
        if stack:
            errors.append(f"Unclosed parenthesis at {stack[0]}")
        if query.count('"') % 2 != 0:
            errors.append("Unbalanced double quotes")
        parts = re.split(r'("[^"]*")', query)
        for i, part in enumerate(parts):
            if i % 2 == 0:
                for m in re.finditer(r"\b([a-zA-ZáéíóúñÁÉÍÓÚÑ]{1,3})\*", part):
                    warnings.append(f"Short wildcard stem < 4 chars: {m.group(0)}")
                for m in re.finditer(r"\b(and|or|not)\b", part):
                    warnings.append(f"Lowercase operator '{m.group(0)}'")
        return {"is_valid": len(errors) == 0, "errors": errors, "warnings": warnings}


def load_query_validator():
    """Loads QueryValidator from sibling bibliometric-search-strategist skill if present, else embedded fallback."""
    candidates = [
        SKILL_DIR.parent / "bibliometric-search-strategist" / "scripts" / "query_synthesizer.py",
        Path.home() / ".gemini" / "config" / "skills" / "bibliometric-search-strategist" / "scripts" / "query_synthesizer.py",
    ]
    for p in candidates:
        if p.exists():
            try:
                spec = importlib.util.spec_from_file_location("query_synthesizer", p)
                mod = importlib.util.module_from_spec(spec)
                assert spec.loader is not None
                spec.loader.exec_module(mod)
                return mod.QueryValidator
            except Exception:
                pass
    return EmbeddedQueryValidator


def resolve_workdir(workdir: str | None) -> Path:
    wd = Path(workdir or ".").resolve()
    wd.mkdir(parents=True, exist_ok=True)
    return wd


_ORIG_GETADDRINFO = socket.getaddrinfo
_HOST_OVERRIDES: dict[str, str] = {}
_DNS_HOOK_INSTALLED = False


def install_host_overrides(env: dict[str, str] | None = None) -> None:
    """Installs fallback host->IP resolution from .env (C3_LLM_HOST / C3_LLM_HOST_IP / LLM_EXTRA_HOSTS) when OS DNS lacks internal records."""
    global _DNS_HOOK_INSTALLED
    env_d = env or {}
    c3_ip = env_d.get("C3_LLM_HOST_IP", "").strip()
    c3_host = env_d.get("C3_LLM_HOST", "").strip()
    if not c3_host and env_d.get("C3_LLM_BASE_URL_GPT", "").strip():
        c3_host = (urllib.parse.urlparse(env_d["C3_LLM_BASE_URL_GPT"].strip()).hostname or "").strip()
    if c3_host and c3_ip:
        _HOST_OVERRIDES[c3_host] = c3_ip
    extra = env_d.get("LLM_EXTRA_HOSTS", "").strip()
    for pair in extra.split(","):
        if ":" in pair:
            h, ip = pair.split(":", 1)
            if h.strip() and ip.strip():
                _HOST_OVERRIDES[h.strip()] = ip.strip()
    if not _DNS_HOOK_INSTALLED and _HOST_OVERRIDES:
        def _patched_getaddrinfo(host, port, *args, **kwargs):
            try:
                return _ORIG_GETADDRINFO(host, port, *args, **kwargs)
            except socket.gaierror:
                if isinstance(host, str) and host in _HOST_OVERRIDES:
                    return _ORIG_GETADDRINFO(_HOST_OVERRIDES[host], port, *args, **kwargs)
                raise

        socket.getaddrinfo = _patched_getaddrinfo
        _DNS_HOOK_INSTALLED = True


def probe_llm_endpoint(base_url: str, api_key: str = "") -> bool:
    """Returns True if an OpenAI-compatible HTTP endpoint responds HTTP 200 on /models."""
    if not str(base_url or "").strip():
        return False
    try:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        req = urllib.request.Request(base_url.rstrip("/") + "/models", headers=headers)
        with urllib.request.urlopen(req, timeout=4) as r:
            return r.status == 200
    except Exception:
        return False


def load_env_vars(workdir: Path, cfg: dict | None = None) -> dict[str, str]:
    env: dict[str, str] = {}
    repo_root = SKILL_DIR.parent.parent.parent
    search_files = [
        workdir / ".env",
        repo_root / ".env",
    ]
    cfg_env = ((cfg or {}).get("endpoints") or {}).get("env_file")
    if cfg_env and Path(cfg_env).exists():
        search_files.insert(0, Path(cfg_env))

    for p in search_files:
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                ln = line.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                k, v = ln.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))

    # Sibling stack fallback solely for C3_* credentials when not defined in workspace/.env
    sibling_c3_env = repo_root.parent / "agentic-data-stack" / ".env"
    if sibling_c3_env.exists():
        for line in sibling_c3_env.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = line.strip()
            if not ln or ln.startswith("#") or "=" not in ln:
                continue
            k, v = ln.split("=", 1)
            ks = k.strip()
            if ks.upper().startswith("C3_"):
                env.setdefault(ks, v.strip().strip('"').strip("'"))

    for k, v in os.environ.items():
        if v:
            env[k] = v
    install_host_overrides(env)
    return env


def resolve_llm_credentials(cfg: dict[str, Any], env: dict[str, str]) -> tuple[str, str, str, int]:
    """Resolves (base_url, api_key, model_name, concurrency) from explicit config/CLI or .env without hardcoded endpoints."""
    install_host_overrides(env)
    ep = cfg.get("endpoints") or {}
    cfg_url = str(ep.get("llm_base_url") or "").strip()
    cfg_model = str(ep.get("llm_model") or "").strip()

    c3_url = env.get("C3_LLM_BASE_URL_GPT", "").strip()
    c3_key = env.get("C3_LLM_API_KEY_GPT", "").strip()
    c3_model = env.get("C3_LLM_MODEL", "").strip()
    use_c3_flag = env.get("USE_C3_LLM", "auto").strip().lower()

    local_url = (env.get("LLM_BASE_URL") or env.get("LM_STUDIO_URL") or "").strip()
    local_key = (env.get("LLM_API_KEY") or env.get("OPENAI_API_KEY") or "lm-studio").strip()
    local_model = env.get("LLM_MODEL", "").strip()

    is_placeholder_cfg = cfg_url in ("", "http://localhost:1234/v1", "http://127.0.0.1:1234/v1", "http://127.0.0.1:1234/v1/") and cfg_model in ("", "local-model", "openai/default")
    c3_host = (urllib.parse.urlparse(c3_url).hostname or "").lower() if c3_url else ""
    points_to_c3 = bool(c3_url and cfg_url.rstrip("/") == c3_url.rstrip("/")) or (bool(c3_host) and c3_host in cfg_url) or (bool(c3_model) and cfg_model == c3_model and bool(c3_url))

    if (points_to_c3 or (is_placeholder_cfg and c3_url and c3_key and use_c3_flag != "false")) and c3_key:
        target_url = (cfg_url if points_to_c3 and cfg_url else c3_url).rstrip("/")
        target_model = cfg_model if cfg_model not in ("", "local-model", "openai/default") else c3_model
        if points_to_c3 or use_c3_flag == "true" or probe_llm_endpoint(target_url, c3_key):
            base_url, api_key, model = target_url, c3_key, target_model
        else:
            base_url = (cfg_url or local_url).rstrip("/")
            api_key = local_key
            model = cfg_model if cfg_model not in ("", "local-model", "openai/default") else local_model
    else:
        base_url = (cfg_url or local_url).rstrip("/")
        api_key = local_key
        model = cfg_model if cfg_model not in ("", "local-model", "openai/default") else local_model

    if base_url and not model and probe_llm_endpoint(base_url, api_key):
        try:
            req = urllib.request.Request(base_url + "/models", headers={"Authorization": f"Bearer {api_key}"} if api_key else {})
            with urllib.request.urlopen(req, timeout=4) as r:
                import json
                data = json.loads(r.read().decode("utf-8", errors="ignore")).get("data") or []
                if data and isinstance(data[0], dict):
                    model = str(data[0].get("id") or "").strip()
        except Exception:
            pass

    cfg_conc = int(ep.get("llm_concurrency") or env.get("LLM_CONCURRENCY") or 0)
    if cfg_conc > 0:
        concurrency = cfg_conc
    elif not base_url:
        concurrency = 1
    else:
        parsed_host = (urllib.parse.urlparse(base_url).hostname or "").lower()
        is_local_host = parsed_host in ("localhost", "127.0.0.1", "0.0.0.0", "172.17.0.1", "host.docker.internal")
        concurrency = 1 if is_local_host else 10
    return base_url, api_key, model, concurrency


def resolve_embedding_credentials(cfg: dict[str, Any], env: dict[str, str]) -> tuple[str, str, str, str]:
    """Resolves (embed_base_url, api_key, embed_model, local_hf_model) prioritizing explicit config then .env."""
    install_host_overrides(env)
    ep = cfg.get("endpoints") or {}
    embed_url = (
        str(ep.get("embedding_base_url") or "").strip()
        or env.get("EMBEDDING_BASE_URL", "").strip()
        or env.get("LLM_BASE_URL", "").strip()
        or env.get("LM_STUDIO_URL", "").strip()
    ).rstrip("/")
    api_key = (
        env.get("EMBEDDING_API_KEY", "").strip()
        or env.get("LLM_API_KEY", "").strip()
        or env.get("OPENAI_API_KEY", "").strip()
        or "lm-studio"
    )
    embed_model = (
        str(ep.get("embedding_model") or "").strip()
        or env.get("EMBEDDING_MODEL", "").strip()
    )
    local_hf_model = (
        str(ep.get("local_hf_embedding_model") or "").strip()
        or env.get("LOCAL_HF_EMBEDDING_MODEL", "").strip()
    )
    return embed_url, api_key, embed_model, local_hf_model


def load_or_create_config(
    workdir: Path,
    config_path: str | None = None,
    topic_en: str | None = None,
    topic_es: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    country: str | None = None,
    country_name: str | None = None,
    biomedical: bool | None = None,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    embedding_base_url: str | None = None,
    embedding_model: str | None = None,
    analytical_intent: str | None = None,
    intent_notes: str | None = None,
) -> tuple[dict[str, Any], Path]:
    cfg_file = Path(config_path) if config_path else (workdir / "delineation_config.yaml")
    created_new = not cfg_file.exists()
    if cfg_file.exists():
        cfg = yaml.safe_load(cfg_file.read_text(encoding="utf-8"))
    else:
        cfg = yaml.safe_load(TEMPLATE_CFG.read_text(encoding="utf-8"))

    cfg.setdefault("domain", {})
    cfg["domain"].setdefault("analytical_intent", "comprehensive_mapping")
    cfg["domain"].setdefault("intent_notes", "")

    if topic_en:
        cfg["domain"]["seed_topic_en"] = topic_en
        slug = re.sub(r"[^a-z0-9]+", "_", topic_en.lower()).strip("_")[:48]
        cfg["domain"]["project_slug"] = slug or "custom_field"
    if topic_es:
        cfg["domain"]["seed_topic_es"] = topic_es
    elif topic_en and cfg["domain"].get("seed_topic_es") == "Tu tema cientifico":
        cfg["domain"]["seed_topic_es"] = topic_en
    if analytical_intent is not None and str(analytical_intent).strip():
        raw_i = str(analytical_intent).strip().lower()
        cfg["domain"]["analytical_intent"] = _INTENT_ALIASES.get(raw_i, raw_i)
    if intent_notes is not None:
        cfg["domain"]["intent_notes"] = str(intent_notes).strip()
    if year_from is not None:
        cfg["scope"]["year_start"] = int(year_from)
    if year_to is not None:
        cfg["scope"]["year_end"] = int(year_to)
    if country is not None:
        c_up = country.strip().upper()
        cfg["scope"]["geo_country_code"] = c_up
        cfg["geography_rescue"]["iso_code"] = c_up
        if country_name:
            cfg["scope"]["geo_country_name"] = country_name
    elif country_name:
        cfg["scope"]["geo_country_name"] = country_name
    if biomedical is not None:
        cfg["domain"]["is_biomedical"] = bool(biomedical)

    # Apply env overrides only on initial creation without baking hardcoded endpoints over .env
    env = load_env_vars(workdir, cfg)
    if created_new:
        if env.get("OPENALEX_MAILTO") or env.get("OPENALEX_EMAIL"):
            cfg["endpoints"]["openalex_mailto"] = env.get("OPENALEX_MAILTO") or env.get("OPENALEX_EMAIL")
    elif not cfg["endpoints"].get("openalex_mailto"):
        if env.get("OPENALEX_MAILTO") or env.get("OPENALEX_EMAIL"):
            cfg["endpoints"]["openalex_mailto"] = env.get("OPENALEX_MAILTO") or env.get("OPENALEX_EMAIL")

    if llm_base_url:
        cfg["endpoints"]["llm_base_url"] = llm_base_url
    if llm_model:
        cfg["endpoints"]["llm_model"] = llm_model
    if embedding_base_url:
        cfg["endpoints"]["embedding_base_url"] = embedding_base_url
    if embedding_model:
        cfg["endpoints"]["embedding_model"] = embedding_model

    if created_new or any(
        x is not None
        for x in (
            topic_en, topic_es, year_from, year_to, country, country_name,
            biomedical, llm_base_url, llm_model, embedding_base_url, embedding_model,
            analytical_intent, intent_notes,
        )
    ):
        cfg_file.write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return cfg, cfg_file


def phase_dir(workdir: Path, phase_name: str) -> Path:
    p = workdir / "delineation" / phase_name
    p.mkdir(parents=True, exist_ok=True)
    return p


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(text or "")) if not unicodedata.combining(c))


def filter_safe_homonyms(homonyms: list[str], protected_terms: list[str]) -> list[str]:
    """Removes core field terms/subphrases so LLM-suggested homonym lists cannot poison positive seeds."""
    prot = {strip_accents(t).lower().replace("*", "").strip() for t in protected_terms if len(str(t).replace("*", "").strip()) >= 4}
    safe: list[str] = []
    for h in homonyms or []:
        hs = str(h).strip()
        hn = strip_accents(hs).lower().replace("*", "").strip()
        if len(hn) < 3 or hn in prot:
            continue
        if len(hn) >= 5 and any((hn in pt or pt in hn) for pt in prot if len(pt) >= 5):
            continue
        safe.append(hs)
    return list(dict.fromkeys(safe))


def norm_doi(val: Any) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    s = str(val).strip().lower()
    s = re.sub(r"^https?://(dx\.)?doi\.org/", "", s)
    s = re.sub(r"^doi:\s*", "", s)
    return s if "/" in s else ""


def norm_pmid(val: Any) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    s = re.sub(r"\D+", "", str(val).split(".")[0])
    return s if 4 <= len(s) <= 10 else ""


def norm_oa_id(val: Any) -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return ""
    m = re.search(r"(W\d+)", str(val).strip(), flags=re.IGNORECASE)
    return m.group(1).upper() if m else ""


def norm_title(val: Any) -> str:
    s = strip_accents(str(val or "")).lower()
    s = re.sub(r"^\[+|\]+$", "", s.strip())
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def first_author_surname(val: Any) -> str:
    s = strip_accents(str(val or "")).lower().strip()
    if not s:
        return ""
    first = re.split(r"[;|]", s)[0].strip()
    if "," in first:
        return re.sub(r"[^a-z]", "", first.split(",")[0])
    parts = re.findall(r"[a-z]{2,}", first)
    return parts[-1] if parts else ""


def safe_read_csv(path: Path) -> pd.DataFrame:
    """Reads CSV safely, returning an empty DataFrame if missing or empty/headerless."""
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def _split_list(val: Any, sep_rx: str = r"[;|,]+") -> list[str]:
    if isinstance(val, (list, np.ndarray)):
        return [str(x).strip() for x in val if str(x or "").strip()]
    s = str(val or "").strip()
    if not s:
        return []
    return [p.strip() for p in re.split(sep_rx, s) if p.strip()]


def to_canonical_corpus(df: pd.DataFrame) -> pd.DataFrame:
    """
    Converts the internal Phase 5 dataframe into a canonical Parquet table matching
    sos-mcp-services shared/canonical_schema.py (27 CANONICAL_COLUMNS) while preserving
    hydrated bibliometric fields (references, author_ids, institutions, percentiles, SDGs)
    and delineation audit columns (final_corpus_layer, zona_triaje, margin_score, rrf_score, domain, field, subfield, language, doc_type_norm).
    """
    out = pd.DataFrame(index=df.index)
    oids = df.get("oa_id", pd.Series("", index=df.index)).fillna("").astype(str).tolist()
    uids = df.get("work_uid", pd.Series("", index=df.index)).fillna("").astype(str).tolist()
    out["id"] = [f"https://openalex.org/{o}" if o else u for o, u in zip(oids, uids)]
    out["doi"] = df.get("doi_norm", pd.Series("", index=df.index)).replace("", None)
    out["pmid"] = df.get("pmid_norm", pd.Series("", index=df.index)).replace("", None)
    out["pmcid"] = df.get("pmcid", pd.Series("", index=df.index)).replace("", None)
    out["title"] = df.get("title", pd.Series("", index=df.index)).fillna("").astype(str)
    out["abstract"] = df.get("abstract_final", pd.Series("", index=df.index)).fillna("").astype(str)
    out["publication_year"] = pd.to_numeric(df.get("publication_year", 0), errors="coerce").astype("Int64")
    out["publication_date"] = out["publication_year"].apply(lambda y: f"{int(y)}-01-01" if pd.notna(y) and y > 0 else None)
    out["journal_name"] = df.get("source_venue", pd.Series("", index=df.index)).replace("", None)
    out["issn"] = df.get("issn", pd.Series(None, index=df.index)).replace("", None)
    out["publisher"] = df.get("publisher", pd.Series(None, index=df.index)).replace("", None)
    out["cited_by_count"] = pd.to_numeric(df.get("cited_by_count", 0), errors="coerce").fillna(0).astype("int64")
    raw_oa = df.get("is_oa", pd.Series(False, index=df.index)).astype(str).str.lower()
    out["is_oa"] = raw_oa.isin(["true", "1", "yes", "open access", "gold", "diamond", "green", "hybrid", "bronze"])
    out["oa_status"] = df.get("oa_status", pd.Series("closed", index=df.index)).replace("", "closed").astype(str).str.lower()
    out["apc_paid_usd"] = pd.to_numeric(df.get("apc_paid_usd", 0.0), errors="coerce").fillna(0.0).astype(float)
    out["apc_list_usd"] = pd.to_numeric(df.get("apc_list_usd", 0.0), errors="coerce").fillna(0.0).astype(float)
    out["author_names"] = df.get("author_names", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[;|]+"))
    out["author_ids"] = df.get("author_ids", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[;|,\s]+"))

    inst_names_list = df.get("institution_names", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[|;]+"))
    raw_aff_list = df.get("affiliations_raw", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[|]+"))
    out["institution_names"] = inst_names_list
    out["institution_rors"] = df.get("institution_rors", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[|;\s,]+"))
    out["raw_affiliations"] = raw_aff_list
    out["affiliations"] = [inst if inst else raw for inst, raw in zip(inst_names_list, raw_aff_list)]

    countries_list = df.get("country_codes", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[,;\s|]+"))
    out["countries"] = countries_list
    out["all_country_codes"] = countries_list
    out["country_code"] = [c[0].upper() if c else "" for c in countries_list]

    out["keywords"] = df.get("keywords", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[,;]+"))
    out["mesh_terms"] = [[] for _ in range(len(df))]
    out["topics"] = df.get("topic", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[;|]+"))
    out["topic"] = df.get("topic", pd.Series("", index=df.index)).fillna("").astype(str)
    out["fwci"] = pd.to_numeric(df.get("fwci", 0.0), errors="coerce").fillna(0.0).astype(float)
    out["percentile"] = pd.to_numeric(df.get("percentile", np.nan), errors="coerce").astype(float)
    raw_top10 = df.get("is_top_10", pd.Series(0, index=df.index))
    out["is_top_10"] = pd.to_numeric(raw_top10.replace({True: 1, False: 0, "true": 1, "True": 1, "false": 0, "False": 0}), errors="coerce").fillna(0).astype(int)
    raw_top1 = df.get("is_top_1", pd.Series(0, index=df.index))
    out["is_top_1"] = pd.to_numeric(raw_top1.replace({True: 1, False: 0, "true": 1, "True": 1, "false": 0, "False": 0}), errors="coerce").fillna(0).astype(int)

    ref_src = df["referenced_works"] if "referenced_works" in df.columns else df.get("references", pd.Series("", index=df.index))
    refs_list = ref_src.apply(lambda x: _split_list(x, r"[|;\s,]+"))
    out["references"] = refs_list
    out["referenced_works"] = refs_list

    out["sdg_ids"] = df.get("sdg_ids", pd.Series("", index=df.index)).apply(lambda x: _split_list(x, r"[|;]+"))
    raw_doaj = df.get("is_doaj_journal", pd.Series(False, index=df.index)).astype(str).str.lower()
    out["is_doaj_journal"] = raw_doaj.isin(["true", "1", "yes"])
    raw_core_j = df.get("is_core_journal", pd.Series(False, index=df.index)).astype(str).str.lower()
    out["is_core_journal"] = raw_core_j.isin(["true", "1", "yes"])
    out["source_harvester"] = df.get("sources_list", pd.Series("hybrid_delineation", index=df.index)).astype(str)

    # Extra metadata & delineation layer columns for downstream stratified filtering
    for extra in [
        "work_uid", "oa_id", "language", "doc_type_norm", "domain", "field", "subfield",
        "final_corpus_layer", "zona_triaje", "via_captacion", "margin_score", "rrf_score",
        "lex_score", "llm_decision", "snowball_rescued",
    ]:
        if extra in df.columns:
            out[extra] = df[extra].values
    return out
