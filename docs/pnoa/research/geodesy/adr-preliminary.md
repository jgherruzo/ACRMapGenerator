# ADR (PRELIMINARY): Horizontal CRS and vertical reference — Córdoba PNOA LiDAR pilot

**Status:** PRELIMINARY — **not a release decision**. This ADR is based on officially documented sources only, reviewed before any tiles were downloaded or inspected. It is superseded by the definitive ADR (`docs/pnoa/research/geodesy/adr.md`, T-09) after raw tile inspection.

**Scope:** Pilot route `pilot/espiel_ss4.route.geojson` ("SS 4+7 Espiel, Rally Sierra Morena 2026", 4.82 km, N-502a/N-432A, Espiel, Córdoba province; ACR scenario `espiel_ss4`; route geometry in WGS84 lon/lat per the route file / D-0026).

**Owners / next steps:** lidar-data-specialist (T-08) inspects raw tiles and records header/VLR evidence; geodesy-specialist (T-09) issues the definitive ADR; spec-keeper (T-10) registers the binding ledger entries.

**Rule applied (SPEC 4.2 / D-0013):** vertical reference `unknown` blocks production use. This document does **not** mark the vertical reference as `verified`.

---

## 1. Horizontal CRS

### Decision (preliminary)

- **Working / target horizontal CRS for the pilot: `EPSG:25830` — ETRS89 / UTM zone 30N.**
- This confirms the working-CRS choice recorded in D-0026 and the SPEC 4.1 target, subject to the residual confirmations below. It is a documented-source decision, not a tile-inspection result.

### Cited basis

1. **EPSG Geodetic Parameter Dataset / epsg.io (EPSG:25830).** "ETRS89 / UTM zone 30N" (projected CRS). Geodetic CRS: ETRS89; datum: European Terrestrial Reference System 1989 ensemble; ellipsoid: GRS 1980. Area of use includes "Spain - mainland - onshore and offshore" (and Europe 6°W–0°W). Axes: Easting/Northing in metres. Scope: "Engineering survey, topographic mapping".  
   Source: https://epsg.io/25830 (accessed 2026-12-08).

2. **PNOA-LiDAR / CNIG catalogue (distribution).** The CNIG LiDAR download catalogue states: "Sistema de Referencia Geodésico: ETRS89 en la península, Illes Balears, Ceuta y Melilla, y REGCAN95 en Canarias (ambos sistemas compatibles con WGS84). Proyección UTM en el huso correspondiente." Córdoba province is on the Iberian Peninsula and falls in UTM zone 30N (husos 28/29/30/31 are offered; Córdoba corresponds to huso 30).  
   Source: https://centrodedescargas.cnig.es/CentroDescargas/catalogo.do?Serie=LIDAR (accessed 2026-12-08; page text "LiDAR - 1ª Cobertura").

3. **PNOA-LiDAR 3rd-coverage flight technical specification (IGN/CNIG, official).** Section 1 "SISTEMA GEODÉSICO DE REFERENCIA": "a) Sistema Geodésico de Referencia en la Península, Illes Balears, Ceuta y Melilla: ETRS89 Todo el trabajo se realizará en ETRS89, basándose exclusivamente en vértices REGENTE de la Red Geodésica Nacional"; "d) Proyección cartográfica UTM Referido al huso correspondiente a cada zona"; "e) Huso UTM a emplear Cada cuadrícula se entregará en su huso oficial. Las cuadrículas que caigan entre dos husos, se entregarán en ambos".  
   Source: "Especificaciones Técnicas para la realización del vuelo LiDAR..." (PNOA-LiDAR 3ª cobertura), IGN/CNIG, Ed. 1.1, 14/07/2022 (PDF metadata date 2024-03-07). https://pnoa.ign.es/resources/archivos/EspTec/230105-LID3-SPC-LID-0036-IGN_Ed_1.1_EETT.pdf (accessed 2026-12-08).

4. **PNOA-LiDAR 2nd-coverage flight technical specification (IGN, official, 2019 block).** Same structure: "ETRS89... UTM... Cada cuadrícula se realizará en su huso" (peninsula/Balearic/Ceuta/Melilla).  
   Source: https://pnoa.ign.es/resources/archivos/EspTec/181710_Especificaciones_VL_2019.pdf (accessed 2026-12-08).

