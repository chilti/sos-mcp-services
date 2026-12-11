---
name: radar-cientifico-integrado
description: >-
  Orquestador integral punta a punta para estudios cienciométricos temáticos o territoriales (México/SNII o global): coordina delimitación V3/OpenAlex local, detección multimodal de frentes Leiden y linajes aluviales AMI, cartografía Big SOM, red interactiva VOSviewer (Docs ↔ FWCI en modo Overlay), leyes clásicas, geopolítica, Acceso Abierto y ODS; aplica correcciones automáticas de renderizado y compila en un solo flujo el reporte en Markdown (.md), Word (.docx), PDF (.pdf), Portal HTML único autocontenido y Presentación Ejecutiva 16:9 estilo claro GobMX (con modo opcional --sin-autores).
---

# Radar Científico Integrado (Punta a Punta → HTML · Word · PDF · Presentación 16:9)

## Overview

Esta skill coordina el flujo completo de inteligencia científica desde la delimitación del campo y cosecha en OpenAlex/ClickHouse hasta la entrega sincronizada de todos los productos editoriales e interactivos en un tema nuevo:
1. Manuscrito técnico **Markdown (`.md`)** + **Word (`.docx`)** + **PDF (`.pdf`)**.
2. **Portal HTML único autocontenido** (`REPORTE_INTEGRADO_<TEMA>.html`) con estética clara editorial **GobMX** (sin escudos ni logos oficiales), submódulos comprimidos `gzip + base64` de carga perezosa y tablas buscables exportables a CSV.
3. **Presentación ejecutiva 16:9** (`960 × 540 pt`, `.html` editable + `.pdf` vía Chrome Headless) basada en [`plantilla_presentacion_16_9.html`](assets/plantilla_presentacion_16_9.html).

## Dependencies

Esta skill **no reimplementa** motores analíticos ya existentes; orquesta las siguientes skills instaladas:
- **Co-Diseño con Especialistas y Contexto del Dominio:** `domain-expert-codesign` (`./domain_context.yaml`, 5 macro-arquetipos y 3 Checkpoints para especialistas).
- **Delimitación y Cosecha:** `hybrid-field-delineation` (V3-Semantic + Cluster Canaries), `bibliometric-search-strategist`, `openalex-search-engineer` (ClickHouse local sin JOINs) y `openalex-harvester`.
- **Métricas y Leyes Clásicas:** `tlachia-metrics-engine` (35+ indicadores) y `classical-bibliometrics-laws` (Crecimiento Logístico, Bradford, Lotka, Price).
- **Frentes y Evolución Longitudinal:** `topics-research-fronts-intelligence` y `research-fronts-detection-expert` (Leiden + aluvial AMI).
- **Cartografía SOM:** `som-methodological-expert` (Big SOM + Vesanto), `som-trajectory-mapping` y `neural-longitudinal-mapping`.
- **Redes y Talento SNII:** `bibliometric-network-analyst` (VOSviewer / KnoMap) y `snii-identity-resolver` (cuando el estudio cubre México).
- **Dimensiones Complementarias:** `geopolitical-collaboration-analyst`, `open-access-monitor` y `sdg-impact-intelligence`.
- **Estructura Editorial:** `template-radar-frentes-investigacion`.

## Quick Start

```bash
# Desde el directorio raíz de esta skill (o pasando la ruta relativa al proyecto):
# 1. Corregir visualizaciones generadas en ./reportes/ (SOM, Aluvial SVG, VOSviewer)
uv run scripts/radar_integrado_cli.py patch-visuals --workspace ./ --fix-all

# 2. Compilar Word (.docx) y PDF (.pdf) desde el manuscrito Markdown
uv run scripts/radar_integrado_cli.py build-docx-pdf --workspace ./ --md ./REPORTE_RADAR_TEMA.md --tema TEMA

# 3. Ensamblar Portal HTML único GobMX
uv run scripts/radar_integrado_cli.py build-portal-html --workspace ./ --md ./REPORTE_RADAR_TEMA.md --tema TEMA --output ./REPORTE_INTEGRADO_TEMA.html

# 4. Verificar paridad y compresión de todos los entregables
uv run scripts/radar_integrado_cli.py verify-all --workspace ./ --tema TEMA
```

## Workflow (Punta a Punta con Puntos de Pausa)

Consulta [`references/checklist_ejecucion.md`](references/checklist_ejecucion.md) y [`references/schema_entregables.md`](references/schema_entregables.md) antes de iniciar.

