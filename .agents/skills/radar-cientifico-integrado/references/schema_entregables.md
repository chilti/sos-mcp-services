# Esquema de Workspace y Entregables Finales

## Estructura de Entrada Esperada (`--workspace ./`)
- `./corpus.parquet`: Corpus canónico enriquecido (`id`, `doi`, `title`, `publication_year`, `type`, `cited_by_count`, `is_oa`, `oa_status`, `fwci`, `is_top_10`, `author_ids`, `institution_names`, `country_code`, `domain`, `field`, `subfield`, `topic`, `sdg_ids`, `referenced_works`).
- `./matrices/*.parquet` (opcional `investigadores_snii_*.parquet`, `indicadores_*.parquet`).
- `./reportes/`:
  - `exploracion/coupling/fronts_summary.csv` y `fronts_network.json`
  - `lineages_summary.csv` y `alluvial_lineages.html`
  - `som_frentes/`, `som_instituciones/`, `som_snii/` (cada uno con `som_state.json`, `som_profiles.csv`, `som_dashboard.html`)
  - `vosviewer_keywords.json`, `red_keywords_vosviewer.html`, `red_keywords_knomap.html`
  - `red_colaboracion_snii_vosviewer.html` (si aplica SNII)
  - `geopolitical_dashboard.html`, `oa_breakdown.html`, `sdg_impact_dashboard.html`, `growth_kinetics.html`
  - Figuras PNG (`*.png`) generadas por las skills analíticas.

## Entregables Finales Generados en la Raíz del Proyecto
1. `./REPORTE_RADAR_<TEMA>.md`: Manuscrito maestro en Markdown.
2. `./REPORTE_RADAR_<TEMA>.docx`: Documento Word compilado desde el Markdown/HTML editorial.
3. `./REPORTE_RADAR_<TEMA>.pdf`: PDF editorial multipágina compilado vía LibreOffice/Chrome.
4. `./REPORTE_INTEGRADO_<TEMA>.html`: Portal único autocontenido (estética clara GobMX sin logos oficiales, submódulos comprimidos gzip+base64 y tablas buscables exportables a CSV).
5. `./PRESENTACION_<TEMA>.html` y `./PRESENTACION_<TEMA>.pdf`: Presentación ejecutiva 16:9 (`960×540 pt`, `1280×720 px`), editable y con modo proyección en navegador.