5. **REDIAM (Junta de Andalucía) PNOA-LiDAR Andalucía page.** "El sistema geodésico de referencia es ETRS89 y proyección UTM huso 30 extendido para toda la región." (Andalusia is distributed by REDIAM on extended UTM zone 30). Córdoba lies within natural UTM zone 30N, so extended-zone-30 handling is consistent with EPSG:25830 for this pilot; but see residual uncertainty below.  
   Source: https://www.juntadeandalucia.es/medioambiente/portal/acceso-rediam/observacion-caracterizacion-territorio/observacion/bases-referencia-cartografica/cobertura-lidar (accessed 2026-12-08).

6. **Project decision / spec.** D-0026 records pilot working CRS EPSG:25830; SPEC 4.1 states "For Córdoba province, use ETRS89 / UTM zone 30N (EPSG:25830) as the target horizontal CRS, subject to confirming the source CRS and the existing ACRMapGenerator working CRS."

### Residual uncertainty (horizontal)

- **Actual tile CRS not inspected.** The definitive horizontal CRS must be read from the downloaded LAS/LAZ header/VLR (and any accompanying metadata) for the exact tiles used (T-08/T-09). Do not rely on this ADR alone.
- **ACR working CRS not re-confirmed here.** SPEC 4.1 requires confirming the existing ACRMapGenerator working CRS matches. This ADR does not inspect ACR code/config; that confirmation remains for the implementation/integration path (and must be consistent with EPSG:25830).
- **REDIAM "huso 30 extendido para toda la región".** REDIAM states extended UTM 30 for all Andalusia. For Córdoba (naturally zone 30) this is not expected to change the EPSG code, but it confirms a distribution convention; the actual CNIG-downloaded tile CRS must still be read from the file. If a tile were sourced from a REDIAM-local product rather than CNIG, its CRS/axis order/extent conventions must be verified from its own metadata.
- **Axis/order/encoding.** EPSG:25830 is Easting, Northing in metres. The LAS/LAZ CRS encoding (WKT/GeoTIFF VLR/EPSG code) must be confirmed on inspection (T-08).

**Preliminary horizontal conclusion:** EPSG:25830 is the correct target/working horizontal CRS for Córdoba province per official sources and project decision. Status: **documented, pending file-level confirmation** (not a metadata invention; not a substitute for T-09 inspection).

---

## 2. Vertical reference

### Status: `UNCONFIRMED`

The vertical reference is **not verified**. No value is invented. The conflicting official statements below prevent a defensible verified decision before inspecting the actual product metadata / LAS headers. Per SPEC 4.2 and D-0013, `vertical_reference_status: "unknown"` blocks production use.

### Documented candidates (official sources)

