# Checklist de Ejecución y Puntos de Pausa

## 1. Puntos de Pausa Interactivos (Antes de Ejecutar Cargas Pesadas)
1. **Fuente de datos y JOINs en ClickHouse:**
   - Confirmar si se usará ClickHouse local (`rag.works_flat` / `rag.works_academic_all`) o API REST de OpenAlex.
   - **Regla estricta:** Nunca ejecutar un `JOIN` en ClickHouse sin autorización previa del usuario. Usar lotes `id IN (...)` en su lugar.
2. **Delimitación temática, geográfica y temporal (Fase 0):**
   - Presentar el conteo preliminar de registros núcleo vs. periferia (`STRICT_CORE` / `EXTENDED_INTERDISCIPLINARY`), país (`MX` o global) y rango de años (`2010–2025` u otro) antes de lanzar el enriquecimiento completo.
3. **Padrón SNII y política de anonimización:**
   - Cuando aplique a México, confirmar si se cruza contra el Padrón Oficial SNII y si los entregables finales serán nominales o anonimizados (`--sin-autores`).

## 2. Verificación de Calidad (QA) Previa a Entrega
- [ ] `patch-visuals` aplicado: etiquetas completas en SOM (`som_frentes`, `som_instituciones`, `som_snii`), Aluvial SVG legible y sin traslapes, VOSviewer palabras clave sin `NaN`, VOSviewer SNII con `Overlay` por defecto y red de frentes interactiva generada.
- [ ] Cero columnas vacías con `N/D` o `N/A`; omisión limpia de pestañas opcionales sin señal empírica.
- [ ] Referencias bibliográficas verificadas 1:1 en OpenAlex y tono editorial sobrio sin superlativos.
- [ ] Todos los entregables compilados y validados con `verify-all` (descompresión gzip 100%, PDF `960×540 pt` en presentación, sin logos oficiales).