### Fase 0–1: Encuadre del Dominio, Delimitación, Cosecha y Enriquecimiento (`./corpus.parquet`)
0. **[PAUSA 0 — Encuadre con Especialistas]** Si no existe `./domain_context.yaml`, aplicar `domain-expert-codesign` (preguntar si participan especialistas del área, audiencia/enfoque editorial, referente externo del sector e hitos/canales propios del dominio; inicializar `domain_context_cli.py init` para fijar política de *proceedings*/patentes/libros según el macro-arquetipo).
1. **[PAUSA 1]** Confirmar con el usuario fuente de datos (ClickHouse local vs. API OpenAlex) y **nunca ejecutar `JOIN` en ClickHouse sin autorización previa**.
2. Ejecutar `hybrid-field-delineation` + `openalex-search-engineer` (o `openalex-harvester`).
3. **[PAUSA 2 / Checkpoint 1]** Reportar conteo preliminar (`STRICT_CORE` / `EXTENDED_INTERDISCIPLINARY`), país (`MX` o global) y ventana temporal (y si `has_domain_experts: true`, exportar `export-checkpoint --stage 1_delineation`) antes de enriquecer referencias, `author_ids`, instituciones, `FWCI` y `ODS`.

### Fase 2–3: Frentes, SOM, Redes, Geopolítica, OA, ODS y SNII
4. **[PAUSA 3]** Si el estudio es de México, confirmar cruce con Padrón Oficial SNII (`snii-identity-resolver`), generación de red VOSviewer (`Docs ↔ FWCI`) y si los reportes finales llevarán nombres de autores o usarán `--sin-autores`.
5. Ejecutar `topics-research-fronts-intelligence`, `som-methodological-expert`, `classical-bibliometrics-laws`, `geopolitical-collaboration-analyst`, `open-access-monitor` y `sdg-impact-intelligence` según señal empírica.
6. Ejecutar **`radar_integrado_cli.py patch-visuals --workspace ./ --fix-all`** para asegurar:
   - Etiquetas completas en los tableros SOM (`som_frentes`, `som_instituciones`, `som_snii`) sin límite de 40 textos y con botón `Mostrar Todas`.
   - Diagrama aluvial SVG interactivo con ordenamiento dinámico por flujo.
   - Coordenadas acotadas en Python para la red de palabras clave VOSviewer (sin divergencia `NaN`), modo `Overlay` (`FWCI promedio`) por defecto en la red VOSviewer SNII, y red VOSviewer interactiva para los 55+ frentes de acoplamiento.

### Fase 4: Curaduría con Especialistas, Redacción y Compilación Unificada
6b. **[Checkpoint 2 y 3 — Especialistas]** Si `has_domain_experts: true` en `./domain_context.yaml`, exportar las guías de lectura experta de frentes/eras históricas (`2_fronts_history`) y opciones editoriales/enriquecimientos (`3_editorial_options`) mediante `domain-expert-codesign` antes de fijar la narrativa final.
7. Redactar `./REPORTE_RADAR_<TEMA>.md` siguiendo `template-radar-frentes-investigacion` e inyectando el contexto de `./domain_context.yaml` (tablas sin columnas `N/D`, referencias verificadas 1:1 en OpenAlex, tono sobrio sin superlativos).
8. Compilar `./REPORTE_RADAR_<TEMA>.docx` y `./REPORTE_RADAR_<TEMA>.pdf` (`build-docx-pdf`).
9. Ensamblar `./REPORTE_INTEGRADO_<TEMA>.html` (`build-portal-html`) con tema claro editorial GobMX.
10. Generar `./PRESENTACION_<TEMA>.html` y `./PRESENTACION_<TEMA>.pdf` (`build-deck` usando [`assets/plantilla_presentacion_16_9.html`](assets/plantilla_presentacion_16_9.html), `960 × 540 pt` vía Chrome Headless).
11. Correr `verify-all` y validar visualmente las láminas y pestañas clave.
12. *(Opcional para equipos multidisciplinarios)* Invocar **`research-onboarding-kit`** (`inspect -> build -> audit` en `./00_Kit_Equipo/`) para generar el Portal *offline* con audios conversacionales, 2 fichas interactivas por rol (**Especialista en el Dominio** y **Científico de Datos**), paquete NotebookLM y Mapa del Iceberg en el idioma del usuario.