| Candidate | What the source states | Source (official) | Notes |
|---|---|---|---|
| **A. Orthometric heights, geoid EGM08 (product-level / catalogue / specs table)** | "Sistema de Referencia Geodésico... Proyección UTM en el huso correspondiente. Alturas ortométricas." (CNIG LiDAR 1st-coverage catalogue page). | CNIG download catalogue, LiDAR 1ª cobertura: https://centrodedescargas.cnig.es/CentroDescargas/catalogo.do?Serie=LIDAR (accessed 2026-12-08). | Distribution/catalogue statement; no geoid model named on this page. |
| **A2. Orthometric heights, EGM08 (PNOA-LiDAR specs table, all coverages)** | "Sistema de referencia altimétrico \| Altitudes ortométricas, geoide de referencia EGM08" (row shown for Primera/Segunda/Tercera cobertura). | PNOA-LiDAR Especificaciones técnicas: https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas (accessed 2026-12-08). | Product-level summary table; does not by itself prove the per-tile LAS vertical datum encoding. |
| **B. Ellipsoidal heights referenced to ETRS89 (GRS80 ellipsoid) (flight/acquisition specs)** | "c Altitudes elipsoidales Los datos serán entregados en alturas elipsoidales referidas a ETRS89 (elipsoide GRS80)". | PNOA-LiDAR 3ª cobertura, Especificaciones Técnicas vuelo LiDAR, IGN/CNIG, Ed. 1.1, 14/07/2022: https://pnoa.ign.es/resources/archivos/EspTec/230105-LID3-SPC-LID-0036-IGN_Ed_1.1_EETT.pdf (accessed 2026-12-08), section 1.c. | Flight/delivery specification. "Entregados" (delivered) is explicit but applies to the flight-deliverable context of this spec. |
| **B2. Ellipsoidal heights ETRS89 (GRS80) (2nd-coverage flight spec example)** | "c Altitudes elipsoidales Se utilizarán únicamente alturas elipsoidales referidas a ETRS89 en todos los procesos de cálculo (elipsoide GRS80)". | PNOA-LiDAR 2ª cobertura (2019, CyL block example), Especificaciones Técnicas vuelo LiDAR: https://pnoa.ign.es/resources/archivos/EspTec/181710_Especificaciones_VL_2019.pdf (accessed 2026-12-08), section 1.c. | States "en todos los procesos de cálculo" (during processing); not identical wording to "entregados". |
| **C. Orthometric heights in final/classified product, converted from ellipsoidal using EGM2008-REDNAP (3rd-coverage classification spec)** | "c Cotas ortométricas Se utilizarán únicamente cotas ortométricas en todos los procesos de cálculo y en los productos finales"; "d ... Para realizar la transformación de alturas elipsoidales a cotas ortométricas, se utilizará el modelo de geoide EGM2008- REDNAP (Adaptación del geoide mundial EGM08 a España)". | PNOA-LiDAR 3ª cobertura, Especificaciones Técnicas de la clasificación, IGN, Ed. 2.0, 20/03/2026: http://pnoa.ign.es/resources/archivos/EspTec/Especificaciones_tecnicas_clasificacion-LID3.pdf (accessed 2026-12-08), sections 1.c-1.d. | Explicitly describes ellipsoidal→orthometric conversion for classified/final 3rd-coverage products and names the geoid model as EGM2008-REDNAP. This is a strong candidate for 3rd-coverage *final* products, but it is coverage-specific and does not by itself certify the Córdoba pilot tiles. |
| **D. Orthometric Z, REDIAM Andalucía distribution** | "Los datos se proporcionan con coordenada Z corrrespondiente a las altitudes Ortométricas." Also: "2. Cambio de datum de la coordenada Z (de altitudes elipsoidales a ortométricas)." CRS stated as "ETRS89 y proyección UTM huso 30 extendido para toda la región". | REDIAM (Junta de Andalucía), "Cobertura LiDAR": https://www.juntadeandalucia.es/medioambiente/portal/acceso-rediam/observacion-caracterizacion-territorio/observacion/bases-referencia-cartografica/cobertura-lidar (accessed 2026-12-08). | REDIAM distribution is explicit about orthometric Z and an ellipsoidal→orthometric conversion step; geoid model is not named on this page. REDIAM products may be a different distribution/processing lineage than CNIG-downloaded tiles. |

### The conflict (explicit)

The official sources are not uniform:

- **Orthometric / geoid-stated (catalogue & product summaries):** CNIG catalogue says "Alturas ortométricas"; PNOA specs table says "Altitudes ortométricas, geoide de referencia EGM08"; REDIAM says "altitudes Ortométricas" and describes a Z datum change from ellipsoidal to orthometric.
- **Ellipsoidal (flight/acquisition specs):** PNOA 3rd-coverage flight spec says "alturas elipsoidales referidas a ETRS89 (elipsoide GRS80)"; PNOA 2nd-coverage 2019 flight spec says "alturas elipsoidales referidas a ETRS89... en todos los procesos de cálculo (elipsoide GRS80)".

**Plausible reconciliation (HYPOTHESIS, not a decision):** the flight/acquisition deliverable may be ellipsoidal (GRS80/ETRS89), while the final distributed/classified product is converted to orthometric heights using EGM2008-REDNAP (per 3rd-coverage classification spec) / "EGM08" (per specs table). REDIAM explicitly states it performs the ellipsoidal→orthometric datum change. This would explain why both "ellipsoidal" and "orthometric" appear in official documentation. **However, this hypothesis is not verified for the pilot tiles.** It must not be used as an implicit vertical transform, offset, or datum assignment.

### Why this remains UNCONFIRMED (blocking for verification)

- The pilot tile set / coverage / distribution lineage is not yet fixed (tiles UNCONFIRMED in T-03; 3rd coverage preferred but not downloaded).
- "EGM08" (specs table) and "EGM2008-REDNAP (Adaptación del geoide mundial EGM08 a España)" (3rd-coverage classification spec) are related but not textually identical identifiers; the exact geoid realization used for the delivered product must be confirmed from product metadata.
- CNIG-distributed tiles and REDIAM-distributed tiles may have different processing lineages (REDIAM states it performs Z datum change; CNIG 3rd-coverage classification also states orthometric final products). The pilot must use the metadata of the actual source used.
- The LAS/LAZ file itself may or may not carry an explicit vertical CRS/datum in VLR/WKT; absence of VLR evidence is not proof of orthometric or ellipsoidal.
- No tile has been inspected (no download yet; T-08 pending).

### What evidence would settle it (for T-08 / T-09)

T-09 (geodesy-specialist, definitive ADR) may mark vertical reference `verified` **only** with cited evidence. The minimum evidence to settle the question:

1. **LAS/LAZ header + CRS/VLR evidence (primary, file-level):** read the exact downloaded tiles' LAS header (LAS version, PDRF, CRS GeoTIFF keys / OGC WKT VLR / GeoKeyDirectoryTag). Record: is a vertical CRS/datum/geoid encoded? If yes, cite the exact VLR/WKT string/value. If no, record "no vertical CRS encoded in VLR" (this does NOT by itself prove the datum).
2. **CNIG product metadata for the exact tile/coverage:** the CNIG download "detalleArchivo"/metadata page for the specific tile(s), or the official product metadata/XML shipped with the download, stating vertical reference/geoid. Cite the exact URL/field/sentence.
3. **Coverage-specific official spec matching the actual product:** confirm whether the tile is 1st/2nd/3rd coverage and which distribution (CNIG vs REDIAM). Then cite the matching official spec: for 3rd-coverage CNIG final classified product, the classification spec (Ed. 2.0, 2026-03-23) is the strongest official statement found so far (orthometric, EGM2008-REDNAP). For REDIAM-distributed Andalusia product, the REDIAM page is the distribution statement (orthometric, geoid not named on page) plus any per-product metadata.
4. **Cross-check (consistency, not a datum proof):** compare a small set of LAS Z values against an independent orthometric reference (e.g., IGN/Red Geodésica/MDT reference) at known points — only as a consistency check supporting (not replacing) metadata evidence. Any comparison must define acceptance thresholds after confirming product accuracy (SPEC 15 / SPEC 4.2).
5. **Decision rule for T-09:** if (1)-(3) consistently identify the same vertical reference (e.g., orthometric heights, EGM2008-REDNAP / EPSG compound as encoded), record it as `verified` with citations and the exact transformation/grid if any was applied. If sources disagree, or VLR is absent and product metadata is ambiguous, keep `vertical_reference_status: "unknown"` and report both candidates.

**Who reads it:** T-08 (lidar-data-specialist) runs `inspect` on raw tiles and extracts/reports the header/VLR/metadata evidence; T-09 (geodesy-specialist) makes the binding vertical determination from that evidence plus cited official sources.

---

## 3. Consequences

- **`vertical_reference_status` = `unknown` (current).** This is the only defensible status before inspection.
- **Production use is blocked** while vertical reference is unknown (SPEC 4.2, D-0013). The dataset must not be treated as production-ready.
- **Pilot preprocessing may proceed for testing only** with an explicit warning and a documented comparison against a trusted benchmark (SPEC 4.2). Any pilot output produced before vertical verification must carry `vertical_reference_status: "unknown"` in its manifest/metadata and must not be presented as production-validated.
- **No vertical transformation is applied now.** No offset, no geoid grid, no Z rescaling, no datum reassignment. Original Z values in original source files are immutable (SPEC 3.2 / 4.2).
- **Horizontal CRS can be used as working target (EPSG:25830)** for planning/preprocessing configuration, but file-level CRS must be confirmed on inspection before any reprojection claim is made.
- **T-09 must not "verify" by assumption.** A plausible reconciliation (ellipsoidal capture → orthometric final product via EGM2008-REDNAP) exists in official docs, but it is not proof for the specific pilot tiles.

---

## 4. Sources

Official sources consulted (accessed 2026-12-08 unless noted):

- CNIG Centro de Descargas — LiDAR 1ª Cobertura catalogue page (CRS/vertical statement "Alturas ortométricas"; download grid): https://centrodedescargas.cnig.es/CentroDescargas/catalogo.do?Serie=LIDAR
- PNOA-LiDAR — Especificaciones técnicas (summary table: "Altitudes ortométricas, geoide de referencia EGM08"; coverage parameters): https://pnoa.ign.es/pnoa-lidar/especificaciones-tecnicas
- PNOA-LiDAR — Presentación: https://pnoa.ign.es/pnoa-lidar/presentacion
- PNOA-LiDAR 3ª cobertura — Estado/description: https://pnoa.ign.es/pnoa-lidar/tercera-cobertura
- IGN/CNIG — Especificaciones Técnicas vuelo LiDAR, 3ª cobertura (Ed. 1.1, 14/07/2022; PDF metadata 2024-03-07). Section 1.c: ellipsoidal heights ETRS89 (GRS80): https://pnoa.ign.es/resources/archivos/EspTec/230105-LID3-SPC-LID-0036-IGN_Ed_1.1_EETT.pdf
- IGN — Especificaciones Técnicas vuelo LiDAR, 2ª cobertura 2019 (17/10/2018; PDF metadata 2024-10-02). Section 1.c: ellipsoidal heights ETRS89 (GRS80) in calculation processes: https://pnoa.ign.es/resources/archivos/EspTec/181710_Especificaciones_VL_2019.pdf
- IGN — Especificaciones técnicas de la clasificación datos LiDAR 3ª cobertura (Ed. 2.0, 20/03/2026). Sections 1.c-1.d: orthometric heights in final products; EGM2008-REDNAP geoid for ellipsoidal→orthometric transformation: http://pnoa.ign.es/resources/archivos/EspTec/Especificaciones_tecnicas_clasificacion-LID3.pdf
- IGN/CNIG — 3rd-coverage block-specific flight spec (Cataluña, Ed. 1.1, 2023-01-05; PDF metadata 2023-07-03) (confirms same geodetic frame structure): https://pnoa.ign.es/resources/archivos/EspTec/2022__Especificaciones_VL_Catalu%C3%B1a.pdf
- REDIAM (Junta de Andalucía) — Cobertura LiDAR (ETRS89, UTM huso 30 extendido; orthometric Z; explicit Z datum change from ellipsoidal to orthometric): https://www.juntadeandalucia.es/medioambiente/portal/acceso-rediam/observacion-caracterizacion-territorio/observacion/bases-referencia-cartografica/cobertura-lidar
- REDIAM — Modelos Digitales de Elevaciones (context, PNOA-LiDAR Andalucía 2020-21): https://www.juntadeandalucia.es/medioambiente/portal/acceso-rediam/geoportal/raster-formato-cog/bases-referencia-y-elevaciones/modelos-digitales-elevaciones
- EPSG Geodetic Parameter Dataset — EPSG:25830 (ETRS89 / UTM zone 30N): https://epsg.io/25830
- Project sources (internal, non-authoritative for datum): `docs/pnoa/SPEC.md` sections 4.1/4.2/4.3/15; `docs/pnoa/decisions-ledger.yaml` D-0013, D-0026; `docs/pnoa/research/sources/tiles.md` (T-03, notes the same conflict).

**Not used as evidence:** no raw tile inspection, no LAS header/VLR, no download, no unofficial forum/wiki, no assumed transformation.
